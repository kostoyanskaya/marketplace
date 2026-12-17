#!/usr/bin/env bash
# Установка на Ubuntu 22.04 / 24.04 без Docker. Запускать через sudo.
#
# Необязательные переменные:
#   DOMAIN               имя сайта (по умолчанию любой адрес)
#   BASIC_AUTH_USER      логин для входа на сайт
#   BASIC_AUTH_PASSWORD  пароль для входа на сайт
set -euo pipefail

APP_DIR=/opt/mp-analytics
APP_USER=mpapp
DOMAIN="${DOMAIN:-_}"
SRC="$(cd "$(dirname "$0")/.." && pwd)"

if [ "$(id -u)" -ne 0 ]; then
  echo "Запустите через sudo: sudo bash deploy/install.sh" >&2
  exit 1
fi

echo "==> Системные пакеты"
apt-get update -y
apt-get install -y python3 python3-venv python3-pip nginx rsync curl \
  apache2-utils

node_major=0
if command -v node >/dev/null; then
  node_major="$(node -v | sed 's/v\([0-9]*\).*/\1/')"
fi
if [ "$node_major" -lt 18 ]; then
  echo "==> Node.js 20"
  curl -fsSL https://deb.nodesource.com/setup_20.x | bash -
  apt-get install -y nodejs
fi

echo "==> Копирую проект в $APP_DIR"
id -u "$APP_USER" >/dev/null 2>&1 || \
  useradd --system --home "$APP_DIR" --shell /usr/sbin/nologin "$APP_USER"
mkdir -p "$APP_DIR"
rsync -a --delete \
  --exclude node_modules --exclude .venv --exclude dist \
  --exclude backend/data --exclude backend/.env \
  "$SRC/" "$APP_DIR/"
if [ ! -f "$APP_DIR/backend/.env" ]; then
  cp "$APP_DIR/backend/.env.example" "$APP_DIR/backend/.env"
fi
mkdir -p "$APP_DIR/backend/data"

echo "==> Бэкенд (Python)"
python3 -m venv "$APP_DIR/backend/.venv"
"$APP_DIR/backend/.venv/bin/pip" install -q --upgrade pip
"$APP_DIR/backend/.venv/bin/pip" install -q \
  -r "$APP_DIR/backend/requirements.txt"

echo "==> Фронтенд (сборка)"
cd "$APP_DIR/frontend"
npm ci --no-audit --no-fund
npm run build

chown -R "$APP_USER":"$APP_USER" "$APP_DIR"
chmod 600 "$APP_DIR/backend/.env"

echo "==> Служба systemd"
cp "$APP_DIR/deploy/mp-analytics.service" /etc/systemd/system/
systemctl daemon-reload
systemctl enable mp-analytics
systemctl restart mp-analytics

echo "==> nginx"
if [ -n "${BASIC_AUTH_USER:-}" ] && [ -n "${BASIC_AUTH_PASSWORD:-}" ]; then
  htpasswd -bc /etc/nginx/mp-analytics.htpasswd \
    "$BASIC_AUTH_USER" "$BASIC_AUTH_PASSWORD"
  cat > /etc/nginx/mp-analytics-auth.conf <<'AUTH'
auth_basic "Marketplace analytics";
auth_basic_user_file /etc/nginx/mp-analytics.htpasswd;
AUTH
else
  : > /etc/nginx/mp-analytics-auth.conf
  echo "ВНИМАНИЕ: пароль на сайт не задан, данные видны всем."
fi
sed "s/__DOMAIN__/$DOMAIN/" "$APP_DIR/deploy/nginx.conf" \
  > /etc/nginx/sites-available/mp-analytics
ln -sf /etc/nginx/sites-available/mp-analytics \
  /etc/nginx/sites-enabled/mp-analytics
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl reload nginx

echo
echo "Готово. Откройте http://${DOMAIN/_/<IP-сервера>}/"
echo "Токены площадок: sudo nano $APP_DIR/backend/.env"
echo "Затем: sudo systemctl restart mp-analytics"
