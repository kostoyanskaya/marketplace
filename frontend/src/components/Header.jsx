import { MP, PRESETS } from "../format";

const TABS = [
  ["overview", "Обзор"],
  ["products", "Товары"],
  ["operations", "Операции"],
  ["stock", "Остатки"],
];

export function Header({ meta, onSync, busy }) {
  return (
    <header className="top">
      <div className="brand">Маркетплейсы · деньги</div>
      <div className="badges">
        {meta && Object.entries(meta.modes).map(([code, mode]) => (
          <span key={code} className={"badge " + mode}>
            <i className="dot" style={{ background: MP[code].color }} />
            {MP[code].label}
            <em>{mode === "live" ? "данные кабинета" : "демо-данные"}</em>
          </span>
        ))}
        <button className="btn ghost" onClick={onSync} disabled={busy}>
          {busy ? "Загружаю…" : "Обновить из площадок"}
        </button>
      </div>
    </header>
  );
}

export function Nav({ tab, onTab, period, onPreset, onCustom }) {
  return (
    <>
      <nav className="nav" aria-label="Разделы">
        {TABS.map(([key, label]) => (
          <button
            key={key}
            className={"tab" + (tab === key ? " active" : "")}
            onClick={() => onTab(key)}
          >
            {label}
          </button>
        ))}
        <div className="period">
          {PRESETS.map((p) => (
            <button
              key={p.key}
              className={"chip" + (period.key === p.key ? " active" : "")}
              onClick={() => onPreset(p.key)}
            >
              {p.label}
            </button>
          ))}
          <input type="date" value={period.from} aria-label="С даты"
                 onChange={(e) => onCustom({ from: e.target.value })} />
          <input type="date" value={period.to} aria-label="По дату"
                 onChange={(e) => onCustom({ to: e.target.value })} />
        </div>
      </nav>
    </>
  );
}
