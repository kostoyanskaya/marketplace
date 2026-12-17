import { useMemo } from "react";
import {
  Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer,
  Tooltip, XAxis, YAxis,
} from "recharts";
import { MP, pct, rub, shortDate } from "../format";

const PALETTE = [
  "#005bff", "#2ee59d", "#ffb020", "#cb11ab", "#ff5c7a", "#7a5cff",
];
const thousands = (v) => `${Math.round(v / 1000)}к`;

/** Revenue per day, stacked by marketplace. */
export function RevenueByMarketplace({ sales }) {
  const data = useMemo(() => {
    const days = new Map();
    for (const s of sales) {
      const row = days.get(s.date) || { date: s.date, ozon: 0, wb: 0 };
      row[s.marketplace] += s.revenue;
      days.set(s.date, row);
    }
    return [...days.values()].sort((a, b) => a.date.localeCompare(b.date));
  }, [sales]);

  return (
    <section className="card">
      <h2>Откуда приходит выручка</h2>
      <p className="hint">По дням: Ozon и Wildberries</p>
      <div style={{ height: 260 }}>
        <ResponsiveContainer>
          <BarChart data={data}>
            <CartesianGrid stroke="#e6eaf6" vertical={false} />
            <XAxis dataKey="date" tickFormatter={shortDate}
                   tick={{ fontSize: 12 }} />
            <YAxis tickFormatter={thousands} tick={{ fontSize: 12 }}
                   width={44} />
            <Tooltip
              formatter={(v, name) => [rub(v), MP[name].label]}
              labelFormatter={shortDate}
              cursor={{ fill: "#eef1fa" }}
            />
            <Bar dataKey="ozon" stackId="a" fill="#005bff" />
            <Bar dataKey="wb" stackId="a" fill="#cb11ab"
                 radius={[6, 6, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <div className="legend">
        {Object.entries(MP).map(([code, mp]) => (
          <span key={code}>
            <i className="dot" style={{ background: mp.color }} />
            {mp.label}
          </span>
        ))}
      </div>
    </section>
  );
}

/** Donut: each product's share of the total profit. */
export function ProfitShare({ products }) {
  const items = products
    .filter((p) => p.profit > 0)
    .map((p, i) => ({ ...p, color: PALETTE[i % PALETTE.length] }));
  const total = items.reduce((acc, p) => acc + p.profit, 0);

  return (
    <section className="card">
      <h2>Кто делает прибыль</h2>
      <p className="hint">Доля каждого товара в прибыли периода</p>
      {!items.length ? (
        <div className="empty">Прибыльных товаров нет</div>
      ) : (
        <div className="donut-row">
          <div className="donut">
            <ResponsiveContainer>
              <PieChart>
                <Pie data={items} dataKey="profit" nameKey="name"
                     innerRadius="62%" outerRadius="100%"
                     paddingAngle={2} stroke="none">
                  {items.map((p) => (
                    <Cell key={p.product_id} fill={p.color} />
                  ))}
                </Pie>
                <Tooltip formatter={(v, name) => [rub(v), name]} />
              </PieChart>
            </ResponsiveContainer>
            <div className="donut-center">
              <span>Прибыль</span>
              <strong>{rub(total)}</strong>
            </div>
          </div>
          <ul className="share-list">
            {items.map((p) => (
              <li key={p.product_id}>
                <i className="dot" style={{ background: p.color }} />
                <span>{p.name}</span>
                <b>{pct((p.profit / total) * 100)}</b>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
