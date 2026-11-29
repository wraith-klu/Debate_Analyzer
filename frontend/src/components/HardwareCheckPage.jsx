/**
 * HardwareCheckPage.jsx
 * Non-intrusive Hardware & System Readiness Diagnostics.
 * Checks client microphones, speakers, Web Audio/WS APIs, and host CPU/RAM/Disk/AI engines
 * without interfering with active debate sessions or laptop performance.
 */
import React, { useState, useEffect, useRef } from 'react';
import { IconBrand, IconMic, IconCheck, IconAlert, IconShieldCheck } from './Icons';
import ThemeToggle from './ThemeToggle';
import { apiUrl } from '../config';

function StatusBadge({ ok, labelOk = 'Connected', labelFail = 'Not Detected', optional = false }) {
  if (ok) {
    return (
      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-500/10 border border-emerald-500/30 text-emerald-700 dark:text-emerald-300">
        <IconCheck className="w-3 h-3" />
        {labelOk}
      </span>
    );
  }
  if (optional) {
    return (
      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-slate-200/70 dark:bg-white/5 border border-slate-300 dark:border-white/10 text-slate-600 dark:text-slate-300">
        {labelFail}
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-rose-500/10 border border-rose-500/30 text-rose-700 dark:text-rose-300">
      <IconAlert className="w-3 h-3" />
      {labelFail}
    </span>
  );
}

export default function HardwareCheckPage({ onBack, theme, onToggleTheme, connected }) {
  const [mics, setMics] = useState([]);
  const [speakers, setSpeakers] = useState([]);
  const [micPermission, setMicPermission] = useState('unknown'); // 'unknown' | 'granted' | 'denied'
  const [testingMic, setTestingMic] = useState(false);
  const [micLevel, setMicLevel] = useState(0);
  const [hostStatus, setHostStatus] = useState(null);
  const [pingMs, setPingMs] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const streamRef = useRef(null);
  const ctxRef = useRef(null);
  const rafRef = useRef(null);

  const browserCaps = {
    webAudio: typeof window !== 'undefined' && !!(window.AudioContext || window.webkitAudioContext),
    mediaDevices: typeof navigator !== 'undefined' && !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia),
    webSocket: typeof window !== 'undefined' && 'WebSocket' in window,
  };

  const scanDevices = async () => {
    if (!navigator.mediaDevices?.enumerateDevices) return;
    try {
      const devices = await navigator.mediaDevices.enumerateDevices();
      const audioIn = devices.filter((d) => d.kind === 'audioinput');
      const audioOut = devices.filter((d) => d.kind === 'audiooutput');
      setMics(audioIn);
      setSpeakers(audioOut);
      if (audioIn.some((d) => d.label)) {
        setMicPermission('granted');
      }
    } catch (e) {
      console.error('Device enumeration failed:', e);
    }
  };

  const fetchHostStatus = async () => {
    setLoading(true);
    setError('');
    try {
      const t0 = performance.now();
      const res = await fetch(apiUrl('/api/hardware/status'));
      const elapsed = Math.round(performance.now() - t0);
      setPingMs(elapsed);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setHostStatus(data);
    } catch (e) {
      setError('Could not reach backend /api/hardware/status. Make sure uvicorn is running on port 8000.');
      setHostStatus(null);
    } finally {
      setLoading(false);
    }
  };

  const runAllChecks = async () => {
    await Promise.all([scanDevices(), fetchHostStatus()]);
  };

  useEffect(() => {
    runAllChecks();
    return () => stopMicTest();
  }, []);

  const startMicTest = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      setMicPermission('granted');
      await scanDevices();

      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      const ctx = new AudioCtx();
      const src = ctx.createMediaStreamSource(stream);
      const analyser = ctx.createAnalyser();
      analyser.fftSize = 256;
      src.connect(analyser);

      const dataArray = new Uint8Array(analyser.frequencyBinCount);
      const updateLevel = () => {
        analyser.getByteTimeDomainData(dataArray);
        let sumSq = 0;
        for (let i = 0; i < dataArray.length; i++) {
          const norm = (dataArray[i] - 128) / 128;
          sumSq += norm * norm;
        }
        const rms = Math.sqrt(sumSq / dataArray.length);
        setMicLevel(Math.min(100, Math.round(rms * 350)));
        rafRef.current = requestAnimationFrame(updateLevel);
      };

      streamRef.current = stream;
      ctxRef.current = ctx;
      setTestingMic(true);
      updateLevel();
    } catch (err) {
      setMicPermission('denied');
      setError('Microphone permission denied or no microphone connected: ' + err.message);
    }
  };

  const stopMicTest = () => {
    if (rafRef.current) cancelAnimationFrame(rafRef.current);
    if (ctxRef.current) {
      ctxRef.current.close().catch(() => {});
      ctxRef.current = null;
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    setTestingMic(false);
    setMicLevel(0);
  };

  const host = hostStatus?.host;
  const engines = hostStatus?.engines;
  const micDetected = mics.length > 0;
  const laptopReady =
    browserCaps.webAudio &&
    browserCaps.mediaDevices &&
    browserCaps.webSocket &&
    micDetected &&
    Boolean(host);

  return (
    <div className="min-h-screen text-slate-900 dark:text-slate-100 flex flex-col">
      {/* Navbar */}
      <header className="bg-white/80 dark:bg-slate-950/80 border-b border-slate-200 dark:border-white/10 px-6 h-16 flex items-center justify-between gap-4 sticky top-0 z-30 backdrop-blur-xl">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center shadow-md shadow-indigo-500/20">
            <IconBrand className="w-4 h-4 text-white" />
          </div>
          <div>
            <span className="font-bold text-slate-900 dark:text-white tracking-tight">Hardware &amp; System Check</span>
            <span className="hidden sm:inline-block ml-2 text-[11px] text-slate-500 dark:text-slate-400">
              Non-intrusive diagnostics
            </span>
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          <ThemeToggle theme={theme} onToggle={onToggleTheme} />
          <button
            type="button"
            onClick={runAllChecks}
            disabled={loading}
            className="px-3.5 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 dark:bg-white/5 dark:hover:bg-white/10 border border-slate-200 dark:border-white/10 text-xs font-semibold transition"
          >
            {loading ? 'Scanning...' : 'Re-scan Hardware'}
          </button>
          <button
            type="button"
            onClick={() => {
              stopMicTest();
              onBack();
            }}
            className="px-3.5 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold transition"
          >
            Back to App
          </button>
        </div>
      </header>

      <main className="flex-1 max-w-6xl w-full mx-auto p-6 space-y-6">
        {/* Overall Readiness Banner */}
        <div
          className={`rounded-2xl border p-5 flex flex-wrap items-center justify-between gap-4 ${
            laptopReady
              ? 'bg-emerald-50/90 dark:bg-emerald-950/20 border-emerald-200 dark:border-emerald-500/30'
              : 'bg-amber-50/90 dark:bg-amber-950/20 border-amber-200 dark:border-amber-500/30'
          }`}
        >
          <div className="flex items-center gap-3.5">
            <div
              className={`w-10 h-10 rounded-xl flex items-center justify-center ${
                laptopReady
                  ? 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300'
                  : 'bg-amber-500/15 text-amber-700 dark:text-amber-300'
              }`}
            >
              <IconShieldCheck className="w-5 h-5" />
            </div>
            <div>
              <div className="font-bold text-sm text-slate-900 dark:text-white">
                {laptopReady ? 'All Required Hardware & Engines Connected' : 'Action Needed or Engine Offline'}
              </div>
              <div className="text-xs text-slate-600 dark:text-slate-400 mt-0.5">
                {laptopReady
                  ? 'Your laptop microphone, browser audio pipeline, and backend AI engines are ready.'
                  : 'Check microphone connection or ensure the backend server is running on port 8000.'}
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3 text-xs">
            <StatusBadge ok={connected} labelOk="WS Connected" labelFail="WS Offline" />
            {pingMs !== null && (
              <span className="font-mono text-slate-600 dark:text-slate-300 bg-white/80 dark:bg-white/5 px-2.5 py-1 rounded-lg border border-slate-200 dark:border-white/10">
                Ping: {pingMs} ms
              </span>
            )}
          </div>
        </div>

        {error && (
          <div className="bg-red-500/10 border border-red-500/30 rounded-xl px-4 py-3 text-red-700 dark:text-red-300 text-xs flex items-center gap-2">
            <IconAlert className="w-4 h-4 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Client Audio & Browser Hardware */}
          <section className="bg-white/90 dark:bg-slate-900/70 backdrop-blur-xl border border-slate-200 dark:border-white/10 rounded-2xl p-6 space-y-5 shadow-sm dark:shadow-none">
            <div className="flex items-center justify-between border-b border-slate-200 dark:border-white/10 pb-3">
              <div>
                <h2 className="text-sm font-bold text-slate-900 dark:text-white uppercase tracking-wider">
                  Audio &amp; Client Hardware
                </h2>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                  Microphones, speakers, and browser streaming APIs
                </p>
              </div>
              <StatusBadge ok={micDetected} labelOk={`${mics.length} Mic(s)`} labelFail="No Mic" />
            </div>

            {/* Live Mic Tester */}
            <div className="bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-white/10 rounded-xl p-4 space-y-3">
              <div className="flex items-center justify-between gap-3">
                <div>
                  <div className="text-xs font-semibold text-slate-900 dark:text-white">Live Microphone Test</div>
                  <div className="text-[11px] text-slate-500 dark:text-slate-400">
                    Tests input signal locally and releases the mic when stopped
                  </div>
                </div>
                {!testingMic ? (
                  <button
                    type="button"
                    onClick={startMicTest}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-sky-600 hover:bg-sky-500 text-white text-xs font-semibold transition"
                  >
                    <IconMic className="w-3.5 h-3.5" />
                    Test Mic
                  </button>
                ) : (
                  <button
                    type="button"
                    onClick={stopMicTest}
                    className="px-3.5 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-white text-xs font-semibold transition"
                  >
                    Stop Test
                  </button>
                )}
              </div>

              {testingMic && (
                <div>
                  <div className="flex justify-between text-[11px] text-slate-500 dark:text-slate-400 mb-1">
                    <span>Input Signal Level</span>
                    <span className={micLevel > 5 ? 'text-emerald-600 dark:text-emerald-400 font-semibold' : ''}>
                      {micLevel > 5 ? 'Voice Detected' : 'Speak into microphone...'}
                    </span>
                  </div>
                  <div className="w-full h-2 bg-slate-200 dark:bg-slate-800 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-sky-500 dark:bg-sky-400 transition-all duration-75 rounded-full"
                      style={{ width: `${Math.max(4, micLevel)}%` }}
                    />
                  </div>
                </div>
              )}
            </div>

            {/* Detected Microphones List */}
            <div>
              <div className="text-xs font-semibold text-slate-700 dark:text-slate-300 mb-2">
                Detected Microphones ({mics.length})
              </div>
              {mics.length === 0 ? (
                <p className="text-xs text-rose-600 dark:text-rose-400">
                  No audio input devices found. Connect a microphone or click &ldquo;Test Mic&rdquo; to grant permission.
                </p>
              ) : (
                <ul className="space-y-1.5">
                  {mics.map((m, idx) => (
                    <li
                      key={m.deviceId || idx}
                      className="text-xs bg-slate-50 dark:bg-slate-950/50 border border-slate-200 dark:border-white/5 rounded-lg px-3 py-2 flex items-center justify-between"
                    >
                      <span className="truncate text-slate-800 dark:text-slate-200">
                        {m.label || `Microphone ${idx + 1} (Click "Test Mic" to reveal name)`}
                      </span>
                      <StatusBadge ok={true} labelOk="Ready" />
                    </li>
                  ))}
                </ul>
              )}
            </div>

            {/* Browser Capabilities */}
            <div className="grid grid-cols-3 gap-2.5 pt-1 text-xs">
              <div className="bg-slate-50 dark:bg-slate-950/50 border border-slate-200 dark:border-white/5 rounded-xl p-3">
                <div className="text-[11px] text-slate-500 mb-1">Web Audio API</div>
                <StatusBadge ok={browserCaps.webAudio} labelOk="Supported" labelFail="Missing" />
              </div>
              <div className="bg-slate-50 dark:bg-slate-950/50 border border-slate-200 dark:border-white/5 rounded-xl p-3">
                <div className="text-[11px] text-slate-500 mb-1">WebSockets</div>
                <StatusBadge ok={browserCaps.webSocket} labelOk="Supported" labelFail="Missing" />
              </div>
              <div className="bg-slate-50 dark:bg-slate-950/50 border border-slate-200 dark:border-white/5 rounded-xl p-3">
                <div className="text-[11px] text-slate-500 mb-1">Speakers</div>
                <StatusBadge ok={speakers.length > 0} labelOk={`${speakers.length} Found`} labelFail="Default" optional />
              </div>
            </div>
          </section>

          {/* Host Compute & AI Engines */}
          <section className="bg-white/90 dark:bg-slate-900/70 backdrop-blur-xl border border-slate-200 dark:border-white/10 rounded-2xl p-6 space-y-5 shadow-sm dark:shadow-none">
            <div className="flex items-center justify-between border-b border-slate-200 dark:border-white/10 pb-3">
              <div>
                <h2 className="text-sm font-bold text-slate-900 dark:text-white uppercase tracking-wider">
                  Host Compute &amp; AI Engines
                </h2>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                  Laptop CPU, RAM, storage, and loaded inference models
                </p>
              </div>
              <StatusBadge ok={Boolean(host)} labelOk="Online" labelFail="Offline" />
            </div>

            {host ? (
              <>
                <div className="grid grid-cols-2 gap-3 text-xs">
                  <div className="bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-white/10 rounded-xl p-3.5">
                    <div className="text-slate-500 dark:text-slate-400 text-[11px]">CPU Cores</div>
                    <div className="text-lg font-bold font-mono text-slate-900 dark:text-white mt-0.5">
                      {host.cpu_cores} Threads
                    </div>
                    <div className="text-[11px] text-slate-500 truncate mt-0.5">{host.os}</div>
                  </div>

                  <div className="bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-white/10 rounded-xl p-3.5">
                    <div className="text-slate-500 dark:text-slate-400 text-[11px]">System RAM</div>
                    <div className="text-lg font-bold font-mono text-slate-900 dark:text-white mt-0.5">
                      {host.ram_available_gb ?? '—'} / {host.ram_total_gb ?? '—'} GB
                    </div>
                    <div className="text-[11px] text-slate-500 mt-0.5">Available / Total</div>
                  </div>

                  <div className="bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-white/10 rounded-xl p-3.5">
                    <div className="text-slate-500 dark:text-slate-400 text-[11px]">Disk Storage</div>
                    <div className="text-lg font-bold font-mono text-slate-900 dark:text-white mt-0.5">
                      {host.disk_free_gb} GB Free
                    </div>
                    <div className="text-[11px] text-slate-500 mt-0.5">of {host.disk_total_gb} GB</div>
                  </div>

                  <div className="bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-white/10 rounded-xl p-3.5">
                    <div className="text-slate-500 dark:text-slate-400 text-[11px]">GPU Acceleration</div>
                    <div className="mt-1">
                      <StatusBadge
                        ok={host.gpu_available}
                        labelOk={host.gpu_name || 'CUDA Ready'}
                        labelFail="CPU Mode (Ready)"
                        optional={true}
                      />
                    </div>
                  </div>
                </div>

                {/* Loaded Models */}
                <div>
                  <div className="text-xs font-semibold text-slate-700 dark:text-slate-300 mb-2">
                    Backend AI Pipeline Readiness
                  </div>
                  <div className="space-y-1.5 text-xs">
                    {[
                      { label: 'faster-whisper ASR (base.en INT8)', ok: engines?.whisper_asr, opt: false },
                      { label: 'Argument Classifier (ONNX INT8)', ok: engines?.argument_onnx, opt: false },
                      { label: 'Fallacy Classifier (ONNX INT8)', ok: engines?.fallacy_onnx, opt: false },
                      { label: 'NLI Cross-Encoder Linker', ok: engines?.nli_linker, opt: false },
                      { label: 'Gemini 3.5 Flash API Key', ok: engines?.gemini_api_configured, opt: true, fail: 'Offline Fallback' },
                    ].map((item) => (
                      <div
                        key={item.label}
                        className="bg-slate-50 dark:bg-slate-950/50 border border-slate-200 dark:border-white/5 rounded-lg px-3 py-2 flex items-center justify-between"
                      >
                        <span className="text-slate-800 dark:text-slate-200">{item.label}</span>
                        <StatusBadge
                          ok={Boolean(item.ok)}
                          labelOk="Loaded"
                          labelFail={item.fail || 'Not Loaded'}
                          optional={item.opt}
                        />
                      </div>
                    ))}
                  </div>
                </div>
              </>
            ) : (
              <div className="text-center py-12 text-xs text-slate-500">
                {loading ? 'Querying host hardware...' : 'Host metrics unavailable while backend is offline.'}
              </div>
            )}
          </section>
        </div>
      </main>
    </div>
  );
}
