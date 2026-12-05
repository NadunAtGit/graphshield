import { api } from "../api";
import { useApi } from "../useApi";

export default function OverviewBar() {
  const { data, error } = useApi(() => api.overview(), []);
  if (error) return <div className="error">API unavailable: {error}. Is uvicorn running?</div>;
  if (!data) return <div className="overview muted">Loading overview…</div>;

  const leads = data.crosstab.find((r) => r.riskBand === "high" && r.knownClass === "unknown")?.n ?? 0;
  const m = data.model;
  const cards = [
    ["Transactions", data.totalTransactions],
    ["Confirmed illicit", data.byKnownClass.illicit ?? 0],
    ["Predicted high risk", data.byRiskBand.high ?? 0],
    ["Unlabelled high-risk leads", leads],
  ];

  return (
    <div className="overview">
      {cards.map(([label, value]) => (
        <div key={label} className="card">
          <div className="card-value">{value.toLocaleString()}</div>
          <div className="card-label">{label}</div>
        </div>
      ))}
      <div className="card">
        <div className="card-value">{m.test_metrics.pr_auc.toFixed(3)}</div>
        <div className="card-label">Model PR-AUC (test steps 35–49)</div>
      </div>
      <div className="model-tag">
        {m.model_name}@{m.model_version} · threshold {m.threshold.toFixed(3)} · high ≥ {m.high_band}
      </div>
    </div>
  );
}