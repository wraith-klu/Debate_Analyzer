import React, { useState, useEffect, useRef, useMemo } from 'react';
import DebateSetupForm from './components/DebateSetupForm';
import SentenceCard from './components/SentenceCard';
import TurnPanel from './components/TurnPanel';
import ScorecardRadar from './components/ScorecardRadar';
import ArgumentGraph from './components/ArgumentGraph';
import HardwareCheckPage from './components/HardwareCheckPage';
import ThemeToggle from './components/ThemeToggle';
import { apiUrl, getWsUrl } from './config';
import {
  IconBrand,
  IconSparkles,
  IconCheck,
  IconAlert,
  IconPlay,
  IconMic,
} from './components/Icons';

export default function App() {
  const [theme, setTheme] = useState(() => localStorage.getItem('debate_theme') || 'dark');
  const [phase, setPhase] = useState('setup'); // 'setup' | 'debating' | 'summary' | 'hardware'
  const [previousPhase, setPreviousPhase] = useState('setup');
  const [connected, setConnected] = useState(false);

  const [topic, setTopic] = useState('');
  const [teamA, setTeamA] = useState({ name: 'Proposition (Team A)', speaker: 'Speaker 1' });
  const [teamB, setTeamB] = useState({ name: 'Opposition (Team B)', speaker: 'Speaker 2' });

  const [currentSpeaker, setCurrentSpeaker] = useState('debater_1');
  const [talkTime, setTalkTime] = useState({ debater_1: 0, debater_2: 0 });
  const [sentences, setSentences] = useState([]);
  const [turnHistory, setTurnHistory] = useState([]);
  const [claims, setClaims] = useState({ debater_1: [], debater_2: [] });
  const [latestRubric, setLatestRubric] = useState(null);
  const [activeTab, setActiveTab] = useState('transcript');
  const [speakerFilter, setSpeakerFilter] = useState('all');
  const [toastAlerts, setToastAlerts] = useState([]);
  const [isSimulating, setIsSimulating] = useState(false);
  const [fullAnalysis, setFullAnalysis] = useState(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [isEndingTurn, setIsEndingTurn] = useState(false);
  const [expandAllCards, setExpandAllCards] = useState(false);

  const wsRef = useRef(null);
  const transcriptEndRef = useRef(null);

  useEffect(() => {
    const root = document.documentElement;
    if (theme === 'dark') {
      root.classList.add('dark');
    } else {
      root.classList.remove('dark');
    }
    localStorage.setItem('debate_theme', theme);
  }, [theme]);

  const toggleTheme = () => setTheme((prev) => (prev === 'dark' ? 'light' : 'dark'));

  useEffect(() => {
    const wsUri = getWsUrl('/ws/dashboard');

    let reconnectTimer = null;
    function connect() {
      const ws = new WebSocket(wsUri);
      wsRef.current = ws;

      ws.onopen = () => setConnected(true);
      ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data);
          handleMessage(msg);
        } catch (e) {
          console.error('Error parsing WS message:', e);
        }
      };
      ws.onclose = () => {
        setConnected(false);
        reconnectTimer = setTimeout(connect, 2500);
      };
      ws.onerror = () => setConnected(false);
    }
    connect();

    return () => {
      if (reconnectTimer) clearTimeout(reconnectTimer);
      if (wsRef.current) wsRef.current.close();
    };
  }, []);

  useEffect(() => {
    transcriptEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [sentences]);

  const applyTurnSummary = (summary) => {
    if (!summary) return;
    setTurnHistory((prev) => {
      if (summary.turn_id && prev.some((t) => t.turn_id === summary.turn_id)) {
        return prev;
      }
      setTalkTime((tPrev) => ({
        ...tPrev,
        [summary.speaker_id]: (tPrev[summary.speaker_id] || 0) + (summary.duration_seconds || 0),
      }));
      return [...prev, summary];
    });
    setCurrentSpeaker(summary.speaker_id === 'debater_1' ? 'debater_2' : 'debater_1');
    if (summary.evaluation) setLatestRubric(summary.evaluation);
  };

  const handleMessage = (msg) => {
    if (msg.type === 'debate_state_sync') {
      const p = msg.payload;
      if (p.topic) setTopic(p.topic);
      if (p.team_a) setTeamA(p.team_a);
      if (p.team_b) setTeamB(p.team_b);
      setCurrentSpeaker(p.current_speaker || 'debater_1');
      setTalkTime(p.talk_time || { debater_1: 0, debater_2: 0 });
      setSentences(p.recent_sentences || []);
      setTurnHistory(p.turn_history || []);
      setClaims(p.claims || { debater_1: [], debater_2: [] });
      if (p.full_analysis) {
        setFullAnalysis(p.full_analysis);
        setExpandAllCards(true);
      }

      if (p.turn_history && p.turn_history.length > 0) {
        const lastTurn = p.turn_history[p.turn_history.length - 1];
        if (lastTurn.evaluation) setLatestRubric(lastTurn.evaluation);
      } else {
        setLatestRubric(null);
      }

      if ((p.recent_sentences && p.recent_sentences.length > 0) || (p.turn_history && p.turn_history.length > 0)) {
        setPhase((prev) => (prev === 'setup' ? 'debating' : prev));
      }
    } else if (msg.type === 'sentence_analyzed') {
      const s = msg.payload;
      setSentences((prev) => [...prev, s]);

      if (s.component?.label === 'Claim') {
        setClaims((prev) => ({
          ...prev,
          [s.speaker_id]: [...(prev[s.speaker_id] || []), { claim_id: s.sentence_id, text: s.text }],
        }));
      }

      if (s.fallacy?.has_fallacy && s.fallacy.fallacy_type !== 'None') {
        const alertId = `${s.sentence_id}-${Date.now()}`;
        setToastAlerts((prev) => [
          { id: alertId, speaker: s.speaker_id, type: s.fallacy.fallacy_type, text: s.text },
          ...prev.slice(0, 3),
        ]);
        setTimeout(() => {
          setToastAlerts((prev) => prev.filter((a) => a.id !== alertId));
        }, 6000);
      }
    } else if (msg.type === 'turn_ended') {
      applyTurnSummary(msg.payload);
      setIsEndingTurn(false);
    } else if (msg.type === 'rubric_ready') {
      setLatestRubric(msg.payload);
    } else if (msg.type === 'analysis_ready') {
      const p = msg.payload;
      if (p.full_analysis) {
        setFullAnalysis(p.full_analysis);
        setExpandAllCards(true);
      }
      if (p.sentences) setSentences(p.sentences);
      setIsAnalyzing(false);
    }
  };

  const handleDebateStarted = (state) => {
    if (state) {
      setTopic(state.topic || '');
      setTeamA(state.team_a || { name: 'Proposition (Team A)', speaker: 'Speaker 1' });
      setTeamB(state.team_b || { name: 'Opposition (Team B)', speaker: 'Speaker 2' });
      setCurrentSpeaker(state.current_speaker || 'debater_1');
    }
    setSentences([]);
    setTurnHistory([]);
    setClaims({ debater_1: [], debater_2: [] });
    setLatestRubric(null);
    setFullAnalysis(null);
    setExpandAllCards(false);
    setToastAlerts([]);
    setPhase('debating');
  };

  const handleEndTurn = async (speakerId) => {
    if (isEndingTurn) return;
    setIsEndingTurn(true);
    try {
      const res = await fetch(
        apiUrl(`/api/debate/turn/end?speaker_id=${encodeURIComponent(speakerId)}`),
        { method: 'POST' }
      );
      if (res.ok) {
        const data = await res.json();
        if (data.summary) applyTurnSummary(data.summary);
      }
    } catch (e) {
      console.error('End turn failed:', e);
      if (wsRef?.current?.readyState === WebSocket.OPEN) {
        wsRef.current.send(JSON.stringify({ action: 'end_turn', speaker_id: speakerId }));
      }
    } finally {
      setIsEndingTurn(false);
    }
  };

  const handleRunAnalysis = async () => {
    setIsAnalyzing(true);
    try {
      const res = await fetch(apiUrl('/api/debate/analyze'), { method: 'POST' });
      if (res.ok) {
        const data = await res.json();
        if (data.full_analysis) {
          setFullAnalysis(data.full_analysis);
          setExpandAllCards(true);
        }
        if (data.sentences) setSentences(data.sentences);
      }
    } catch (e) {
      console.error('Analysis failed:', e);
    } finally {
      setIsAnalyzing(false);
    }
  };

  const handleTriggerMock = async () => {
    setIsSimulating(true);
    try {
      await fetch(apiUrl('/api/debate/mock/stream'), { method: 'POST' });
      setPhase('debating');
    } catch (e) {
      console.error('Mock stream failed:', e);
    } finally {
      setTimeout(() => setIsSimulating(false), 3000);
    }
  };

  const handleNewDebate = async () => {
    try {
      await fetch(apiUrl('/api/debate/reset'), { method: 'POST' });
    } catch (e) {
      console.error('Reset failed:', e);
    }
    setSentences([]);
    setTurnHistory([]);
    setClaims({ debater_1: [], debater_2: [] });
    setLatestRubric(null);
    setFullAnalysis(null);
    setExpandAllCards(false);
    setToastAlerts([]);
    setPhase('setup');
  };

  const hasTeamASpoken = useMemo(
    () => sentences.some((s) => s.speaker_id === 'debater_1'),
    [sentences]
  );

  const hasTeamBSpoken = useMemo(
    () => sentences.some((s) => s.speaker_id === 'debater_2'),
    [sentences]
  );

  const bothSpoken = hasTeamASpoken && hasTeamBSpoken;

  const filteredSentences = useMemo(() => {
    if (speakerFilter === 'all') return sentences;
    return sentences.filter((s) => s.speaker_id === speakerFilter);
  }, [sentences, speakerFilter]);

  const summaryStats = useMemo(() => {
    const calcTeam = (speakerId) => {
      const teamSents = sentences.filter((s) => s.speaker_id === speakerId);
      const teamTurns = turnHistory.filter((t) => t.speaker_id === speakerId);
      const ratings = teamSents
        .map((s) => s.evaluation?.rating)
        .filter((r) => typeof r === 'number');
      const avgRating = ratings.length
        ? (ratings.reduce((a, b) => a + b, 0) / ratings.length).toFixed(1)
        : '—';
      const rubricTotals = teamTurns
        .map((t) => t.evaluation?.total_score)
        .filter((r) => typeof r === 'number');
      const avgRubric = rubricTotals.length
        ? (rubricTotals.reduce((a, b) => a + b, 0) / rubricTotals.length).toFixed(1)
        : '—';

      return {
        sentenceCount: teamSents.length,
        claimsCount: teamSents.filter((s) => s.component?.label === 'Claim').length,
        premisesCount: teamSents.filter((s) => s.component?.label === 'Premise').length,
        fallaciesCount: teamSents.filter((s) => s.fallacy?.has_fallacy && s.fallacy.fallacy_type !== 'None').length,
        avgRating: avgRating === '—' ? null : parseFloat(avgRating),
        avgRatingDisplay: avgRating,
        avgRubric: avgRubric === '—' ? null : parseFloat(avgRubric),
        avgRubricDisplay: avgRubric,
      };
    };

    const a = calcTeam('debater_1');
    const b = calcTeam('debater_2');

    const scoreA = (a.avgRating || 0) * 2 + (a.avgRubric || 0);
    const scoreB = (b.avgRating || 0) * 2 + (b.avgRubric || 0);
    let verdict = 'Tie / Insufficient Data';
    if (a.sentenceCount > 0 || b.sentenceCount > 0) {
      if (scoreA > scoreB + 0.5) verdict = `${teamA.name} Leads`;
      else if (scoreB > scoreA + 0.5) verdict = `${teamB.name} Leads`;
      else verdict = 'Closely Contested Tie';
    }

    return { a, b, verdict };
  }, [sentences, turnHistory, teamA, teamB]);

  const openHardwareCheck = () => {
    setPreviousPhase(phase);
    setPhase('hardware');
  };

  if (phase === 'hardware') {
    return (
      <HardwareCheckPage
        onBack={() => setPhase(previousPhase === 'hardware' ? 'setup' : previousPhase)}
        theme={theme}
        onToggleTheme={toggleTheme}
        connected={connected}
      />
    );
  }

  if (phase === 'setup') {
    return (
      <DebateSetupForm
        onDebateStarted={handleDebateStarted}
        connected={connected}
        onRunMock={handleTriggerMock}
        isSimulating={isSimulating}
        theme={theme}
        onToggleTheme={toggleTheme}
        onOpenHardware={openHardwareCheck}
      />
    );
  }

  if (phase === 'summary') {
    return (
      <div className="min-h-screen text-slate-900 dark:text-slate-100 pb-12">
        <header className="border-b border-slate-200 dark:border-white/10 bg-white/80 dark:bg-slate-950/80 backdrop-blur-xl sticky top-0 z-30">
          <div className="max-w-6xl mx-auto px-6 h-16 flex items-center justify-between gap-4">
            <div className="flex items-center gap-3 min-w-0">
              <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center">
                <IconBrand className="w-4 h-4 text-white" />
              </div>
              <div className="truncate">
                <span className="text-xs font-semibold uppercase tracking-wider text-indigo-600 dark:text-indigo-400">
                  Final Adjudication
                </span>
                <div className="text-sm font-bold text-slate-900 dark:text-white truncate">{topic || 'Debate Session'}</div>
              </div>
            </div>
            <div className="flex items-center gap-2.5">
              <ThemeToggle theme={theme} onToggle={toggleTheme} />

          <button
            type="button"
            onClick={openHardwareCheck}
            className="px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 dark:bg-white/5 dark:hover:bg-white/10 border border-slate-200 dark:border-white/10 text-xs font-semibold text-slate-700 dark:text-slate-200 transition"
          >
            Hardware
          </button>
              <button
                type="button"
                onClick={() => setPhase('debating')}
                className="px-3.5 py-2 rounded-lg bg-slate-100 hover:bg-slate-200 dark:bg-white/5 dark:hover:bg-white/10 border border-slate-200 dark:border-white/10 text-xs font-semibold transition"
              >
                Back to Studio
              </button>
              <button
                type="button"
                onClick={handleNewDebate}
                className="px-3.5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold transition"
              >
                New Debate
              </button>
            </div>
          </div>
        </header>

        <div className="max-w-6xl mx-auto px-6 pt-8 space-y-6">
          <div className="bg-gradient-to-r from-indigo-50 via-white to-violet-50 dark:from-indigo-950/60 dark:via-slate-900/90 dark:to-violet-950/60 border border-indigo-200 dark:border-indigo-500/30 rounded-2xl p-8 text-center shadow-lg dark:shadow-2xl">
            <div className="inline-flex items-center gap-1.5 text-xs uppercase tracking-widest text-indigo-700 dark:text-indigo-300 font-bold mb-2">
              <IconSparkles className="w-4 h-4" />
              AI Adjudication Verdict
            </div>
            <div className="text-3xl sm:text-4xl font-extrabold text-slate-900 dark:text-white tracking-tight">
              {fullAnalysis?.winner || summaryStats.verdict}
            </div>
            {fullAnalysis?.verdict_reason && (
              <p className="text-sm text-slate-600 dark:text-slate-300 max-w-2xl mx-auto mt-3 leading-relaxed">
                {fullAnalysis.verdict_reason}
              </p>
            )}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {[
              { team: teamA, stats: summaryStats.a, color: 'sky', label: 'Team A · Proposition', text: fullAnalysis?.team_a_analysis },
              { team: teamB, stats: summaryStats.b, color: 'rose', label: 'Team B · Opposition', text: fullAnalysis?.team_b_analysis },
            ].map(({ team, stats, color, label, text }) => (
              <div
                key={label}
                className={`rounded-2xl border p-6 backdrop-blur-xl shadow-sm dark:shadow-none ${
                  color === 'sky'
                    ? 'bg-sky-50/80 dark:bg-sky-950/15 border-sky-200 dark:border-sky-500/25'
                    : 'bg-rose-50/80 dark:bg-rose-950/15 border-rose-200 dark:border-rose-500/25'
                }`}
              >
                <div className={`text-xs font-bold uppercase tracking-wider mb-1 ${color === 'sky' ? 'text-sky-700 dark:text-sky-400' : 'text-rose-700 dark:text-rose-400'}`}>
                  {label}
                </div>
                <h2 className="text-xl font-bold text-slate-900 dark:text-white">{team.name}</h2>
                <p className="text-xs text-slate-500 dark:text-slate-400 mb-5">Speaker: {team.speaker}</p>

                <div className="grid grid-cols-2 gap-3 text-sm mb-4">
                  <div className="bg-white/90 dark:bg-slate-950/60 border border-slate-200 dark:border-white/10 rounded-xl p-3.5">
                    <div className="text-slate-500 dark:text-slate-400 text-[11px]">Avg Sentence Rating</div>
                    <div className="text-2xl font-bold font-mono text-amber-600 dark:text-amber-300 mt-1">
                      {stats.avgRatingDisplay} <span className="text-xs text-slate-400 dark:text-slate-500">/10</span>
                    </div>
                  </div>
                  <div className="bg-white/90 dark:bg-slate-950/60 border border-slate-200 dark:border-white/10 rounded-xl p-3.5">
                    <div className="text-slate-500 dark:text-slate-400 text-[11px]">Avg Turn Rubric</div>
                    <div className="text-2xl font-bold font-mono text-indigo-600 dark:text-indigo-300 mt-1">
                      {stats.avgRubricDisplay} <span className="text-xs text-slate-400 dark:text-slate-500">/20</span>
                    </div>
                  </div>
                  <div className="bg-white/90 dark:bg-slate-950/60 border border-slate-200 dark:border-white/10 rounded-xl p-3.5">
                    <div className="text-slate-500 dark:text-slate-400 text-[11px]">Claims / Premises</div>
                    <div className="text-lg font-bold font-mono text-slate-900 dark:text-white mt-1">
                      {stats.claimsCount} / {stats.premisesCount}
                    </div>
                  </div>
                  <div className="bg-white/90 dark:bg-slate-950/60 border border-slate-200 dark:border-white/10 rounded-xl p-3.5">
                    <div className="text-slate-500 dark:text-slate-400 text-[11px]">Fallacies Flagged</div>
                    <div className="text-lg font-bold font-mono text-orange-600 dark:text-orange-400 mt-1">
                      {stats.fallaciesCount}
                    </div>
                  </div>
                </div>

                {text && (
                  <p className="text-xs text-slate-700 dark:text-slate-300 bg-white/80 dark:bg-slate-950/50 border border-slate-200 dark:border-white/5 rounded-xl p-3.5 leading-relaxed">
                    {text}
                  </p>
                )}
              </div>
            ))}
          </div>

          {/* Comparative Claim Analysis in Final Verdict */}
          {fullAnalysis ? (
            <div className="bg-gradient-to-br from-indigo-50/90 via-white to-white dark:from-indigo-950/40 dark:via-slate-900/90 dark:to-slate-900/90 border border-indigo-200 dark:border-indigo-500/30 rounded-2xl p-6 space-y-4 shadow-sm dark:shadow-xl">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 dark:border-white/10 pb-3">
                <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-indigo-700 dark:text-indigo-300">
                  <IconSparkles className="w-4 h-4" />
                  Comparative Claim Analysis
                </div>
                <span className="px-3 py-1 rounded-full bg-emerald-500/10 dark:bg-emerald-500/15 border border-emerald-500/30 text-emerald-700 dark:text-emerald-300 text-xs font-semibold">
                  Verdict: {fullAnalysis.winner}
                </span>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs leading-relaxed">
                <div className="bg-sky-50/80 dark:bg-sky-950/20 border border-sky-200 dark:border-sky-500/20 rounded-xl p-4">
                  <div className="font-bold text-sky-800 dark:text-sky-300 mb-1.5">
                    {teamA.name} ({teamA.speaker})
                  </div>
                  <p className="text-slate-700 dark:text-slate-300">{fullAnalysis.team_a_analysis}</p>
                </div>
                <div className="bg-rose-50/80 dark:bg-rose-950/20 border border-rose-200 dark:border-rose-500/20 rounded-xl p-4">
                  <div className="font-bold text-rose-800 dark:text-rose-300 mb-1.5">
                    {teamB.name} ({teamB.speaker})
                  </div>
                  <p className="text-slate-700 dark:text-slate-300">{fullAnalysis.team_b_analysis}</p>
                </div>
              </div>

              <div className="bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-white/10 rounded-xl p-4 text-xs leading-relaxed">
                <div className="font-bold text-indigo-700 dark:text-indigo-300 mb-1">Head-to-Head Comparison</div>
                <p className="text-slate-700 dark:text-slate-300">{fullAnalysis.head_to_head_comparison}</p>
                {fullAnalysis.verdict_reason && (
                  <p className="text-emerald-700 dark:text-emerald-300/90 mt-2 font-medium">
                    Rationale: {fullAnalysis.verdict_reason}
                  </p>
                )}
              </div>
            </div>
          ) : bothSpoken && (
            <div className="bg-white/90 dark:bg-slate-900/60 border border-slate-200 dark:border-white/10 rounded-2xl p-5 flex flex-wrap items-center justify-between gap-4 shadow-sm">
              <div>
                <div className="text-xs font-bold uppercase tracking-wider text-indigo-700 dark:text-indigo-300">
                  Comparative Claim Analysis
                </div>
                <p className="text-xs text-slate-600 dark:text-slate-400 mt-1">
                  {isAnalyzing
                    ? 'Running Gemini comparative claim analysis & sentence fact-checks — please wait a moment...'
                    : 'Run AI Analysis to generate the head-to-head claim comparison and detailed rationale.'}
                </p>
              </div>
              <button
                type="button"
                onClick={handleRunAnalysis}
                disabled={isAnalyzing}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 disabled:opacity-60 text-white text-xs font-bold shadow-md transition-all"
              >
                {isAnalyzing ? (
                  <span className="w-3.5 h-3.5 rounded-full border-2 border-white border-t-transparent animate-spin" />
                ) : (
                  <IconSparkles className="w-4 h-4" />
                )}
                {isAnalyzing ? 'Analyzing...' : 'Run AI Analysis'}
              </button>
            </div>
          )}

          <div className="bg-white/90 dark:bg-slate-900/60 border border-slate-200 dark:border-white/10 rounded-2xl p-6 shadow-sm dark:shadow-none">
            <h3 className="text-sm font-bold text-slate-900 dark:text-white uppercase tracking-wider mb-4">
              Sentence-by-Sentence Audit ({sentences.length})
            </h3>
            {sentences.length === 0 ? (
              <p className="text-slate-500 text-sm">No sentences recorded yet.</p>
            ) : (
              sentences.map((s) => (
                <SentenceCard key={s.sentence_id} sentence={s} teamA={teamA} teamB={teamB} defaultExpanded={true} />
              ))
            )}
          </div>
        </div>
      </div>
    );
  }

  // PHASE: DEBATING STUDIO
  return (
    <div className="min-h-screen text-slate-900 dark:text-slate-100 flex flex-col">
      <header className="bg-white/80 dark:bg-slate-950/80 border-b border-slate-200 dark:border-white/10 px-6 h-16 flex items-center justify-between gap-4 sticky top-0 z-30 backdrop-blur-xl">
        <div className="flex items-center gap-4 min-w-0">
          <div className="flex items-center gap-2.5 flex-shrink-0">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center shadow-md shadow-indigo-500/20">
              <IconBrand className="w-4 h-4 text-white" />
            </div>
            <span className="font-bold text-slate-900 dark:text-white tracking-tight hidden sm:inline">Debate Analyzer</span>
          </div>

          <div className="h-5 w-px bg-slate-200 dark:bg-white/10 hidden sm:block" />

          <div className="truncate max-w-md flex items-center gap-2">
            <span className="text-[11px] uppercase tracking-wider px-2 py-0.5 rounded bg-indigo-500/10 dark:bg-indigo-500/15 border border-indigo-500/25 dark:border-indigo-500/30 text-indigo-700 dark:text-indigo-300 font-semibold flex-shrink-0">
              Motion
            </span>
            <span className="text-sm text-slate-700 dark:text-slate-200 font-medium truncate">{topic || 'Active Debate'}</span>
          </div>
        </div>

        <div className="flex items-center gap-2 flex-shrink-0">
          <span
            className={`hidden md:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-medium border ${
              connected
                ? 'bg-emerald-500/10 border-emerald-500/25 text-emerald-700 dark:text-emerald-300'
                : 'bg-red-500/10 border-red-500/25 text-red-700 dark:text-red-300'
            }`}
          >
            <span className={`w-1.5 h-1.5 rounded-full ${connected ? 'bg-emerald-500 animate-pulse' : 'bg-red-500'}`} />
            {connected ? 'Live' : 'Offline'}
          </span>

          <ThemeToggle theme={theme} onToggle={toggleTheme} />

          <button
            type="button"
            onClick={openHardwareCheck}
            className="px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 dark:bg-white/5 dark:hover:bg-white/10 border border-slate-200 dark:border-white/10 text-xs font-semibold text-slate-700 dark:text-slate-200 transition"
          >
            Hardware
          </button>

          <button
            type="button"
            onClick={handleTriggerMock}
            disabled={isSimulating}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 dark:bg-white/5 dark:hover:bg-white/10 border border-slate-200 dark:border-white/10 text-xs font-semibold text-slate-800 dark:text-slate-200 transition"
          >
            <IconPlay className="w-3.5 h-3.5 text-indigo-600 dark:text-indigo-400" />
            {isSimulating ? 'Simulating...' : 'Mock Demo'}
          </button>

          <button
            type="button"
            onClick={() => setPhase('summary')}
            className="px-3.5 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-semibold text-white transition shadow-md shadow-indigo-600/20"
          >
            Final Verdict
          </button>

          <button
            type="button"
            onClick={handleNewDebate}
            className="px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-red-50 dark:bg-white/5 dark:hover:bg-red-500/15 border border-slate-200 dark:border-white/10 hover:border-red-300 dark:hover:border-red-500/30 text-xs font-semibold text-slate-700 dark:text-slate-300 hover:text-red-600 dark:hover:text-red-300 transition"
          >
            Reset
          </button>
        </div>
      </header>

      {/* Fallacy Toast Stack */}
      {toastAlerts.length > 0 && (
        <div className="fixed bottom-5 right-5 z-50 space-y-2 max-w-sm">
          {toastAlerts.map((a) => (
            <div
              key={a.id}
              className="animate-fade-up bg-white/95 dark:bg-slate-900/95 backdrop-blur-xl border border-orange-300 dark:border-orange-500/50 rounded-xl p-3.5 shadow-2xl text-xs"
            >
              <div className="flex items-center gap-1.5 font-bold text-orange-700 dark:text-orange-300 mb-1">
                <IconAlert className="w-4 h-4 text-orange-500 dark:text-orange-400" />
                Fallacy Flagged: {a.type} ({a.speaker === 'debater_1' ? teamA.speaker : teamB.speaker})
              </div>
              <div className="text-slate-600 dark:text-slate-300 line-clamp-2">{a.text}</div>
            </div>
          ))}
        </div>
      )}

      {/* Main Content */}
      <main className="flex-1 max-w-7xl w-full mx-auto p-6 grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 flex flex-col gap-5">
          <TurnPanel
            currentSpeaker={currentSpeaker}
            teamA={teamA}
            teamB={teamB}
            wsRef={wsRef}
            talkTime={talkTime}
            onEndTurn={handleEndTurn}
            isEndingTurn={isEndingTurn}
          />

          {/* Background Task Status Banner */}
          {(isEndingTurn || isAnalyzing || isSimulating) && (
            <div className="animate-fade-up flex items-center gap-3 px-4 py-3 rounded-xl bg-indigo-50/95 dark:bg-indigo-950/50 border border-indigo-200 dark:border-indigo-500/35 text-xs text-indigo-800 dark:text-indigo-200 shadow-sm">
              <span className="w-4 h-4 rounded-full border-2 border-indigo-500 border-t-transparent animate-spin flex-shrink-0" />
              <div className="flex-1">
                <span className="font-bold">Background Task Running: </span>
                <span>
                  {isEndingTurn
                    ? 'Evaluating turn rubric with AI & switching speaker — please wait a moment...'
                    : isAnalyzing
                      ? 'Running Gemini comparative claim analysis & sentence fact-checks — please wait a moment...'
                      : 'Streaming mock debate & classifying sentences — please wait a moment...'}
                </span>
              </div>
            </div>
          )}

          {/* Both-Speakers Progress & Run Analysis CTA */}
          <div className="bg-white/90 dark:bg-slate-900/70 backdrop-blur-xl border border-slate-200 dark:border-white/10 rounded-2xl p-4 flex flex-wrap items-center justify-between gap-4 shadow-sm dark:shadow-none">
            <div className="flex items-center gap-4 text-xs">
              <span
                className={`inline-flex items-center gap-1.5 font-semibold ${
                  hasTeamASpoken ? 'text-emerald-700 dark:text-emerald-300' : 'text-slate-500 dark:text-slate-400'
                }`}
              >
                <span
                  className={`w-4 h-4 rounded-full flex items-center justify-center ${
                    hasTeamASpoken ? 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400' : 'bg-slate-100 dark:bg-white/5 text-slate-500'
                  }`}
                >
                  {hasTeamASpoken ? <IconCheck className="w-3 h-3" /> : '1'}
                </span>
                {teamA.speaker || 'Team A'} {hasTeamASpoken ? 'Recorded' : 'Pending'}
              </span>

              <span className="text-slate-300 dark:text-slate-700">·</span>

              <span
                className={`inline-flex items-center gap-1.5 font-semibold ${
                  hasTeamBSpoken ? 'text-emerald-700 dark:text-emerald-300' : 'text-slate-500 dark:text-slate-400'
                }`}
              >
                <span
                  className={`w-4 h-4 rounded-full flex items-center justify-center ${
                    hasTeamBSpoken ? 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400' : 'bg-slate-100 dark:bg-white/5 text-slate-500'
                  }`}
                >
                  {hasTeamBSpoken ? <IconCheck className="w-3 h-3" /> : '2'}
                </span>
                {teamB.speaker || 'Team B'} {hasTeamBSpoken ? 'Recorded' : 'Pending'}
              </span>
            </div>

            {bothSpoken ? (
              <button
                type="button"
                onClick={handleRunAnalysis}
                disabled={isAnalyzing}
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 disabled:opacity-50 text-white text-xs font-bold shadow-lg shadow-indigo-600/25 transition-all"
              >
                <IconSparkles className="w-4 h-4" />
                {isAnalyzing ? 'Analyzing Both Claims...' : 'Run AI Analysis'}
              </button>
            ) : (
              <span className="text-xs text-slate-500">
                Record both speakers to unlock comparative claim analysis
              </span>
            )}
          </div>

          {/* Comparative Text-Format Analysis Report */}
          {fullAnalysis && (
            <div className="animate-fade-up bg-gradient-to-br from-indigo-50/90 via-white to-white dark:from-indigo-950/40 dark:via-slate-900/90 dark:to-slate-900/90 border border-indigo-200 dark:border-indigo-500/30 rounded-2xl p-5 space-y-4 shadow-md dark:shadow-xl">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 dark:border-white/10 pb-3">
                <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-indigo-700 dark:text-indigo-300">
                  <IconSparkles className="w-4 h-4" />
                  Comparative Claim Analysis
                </div>
                <span className="px-3 py-1 rounded-full bg-emerald-500/10 dark:bg-emerald-500/15 border border-emerald-500/30 text-emerald-700 dark:text-emerald-300 text-xs font-semibold">
                  Verdict: {fullAnalysis.winner}
                </span>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs leading-relaxed">
                <div className="bg-sky-50/80 dark:bg-sky-950/20 border border-sky-200 dark:border-sky-500/20 rounded-xl p-3.5">
                  <div className="font-bold text-sky-800 dark:text-sky-300 mb-1.5">
                    {teamA.name} ({teamA.speaker})
                  </div>
                  <p className="text-slate-700 dark:text-slate-300">{fullAnalysis.team_a_analysis}</p>
                </div>
                <div className="bg-rose-50/80 dark:bg-rose-950/20 border border-rose-200 dark:border-rose-500/20 rounded-xl p-3.5">
                  <div className="font-bold text-rose-800 dark:text-rose-300 mb-1.5">
                    {teamB.name} ({teamB.speaker})
                  </div>
                  <p className="text-slate-700 dark:text-slate-300">{fullAnalysis.team_b_analysis}</p>
                </div>
              </div>

              <div className="bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-white/10 rounded-xl p-3.5 text-xs leading-relaxed">
                <div className="font-bold text-indigo-700 dark:text-indigo-300 mb-1">Head-to-Head Comparison</div>
                <p className="text-slate-700 dark:text-slate-300">{fullAnalysis.head_to_head_comparison}</p>
                {fullAnalysis.verdict_reason && (
                  <p className="text-emerald-700 dark:text-emerald-300/90 mt-2 font-medium">
                    Rationale: {fullAnalysis.verdict_reason}
                  </p>
                )}
              </div>
            </div>
          )}

          {/* View Switcher & Filters */}
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex bg-slate-200/70 dark:bg-slate-900/80 border border-slate-300/60 dark:border-white/10 rounded-xl p-1">
              <button
                type="button"
                onClick={() => setActiveTab('transcript')}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition ${
                  activeTab === 'transcript'
                    ? 'bg-indigo-600 text-white shadow-sm'
                    : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
                }`}
              >
                Sentence Breakdown ({sentences.length})
              </button>
              <button
                type="button"
                onClick={() => setActiveTab('graph')}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition ${
                  activeTab === 'graph'
                    ? 'bg-indigo-600 text-white shadow-sm'
                    : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
                }`}
              >
                Argument Graph
              </button>
            </div>

            {activeTab === 'transcript' && (
              <div className="flex items-center gap-2 text-xs">
                {sentences.length > 0 && (
                  <button
                    type="button"
                    onClick={() => setExpandAllCards(!expandAllCards)}
                    className="px-2.5 py-1 rounded-lg bg-white dark:bg-white/5 hover:bg-slate-100 dark:hover:bg-white/10 border border-slate-200 dark:border-white/10 text-slate-700 dark:text-slate-300 font-medium transition"
                  >
                    {expandAllCards ? 'Collapse All' : 'Expand All'}
                  </button>
                )}
                <div className="flex gap-1">
                  {[
                    { id: 'all', label: 'All' },
                    { id: 'debater_1', label: teamA.speaker || 'Team A' },
                    { id: 'debater_2', label: teamB.speaker || 'Team B' },
                  ].map((f) => (
                    <button
                      key={f.id}
                      type="button"
                      onClick={() => setSpeakerFilter(f.id)}
                      className={`px-2.5 py-1 rounded-lg border font-medium transition ${
                        speakerFilter === f.id
                          ? 'bg-slate-900 dark:bg-slate-800 border-indigo-500/60 text-white'
                          : 'bg-white dark:bg-slate-900/60 border-slate-200 dark:border-white/10 text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
                      }`}
                    >
                      {f.label}
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>

          {activeTab === 'transcript' ? (
            <div className="bg-white/80 dark:bg-slate-900/50 border border-slate-200 dark:border-white/10 rounded-2xl p-4 flex-1 min-h-[420px] max-h-[640px] overflow-y-auto custom-scrollbar shadow-sm dark:shadow-none">
              {filteredSentences.length === 0 ? (
                <div className="h-full flex flex-col items-center justify-center text-center py-16 text-slate-500">
                  <div className="w-12 h-12 rounded-2xl bg-slate-100 dark:bg-white/5 border border-slate-200 dark:border-white/10 flex items-center justify-center mb-3 text-slate-400">
                    <IconMic className="w-6 h-6" />
                  </div>
                  <p className="text-sm font-semibold text-slate-700 dark:text-slate-300">
                    Waiting for {currentSpeaker === 'debater_1' ? teamA.speaker : teamB.speaker} to speak
                  </p>
                  <p className="text-xs text-slate-500 mt-1 max-w-sm">
                    Click &ldquo;Start Speaking&rdquo; above to stream audio, or click &ldquo;Mock Demo&rdquo; in the top bar to preview live analysis.
                  </p>
                </div>
              ) : (
                <>
                  {filteredSentences.map((s) => (
                    <SentenceCard
                      key={s.sentence_id}
                      sentence={s}
                      teamA={teamA}
                      teamB={teamB}
                      defaultExpanded={expandAllCards}
                    />
                  ))}
                  <div ref={transcriptEndRef} />
                </>
              )}
            </div>
          ) : (
            <div className="min-h-[460px] flex flex-col">
              <ArgumentGraph claims={claims} sentences={sentences} />
            </div>
          )}
        </div>

        {/* Right Sidebar (5 cols) */}
        <div className="lg:col-span-5 flex flex-col gap-5">
          <div className="grid grid-cols-2 gap-3">
            <div className="bg-sky-50/90 dark:bg-sky-950/20 border border-sky-200 dark:border-sky-500/25 rounded-2xl p-4 shadow-sm dark:shadow-none">
              <div className="text-[11px] font-bold uppercase tracking-wider text-sky-700 dark:text-sky-400">Proposition</div>
              <div className="font-bold text-sm text-slate-900 dark:text-white truncate mt-0.5">{teamA.name}</div>
              <div className="text-xs text-slate-500 dark:text-slate-400 truncate">{teamA.speaker}</div>
              <div className="mt-3 pt-2.5 border-t border-sky-200/80 dark:border-white/10 flex items-baseline justify-between">
                <span className="text-[11px] text-slate-500 dark:text-slate-400">Avg Rating</span>
                <span className="text-sm font-bold font-mono text-sky-700 dark:text-sky-300">
                  {summaryStats.a.avgRatingDisplay}/10
                </span>
              </div>
            </div>

            <div className="bg-rose-50/90 dark:bg-rose-950/20 border border-rose-200 dark:border-rose-500/25 rounded-2xl p-4 shadow-sm dark:shadow-none">
              <div className="text-[11px] font-bold uppercase tracking-wider text-rose-700 dark:text-rose-400">Opposition</div>
              <div className="font-bold text-sm text-slate-900 dark:text-white truncate mt-0.5">{teamB.name}</div>
              <div className="text-xs text-slate-500 dark:text-slate-400 truncate">{teamB.speaker}</div>
              <div className="mt-3 pt-2.5 border-t border-rose-200/80 dark:border-white/10 flex items-baseline justify-between">
                <span className="text-[11px] text-slate-500 dark:text-slate-400">Avg Rating</span>
                <span className="text-sm font-bold font-mono text-rose-700 dark:text-rose-300">
                  {summaryStats.b.avgRatingDisplay}/10
                </span>
              </div>
            </div>
          </div>

          <div className="bg-white/90 dark:bg-slate-900/60 backdrop-blur-xl border border-slate-200 dark:border-white/10 rounded-2xl p-5 shadow-sm dark:shadow-none">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300">
                Latest Turn Rubric
              </h3>
              {latestRubric && (
                <span className="px-2.5 py-0.5 rounded-full bg-indigo-500/10 dark:bg-indigo-500/15 border border-indigo-500/25 dark:border-indigo-500/30 text-indigo-700 dark:text-indigo-300 text-xs font-bold font-mono">
                  {latestRubric.total_score} / 20
                </span>
              )}
            </div>

            {latestRubric ? (
              <div className="space-y-4">
                <ScorecardRadar rubric={latestRubric} />
                <p className="text-xs text-slate-700 dark:text-slate-300 bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-white/5 rounded-xl p-3 leading-relaxed">
                  {latestRubric.summary}
                </p>
                {latestRubric.key_vulnerabilities && latestRubric.key_vulnerabilities.length > 0 && (
                  <div>
                    <div className="text-[11px] font-bold uppercase text-amber-600 dark:text-amber-400 mb-1.5">
                      Key Vulnerabilities
                    </div>
                    <ul className="list-disc list-inside text-xs text-slate-600 dark:text-slate-400 space-y-1">
                      {latestRubric.key_vulnerabilities.map((v, idx) => (
                        <li key={idx}>{v}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            ) : (
              <div className="text-center py-10 text-slate-500 text-xs">
                End a speaker&apos;s turn to generate the 4-dimension Turn Rubric Scorecard.
              </div>
            )}
          </div>

          <div className="bg-white/90 dark:bg-slate-900/60 backdrop-blur-xl border border-slate-200 dark:border-white/10 rounded-2xl p-5 flex-1 shadow-sm dark:shadow-none">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300 mb-3">
              Turn History ({turnHistory.length})
            </h3>
            {turnHistory.length === 0 ? (
              <p className="text-xs text-slate-500">No completed turns yet.</p>
            ) : (
              <div className="space-y-2 max-h-60 overflow-y-auto custom-scrollbar">
                {turnHistory.map((t, i) => {
                  const isA = t.speaker_id === 'debater_1';
                  return (
                    <div
                      key={t.turn_id}
                      onClick={() => t.evaluation && setLatestRubric(t.evaluation)}
                      className="cursor-pointer bg-slate-50 hover:bg-slate-100 dark:bg-slate-950/50 dark:hover:bg-slate-800/70 border border-slate-200 dark:border-white/10 rounded-xl p-3 flex items-center justify-between transition"
                    >
                      <div>
                        <div className={`text-xs font-bold ${isA ? 'text-sky-700 dark:text-sky-300' : 'text-rose-700 dark:text-rose-300'}`}>
                          Turn {i + 1} · {isA ? teamA.speaker : teamB.speaker}
                        </div>
                        <div className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">
                          {t.sentence_count} sentences · {t.claims_count} claims · {t.fallacies_count} fallacies
                        </div>
                      </div>
                      {t.evaluation && (
                        <span className="text-sm font-bold font-mono text-slate-900 dark:text-white">
                          {t.evaluation.total_score}/20
                        </span>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
