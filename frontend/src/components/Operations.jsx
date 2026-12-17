import { useState } from "react";
import Table from "./Table";
import { Market, Margin, Profit } from "./common";
import { fullDate, num, rub, rub2 } from "../format";

export default function Operations({
  sales, receipts, onSale, onAdd,
}) {
  const [view, setView] = useState("sales");
  const orderedSales = [...sales].sort(
    (a, b) => b.date.localeCompare(a.date) || b.id - a.id
  );

  const saleColumns = [
    { key: "date", label: "Дата", left: true,
      render: (r) => fullDate(r.date) },
    { key: "marketplace", label: "Площадка", left: true,
      render: (r) => <Market code={r.marketplace} /> },
    { key: "product", label: "Товар", left: true },
    { key: "qty", label: "Кол-во",
      render: (r) => num(r.qty) + (r.returned ? ` (−${r.returned})` : "") },
    { key: "price", label: "Цена", render: (r) => rub2(r.price) },
    { key: "revenue", label: "Выручка", render: (r) => rub(r.revenue) },
    { key: "cogs", label: "Себестоимость", render: (r) => rub(r.cogs) },
    { key: "expenses", label: "Расходы", render: (r) => rub(r.expenses) },
    { key: "profit", label: "Прибыль",
      render: (r) => <Profit value={r.profit} /> },
    { key: "margin", label: "Маржа",
      render: (r) => <Margin value={r.margin} /> },
  ];

  const receiptColumns = [
    { key: "date", label: "Дата", left: true,
      render: (r) => fullDate(r.date) },
    { key: "product", label: "Товар", left: true },
    { key: "supplier", label: "Источник", left: true,
      render: (r) => r.supplier || "—" },
    { key: "qty", label: "Кол-во", render: (r) => num(r.qty) },
    { key: "unit_cost", label: "Цена закупки",
      render: (r) => rub2(r.unit_cost) },
    { key: "sum", label: "Сумма",
      render: (r) => rub(r.qty * r.unit_cost) },
  ];

  return (
    <>
      <div className="bar-head">
        <div className="seg-ctl">
          <button
            className={"chip" + (view === "sales" ? " active" : "")}
            onClick={() => setView("sales")}
          >
            Продажи · {sales.length}
          </button>
          <button
            className={"chip" + (view === "receipts" ? " active" : "")}
            onClick={() => setView("receipts")}
          >
            Поступления · {receipts.length}
          </button>
        </div>
        <div className="seg-ctl">
          <button className="btn" onClick={() => onAdd("receipt")}>
            + Поступление
          </button>
          <button className="btn mint" onClick={() => onAdd("sale")}>
            + Продажа
          </button>
        </div>
      </div>
      {view === "sales" ? (
        <Table
          columns={saleColumns}
          rows={orderedSales}
          onRowClick={(r) => onSale(r.id)}
          empty="За выбранный период продаж нет"
        />
      ) : (
        <Table columns={receiptColumns} rows={receipts}
               empty="Поступлений нет" />
      )}
    </>
  );
}
