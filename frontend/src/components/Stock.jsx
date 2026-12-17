import { Fragment, useState } from "react";
import { fullDate, num, rub, rub2 } from "../format";

export default function Stock({ stock }) {
  const [open, setOpen] = useState(null);
  const total = stock.reduce((acc, s) => acc + s.value, 0);
  const units = stock.reduce((acc, s) => acc + s.qty, 0);

  if (!stock.length) return <div className="empty">Остатков нет</div>;
  return (
    <>
      <div className="warn" style={{ background: "#eaf1ff",
                                     borderColor: "#c4d6ff" }}>
        В остатках {num(units)} шт. на {rub(total)} — оценка по ценам
        закупки оставшихся партий (FIFO).
      </div>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Товар</th><th>Остаток, шт.</th>
              <th>Средняя цена</th><th>Стоимость</th>
            </tr>
          </thead>
          <tbody>
            {stock.map((s) => (
              <Fragment key={s.product_id}>
                <tr
                  className="click"
                  onClick={() => setOpen(open === s.product_id
                    ? null : s.product_id)}
                >
                  <td>{open === s.product_id ? "▾ " : "▸ "}{s.product}</td>
                  <td>{num(s.qty)}</td>
                  <td>{rub2(s.avg_cost)}</td>
                  <td><b>{rub(s.value)}</b></td>
                </tr>
                {open === s.product_id && s.lots.map((l) => (
                  <tr key={l.lot_id} style={{ color: "var(--muted)" }}>
                    <td>партия от {fullDate(l.date)}</td>
                    <td>{num(l.remaining)} из {num(l.qty)}</td>
                    <td>{rub2(l.unit_cost)}</td>
                    <td>{rub(l.value)}</td>
                  </tr>
                ))}
              </Fragment>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
