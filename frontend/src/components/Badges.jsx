const BAND = { high: "High", medium: "Medium", low: "Low" };

export function RiskBadge({ band, score, compact = false }) {
  return (
    <span className={`badge band-${band}`}>
      {!compact && "Predicted: "}{BAND[band]}{score != null && ` · ${score.toFixed(compact ? 3 : 4)}`}
    </span>
  );
}

export function ClassBadge({ knownClass, compact = false }) {
  return (
    <span className={`badge class-${knownClass}`}>
      {!compact && "Confirmed: "}{knownClass === "unknown" ? "unlabelled" : knownClass}
    </span>
  );
}