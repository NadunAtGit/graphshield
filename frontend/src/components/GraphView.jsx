import { useEffect, useRef } from "react";
import cytoscape from "cytoscape";

// Fill = PREDICTED band. Shape/border = CONFIRMED class. Centre = blue ring + label.
const STYLE = [
  { selector: "node", style: {
      width: 18, height: 18, "background-color": "#2ca02c",
      "border-width": 2, "border-color": "#9aa5b1", "border-style": "dashed", label: "" } },
  { selector: 'node[band = "high"]', style: { "background-color": "#d62728" } },
  { selector: 'node[band = "medium"]', style: { "background-color": "#ff9f1c" } },
  { selector: 'node[cls = "illicit"]', style: {
      shape: "diamond", width: 26, height: 26,
      "border-color": "#111", "border-width": 3, "border-style": "solid" } },
  { selector: 'node[cls = "licit"]', style: { "border-color": "#1e6b2e", "border-style": "solid" } },
  { selector: "node[?centre]", style: {
      width: 34, height: 34, label: "data(label)", "font-size": 10,
      "text-valign": "bottom", "text-margin-y": 4,
      "border-width": 4, "border-color": "#1f6feb", "border-style": "solid" } },
  { selector: "edge", style: {
      width: 1.5, "line-color": "#b8c2cc", "target-arrow-color": "#b8c2cc",
      "target-arrow-shape": "triangle", "curve-style": "bezier", "arrow-scale": 0.8 } },
];

export default function GraphView({ data, onSelect }) {
  const containerRef = useRef(null);

  useEffect(() => {
    if (!data || !containerRef.current) return;

    const elements = [
      ...data.nodes.map((n) => ({ data: {
        id: String(n.txId),
        label: `${n.txId} · ${n.riskScore.toFixed(3)}`,
        band: n.riskBand, cls: n.knownClass, centre: n.distance === 0,
      } })),
      ...data.edges.map((e) => ({ data: {
        id: `${e.source}->${e.target}`, source: String(e.source), target: String(e.target),
      } })),
    ];

    const cy = cytoscape({
      container: containerRef.current,
      elements,
      style: STYLE,
      layout: { name: "cose", animate: false, padding: 20 },
      minZoom: 0.2,
      maxZoom: 3,
    });

    cy.on("tap", "node", (e) => onSelect(Number(e.target.id())));                 // investigate neighbour
    cy.on("mouseover", "node", (e) => e.target.style("label", e.target.data("label")));
    cy.on("mouseout", "node", (e) => { if (!e.target.data("centre")) e.target.removeStyle("label"); });

    return () => cy.destroy();   // clean up when data changes or the component unmounts
  }, [data, onSelect]);

  return <div ref={containerRef} className="graph" />;
}

export function GraphLegend() {
  return (
    <div className="legend">
      <span><b>Fill = predicted:</b></span>
      <span><i className="swatch" style={{ background: "#d62728" }} />high</span>
      <span><i className="swatch" style={{ background: "#ff9f1c" }} />medium</span>
      <span><i className="swatch" style={{ background: "#2ca02c" }} />low</span>
      <span><b>Shape = confirmed:</b> ◆ illicit · ● solid border licit · ◌ dashed border unlabelled</span>
      <span>Arrows = money flow · click a node to investigate it · hover for txId and risk</span>
    </div>
  );
}