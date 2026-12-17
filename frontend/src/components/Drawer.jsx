import { useEffect } from "react";
import Table from "./Table";
import { Market, Margin, Profit } from "./common";
import {
  KINDS, fullDate, num, pct, periodLabel, rub, rub2,
} from "../format";

export function Drawer({ title, subtitle, onClose, children }) {
  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <div className="overlay" onClick={onClose}>
      <aside
        className="drawer"
        role="dialog"
        aria-label={title}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="drawer-head">
          <div>
            <h2>{title}</h2>
            {subtitle && <p>{subtitle}</p>}
          </div>
          <button className="x" onClick={onClose} aria-label="Закрыть">
            ✕
          </button>
        </div>
        {children}
      </aside>
    </div>
  );
}

const lots = (line) =>
  line.allocations
    .map((a) => `${a.qty - a.returned} × ${rub(a.unit_cost)}`)
    .join(" + ") || "—";

const base = [
  { key: "date", label: "Дата", left: true,
    render: (r) => fullDate(r.date) },
  { key: "marketplace", label: "Площадка", left: true,
    render: (r) => <Market code={r.marketplace} /> },
  { key: "product", label: "Товар", left: true },
];

const METRICS = {
  revenue: {
    title: "Выручка",
    formula: "Цена продажи × количество, за вычетом возвратов.",
    total: "revenue",
    columns: [
      { key: "units", label: "Шт.", render: (r) => num(r.units) },
      { key: "price", label: "Цена", render: (r) => rub2(r.price) },
      { key: "revenue", label: "Выручка", render: (r) => rub(r.revenue) },
    ],
  },
  cogs: {
    title: "Себестоимость (FIFO)",
    formula: "Списываем самые ранние партии закупки первыми.",
    total: "cogs",
    columns: [
      { key: "units", label: "Шт.", render: (r) => num(r.units) },
      { key: "lots", label: "Из каких партий", render: lots },
      { key: "cogs", label: "Себестоимость", render: (r) => rub(r.cogs) },
    ],
  },
  expenses: {
    title: "Расходы площадок",
    formula: "Комиссия + логистика + реклама + прочее.",
    total: "expenses",
    columns: [
      ...Object.entries(KINDS).map(([key, label]) => ({
        key, label, render: (r) => rub(r[key]),
      })),
      { key: "expenses", label: "Итого", render: (r) => rub(r.expenses) },
    ],
  },
  profit: {
    title: "Прибыль",
    formula: "Выручка − себестоимость − расходы площадок.",
    total: "profit",
    columns: [
      { key: "revenue", label: "Выручка", render: (r) => rub(r.revenue) },
      { key: "cogs", label: "Себест.", render: (r) => rub(r.cogs) },
      { key: "expenses", label: "Расходы", render: (r) => rub(r.expenses) },
      { key: "profit", label: "Прибыль",
        render: (r) => <Profit value={r.profit} /> },
    ],
  },
};

export function MetricDetail({
  metric, sales, kpi, period, onClose,
}) {
  const spec = METRICS[metric];
  const sum = (key) => sales.reduce((acc, r) => acc + r[key], 0);
  const footer = { date: "Итого" };
  spec.columns.forEach((c) => {
    if (c.key !== "lots" && c.key !== "price") {
      footer[c.key] = c.key === "units" ? num(sum(c.key)) : rub(sum(c.key));
    }
  });
  const loose = kpi.unallocated || 0;
  return (
    <Drawer
      onClose={onClose}
      title={spec.title}
      subtitle={`${periodLabel(period)} · показатель: ${rub(kpi[spec.total])}`}
    >
      <div className="formula">{spec.formula}</div>
      <Table
        columns={[...base, ...spec.columns]}
        rows={[...sales].sort((a, b) => b.date.localeCompare(a.date))}
        footer={footer}
      />
      {loose > 0 && metric !== "revenue" && metric !== "cogs" && (
        <p className="hint">
          Дополнительно учтены расходы без привязки к продаже: {rub(loose)}.
        </p>
      )}
    </Drawer>
  );
}

export function StockDetail({ stock, kpi, onClose }) {
  return (
    <Drawer
      onClose={onClose}
      title="Деньги в остатках"
      subtitle={`${num(kpi.stock_units)} шт. на ${rub(kpi.stock_value)}`}
    >
      {stock.map((s) => (
        <div key={s.product_id}>
          <h3 className="sub">{s.product} · {rub(s.value)}</h3>
          <Table
            columns={[
              { key: "date", label: "Партия от", left: true,
                render: (r) => fullDate(r.date) },
              { key: "remaining", label: "Осталось, шт.",
                render: (r) => `${r.remaining} из ${r.qty}` },
              { key: "unit_cost", label: "Цена",
                render: (r) => rub2(r.unit_cost) },
              { key: "value", label: "Стоимость",
                render: (r) => rub(r.value) },
            ]}
            rows={s.lots.map((l) => ({ ...l, id: l.lot_id }))}
          />
        </div>
      ))}
    </Drawer>
  );
}

export function SaleDetail({ sale, onClose }) {
  const costRows = sale.allocations.map((a) => ({ ...a, id: a.lot_id }));
  return (
    <Drawer
      onClose={onClose}
      title={`Продажа ${sale.product}`}
      subtitle={`${fullDate(sale.date)} · ${num(sale.qty)} шт. × ${
        rub2(sale.price)}`}
    >
      <div className="formula">
        Выручка {rub(sale.revenue)} − себестоимость {rub(sale.cogs)} −
        расходы {rub(sale.expenses)} = <Profit value={sale.profit} />
        {" "}(маржа <Margin value={sale.margin} />)
      </div>
      <h3 className="sub">Списание по FIFO</h3>
      <Table
        columns={[
          { key: "receipt_date", label: "Партия от", left: true,
            render: (r) => fullDate(r.receipt_date) },
          { key: "qty", label: "Списано, шт.", render: (r) => num(r.qty) },
          { key: "returned", label: "Возврат, шт.",
            render: (r) => num(r.returned) },
          { key: "unit_cost", label: "Цена",
            render: (r) => rub2(r.unit_cost) },
          { key: "sum", label: "Сумма",
            render: (r) => rub((r.qty - r.returned) * r.unit_cost) },
        ]}
        rows={costRows}
        empty="Нет закупочных партий"
      />
      {sale.shortage > 0 && (
        <p className="error">
          Не хватило партий на {sale.shortage} шт. — добавьте поступление.
        </p>
      )}
      <h3 className="sub">Расходы площадки</h3>
      <Table
        columns={[
          { key: "k", label: "Вид", left: true, render: (r) => r.label },
          { key: "v", label: "Сумма", render: (r) => rub(r.value) },
        ]}
        rows={Object.entries(KINDS)
          .map(([key, label]) => ({ id: key, label, value: sale[key] }))
          .filter((r) => r.value > 0)}
        empty="Расходов нет"
        footer={{ k: "Итого", v: rub(sale.expenses) }}
      />
    </Drawer>
  );
}

export function ProductDetail({ product, sales, onClose }) {
  const sum = (k) => sales.reduce((acc, r) => acc + r[k], 0);
  const revenue = sum("revenue");
  const profit = sum("profit");
  return (
    <Drawer
      onClose={onClose}
      title={product.name}
      subtitle={`Прибыль ${rub(profit)} · маржа ${pct(
        revenue ? (profit / revenue) * 100 : 0)}`}
    >
      <Table
        columns={[
          ...base.slice(0, 2),
          { key: "units", label: "Шт.", render: (r) => num(r.units) },
          { key: "revenue", label: "Выручка",
            render: (r) => rub(r.revenue) },
          { key: "cogs", label: "Себест.", render: (r) => rub(r.cogs) },
          { key: "expenses", label: "Расходы",
            render: (r) => rub(r.expenses) },
          { key: "profit", label: "Прибыль",
            render: (r) => <Profit value={r.profit} /> },
        ]}
        rows={[...sales].sort((a, b) => b.date.localeCompare(a.date))}
        empty="Продаж за период нет"
      />
    </Drawer>
  );
}
