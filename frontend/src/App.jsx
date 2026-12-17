import { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import { presetRange } from "./format";
import { Header, Nav } from "./components/Header";
import Overview from "./components/Overview";
import Products from "./components/Products";
import Operations from "./components/Operations";
import Stock from "./components/Stock";
import { ReceiptForm, SaleForm } from "./components/Forms";
import {
  MetricDetail, ProductDetail, SaleDetail, StockDetail,
} from "./components/Drawer";

export default function App() {
  const [period, setPeriod] = useState(() => presetRange("month"));
  const [tab, setTab] = useState("overview");
  const [meta, setMeta] = useState(null);
  const [data, setData] = useState(null);
  const [drawer, setDrawer] = useState(null);
  const [toast, setToast] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    const range = { date_from: period.from, date_to: period.to };
    try {
      const [summary, sales, receipts, stock, products] =
        await Promise.all([
          api.summary(range), api.sales(range), api.receipts(),
          api.stock(range), api.products(),
        ]);
      setData({ summary, sales, receipts, stock, products });
      setError(null);
    } catch (e) {
      setError(e.message);
    }
  }, [period]);

  useEffect(() => { load(); }, [load]);
  useEffect(() => { api.meta().then(setMeta).catch(() => {}); }, []);
  useEffect(() => {
    if (!toast) return undefined;
    const timer = setTimeout(() => setToast(null), 4000);
    return () => clearTimeout(timer);
  }, [toast]);

  const close = () => setDrawer(null);
  const saved = (message) => { close(); setToast(message); load(); };

  const sync = async () => {
    setBusy(true);
    try {
      const runs = await api.sync();
      const failed = runs.filter((r) => r.status === "error");
      setToast(failed.length
        ? `Ошибка: ${failed[0].marketplace} — ${failed[0].message}`
        : "Данные обновлены");
      await load();
    } catch (e) {
      setToast(`Ошибка: ${e.message}`);
    } finally {
      setBusy(false);
    }
  };

  const preset = (key) => setPeriod(presetRange(key));
  const custom = (patch) =>
    setPeriod((p) => ({ ...p, ...patch, key: "custom" }));

  const renderDrawer = () => {
    if (!drawer || !data) return null;
    const { kpi } = data.summary;
    if (drawer.type === "metric") {
      return <MetricDetail metric={drawer.metric} sales={data.sales}
                           kpi={kpi} period={period} onClose={close} />;
    }
    if (drawer.type === "stock") {
      return <StockDetail stock={data.stock} kpi={kpi} onClose={close} />;
    }
    if (drawer.type === "sale") {
      const sale = data.sales.find((s) => s.id === drawer.id);
      return sale && <SaleDetail sale={sale} onClose={close} />;
    }
    if (drawer.type === "product") {
      const product = data.products.find((p) => p.id === drawer.id);
      const sales = data.sales.filter((s) => s.product_id === drawer.id);
      return product && <ProductDetail product={product} sales={sales}
                                       onClose={close} />;
    }
    const Form = drawer.kind === "sale" ? SaleForm : ReceiptForm;
    return <Form products={data.products} onClose={close} onSaved={saved} />;
  };

  const openMetric = (metric) =>
    setDrawer(metric === "stock"
      ? { type: "stock" } : { type: "metric", metric });

  return (
    <div className="app">
      <Header meta={meta} onSync={sync} busy={busy} />
      <Nav tab={tab} onTab={setTab} period={period}
           onPreset={preset} onCustom={custom} />
      {error && (
        <div className="warn">
          Не удалось загрузить данные: {error}. Запущен ли бэкенд на :8000?
        </div>
      )}
      {data && tab === "overview" && (
        <Overview summary={data.summary} sales={data.sales}
                  period={period}
                  onOpen={openMetric}
                  onProduct={(id) => setDrawer({ type: "product", id })} />
      )}
      {data && tab === "products" && (
        <Products summary={data.summary} sales={data.sales}
                  stock={data.stock}
                  onProduct={(id) => setDrawer({ type: "product", id })} />
      )}
      {data && tab === "operations" && (
        <Operations sales={data.sales} receipts={data.receipts}
                    onSale={(id) => setDrawer({ type: "sale", id })}
                    onAdd={(kind) => setDrawer({ type: "form", kind })} />
      )}
      {data && tab === "stock" && <Stock stock={data.stock} />}
      {renderDrawer()}
      {toast && <div className="toast" role="status">{toast}</div>}
    </div>
  );
}
