"use client";

import { useEffect, useMemo, useRef } from "react";
import * as d3 from "d3";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { formatBytes, riskScore, shortHash, type ScanResponse } from "@/lib/api";

export function SignalBarChart({ signals }: { signals: readonly (readonly [string, number])[] }) {
  const data = signals.map(([name, value]) => ({ name, value: Math.round(value) }));
  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 10, right: 10, bottom: 10, left: -18 }}>
          <CartesianGrid stroke="rgba(125,249,219,.14)" vertical={false} />
          <XAxis dataKey="name" tick={{ fill: "rgba(207,250,254,.72)", fontSize: 11 }} tickLine={false} axisLine={false} />
          <YAxis tick={{ fill: "rgba(207,250,254,.55)", fontSize: 11 }} tickLine={false} axisLine={false} domain={[0, 100]} />
          <Tooltip
            cursor={{ fill: "rgba(34,211,238,.08)" }}
            contentStyle={{
              background: "rgba(2,8,10,.96)",
              border: "1px solid rgba(103,232,249,.26)",
              borderRadius: 8,
              color: "#ecfeff",
            }}
          />
          <Bar dataKey="value" radius={[4, 4, 0, 0]} fill="url(#hudBar)" />
          <defs>
            <linearGradient id="hudBar" x1="0" x2="0" y1="0" y2="1">
              <stop offset="0%" stopColor="#67e8f9" />
              <stop offset="65%" stopColor="#34d399" />
              <stop offset="100%" stopColor="#facc15" />
            </linearGradient>
          </defs>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

type GraphNode = d3.SimulationNodeDatum & {
  id: string;
  label: string;
  detail: string;
  group: "core" | "verdict" | "model" | "static" | "identity" | "output" | "image" | "timeline";
  weight: number;
};

type GraphLink = d3.SimulationLinkDatum<GraphNode> & {
  source: string | GraphNode;
  target: string | GraphNode;
};

export function D3ForceGraph({ result }: { result: ScanResponse | null }) {
  const svgRef = useRef<SVGSVGElement | null>(null);

  const graph = useMemo(() => {
    const confidence = result ? `${(result.scan.confidence * 100).toFixed(1)}%` : "awaiting scan";
    const entropy = result?.scan.obfuscation;
    const density = entropy?.total_blocks ? `${((entropy.high_entropy_blocks / entropy.total_blocks) * 100).toFixed(1)}%` : "0.0%";
    const completedStages = result?.timeline.filter((event) => event.status.toLowerCase() !== "skipped").length ?? 0;
    const nodes: GraphNode[] = [
      { id: "sample", label: "sample", detail: result ? formatBytes(result.scan.file_size_bytes) : "no file", group: "core", weight: 36 },
      { id: "sha", label: "sha-256", detail: shortHash(result?.scan.sha256), group: "identity", weight: 26 },
      { id: "model", label: "model", detail: result?.model.loaded ? "loaded" : "standby", group: "model", weight: 27 },
      { id: "confidence", label: "confidence", detail: confidence, group: "model", weight: 28 },
      { id: "verdict", label: result?.scan.classification || "verdict", detail: `${riskScore(result)}/100 risk`, group: "verdict", weight: 31 },
      { id: "entropy", label: entropy?.entropy_category || "entropy", detail: entropy ? entropy.overall_entropy.toFixed(4) : "pending", group: "static", weight: 27 },
      { id: "density", label: "dense blocks", detail: density, group: "static", weight: 26 },
      { id: "obfuscation", label: entropy?.obfuscation_risk_level || "obfuscation", detail: "static risk", group: "static", weight: 28 },
      { id: "image", label: "byte image", detail: result ? `${result.image.width}x${result.image.height}` : "pending", group: "image", weight: 27 },
      { id: "timeline", label: "timeline", detail: result ? `${completedStages}/${result.timeline.length} stages` : "pending", group: "timeline", weight: 27 },
      { id: "robust-report", label: "robust pdf", detail: result ? "ready" : "locked", group: "output", weight: 25 },
      { id: "simple-report", label: "simple pdf", detail: result ? "ready" : "locked", group: "output", weight: 25 },
    ];
    const links: GraphLink[] = [
      { source: "sample", target: "sha" },
      { source: "sample", target: "image" },
      { source: "sample", target: "model" },
      { source: "model", target: "confidence" },
      { source: "confidence", target: "verdict" },
      { source: "sample", target: "entropy" },
      { source: "entropy", target: "density" },
      { source: "density", target: "obfuscation" },
      { source: "obfuscation", target: "verdict" },
      { source: "verdict", target: "timeline" },
      { source: "timeline", target: "robust-report" },
      { source: "timeline", target: "simple-report" },
    ];
    return { nodes, links };
  }, [result]);

  useEffect(() => {
    const element = svgRef.current;
    if (!element) return;
    const svg = d3.select(svgRef.current);
    svg.selectAll("*").remove();
    const width = Math.max(element.clientWidth || 900, 320);
    const height = Math.max(element.clientHeight || 500, 360);
    svg.attr("viewBox", `0 0 ${width} ${height}`);

    const color = d3
      .scaleOrdinal<GraphNode["group"], string>()
      .domain(["core", "verdict", "model", "static", "identity", "output", "image", "timeline"])
      .range(["#facc15", "#fb7185", "#34d399", "#67e8f9", "#c4b5fd", "#f8fafc", "#38bdf8", "#a78bfa"]);

    const simulation = d3
      .forceSimulation(graph.nodes)
      .force("link", d3.forceLink<GraphNode, GraphLink>(graph.links).id((node) => node.id).distance(width < 640 ? 82 : 124).strength(0.78))
      .force("charge", d3.forceManyBody().strength(width < 640 ? -260 : -470))
      .force("center", d3.forceCenter(width / 2, height / 2))
      .force("x", d3.forceX(width / 2).strength(0.04))
      .force("y", d3.forceY(height / 2).strength(0.04))
      .force("collision", d3.forceCollide<GraphNode>().radius((node) => node.weight + (width < 640 ? 28 : 42)));

    const link = svg
      .append("g")
      .attr("stroke", "rgba(125,249,219,.36)")
      .attr("stroke-width", 1.4)
      .selectAll("line")
      .data(graph.links)
      .join("line");

    const node = svg
      .append("g")
      .selectAll("g")
      .data(graph.nodes)
      .join("g");

    node.call(d3.drag<SVGGElement, GraphNode>()
        .on("start", (event, d) => {
          if (!event.active) simulation.alphaTarget(0.3).restart();
          d.fx = d.x;
          d.fy = d.y;
        })
        .on("drag", (event, d) => {
          d.fx = event.x;
          d.fy = event.y;
        })
        .on("end", (event, d) => {
          if (!event.active) simulation.alphaTarget(0);
          d.fx = null;
          d.fy = null;
        }) as unknown as (selection: typeof node) => void);

    node
      .append("circle")
      .attr("r", (d) => d.weight)
      .attr("fill", "rgba(2,8,10,.96)")
      .attr("stroke", (d) => color(d.group))
      .attr("stroke-width", (d) => (d.id === "sample" ? 2.5 : 1.6));

    node
      .append("text")
      .attr("text-anchor", "middle")
      .attr("dy", "-0.2em")
      .attr("fill", (d) => color(d.group))
      .attr("font-size", width < 640 ? 8 : 10)
      .attr("font-weight", 700)
      .attr("font-family", "ui-monospace, Menlo, Consolas, monospace")
      .text((d) => d.label);

    node
      .append("text")
      .attr("text-anchor", "middle")
      .attr("dy", "1.1em")
      .attr("fill", "rgba(207,250,254,.72)")
      .attr("font-size", width < 640 ? 7 : 9)
      .attr("font-family", "ui-monospace, Menlo, Consolas, monospace")
      .text((d) => d.detail);

    simulation.on("tick", () => {
      link
        .attr("x1", (d) => (d.source as GraphNode).x || 0)
        .attr("y1", (d) => (d.source as GraphNode).y || 0)
        .attr("x2", (d) => (d.target as GraphNode).x || 0)
        .attr("y2", (d) => (d.target as GraphNode).y || 0);

      node.attr("transform", (d) => `translate(${d.x || 0},${d.y || 0})`);
    });

    return () => {
      simulation.stop();
    };
  }, [graph]);

  return (
    <div className="relative h-[360px] overflow-hidden rounded-lg border border-cyan-300/20 bg-black/50 grid-shell sm:h-[460px] xl:h-[520px]">
      <div className="scanline" />
      <svg ref={svgRef} className="relative z-10 h-full w-full" />
    </div>
  );
}
