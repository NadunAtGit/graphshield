import { useState } from "react";
import { api } from "../api";
import { useApi } from "../useApi";
import { ClassBadge, RiskBadge } from "./Badges";
import ContextCard from "./ContextCard";
import ExplanationChart from "./ExplanationChart";
import GraphView, { GraphLegend } from "./GraphView";
import InvestigationSummary from "./InvestigationSummary";

export default function TransactionPanel({ txId, onSelect }) {
  const [hops, setHops] = useState(1);
  const tx = useApi(() => api.transaction(txId), [txId]);
  const exp = useApi(() => api.explanation(txId), [txId]);
  const ctx = useApi(() => api.context(txId), [txId]);
  const graph = useApi(() => api.neighbourhood(txId, hops), [txId, hops]);

  if (tx.error) return <section className="panel"><div className="error">{tx.error}</div></section>;
  if (!tx.data) return <section className="panel muted">Loading transaction {txId}…</section>;
  const t = tx.data;

  return (
    <section className="panel">
      <header>
        <h2>Transaction {t.txId}</h2>
        <div className="badges">
          <RiskBadge band={t.riskBand} score={t.riskScore} />
          <ClassBadge knownClass={t.knownClass} />
        </div>
        <div className="muted">Time step {t.timeStep} · in-degree {t.inDegree} · out-degree {t.outDegree}</div>
        {t.scorePeriod.startsWith("training") && (
          <div className="warning">
            Training period (steps 1–34): the model learned from labelled transactions in these steps,
            so this score is optimistic (in-sample).
          </div>
        )}
      </header>

      <InvestigationSummary tx={t} explanation={exp.data} context={ctx.data} />

      <div className="grid-2">
        <div>
          <h3>Why this score? (model explanation)</h3>
          {exp.error ? <div className="error">{exp.error}</div>
            : exp.data ? <ExplanationChart explanation={exp.data} /> : <div className="muted">Loading…</div>}
        </div>
        <div>
          <h3>Graph context</h3>
          {ctx.error ? <div className="error">{ctx.error}</div>
            : ctx.data ? <ContextCard context={ctx.data} onSelect={onSelect} /> : <div className="muted">Loading…</div>}
        </div>
      </div>

      <div className="graph-header">
        <h3>Transaction network</h3>
        <div className="toggle">
          {[1, 2].map((h) => (
            <button key={h} className={h === hops ? "active" : ""} onClick={() => setHops(h)}>
              {h} hop{h > 1 ? "s" : ""}
            </button>
          ))}
        </div>
      </div>
      {graph.error && <div className="error">{graph.error}</div>}
      {graph.data?.truncated && (
        <div className="muted">
          Showing {graph.data.nodes.length - 1} of {graph.data.totalNeighbours} neighbours (closest and highest risk first).
        </div>
      )}
      {graph.data && <GraphView data={graph.data} onSelect={onSelect} />}
      <GraphLegend />
    </section>
  );
}