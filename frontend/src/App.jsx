import { useState } from "react";
import OverviewBar from "./components/OverviewBar";
import RiskQueue from "./components/RiskQueue";
import TransactionPanel from "./components/TransactionPanel";

export default function App() {
  const [selected, setSelected] = useState(null);

  return (
    <div className="app">
      <header className="app-header">
        <h1>GraphShield</h1>
        <span className="muted">Explainable graph-based fraud investigation · Elliptic Bitcoin dataset</span>
      </header>
      <OverviewBar />
      <main className="layout">
        <RiskQueue selected={selected} onSelect={setSelected} />
        {selected
          ? <TransactionPanel key={selected} txId={selected} onSelect={setSelected} />
          : <section className="panel empty">
              Select a transaction from the risk queue, search a txId, or click a node in the network.
            </section>}
      </main>
    </div>
  );
}