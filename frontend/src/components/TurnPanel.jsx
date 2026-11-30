/**
 * TurnPanel.jsx
 * Studio control bar for the active speaker — supports Light & Dark Mode.
 */
import React, { useState, useEffect, useRef } from 'react';
import { IconMic, IconCheck } from './Icons';
import { apiUrl, getWsUrl } from '../config';

export default function TurnPanel({ currentSpeaker, teamA, teamB, wsRef, talkTime, onEndTurn, isEndingTurn = false }) {
  const [micActive, setMicActive] = useState(false);
  const [micLevel, setMicLevel] = useState(0);
  const [micStream, setMicStream] = useState(null);
  const [wsAudio, setWsAudio] = useState(null);
  const [interimText, setInterimText] = useState('');
  const [serverWhisperAvailable, setServerWhisperAvailable] = useState(false);
  const processorRef = useRef(null);
  const contextRef = useRef(null);
  const recognitionRef = useRef(null);
  const micActiveRef = useRef(false);
  const currentSpeakerRef = useRef(currentSpeaker);
  const interimTextRef = useRef('');

  useEffect(() => {
    currentSpeakerRef.current = currentSpeaker;
  }, [currentSpeaker]);

  useEffect(() => {
    let cancelled = false;
    fetch(apiUrl('/api/hardware/status'))
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (!cancelled && data?.ai_services) {
          setServerWhisperAvailable(Boolean(data.ai_services.whisper_asr));
        }
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, []);

  const isTeamA = currentSpeaker === 'debater_1';
  const activeTeam = isTeamA ? teamA : teamB;
  const speakerName = activeTeam?.speaker || (isTeamA ? 'Speaker 1' : 'Speaker 2');
  const teamName = activeTeam?.name || (isTeamA ? 'Team A' : 'Team B');

  const formatTime = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;

  const startMic = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const ctx = new AudioContext({ sampleRate: 16000 });

      const audioWs = new WebSocket(getWsUrl(`/ws/audio/${currentSpeaker}`));
      audioWs.binaryType = 'arraybuffer';

      const source = ctx.createMediaStreamSource(stream);
      const processor = ctx.createScriptProcessor(4096, 1, 1);
      processor.onaudioprocess = (e) => {
        const f32 = e.inputBuffer.getChannelData(0);
        let sumSq = 0;
        for (let i = 0; i < f32.length; i++) {
          sumSq += f32[i] * f32[i];
        }
        const rms = Math.sqrt(sumSq / f32.length);
        setMicLevel(Math.min(100, Math.round(rms * 400)));

        if (audioWs.readyState === WebSocket.OPEN) {
          const i16 = new Int16Array(f32.length);
          for (let i = 0; i < f32.length; i++) {
            i16[i] = Math.max(-32768, Math.min(32767, f32[i] * 32768));
          }
          audioWs.send(i16.buffer);
        }
      };

      source.connect(processor);
      const muteNode = ctx.createGain();
      muteNode.gain.value = 0;
      processor.connect(muteNode);
      muteNode.connect(ctx.destination);

      processorRef.current = processor;
      contextRef.current = ctx;
      setMicStream(stream);
      setWsAudio(audioWs);
      micActiveRef.current = true;
      setMicActive(true);

      // Browser SpeechRecognition fallback when server faster-whisper is unavailable (e.g. Render Free Tier)
      const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!serverWhisperAvailable && SpeechRec) {
        const recognition = new SpeechRec();
        recognition.continuous = true;
        recognition.interimResults = true;
        recognition.lang = 'en-US';

        recognition.onresult = (event) => {
          let interim = '';
          for (let i = event.resultIndex; i < event.results.length; i++) {
            const transcript = event.results[i][0]?.transcript?.trim();
            if (!transcript) continue;
            if (event.results[i].isFinal) {
              interimTextRef.current = '';
              setInterimText('');
              if (wsRef?.current?.readyState === WebSocket.OPEN) {
                wsRef.current.send(
                  JSON.stringify({
                    action: 'submit_transcript',
                    speaker_id: currentSpeakerRef.current,
                    text: transcript,
                  })
                );
              }
            } else {
              interim += transcript + ' ';
            }
          }
          const trimmed = interim.trim();
          if (trimmed) {
            interimTextRef.current = trimmed;
            setInterimText(trimmed);
          }
        };

        recognition.onerror = (ev) => {
          if (ev.error !== 'no-speech' && ev.error !== 'aborted') {
            console.warn('Browser speech recognition error:', ev.error);
          }
        };

        recognition.onend = () => {
          if (micActiveRef.current) {
            try {
              recognition.start();
            } catch (_) {}
          }
        };

        recognition.start();
        recognitionRef.current = recognition;
      }
    } catch (err) {
      alert('Microphone access denied or unavailable: ' + err.message);
    }
  };

  const stopMic = () => {
    micActiveRef.current = false;
    if (recognitionRef.current) {
      const pending = interimTextRef.current.trim();
      interimTextRef.current = '';
      if (pending && wsRef?.current?.readyState === WebSocket.OPEN) {
        wsRef.current.send(
          JSON.stringify({
            action: 'submit_transcript',
            speaker_id: currentSpeakerRef.current,
            text: pending,
          })
        );
      }
      try {
        recognitionRef.current.onresult = null;
        recognitionRef.current.onend = null;
        recognitionRef.current.stop();
      } catch (_) {}
      recognitionRef.current = null;
    }
    setInterimText('');
    if (processorRef.current) processorRef.current.disconnect();
    if (contextRef.current) contextRef.current.close();
    if (micStream) micStream.getTracks().forEach((t) => t.stop());
    if (wsAudio) wsAudio.close();
    setMicActive(false);
    setMicLevel(0);
    setMicStream(null);
    setWsAudio(null);
  };

  const handleEndTurn = async () => {
    if (isEndingTurn) return;
    stopMic();
    if (onEndTurn) {
      await onEndTurn(currentSpeaker);
    } else if (wsRef?.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ action: 'end_turn', speaker_id: currentSpeaker }));
    }
  };

  useEffect(() => () => stopMic(), []);

  const tA = formatTime(talkTime?.debater_1 || 0);
  const tB = formatTime(talkTime?.debater_2 || 0);

  return (
    <div
      className={`rounded-2xl border p-5 backdrop-blur-xl transition-colors shadow-sm dark:shadow-none ${
        isTeamA
          ? 'bg-sky-50/90 dark:bg-sky-950/20 border-sky-200 dark:border-sky-500/30'
          : 'bg-rose-50/90 dark:bg-rose-950/20 border-rose-200 dark:border-rose-500/30'
      }`}
    >
      <div className="flex flex-wrap items-center justify-between gap-4 mb-4">
        <div className="flex items-center gap-3.5">
          <div
            className={`relative w-11 h-11 rounded-xl flex items-center justify-center border ${
              isTeamA
                ? 'bg-sky-500/15 border-sky-500/30 text-sky-700 dark:text-sky-300'
                : 'bg-rose-500/15 border-rose-500/30 text-rose-700 dark:text-rose-300'
            }`}
          >
            {micActive && (
              <span
                className={`absolute inset-0 rounded-xl animate-ping opacity-25 ${
                  isTeamA ? 'bg-sky-400' : 'bg-rose-400'
                }`}
              />
            )}
            <IconMic className="w-5 h-5 relative" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span
                className={`text-[11px] font-bold uppercase tracking-wider ${
                  isTeamA ? 'text-sky-700 dark:text-sky-400' : 'text-rose-700 dark:text-rose-400'
                }`}
              >
                Active Floor
              </span>
              {micActive && (
                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-red-500/15 border border-red-500/30 text-red-700 dark:text-red-300 text-[10px] font-semibold">
                  <span className="w-1.5 h-1.5 rounded-full bg-red-500 animate-pulse" />
                  LIVE
                </span>
              )}
            </div>
            <div className="text-slate-900 dark:text-white font-bold text-lg leading-tight mt-0.5">{speakerName}</div>
            <div className="text-slate-600 dark:text-slate-400 text-xs">{teamName}</div>
          </div>
        </div>

        {/* Talk-time pills */}
        <div className="flex items-center gap-2 bg-white/80 dark:bg-slate-950/60 border border-slate-200 dark:border-white/10 rounded-xl px-3 py-2 text-xs">
          <div className={`flex items-center gap-1.5 ${isTeamA ? 'text-slate-900 dark:text-white' : 'text-slate-500 dark:text-slate-400'}`}>
            <span className="w-2 h-2 rounded-full bg-sky-500" />
            <span>{teamA?.speaker || 'Team A'}</span>
            <span className="font-mono font-semibold text-sky-700 dark:text-sky-300">{tA}</span>
          </div>
          <span className="text-slate-300 dark:text-slate-700">/</span>
          <div className={`flex items-center gap-1.5 ${!isTeamA ? 'text-slate-900 dark:text-white' : 'text-slate-500 dark:text-slate-400'}`}>
            <span className="w-2 h-2 rounded-full bg-rose-500" />
            <span>{teamB?.speaker || 'Team B'}</span>
            <span className="font-mono font-semibold text-rose-700 dark:text-rose-300">{tB}</span>
          </div>
        </div>
      </div>

      {/* Live Mic Input Level */}
      {micActive && (
        <div className="mb-4 bg-white/80 dark:bg-slate-950/50 border border-slate-200 dark:border-white/5 rounded-xl p-3">
          <div className="flex justify-between text-[11px] text-slate-600 dark:text-slate-400 mb-1.5">
            <span>Microphone Signal</span>
            <span className={micLevel > 5 ? 'text-emerald-600 dark:text-emerald-400 font-medium' : 'text-slate-500'}>
              {micLevel > 5 ? 'Voice Detected' : 'Listening...'}
            </span>
          </div>
          <div className="w-full h-1.5 bg-slate-200 dark:bg-slate-800 rounded-full overflow-hidden">
            <div
              className={`h-full transition-all duration-75 rounded-full ${
                isTeamA ? 'bg-sky-500 dark:bg-sky-400' : 'bg-rose-500 dark:bg-rose-400'
              }`}
              style={{ width: `${Math.max(3, micLevel)}%` }}
            />
          </div>
          {interimText && (
            <p className="mt-2 text-xs text-slate-600 dark:text-slate-300 italic truncate">
              &ldquo;{interimText}&rdquo;
            </p>
          )}
        </div>
      )}

      {/* Controls */}
      <div className="flex gap-3">
        {!micActive ? (
          <button
            type="button"
            onClick={startMic}
            className={`flex-1 font-semibold py-3 rounded-xl transition-all text-sm text-white flex items-center justify-center gap-2 shadow-lg ${
              isTeamA
                ? 'bg-sky-600 hover:bg-sky-500 shadow-sky-600/20'
                : 'bg-rose-600 hover:bg-rose-500 shadow-rose-600/20'
            }`}
          >
            <IconMic className="w-4 h-4" />
            Start Speaking
          </button>
        ) : (
          <button
            type="button"
            onClick={stopMic}
            className="flex-1 bg-slate-800 hover:bg-slate-700 text-white font-semibold py-3 rounded-xl transition-all text-sm"
          >
            Pause Microphone
          </button>
        )}

        <button
          type="button"
          onClick={handleEndTurn}
          disabled={isEndingTurn}
          className="flex-1 bg-white/90 hover:bg-white disabled:opacity-60 disabled:cursor-not-allowed dark:bg-white/5 dark:hover:bg-white/10 border border-slate-300 dark:border-white/10 text-slate-800 dark:text-slate-100 font-semibold py-3 rounded-xl transition-all text-sm flex items-center justify-center gap-2"
        >
          {isEndingTurn ? (
            <>
              <span className="w-4 h-4 rounded-full border-2 border-indigo-500 border-t-transparent animate-spin" />
              Scoring Turn...
            </>
          ) : (
            <>
              <IconCheck className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
              End Turn & Switch
            </>
          )}
        </button>
      </div>
    </div>
  );
}
