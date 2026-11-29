/**
 * DebateSetupForm.jsx
 * Landing & Phase 1 Setup Screen — Supports both Light & Dark Mode.
 */
import React, { useState } from 'react';
import { IconBrand, IconSparkles, IconMic, IconPlay, IconAlert } from './Icons';
import ThemeToggle from './ThemeToggle';
import { apiUrl } from '../config';

const SAMPLE_MOTIONS = [
  'Impact of AI on the global job market',
  'Universal Basic Income should be implemented globally',
  'Carbon taxation is the fastest path to net-zero emissions',
  'Social media platforms should be regulated as public utilities',
];

export default function DebateSetupForm({ onDebateStarted, connected, onRunMock, isSimulating, theme, onToggleTheme, onOpenHardware }) {
  const [topic, setTopic] = useState('');
  const [teamAName, setTeamAName] = useState('');
  const [teamASpeaker, setTeamASpeaker] = useState('');
  const [teamBName, setTeamBName] = useState('');
  const [teamBSpeaker, setTeamBSpeaker] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!topic.trim()) {
      setError('Please enter a debate motion or topic.');
      return;
    }
    setError('');
    setLoading(true);
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 15000);
    try {
      const res = await fetch(apiUrl('/api/debate/setup'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        signal: controller.signal,
        body: JSON.stringify({
          topic: topic.trim(),
          team_a_name: teamAName.trim() || 'Proposition (Team A)',
          team_a_speaker: teamASpeaker.trim() || 'Speaker 1',
          team_b_name: teamBName.trim() || 'Opposition (Team B)',
          team_b_speaker: teamBSpeaker.trim() || 'Speaker 2',
        }),
      });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        throw new Error(data.detail || `Server error ${res.status}`);
      }
      const data = await res.json();
      onDebateStarted(data.state);
    } catch (err) {
      if (err.name === 'AbortError') {
        setError('Backend timed out (models may still be loading). Please wait a few seconds and retry.');
      } else {
        setError(err.message || 'Failed to configure debate. Is the backend running on port 8000?');
      }
    } finally {
      clearTimeout(timer);
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col">
      {/* Top Website Navbar */}
      <nav className="border-b border-slate-200 dark:border-white/10 bg-white/80 dark:bg-slate-950/70 backdrop-blur-xl sticky top-0 z-40">
        <div className="max-w-6xl mx-auto px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center shadow-lg shadow-indigo-500/25">
              <IconBrand className="w-5 h-5 text-white" />
            </div>
            <div>
              <span className="font-bold text-slate-900 dark:text-white tracking-tight text-base">Debate Analyzer</span>
              <span className="hidden sm:inline-block ml-2 text-[11px] font-medium px-2 py-0.5 rounded-full bg-indigo-500/10 dark:bg-indigo-500/15 text-indigo-700 dark:text-indigo-300 border border-indigo-500/25 dark:border-indigo-500/30">
                AI Adjudicator
              </span>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <span
              className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-medium border ${
                connected
                  ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-700 dark:text-emerald-300'
                  : 'bg-amber-500/10 border-amber-500/30 text-amber-700 dark:text-amber-300'
              }`}
            >
              <span
                className={`w-2 h-2 rounded-full ${
                  connected ? 'bg-emerald-500 animate-pulse' : 'bg-amber-500 pulse-subtle'
                }`}
              />
              {connected ? 'Engine Ready' : 'Connecting...'}
            </span>

            {onRunMock && (
              <button
                type="button"
                onClick={onRunMock}
                disabled={isSimulating}
                className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-slate-100 hover:bg-slate-200 dark:bg-white/5 dark:hover:bg-white/10 border border-slate-200 dark:border-white/10 text-slate-800 dark:text-slate-200 transition"
              >
                <IconPlay className="w-3.5 h-3.5 text-indigo-600 dark:text-indigo-400" />
                {isSimulating ? 'Launching Demo...' : 'Try Live Demo'}
              </button>
            )}

            {onOpenHardware && (
              <button
                type="button"
                onClick={onOpenHardware}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-slate-100 hover:bg-slate-200 dark:bg-white/5 dark:hover:bg-white/10 border border-slate-200 dark:border-white/10 text-slate-700 dark:text-slate-200 transition"
              >
                Hardware
              </button>
            )}

            <ThemeToggle theme={theme} onToggle={onToggleTheme} />
          </div>
        </div>
      </nav>

      {/* Main Hero + Setup Split */}
      <main className="flex-1 max-w-6xl w-full mx-auto px-6 py-10 lg:py-14 grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
        {/* Left Column */}
        <div className="lg:col-span-5 space-y-6">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-indigo-500/10 border border-indigo-500/25 text-indigo-700 dark:text-indigo-300 text-xs font-semibold">
            <IconSparkles className="w-3.5 h-3.5" />
            Real-Time Speech-to-Argument Intelligence
          </div>

          <h1 className="text-4xl sm:text-5xl font-extrabold text-slate-900 dark:text-white tracking-tight leading-[1.1]">
            Turn spoken debate into{' '}
            <span className="bg-gradient-to-r from-indigo-600 via-sky-600 to-violet-600 dark:from-indigo-400 dark:via-sky-400 dark:to-violet-400 bg-clip-text text-transparent">
              verified insight.
            </span>
          </h1>

          <p className="text-slate-600 dark:text-slate-400 text-base leading-relaxed">
            Set your motion and teams, capture live audio from both sides, and run sentence-by-sentence AI fact-checking, logical fallacy detection, and head-to-head scoring.
          </p>

          <div className="space-y-3 pt-2">
            {[
              { step: '01', title: 'Define Motion & Speakers', desc: 'Set the topic and Proposition vs Opposition teams.' },
              { step: '02', title: 'Record Both Sides', desc: 'Live Whisper transcription + local ONNX claim & fallacy tagging.' },
              { step: '03', title: 'Run AI Adjudication', desc: 'Fact-checks, wrong-claim critiques, 1–10 ratings & verdict.' },
            ].map((item) => (
              <div
                key={item.step}
                className="flex items-start gap-3.5 p-3.5 rounded-xl bg-white/80 dark:bg-slate-900/50 border border-slate-200 dark:border-white/5 shadow-sm dark:shadow-none"
              >
                <span className="font-mono text-xs font-bold text-indigo-700 dark:text-indigo-400 bg-indigo-500/10 border border-indigo-500/20 px-2 py-1 rounded-md">
                  {item.step}
                </span>
                <div>
                  <div className="text-sm font-semibold text-slate-900 dark:text-slate-200">{item.title}</div>
                  <div className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">{item.desc}</div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Right Column: Setup Form Card */}
        <div className="lg:col-span-7">
          <form
            onSubmit={handleSubmit}
            className="bg-white/90 dark:bg-slate-900/75 backdrop-blur-xl border border-slate-200 dark:border-white/10 rounded-2xl p-6 sm:p-8 shadow-xl shadow-slate-200/60 dark:shadow-black/50 space-y-6"
          >
            <div className="flex items-center justify-between border-b border-slate-200 dark:border-white/10 pb-4">
              <div>
                <h2 className="text-lg font-bold text-slate-900 dark:text-white">Configure Debate Session</h2>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">Enter the discussion motion and team rosters</p>
              </div>
              <span className="text-[11px] font-mono text-slate-500 dark:text-slate-400 bg-slate-100 dark:bg-white/5 px-2.5 py-1 rounded-md border border-slate-200 dark:border-white/10">
                STEP 1 / 3
              </span>
            </div>

            {/* Topic */}
            <div>
              <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 uppercase tracking-wider mb-2">
                Debate Motion / Topic <span className="text-rose-500">*</span>
              </label>
              <textarea
                className="w-full bg-slate-50 dark:bg-slate-950/80 border border-slate-300 dark:border-white/10 rounded-xl px-4 py-3 text-slate-900 dark:text-white placeholder-slate-400 dark:placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/70 focus:border-indigo-500/50 resize-none text-sm leading-relaxed transition"
                rows={3}
                placeholder="e.g., Universal Basic Income should be implemented globally"
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                required
              />
              <div className="flex flex-wrap gap-1.5 mt-2.5">
                {SAMPLE_MOTIONS.map((m) => (
                  <button
                    key={m}
                    type="button"
                    onClick={() => setTopic(m)}
                    className="text-[11px] px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-indigo-50 dark:bg-white/5 dark:hover:bg-indigo-500/15 border border-slate-200 dark:border-white/10 hover:border-indigo-400/50 text-slate-600 dark:text-slate-300 hover:text-indigo-700 dark:hover:text-indigo-200 transition truncate max-w-[260px]"
                    title={m}
                  >
                    + {m}
                  </button>
                ))}
              </div>
            </div>

            {/* Teams */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {/* Team A */}
              <div className="bg-sky-50/80 dark:bg-sky-950/20 border border-sky-200 dark:border-sky-500/20 rounded-xl p-4 space-y-3">
                <div className="flex items-center gap-2">
                  <span className="w-2.5 h-2.5 rounded-full bg-sky-500" />
                  <span className="text-sky-700 dark:text-sky-300 font-semibold text-xs uppercase tracking-wider">
                    Team A · Proposition
                  </span>
                </div>
                <div>
                  <label className="block text-[11px] text-slate-600 dark:text-slate-400 mb-1">Team Name</label>
                  <input
                    type="text"
                    className="w-full bg-white dark:bg-slate-950/70 border border-slate-300 dark:border-white/10 rounded-lg px-3 py-2 text-slate-900 dark:text-white placeholder-slate-400 dark:placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-sky-500/60 text-sm"
                    placeholder="Proposition (Team A)"
                    value={teamAName}
                    onChange={(e) => setTeamAName(e.target.value)}
                  />
                </div>
                <div>
                  <label className="block text-[11px] text-slate-600 dark:text-slate-400 mb-1">Speaker Name</label>
                  <input
                    type="text"
                    className="w-full bg-white dark:bg-slate-950/70 border border-slate-300 dark:border-white/10 rounded-lg px-3 py-2 text-slate-900 dark:text-white placeholder-slate-400 dark:placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-sky-500/60 text-sm"
                    placeholder="e.g. Arya"
                    value={teamASpeaker}
                    onChange={(e) => setTeamASpeaker(e.target.value)}
                  />
                </div>
              </div>

              {/* Team B */}
              <div className="bg-rose-50/80 dark:bg-rose-950/20 border border-rose-200 dark:border-rose-500/20 rounded-xl p-4 space-y-3">
                <div className="flex items-center gap-2">
                  <span className="w-2.5 h-2.5 rounded-full bg-rose-500" />
                  <span className="text-rose-700 dark:text-rose-300 font-semibold text-xs uppercase tracking-wider">
                    Team B · Opposition
                  </span>
                </div>
                <div>
                  <label className="block text-[11px] text-slate-600 dark:text-slate-400 mb-1">Team Name</label>
                  <input
                    type="text"
                    className="w-full bg-white dark:bg-slate-950/70 border border-slate-300 dark:border-white/10 rounded-lg px-3 py-2 text-slate-900 dark:text-white placeholder-slate-400 dark:placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-rose-500/60 text-sm"
                    placeholder="Opposition (Team B)"
                    value={teamBName}
                    onChange={(e) => setTeamBName(e.target.value)}
                  />
                </div>
                <div>
                  <label className="block text-[11px] text-slate-600 dark:text-slate-400 mb-1">Speaker Name</label>
                  <input
                    type="text"
                    className="w-full bg-white dark:bg-slate-950/70 border border-slate-300 dark:border-white/10 rounded-lg px-3 py-2 text-slate-900 dark:text-white placeholder-slate-400 dark:placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-rose-500/60 text-sm"
                    placeholder="e.g. Wraith"
                    value={teamBSpeaker}
                    onChange={(e) => setTeamBSpeaker(e.target.value)}
                  />
                </div>
              </div>
            </div>

            {error && (
              <div className="flex items-start gap-2.5 bg-red-500/10 border border-red-500/30 rounded-xl px-4 py-3 text-red-700 dark:text-red-300 text-xs">
                <IconAlert className="w-4 h-4 flex-shrink-0 mt-0.5 text-red-500 dark:text-red-400" />
                <span>{error}</span>
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold py-3.5 rounded-xl text-sm transition-all shadow-lg shadow-indigo-600/25 flex items-center justify-center gap-2"
            >
              {loading ? (
                <>
                  <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24" fill="none">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z" />
                  </svg>
                  Initializing Debate Session...
                </>
              ) : (
                <>
                  <IconMic className="w-4 h-4" />
                  Launch Debate Studio
                </>
              )}
            </button>
          </form>
        </div>
      </main>

      <footer className="border-t border-slate-200 dark:border-white/5 py-4 text-center text-xs text-slate-500">
        Powered by faster-whisper · DeBERTa ONNX · Cross-Encoder NLI · Gemini
      </footer>
    </div>
  );
}
