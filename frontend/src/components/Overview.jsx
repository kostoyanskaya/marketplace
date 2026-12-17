import {
  Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis,
  YAxis,
} from "recharts";
import { BarRow } from "./common";
import { ProfitShare, RevenueByMarketplace } from "./Charts";
import {
  KINDS, MP, num, pct, periodLabel, plural, rub, shortDate,
} from "../format";

function Flow({ kpi, onOpen }) {
  const spent = kpi.cogs + kpi.expenses;
  const total = Math.max(kpi.revenue, spent) || 1;
  const parts = [
    { key: "cogs", cls: "cogs", label: "Себестоимость", value: kpi.cogs },
    { key: "expenses", cls: "spend", label: "Расходы", value: kpi.expenses },
    { key: "profit", cls: "profit", label: "Прибыль",
      value: Math.max(kpi.profit, 0) },
  ];
  return (
    <>
      <div className="flow" role="img" aria-label="Куда ушла выручка">
        {parts.map((p) => (
          <button
            key={p.key}
            type="button"
            className={`seg ${p.cls}`}
            style={{ width: `${(p.value / total) * 100}%` }}
            onClick={() => onOpen(p.key)}
            title={`${p.label}: ${rub(p.value)}`}
          >
            {p.value / total > 0.12 ? p.label : ""}
          </button>
        ))}
      </div>
      <div className="flow-legend">
        <button type="button" onClick={() => onOpen("revenue")}>
          Выручка<b>{rub(kpi.revenue)}</b>
        </button>
        {parts.map((p) => (
          <button key={p.key} type="button" onClick={() => onOpen(p.key)}>
            <i className={p.cls} />
            {p.label}<b>{rub(p.value)}</b>
          </button>
        ))}
      </div>
    </>
  );
}

export default function Overview({
  summary, sales, period, onOpen, onProduct,
}) {
  const { kpi, by_product: products, by_marketplace: markets } = summary;
  const profitable = products.filter((p) => p.revenue > 0 || p.profit < 0);
  const maxProfit = Math.max(...profitable.map((p) => Math.abs(p.profit)), 1);
  const kinds = ["commission", "logistics", "advertising", "other"]
    .map((k) => ({ key: k, value: kpi[k] }))
    .filter((k) => k.value > 0);
  const maxKind = Math.max(...kinds.map((k) => k.value), 1);

  if (!summary.daily.length && !kpi.stock_units) {
    return <div className="empty">За выбранный период операций нет.</div>;
  }

  return (
    <>
      <section className="hero">
        <div className="hero-head">
          <div>
            <p className="label">
              Заработали {periodLabel(period)} · {num(kpi.orders)}{" "}
              {plural(kpi.orders, "продажа", "продажи", "продаж")}
            </p>
            <p className={"big" + (kpi.profit < 0 ? " neg" : "")}>
              {rub(kpi.profit)}
            </p>
          </div>
          <span className={"pill" + (kpi.profit < 0 ? " neg" : "")}>
            маржинальность {pct(kpi.margin)}
          </span>
        </div>
        <Flow kpi={kpi} onOpen={onOpen} />
      </section>

      <div className="kpis">
        <button className="kpi" onClick={() => onOpen("revenue")}>
          <span>Выручка</span>
          <strong>{rub(kpi.revenue)}</strong>
          <small>{num(kpi.units)} шт. продано</small>
        </button>
        <button className="kpi" onClick={() => onOpen("cogs")}>
          <span>Себестоимость (FIFO)</span>
          <strong>{rub(kpi.cogs)}</strong>
          <small>по партиям закупки</small>
        </button>
        <button className="kpi" onClick={() => onOpen("expenses")}>
          <span>Расходы площадок</span>
          <strong>{rub(kpi.expenses)}</strong>
          <small>{pct(kpi.revenue ? kpi.expenses / kpi.revenue * 100 : 0)}
            {" "}от выручки</small>
        </button>
        <button className="kpi" onClick={() => onOpen("stock")}>
          <span>Деньги в остатках</span>
          <strong>{rub(kpi.stock_value)}</strong>
          <small>{num(kpi.stock_units)} шт. на складе</small>
        </button>
      </div>

      {kpi.shortage_units > 0 && (
        <div className="warn">
          Для {num(kpi.shortage_units)} шт. нет закупочной партии —
          их себестоимость считается нулевой. Добавьте поступления.
        </div>
      )}

      <div className="grid">
        <section className="card">
          <h2>Какие товары приносят прибыль</h2>
          <p className="hint">Нажмите на товар, чтобы увидеть продажи</p>
          <div className="rows">
            {profitable.map((p) => (
              <BarRow
                key={p.product_id ?? "none"}
                label={p.name}
                value={p.profit}
                max={maxProfit}
                negative={p.profit < 0}
                note={`· ${pct(p.margin)}`}
                onClick={p.product_id ? () => onProduct(p.product_id) : null}
              />
            ))}
          </div>
        </section>

        <section className="card">
          <h2>Где самые высокие расходы</h2>
          <p className="hint">По видам начислений площадок</p>
          <div className="rows">
            {kinds.map((k) => (
              <BarRow
                key={k.key}
                label={KINDS[k.key]}
                value={k.value}
                max={maxKind}
                onClick={() => onOpen("expenses")}
              />
            ))}
          </div>
          {!kinds.length && <div className="empty">Расходов нет</div>}
        </section>

        <section className="card">
          <h2>Ozon и Wildberries</h2>
          <p className="hint">Выручка, прибыль и маржинальность</p>
          <div className="mps">
            {markets.map((m) => (
              <div
                key={m.marketplace}
                className="mp"
                style={{ background: MP[m.marketplace].color }}
              >
                <h3>{MP[m.marketplace].label}</h3>
                <span>Выручка</span><strong>{rub(m.revenue)}</strong>
                <span>Расходы</span><strong>{rub(m.expenses)}</strong>
                <span>Прибыль</span><strong>{rub(m.profit)}</strong>
                <span>Маржинальность</span><strong>{pct(m.margin)}</strong>
              </div>
            ))}
          </div>
        </section>
      </div>

      <section className="card">
        <h2>Динамика по дням</h2>
        <p className="hint">Выручка и прибыль</p>
        <div style={{ height: 260 }}>
          <ResponsiveContainer>
            <AreaChart data={summary.daily}>
              <defs>
                <linearGradient id="gr" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#005bff" stopOpacity={0.35} />
                  <stop offset="100%" stopColor="#005bff" stopOpacity={0} />
                </linearGradient>
                <linearGradient id="gp" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#2ee59d" stopOpacity={0.6} />
                  <stop offset="100%" stopColor="#2ee59d" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid stroke="#e6eaf6" vertical={false} />
              <XAxis dataKey="date" tickFormatter={shortDate}
                     tick={{ fontSize: 12 }} />
              <YAxis tickFormatter={(v) => `${Math.round(v / 1000)}к`}
                     tick={{ fontSize: 12 }} width={44} />
              <Tooltip
                formatter={(v, n) => [rub(v), n]}
                labelFormatter={shortDate}
              />
              <Area dataKey="revenue" name="Выручка" stroke="#005bff"
                    strokeWidth={2} fill="url(#gr)" />
              <Area dataKey="profit" name="Прибыль" stroke="#0b9d63"
                    strokeWidth={2} fill="url(#gp)" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </section>

      <div className="grid" style={{ marginTop: 16 }}>
        <RevenueByMarketplace sales={sales} />
        <ProfitShare products={products} />
      </div>
    </>
  );
}
