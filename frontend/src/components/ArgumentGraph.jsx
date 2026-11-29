import React, { useEffect, useRef } from 'react';
import { Network, DataSet } from 'vis-network/standalone';

export default function ArgumentGraph({ claims, sentences }) {
  const containerRef = useRef(null);
  const networkRef = useRef(null);

  useEffect(() => {
    if (!containerRef.current) return;

    const nodes = [];
    const edges = [];

    // Debater 1 claims (Affirmative - Blue)
    (claims.debater_1 || []).forEach((c) => {
      nodes.push({
        id: c.claim_id,
        label: `[D1] ${c.text.substring(0, 32)}...`,
        title: c.text,
        shape: 'box',
        color: { background: '#1e3a8a', border: '#3b82f6', highlight: '#60a5fa' },
        font: { color: '#ffffff', size: 12, face: 'sans-serif' },
      });
    });

    // Debater 2 claims (Negative - Purple)
    (claims.debater_2 || []).forEach((c) => {
      nodes.push({
        id: c.claim_id,
        label: `[D2] ${c.text.substring(0, 32)}...`,
        title: c.text,
        shape: 'box',
        color: { background: '#581c87', border: '#a855f7', highlight: '#c084fc' },
        font: { color: '#ffffff', size: 12, face: 'sans-serif' },
      });
    });

    // Collect inter-claim NLI attack/support links
    sentences.forEach((s) => {
      if (s.links && s.links.length > 0) {
        s.links.forEach((l) => {
          edges.push({
            from: l.source_claim_id,
            to: l.target_claim_id,
            label: l.relation,
            color:
              l.relation === 'ATTACK'
                ? { color: '#ef4444', highlight: '#f87171' }
                : { color: '#10b981', highlight: '#34d399' },
            dashes: l.relation === 'ATTACK',
            arrows: 'to',
            font: {
              color: l.relation === 'ATTACK' ? '#fca5a5' : '#86efac',
              size: 10,
              align: 'middle',
            },
          });
        });
      }
    });

    const data = {
      nodes: new DataSet(nodes),
      edges: new DataSet(edges),
    };

    const options = {
      physics: {
        solver: 'forceAtlas2Based',
        forceAtlas2Based: {
          gravitationalConstant: -50,
          centralGravity: 0.01,
          springLength: 100,
        },
      },
      interaction: { hover: true, tooltipDelay: 100 },
    };

    networkRef.current = new Network(containerRef.current, data, options);

    return () => {
      if (networkRef.current) {
        networkRef.current.destroy();
        networkRef.current = null;
      }
    };
  }, [claims, sentences]);

  return (
    <div className="bg-slate-900 rounded-2xl p-4 border border-slate-800 flex-1 flex flex-col">
      <div className="flex items-center justify-between border-b border-slate-800 pb-2 mb-2">
        <div>
          <h3 className="text-xs font-bold uppercase tracking-wider text-slate-200">
            Interactive Attack / Support Graph
          </h3>
          <p className="text-[10px] text-slate-400">
            Force-directed NLI relation map rendered in Vis-Network
          </p>
        </div>
        <div className="flex gap-3 text-[10px]">
          <span className="flex items-center gap-1 text-blue-400">
            <span className="w-2.5 h-2.5 rounded bg-blue-600"></span> D1 Claims
          </span>
          <span className="flex items-center gap-1 text-purple-400">
            <span className="w-2.5 h-2.5 rounded bg-purple-600"></span> D2 Claims
          </span>
          <span className="flex items-center gap-1 text-red-400">
            <span className="w-3 h-0.5 bg-red-500"></span> Attack Edge
          </span>
        </div>
      </div>
      <div
        ref={containerRef}
        className="flex-1 bg-slate-950 rounded-xl border border-slate-800/80 w-full min-h-[360px]"
      />
    </div>
  );
}
