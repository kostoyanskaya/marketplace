const BASE = import.meta.env.VITE_API_URL || "";

async function request(path, options = {}) {
  const res = await fetch(BASE + path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = typeof body.detail === "string"
        ? body.detail
        : JSON.stringify(body.detail);
    } catch {
      /* keep status text */
    }
    throw new Error(detail);
  }
  return res.json();
}

function query(params = {}) {
  const pairs = Object.entries(params).filter(([, v]) => v);
  return pairs.length ? "?" + new URLSearchParams(pairs) : "";
}

const post = (path, body) =>
  request(path, { method: "POST", body: JSON.stringify(body) });

export const api = {
  meta: () => request("/api/meta"),
  products: () => request("/api/products"),
  receipts: () => request("/api/receipts"),
  summary: (p) => request("/api/summary" + query(p)),
  sales: (p) => request("/api/sales" + query(p)),
  stock: (p) => request("/api/stock" + query({ date_to: p.date_to })),
  addReceipt: (body) => post("/api/receipts", body),
  addSale: (body) => post("/api/sales", body),
  sync: () => post("/api/sync", {}),
};
