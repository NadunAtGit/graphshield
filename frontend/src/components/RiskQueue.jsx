import { useState } from "react";
import { api } from "../api";
import { useApi } from "../useApi";
import { ClassBadge, RiskBadge } from "./Badges";

const LIMIT = 25;

export default function RiskQueue({ selected, onSelect }) {
  // Default view = investigation leads: high predicted risk, no confirmed label
  const [filters, setFilters] = useState({ band: "high", knownClass: "unknown", timeStep: "" });
  const [offset, setOffset] = useState(0);
  const [search, setSearch] = useState("");

  const { data, error, loading } = useApi(
    () => api.list({ ...filters, limit: LIMIT, offset }),
    [filters, offset],
  );

  const update = (key) => (e) => {
    setFilters({ ...filters, [key]: e.target.value });
    setOffset(0);                       // new filter -> back to page 1
  };

  const submitSearch = (e) => {
    e.preventDefault();
    const id = Number(search.trim());
    if (Number.isInteger(id) && id > 0) onSelect(id);
  };

  return (
    <section className="panel">
      <h2>Risk queue</h2>

      <form className="search" onSubmit={submitSearch}>
        <input placeholder="Search txId…" value={search} onChange={(e) => setSearch(e.target.value)} />
        <button type="submit">Investigate</button>
      </form>

      <div className="filters">
        <select value={filters.band} onChange={update("band")} aria-label="Predicted band">
          <option value="">All predicted bands</option>
          <option value="high">Predicted high</option>
          <option value="medium">Predicted medium</option>
          <option value="low">Predicted low</option>
        </select>
        <select value={filters.knownClass} onChange={update("knownClass")} aria-label="Confirmed class">
          <option value="">All confirmed</option>
          <option value="unknown">Unlabelled</option>
          <option value="illicit">Confirmed illicit</option>
          <option value="licit">Confirmed licit</option>
        </select>
        <input type="number" min="1" max="49" placeholder="Step"
               value={filters.timeStep} onChange={update("timeStep")} aria-label="Time step" />
      </div>

      {error && <div className="error">{error}</div>}
      {data && (
        <>
          <div className="muted">
            {data.total.toLocaleString()} transactions, highest risk first{loading && " · loading…"}
          </div>
          <table>
            <thead>
              <tr><th>txId</th><th>Step</th><th>Predicted</th><th>Confirmed</th></tr>
            </thead>
            <tbody>
              {data.items.map((tx) => (
                <tr key={tx.txId} className={tx.txId === selected ? "selected" : ""}
                    onClick={() => onSelect(tx.txId)}>
                  <td>{tx.txId}</td>
                  <td>{tx.timeStep}</td>
                  <td><RiskBadge band={tx.riskBand} score={tx.riskScore} compact /></td>
                  <td><ClassBadge knownClass={tx.knownClass} compact /></td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="pager">
            <button disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - LIMIT))}>← Prev</button>
            <span>{data.total ? offset + 1 : 0}–{Math.min(offset + LIMIT, data.total)}</span>
            <button disabled={offset + LIMIT >= data.total} onClick={() => setOffset(offset + LIMIT)}>Next →</button>
          </div>
        </>
      )}
    </section>
  );
}