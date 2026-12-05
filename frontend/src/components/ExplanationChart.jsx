function Bar({ label, value, max }) {
  const half = (Math.abs(value) / max) * 50;          // % of the track on one side of the axis
  return (
    <div className="bar-row">
      <span className="bar-label" title={label}>{label}</span>
      <div className="bar-track">
        <div className="bar-axis" />
        <div className={`bar ${value >= 0 ? "up" : "down"}`}
             style={{ left: value >= 0 ? "50%" : `${50 - half}%`, width: `${half}%` }} />
      </div>
      <span className="bar-value">{value >= 0 ? "+" : ""}{value.toFixed(2)}</span>
    </div>
  );
}

const maxAbs = (vals) => Math.max(...vals.map(Math.abs), 0.001);

export default function ExplanationChart({ explanation }) {
  const gMax = maxAbs(explanation.groups.map((g) => g.contribution));
  const fMax = maxAbs(explanation.topFeatures.map((f) => f.contribution));
  return (
    <div>
      <div className="muted">
        Red pushes towards illicit, green towards licit. Starting point (average): {explanation.baseValue.toFixed(2)} log-odds.
      </div>
      <h4>By feature group</h4>
      {explanation.groups.map((g) => <Bar key={g.group} label={g.group} value={g.contribution} max={gMax} />)}
      <h4>Top individual features</h4>
      {explanation.topFeatures.map((f) => (
        <Bar key={f.feature} label={`${f.feature} (= ${f.value.toFixed(3)})`} value={f.contribution} max={fMax} />
      ))}
      <p className="muted small">{explanation.note}</p>
    </div>
  );
}