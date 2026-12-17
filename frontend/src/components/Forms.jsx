import { useState } from "react";
import { Drawer } from "./Drawer";
import { api } from "../api";
import { iso } from "../format";

function Field({ label, children }) {
  return (
    <div className="field">
      <label>{label}</label>
      {children}
    </div>
  );
}

function useForm(initial, submit, onDone) {
  const [values, setValues] = useState(initial);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const set = (key) => (e) =>
    setValues((v) => ({ ...v, [key]: e.target.value }));
  const onSubmit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await submit(values);
      onDone();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };
  return { values, set, onSubmit, error, busy };
}

const num = (v) => (v === "" ? 0 : Number(v));

export function ReceiptForm({ products, onClose, onSaved }) {
  const form = useForm(
    { date: iso(new Date()), product_id: products[0]?.id ?? "",
      qty: "", unit_cost: "", supplier: "" },
    (v) => api.addReceipt({
      date: v.date,
      product_id: Number(v.product_id),
      qty: Number(v.qty),
      unit_cost: Number(v.unit_cost),
      supplier: v.supplier || null,
    }),
    () => onSaved("Поступление добавлено, показатели пересчитаны"),
  );
  const { values, set } = form;
  return (
    <Drawer title="Новое поступление" onClose={onClose}
            subtitle="Каждое поступление — отдельная партия для FIFO">
      <form className="form" onSubmit={form.onSubmit}>
        <div className="two">
          <Field label="Дата">
            <input type="date" required value={values.date}
                   onChange={set("date")} />
          </Field>
          <Field label="Товар">
            <select value={values.product_id} onChange={set("product_id")}>
              {products.map((p) => (
                <option key={p.id} value={p.id}>{p.name}</option>
              ))}
            </select>
          </Field>
        </div>
        <div className="two">
          <Field label="Количество, шт.">
            <input type="number" min="1" step="1" required
                   value={values.qty} onChange={set("qty")} />
          </Field>
          <Field label="Цена закупки за шт., ₽">
            <input type="number" min="0" step="0.01" required
                   value={values.unit_cost} onChange={set("unit_cost")} />
          </Field>
        </div>
        <Field label="Поставщик (необязательно)">
          <input value={values.supplier} onChange={set("supplier")} />
        </Field>
        {form.error && <p className="error">{form.error}</p>}
        <button className="btn mint" disabled={form.busy}>Сохранить</button>
      </form>
    </Drawer>
  );
}

export function SaleForm({ products, onClose, onSaved }) {
  const form = useForm(
    { date: iso(new Date()), marketplace: "ozon",
      product_id: products[0]?.id ?? "", qty: "", price: "",
      commission: "", logistics: "", advertising: "" },
    (v) => api.addSale({
      date: v.date,
      marketplace: v.marketplace,
      product_id: Number(v.product_id),
      qty: Number(v.qty),
      price: Number(v.price),
      commission: num(v.commission),
      logistics: num(v.logistics),
      advertising: num(v.advertising),
    }),
    () => onSaved("Продажа добавлена, показатели пересчитаны"),
  );
  const { values, set } = form;
  return (
    <Drawer title="Новая продажа" onClose={onClose}
            subtitle="Расходы можно указать сразу — они привяжутся к продаже">
      <form className="form" onSubmit={form.onSubmit}>
        <div className="three">
          <Field label="Дата">
            <input type="date" required value={values.date}
                   onChange={set("date")} />
          </Field>
          <Field label="Площадка">
            <select value={values.marketplace} onChange={set("marketplace")}>
              <option value="ozon">Ozon</option>
              <option value="wb">Wildberries</option>
            </select>
          </Field>
          <Field label="Товар">
            <select value={values.product_id} onChange={set("product_id")}>
              {products.map((p) => (
                <option key={p.id} value={p.id}>{p.name}</option>
              ))}
            </select>
          </Field>
        </div>
        <div className="two">
          <Field label="Количество, шт.">
            <input type="number" min="1" step="1" required
                   value={values.qty} onChange={set("qty")} />
          </Field>
          <Field label="Цена за шт., ₽">
            <input type="number" min="0" step="0.01" required
                   value={values.price} onChange={set("price")} />
          </Field>
        </div>
        <div className="three">
          <Field label="Комиссия, ₽">
            <input type="number" min="0" step="0.01"
                   value={values.commission} onChange={set("commission")} />
          </Field>
          <Field label="Логистика, ₽">
            <input type="number" min="0" step="0.01"
                   value={values.logistics} onChange={set("logistics")} />
          </Field>
          <Field label="Реклама, ₽">
            <input type="number" min="0" step="0.01"
                   value={values.advertising} onChange={set("advertising")} />
          </Field>
        </div>
        {form.error && <p className="error">{form.error}</p>}
        <button className="btn mint" disabled={form.busy}>Сохранить</button>
      </form>
    </Drawer>
  );
}
