const money = new Intl.NumberFormat("ru-RU", {
  style: "currency",
  currency: "RUB",
  maximumFractionDigits: 0,
});
const money2 = new Intl.NumberFormat("ru-RU", {
  style: "currency",
  currency: "RUB",
  minimumFractionDigits: 2,
});
const plain = new Intl.NumberFormat("ru-RU");

export const rub = (v) => money.format(v ?? 0);
export const rub2 = (v) => money2.format(v ?? 0);
export const num = (v) => plain.format(v ?? 0);
export const pct = (v) => `${(v ?? 0).toFixed(1).replace(".", ",")}%`;

export const MP = {
  ozon: { label: "Ozon", color: "var(--ozon)" },
  wb: { label: "Wildberries", color: "var(--wb)" },
};

export const KINDS = {
  commission: "Комиссия",
  logistics: "Логистика",
  advertising: "Реклама",
  other: "Прочее",
};

export const iso = (d) => {
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${d.getFullYear()}-${m}-${day}`;
};

export const shortDate = (s) => `${s.slice(8, 10)}.${s.slice(5, 7)}`;
export const fullDate = (s) => `${shortDate(s)}.${s.slice(0, 4)}`;

export const PRESETS = [
  { key: "week", label: "7 дней" },
  { key: "month", label: "Этот месяц" },
  { key: "30", label: "30 дней" },
  { key: "all", label: "Всё время" },
];

export function presetRange(key) {
  const today = new Date();
  const back = (n) => {
    const d = new Date(today);
    d.setDate(d.getDate() - n);
    return iso(d);
  };
  if (key === "week") return { key, from: back(6), to: iso(today) };
  if (key === "30") return { key, from: back(29), to: iso(today) };
  if (key === "all") return { key, from: "", to: "" };
  const first = new Date(today.getFullYear(), today.getMonth(), 1);
  return { key: "month", from: iso(first), to: iso(today) };
}

export function periodLabel({ from, to }) {
  if (!from && !to) return "за всё время";
  return `${from ? fullDate(from) : "…"} — ${to ? fullDate(to) : "…"}`;
}

export const plural = (n, one, few, many) => {
  const m10 = n % 10;
  const m100 = n % 100;
  if (m10 === 1 && m100 !== 11) return one;
  if (m10 >= 2 && m10 <= 4 && (m100 < 12 || m100 > 14)) return few;
  return many;
};
