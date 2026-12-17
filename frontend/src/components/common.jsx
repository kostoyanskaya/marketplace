import { MP, pct, rub } from "../format";

export function Market({ code }) {
  const mp = MP[code];
  return (
    <span className="tag">
      <i className="dot" style={{ background: mp.color }} />
      {mp.label}
    </span>
  );
}

export const Money = ({ value }) => (
  <span className={value < 0 ? "neg" : ""}>{rub(value)}</span>
);

export const Profit = ({ value }) => (
  <span className={value < 0 ? "neg" : "pos"}>{rub(value)}</span>
);

export const Margin = ({ value }) => (
  <span className={value < 0 ? "neg" : ""}>{pct(value)}</span>
);

export function BarRow({ label, value, max, onClick, negative, note }) {
  const width = max ? Math.min(100, (Math.abs(value) / max) * 100) : 0;
  return (
    <div className="row-bar">
      <button type="button" onClick={onClick} disabled={!onClick}>
        <div className="meta">
          <span>{label}</span>
          <b className={negative ? "neg" : ""}>
            {rub(value)}
            {note && <small> {note}</small>}
          </b>
        </div>
        <div className="track">
          <div
            className={"fill" + (negative ? " neg" : "")}
            style={{ width: `${width}%` }}
          />
        </div>
      </button>
    </div>
  );
}
