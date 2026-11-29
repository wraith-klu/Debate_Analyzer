import React from 'react';

export default function ScorecardRadar({ rubric }) {
  if (!rubric) return null;
  const size = 180;
  const center = size / 2;
  const radius = 60;
  const categories = [
    { name: 'Clarity', val: rubric.clarity.score },
    { name: 'Evidence', val: rubric.evidence.score },
    { name: 'Logic', val: rubric.logic.score },
    { name: 'Rebuttal', val: rubric.rebuttal.score },
  ];

  const angles = [0, Math.PI / 2, Math.PI, (3 * Math.PI) / 2];
  const points = categories
    .map((c, i) => {
      const r = (c.val / 5) * radius;
      const x = center + r * Math.sin(angles[i]);
      const y = center - r * Math.cos(angles[i]);
      return `${x},${y}`;
    })
    .join(' ');

  return (
    <div className="flex flex-col items-center">
      <svg width={size} height={size} className="overflow-visible">
        {/* Background Web Rings */}
        {[1, 2, 3, 4, 5].map((step) => (
          <polygon
            key={step}
            points={angles
              .map(
                (a) =>
                  `${center + (step / 5) * radius * Math.sin(a)},${
                    center - (step / 5) * radius * Math.cos(a)
                  }`
              )
              .join(' ')}
            fill="none"
            stroke="#334155"
            strokeDasharray="2 2"
            strokeWidth="0.8"
          />
        ))}
        {/* Axis lines */}
        {angles.map((a, i) => (
          <line
            key={i}
            x1={center}
            y1={center}
            x2={center + radius * Math.sin(a)}
            y2={center - radius * Math.cos(a)}
            stroke="#475569"
            strokeWidth="1"
          />
        ))}
        {/* Data Polygon */}
        <polygon
          points={points}
          fill={
            rubric.speaker_id === 'debater_1'
              ? 'rgba(59, 130, 246, 0.4)'
              : 'rgba(168, 85, 247, 0.4)'
          }
          stroke={rubric.speaker_id === 'debater_1' ? '#3b82f6' : '#a855f7'}
          strokeWidth="2"
        />
        {/* Metric Labels */}
        <text
          x={center}
          y={center - radius - 8}
          textAnchor="middle"
          fill="#94a3b8"
          fontSize="10"
          fontWeight="bold"
        >
          Clarity ({rubric.clarity.score})
        </text>
        <text
          x={center + radius + 10}
          y={center + 3}
          textAnchor="start"
          fill="#94a3b8"
          fontSize="10"
          fontWeight="bold"
        >
          Evidence ({rubric.evidence.score})
        </text>
        <text
          x={center}
          y={center + radius + 15}
          textAnchor="middle"
          fill="#94a3b8"
          fontSize="10"
          fontWeight="bold"
        >
          Logic ({rubric.logic.score})
        </text>
        <text
          x={center - radius - 10}
          y={center + 3}
          textAnchor="end"
          fill="#94a3b8"
          fontSize="10"
          fontWeight="bold"
        >
          Rebuttal ({rubric.rebuttal.score})
        </text>
      </svg>
    </div>
  );
}
