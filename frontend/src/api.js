async function getJSON(path) {
  const res = await fetch(path);
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    const detail = Array.isArray(body.detail)
      ? body.detail.map((d) => d.msg).join("; ")   // FastAPI validation errors (422)
      : body.detail;
    throw new Error(detail || `${res.status} ${res.statusText}`);
  }
  return res.json();
}

// Drop empty filter values so they aren't sent as ?band=&timeStep=
const clean = (params) =>
  Object.fromEntries(Object.entries(params).filter(([, v]) => v !== "" && v != null));

export const api = {
  overview: () => getJSON("/api/stats/overview"),
  list: (params) => getJSON(`/api/transactions?${new URLSearchParams(clean(params))}`),
  transaction: (id) => getJSON(`/api/transactions/${id}`),
  explanation: (id) => getJSON(`/api/transactions/${id}/explanation`),
  context: (id) => getJSON(`/api/transactions/${id}/context`),
  neighbourhood: (id, hops) => getJSON(`/api/transactions/${id}/neighbourhood?hops=${hops}&limit=150`),
};