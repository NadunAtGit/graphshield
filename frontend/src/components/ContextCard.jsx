export default function ContextCard({ context, onSelect }) {
  const rows = [
    ["Transactions within 2 hops", context.neighboursWithin2Hops],
    ["Predicted high-risk within 2 hops", context.highRiskWithin2Hops],
    ["  … upstream (money came from)", context.upstreamHighRisk],
    ["  … downstream (money went to)", context.downstreamHighRisk],
    ["Confirmed illicit within 2 hops", context.confirmedIllicitWithin2Hops],
  ];
  const path = context.pathToNearestConfirmedIllicit;
  return (
    <div>
      <table className="kv">
        <tbody>
          {rows.map(([k, v]) => <tr key={k}><td>{k}</td><td>{v}</td></tr>)}
        </tbody>
      </table>
      <h4>Path to nearest confirmed illicit</h4>
      {path.length ? (
        <div className="path">
          {path.map((id, i) => (
            <span key={id}>
              {i > 0 && " — "}
              <button className="link" onClick={() => onSelect(id)}>{id}</button>
            </span>
          ))}
        </div>
      ) : <div className="muted">None within 6 hops.</div>}
    </div>
  );
}