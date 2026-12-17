# Выкладка на сервер Ubuntu (без Docker)

Подойдёт любой VPS с Ubuntu 22.04 или 24.04 (1 ГБ памяти достаточно).
Схема: nginx раздаёт сайт и передаёт запросы `/api` серверу на
Python, который работает как служба systemd.

## 1. Загрузить проект на сервер

На своём компьютере (подставьте пользователя и IP):

```bash
scp mp-analytics.zip ubuntu@IP-СЕРВЕРА:~
ssh ubuntu@IP-СЕРВЕРА
```

## 2. Распаковать и установить

На сервере:

```bash
sudo apt-get update && sudo apt-get install -y unzip
unzip mp-analytics.zip
cd mp-analytics
sudo BASIC_AUTH_USER=admin BASIC_AUTH_PASSWORD='ВашПароль' \
  bash deploy/install.sh
```

Если есть домен, добавьте `DOMAIN=example.com` к переменным.
Установка занимает несколько минут. В конце скрипт напишет адрес.

Пароль нужен обязательно: в самой системе входа нет, и без пароля
ваши финансовые данные увидит любой, кто знает адрес.

## 3. Ключи Ozon и Wildberries

```bash
sudo nano /opt/mp-analytics/backend/.env
sudo systemctl restart mp-analytics
```

## 4. Открыть сайт

Зайдите на `http://IP-СЕРВЕРА/`, введите логин и пароль.

## 5. HTTPS (если есть домен)

Домен должен уже указывать на IP сервера.

```bash
sudo apt-get install -y certbot python3-certbot-nginx
sudo certbot --nginx -d example.com
```

## Полезные команды

```bash
sudo systemctl status mp-analytics 
sudo journalctl -u mp-analytics -f
sudo systemctl restart mp-analytics
sudo ufw allow OpenSSH && sudo ufw allow 'Nginx Full' && sudo ufw enable
```

## Обновление версии

Загрузите новый архив, распакуйте и снова запустите
`sudo bash deploy/install.sh`. Данные и `.env` сохранятся.

## Резервная копия

Все данные лежат в одном файле:

```bash
sudo cp /opt/mp-analytics/backend/data/app.db ~/app-backup.db
```
