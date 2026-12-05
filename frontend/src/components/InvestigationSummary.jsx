const fmt = (v) => `${v >= 0 ? "+" : ""}${v.toFixed(2)}`;

export default function InvestigationSummary({ tx, explanation, context }) {
  const lines = [`Predicted risk is ${tx.riskBand.toUpperCase()} (${tx.riskScore.toFixed(4)}).`];

  if (explanation) {
    const top = explanation.groups[0];
    lines.push(`Main driver: ${top.group} (${fmt(top.contribution)} log-odds, ` +
               `${top.contribution >= 0 ? "towards illicit" : "towards licit"}).`);
    const graph = explanation.groups.find((g) => g.group.startsWith("Neighbour risk"));
    if (graph) lines.push(`Graph neighbour risk ${graph.contribution >= 0 ? "raised" : "lowered"} ` +
                          `the score (${fmt(graph.contribution)}).`);
  }
  if (context) {
    lines.push(`Within 2 hops: ${context.neighboursWithin2Hops} transactions, ` +
               `${context.highRiskWithin2Hops} predicted high-risk, ` +
               `${context.confirmedIllicitWithin2Hops} confirmed illicit.`);
    lines.push(context.hopsToNearestConfirmedIllicit != null
      ? `Nearest confirmed illicit transaction: ${context.hopsToNearestConfirmedIllicit} hop(s) away.`
      : "No confirmed illicit transaction within 6 hops.");
  }
  lines.push(tx.knownClass === "unknown" ? "No confirmed label." : `Confirmed label: ${tx.knownClass}.`);

  const knownMiss = tx.knownClass === "illicit" && tx.riskBand === "low";
  const reviewFlag = context && tx.riskBand === "low" && context.confirmedIllicitWithin2Hops > 0;

  return (
    <div className="summary">
      <h3>Investigation summary</h3>
      {knownMiss && (
        <div className="alert">Model miss: this transaction is confirmed illicit, but the model predicted low risk.</div>
      )}
      {reviewFlag && (
        <div className="alert">
          ⚠ Review recommended: low predicted risk, but connected to confirmed illicit activity.
          Model errors cluster, so check its neighbours too.
        </div>
      )}
      <ul>{lines.map((l) => <li key={l}>{l}</li>)}</ul>
    </div>
  );
}