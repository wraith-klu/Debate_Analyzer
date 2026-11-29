/**
 * SentenceCard.jsx
 * Displays one analyzed debate sentence — supports Light & Dark Mode.
 */
import React, { useState, useEffect } from 'react';
import { IconAlert, IconShieldCheck, IconChevron } from './Icons';

const COMPONENT_STYLES = {
  Claim: 'bg-violet-500/10 dark:bg-violet-500/15 border-violet-500/30 text-violet-700 dark:text-violet-300',
  Premise: 'bg-emerald-500/10 dark:bg-emerald-500/15 border-emerald-500/30 text-emerald-700 dark:text-emerald-300',
  Neither: 'bg-slate-100 dark:bg-slate-800/80 border-slate-200 dark:border-white/10 text-slate-600 dark:text-slate-400',
};

function RatingPill({ rating }) {
  const tone =
    rating >= 8
      ? 'text-emerald-700 dark:text-emerald-300 bg-emerald-500/10 dark:bg-emerald-500/15 border-emerald-500/30'
      : rating >= 5
      ? 'text-amber-700 dark:text-amber-300 bg-amber-500/10 dark:bg-amber-500/15 border-amber-500/30'
      : 'text-rose-700 dark:text-rose-300 bg-rose-500/10 dark:bg-rose-500/15 border-rose-500/30';

  return (
    <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full border text-xs font-semibold font-mono ${tone}`}>
      <span>{rating}</span>
      <span className="text-[10px] opacity-70">/10</span>
    </span>
  );
}

export default function SentenceCard({ sentence, teamA, teamB, defaultExpanded = false }) {
  const [expanded, setExpanded] = useState(defaultExpanded);

  useEffect(() => {
    setExpanded(defaultExpanded);
  }, [defaultExpanded]);

  const isTeamA = sentence.speaker_id === 'debater_1';
  const teamInfo = isTeamA ? teamA : teamB;
  const speakerName = teamInfo?.speaker || (isTeamA ? 'Speaker 1' : 'Speaker 2');
  const teamName = teamInfo?.name || (isTeamA ? 'Team A' : 'Team B');
  const initial = speakerName.trim().charAt(0).toUpperCase() || (isTeamA ? 'A' : 'B');

  const compStyle = COMPONENT_STYLES[sentence.component?.label] || COMPONENT_STYLES.Neither;
  const evaluation = sentence.evaluation;
  const hasFallacy = sentence.fallacy?.has_fallacy && sentence.fallacy.fallacy_type !== 'None';
  const attacks = (sentence.links || []).filter((l) => l.relation === 'ATTACK').length;
  const supports = (sentence.links || []).filter((l) => l.relation === 'SUPPORT').length;

  return (
    <article
      className={`animate-fade-up rounded-xl border p-4 mb-3 transition-colors ${
        isTeamA
          ? 'bg-sky-50/70 dark:bg-sky-950/15 border-sky-200 dark:border-sky-500/20 hover:border-sky-300 dark:hover:border-sky-500/35'
          : 'bg-rose-50/70 dark:bg-rose-950/15 border-rose-200 dark:border-rose-500/20 hover:border-rose-300 dark:hover:border-rose-500/35'
      }`}
    >
      {/* Header */}
      <div className="flex items-center justify-between gap-3 mb-2.5">
        <div className="flex items-center gap-2.5 min-w-0">
          <div
            className={`w-7 h-7 rounded-lg flex items-center justify-center text-xs font-bold flex-shrink-0 ${
              isTeamA
                ? 'bg-sky-500/15 dark:bg-sky-500/20 text-sky-700 dark:text-sky-300 border border-sky-500/30'
                : 'bg-rose-500/15 dark:bg-rose-500/20 text-rose-700 dark:text-rose-300 border border-rose-500/30'
            }`}
          >
            {initial}
          </div>
          <div className="truncate">
            <span className={`font-semibold text-sm ${isTeamA ? 'text-sky-800 dark:text-sky-200' : 'text-rose-800 dark:text-rose-200'}`}>
              {speakerName}
            </span>
            <span className="text-slate-500 text-xs ml-2">{teamName}</span>
          </div>
        </div>

        {evaluation && <RatingPill rating={evaluation.rating} />}
      </div>

      {/* Spoken Sentence */}
      <p className="text-slate-800 dark:text-slate-100 text-sm leading-relaxed mb-3 pl-9">{sentence.text}</p>

      {/* Metadata Badges */}
      <div className="flex flex-wrap items-center gap-1.5 pl-9">
        <span className={`inline-flex items-center px-2.5 py-0.5 rounded-md border text-[11px] font-semibold ${compStyle}`}>
          {sentence.component?.label || 'Neither'}
        </span>

        {hasFallacy && (
          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-md bg-orange-500/10 dark:bg-orange-500/15 border border-orange-500/30 text-orange-700 dark:text-orange-300 text-[11px] font-semibold">
            <IconAlert className="w-3 h-3" />
            {sentence.fallacy.fallacy_type}
          </span>
        )}

        {attacks > 0 && (
          <span className="inline-flex items-center px-2.5 py-0.5 rounded-md bg-red-500/10 dark:bg-red-500/15 border border-red-500/30 text-red-700 dark:text-red-300 text-[11px] font-semibold">
            Attacks ({attacks})
          </span>
        )}

        {supports > 0 && (
          <span className="inline-flex items-center px-2.5 py-0.5 rounded-md bg-sky-500/10 dark:bg-sky-500/15 border border-sky-500/30 text-sky-700 dark:text-sky-300 text-[11px] font-semibold">
            Supports ({supports})
          </span>
        )}

        {evaluation?.rating_label && (
          <span className="inline-flex items-center px-2.5 py-0.5 rounded-md bg-white/80 dark:bg-white/5 border border-slate-200 dark:border-white/10 text-slate-600 dark:text-slate-300 text-[11px]">
            {evaluation.rating_label}
          </span>
        )}
      </div>

      {/* Expandable Fact Check & Critique */}
      {evaluation && (evaluation.fact_check || evaluation.critique) && (
        <div className="pl-9 mt-3">
          <button
            type="button"
            onClick={() => setExpanded(!expanded)}
            className="inline-flex items-center gap-1 text-xs font-medium text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-200 transition-colors"
          >
            <IconChevron className={`w-3.5 h-3.5 transition-transform duration-200 ${expanded ? 'rotate-90' : ''}`} />
            {expanded ? 'Hide fact-check & critique' : 'View fact-check & critique'}
          </button>

          {expanded && (
            <div className="mt-2.5 grid grid-cols-1 gap-2.5">
              {evaluation.fact_check && (
                <div className="bg-white/90 dark:bg-slate-950/70 border border-indigo-200 dark:border-indigo-500/20 rounded-lg p-3">
                  <div className="flex items-center gap-1.5 text-[11px] font-semibold text-indigo-700 dark:text-indigo-300 uppercase tracking-wider mb-1">
                    <IconShieldCheck className="w-3.5 h-3.5" />
                    Fact Check
                  </div>
                  <p className="text-slate-700 dark:text-slate-300 text-xs leading-relaxed">{evaluation.fact_check}</p>
                </div>
              )}
              {evaluation.critique && (
                <div className="bg-white/90 dark:bg-slate-950/70 border border-amber-200 dark:border-amber-500/20 rounded-lg p-3">
                  <div className="flex items-center gap-1.5 text-[11px] font-semibold text-amber-700 dark:text-amber-300 uppercase tracking-wider mb-1">
                    <IconAlert className="w-3.5 h-3.5" />
                    Claim Critique
                  </div>
                  <p className="text-slate-700 dark:text-slate-300 text-xs leading-relaxed">{evaluation.critique}</p>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </article>
  );
}
