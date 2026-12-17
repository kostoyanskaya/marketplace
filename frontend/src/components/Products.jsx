import { useMemo, useState } from "react";
import Table from "./Table";
import { Margin, Profit } from "./common";
import { MP, num, rub } from "../format";

const FIELDS = ["units", "revenue", "cogs", "expenses", "profit"];

function aggregate(lines, stockByProduct) {
  const groups = new Map();
  for (const line of lines) {
    const row = groups.get(line.product_id) || {
      product_id: line.product_id, name: line.product,
      units: 0, revenue: 0, cogs: 0, expenses: 0, profit: 0,
    };
    FIELDS.forEach((f) => { row[f] += line[f]; });
    groups.set(line.product_id, row);
  }
  return [...groups.values()].map((r) => ({
    ...r,
    margin: r.revenue ? (r.profit / r.revenue) * 100 : 0,
    stock_qty: stockByProduct[r.product_id]?.qty ?? 0,
    stock_value: stockByProduct[r.product_id]?.value ?? 0,
  })).sort((a, b) => b.profit - a.profit);
}

export default function Products({ summary, sales, stock, onProduct }) {
  const [mp, setMp] = useState("all");
  const rows = useMemo(() => {
    if (mp === "all") return summary.by_product;
    const byProduct = Object.fromEntries(stock.map((s) => [s.product_id, s]));
    return aggregate(sales.filter((s) => s.marketplace === mp), byProduct);
  }, [mp, summary, sales, stock]);

  const columns = [
    { key: "name", label: "Товар", left: true },
    { key: "units", label: "Продано, шт.", render: (r) => num(r.units) },
    { key: "revenue", label: "Выручка", render: (r) => rub(r.revenue) },
    { key: "cogs", label: "Себестоимость", render: (r) => rub(r.cogs) },
    { key: "expenses", label: "Расходы", render: (r) => rub(r.expenses) },
    { key: "profit", label: "Прибыль",
      render: (r) => <Profit value={r.profit} /> },
    { key: "margin", label: "Маржа",
      render: (r) => <Margin value={r.margin} /> },
    { key: "stock_qty", label: "Остаток, шт.",
      render: (r) => num(r.stock_qty) },
    { key: "stock_value", label: "Остаток, ₽",
      render: (r) => rub(r.stock_value) },
  ];

  return (
    <>
      <div className="bar-head">
        <div className="seg-ctl">
          {[["all", "Все площадки"], ["ozon", MP.ozon.label],
            ["wb", MP.wb.label]].map(([key, label]) => (
            <button
              key={key}
              className={"chip" + (mp === key ? " active" : "")}
              onClick={() => setMp(key)}
            >
              {label}
            </button>
          ))}
        </div>
      </div>
      <Table
        columns={columns}
        rows={rows.map((r) => ({ ...r, id: r.product_id }))}
        onRowClick={(r) => r.product_id && onProduct(r.product_id)}
        empty="За выбранный период продаж нет"
      />
    </>
  );
}
