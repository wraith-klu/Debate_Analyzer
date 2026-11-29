"""
Debate Coordinator & Real-Time Streaming Pipeline Engine (Week 4 & 5).
Coordinates:
1. Dual-channel audio ingestion from /ws/audio/{debater_1|debater_2}.
2. Streaming transcription with faster-whisper.
3. Parallel sentence classification (Argument Component ONNX + Fallacy ONNX + NLI Linker).
4. Live broadcast to connected spectator / dashboard WebSockets.
5. Turn-end detection and LLM Rubric Evaluation dispatch.
"""
import asyncio
import time
import uuid
import logging
from typing import Dict, List, Optional, Any

from backend.app.schemas.debate import (
    AnalyzedSentence,
    ComponentClassification,
    FallacyDetection,
    NLILink,
    SentenceEvaluationDetail,
    TurnRubricEvaluation,
    TurnSummary,
    WSMessage
)
from backend.app.services.audio_service import AudioStreamBuffer, transcription_service
from backend.app.services.argument_service import argument_service
from backend.app.services.fallacy_service import fallacy_service
from backend.app.services.nli_service import nli_service
from backend.app.services.rubric_service import rubric_service
from backend.app.services.sentence_llm_service import sentence_llm_service

logger = logging.getLogger("debate-analyzer.coordinator")


class DebateCoordinator:
    def __init__(self):
        # Debate Topic and Teams Setup
        self.topic: str = "Universal Carbon Taxation and Clean Energy Transition"
        self.team_a: Dict[str, str] = {
            "name": "Team A (Affirmative / Proposition)",
            "speaker": "Speaker 1"
        }
        self.team_b: Dict[str, str] = {
            "name": "Team B (Negative / Opposition)",
            "speaker": "Speaker 2"
        }

        # Rolling audio buffers per debater
        self.buffers: Dict[str, AudioStreamBuffer] = {
            "debater_1": AudioStreamBuffer("debater_1"),
            "debater_2": AudioStreamBuffer("debater_2"),
        }
        # Claim registries for cross-speaker NLI attack/support graph
        self.claim_registry: Dict[str, List[Dict[str, str]]] = {
            "debater_1": [],
            "debater_2": [],
        }
        # Debate state memory
        self.current_speaker: Optional[str] = "debater_1"
        self.active_turn_id: str = f"turn_{int(time.time())}_debater_1"
        self.turn_history: List[TurnSummary] = []
        self.all_sentences: List[AnalyzedSentence] = []
        self.active_turn_sentences: List[AnalyzedSentence] = []
        self.turn_start_time: float = time.time()
        self.talk_time: Dict[str, float] = {"debater_1": 0.0, "debater_2": 0.0}
        self.full_analysis: Optional[Dict[str, Any]] = None
        
        # Broadcast callback (injected by main.py ConnectionManager)
        self.broadcast_callback = None

    def set_broadcast_callback(self, callback):
        self.broadcast_callback = callback

    async def broadcast(self, message_type: str, payload: Dict[str, Any]):
        if self.broadcast_callback:
            msg = WSMessage(type=message_type, payload=payload, timestamp=time.time())
            await self.broadcast_callback(msg.model_dump())

    async def ingest_audio_chunk(self, speaker_id: str, chunk: bytes):
        """Processes incoming raw PCM audio bytes for a given speaker."""
        if speaker_id not in self.buffers:
            self.buffers[speaker_id] = AudioStreamBuffer(speaker_id)
            self.claim_registry[speaker_id] = []

        # Automatic speaker switch detection: if another debater starts speaking
        if self.current_speaker and self.current_speaker != speaker_id and len(self.active_turn_sentences) > 0:
            logger.info(f"Speaker transition detected: {self.current_speaker} -> {speaker_id}. Auto-concluding previous turn.")
            await self.end_turn(self.current_speaker)

        buffer = self.buffers[speaker_id]
        buffer.append_audio(chunk)
        self.current_speaker = speaker_id
        
        # Periodic transcription check: if buffer has accumulated > 1.5 seconds of audio
        # 16000 samples/sec * 2 bytes/sample * 1.5s = 48000 bytes
        if len(buffer.audio_bytes) >= 48000:
            audio_np = buffer.get_audio_numpy()
            segments = transcription_service.transcribe_chunk(audio_np)
            if segments:
                for seg in segments:
                    text = seg["text"].strip()
                    if text and text not in buffer.sentences_in_turn:
                        buffer.sentences_in_turn.append(text)
                        await self.process_sentence(speaker_id, text, seg["start"], seg["end"])
                buffer.clear()

    async def process_sentence(self, speaker_id: str, text: str, start_time: float, end_time: float, run_llm: bool = False):
        """
        Runs the fast cascading ML pipeline on every newly completed sentence:
        1. Component classification (Claim/Premise/Neither) via ONNX (<15ms)
        2. Fallacy detection via ONNX (<14ms)
        3. NLI cross-encoder attack/support matching (<30ms)
        4. Optional per-sentence LLM evaluation (deferred to Run Analysis by default for zero-lag audio)
        """
        sentence_id = str(uuid.uuid4())[:8]
        
        # Parallel / cascade inference
        component: ComponentClassification = argument_service.classify_sentence(text)
        fallacy: FallacyDetection = fallacy_service.detect_fallacy(text)
        
        # Opponent claim matching
        opponent_id = "debater_2" if speaker_id == "debater_1" else "debater_1"
        opponent_claims = self.claim_registry.get(opponent_id, [])
        links: List[NLILink] = []
        
        if component.label == "Claim":
            # Register newly articulated claim
            self.claim_registry[speaker_id].append({"claim_id": sentence_id, "text": text})
            # Check for attacks or support against opposing claims
            if opponent_claims:
                links = nli_service.compare_claims(sentence_id, text, opponent_claims)

        # Fast local heuristic during live speech; deep LLM evaluation when run_llm=True or during Run Analysis
        speaker_label = self.team_a["name"] if speaker_id == "debater_1" else self.team_b["name"]
        if run_llm:
            eval_detail = await sentence_llm_service.evaluate_sentence(
                topic=self.topic,
                speaker_id=speaker_id,
                speaker_label=speaker_label,
                sentence_text=text,
                component_label=component.label,
                fallacy_type=fallacy.fallacy_type
            )
        else:
            eval_detail = sentence_llm_service._evaluate_fallback(
                text=text,
                component_label=component.label,
                fallacy_type=fallacy.fallacy_type
            )

        analyzed = AnalyzedSentence(
            sentence_id=sentence_id,
            speaker_id=speaker_id,
            turn_id=self.active_turn_id,
            text=text,
            start_time=round(start_time, 2),
            end_time=round(end_time, 2),
            component=component,
            fallacy=fallacy,
            links=links,
            evaluation=eval_detail,
            timestamp=time.time()
        )
        
        self.all_sentences.append(analyzed)
        self.active_turn_sentences.append(analyzed)
        
        # Broadcast real-time sentence event to React dashboard
        await self.broadcast("sentence_analyzed", analyzed.model_dump())
        logger.info(f"[{speaker_id.upper()}] Analyzed: '{text[:50]}...' -> {component.label} | Fallacy: {fallacy.fallacy_type}")

    async def end_turn(self, speaker_id: Optional[str] = None) -> Optional[TurnSummary]:
        """
        Ends the current speaker's turn. Flushes any remaining buffered audio
        for transcription and triggers the LLM rubric evaluation.
        """
        active_spk = speaker_id or self.current_speaker or "debater_1"

        # Flush any remaining audio in the speaker's buffer before concluding turn
        if active_spk in self.buffers:
            buffer = self.buffers[active_spk]
            if len(buffer.audio_bytes) >= 8000:
                audio_np = buffer.get_audio_numpy()
                segments = transcription_service.transcribe_chunk(audio_np)
                for seg in segments:
                    text = seg["text"].strip()
                    if text and text not in buffer.sentences_in_turn:
                        buffer.sentences_in_turn.append(text)
                        await self.process_sentence(active_spk, text, seg["start"], seg["end"])
                buffer.clear()

        turn_duration = max(1.0, round(time.time() - self.turn_start_time, 1))
        self.talk_time[active_spk] = self.talk_time.get(active_spk, 0.0) + turn_duration
        
        sentences_to_evaluate = list(self.active_turn_sentences)
        opponent_id = "debater_2" if active_spk == "debater_1" else "debater_1"
        opp_claims_text = [c["text"] for c in self.claim_registry.get(opponent_id, [])]
        
        # Run rubric evaluation
        rubric: TurnRubricEvaluation = await rubric_service.evaluate_turn(
            turn_id=self.active_turn_id,
            speaker_id=active_spk,
            sentences=sentences_to_evaluate,
            opponent_claims=opp_claims_text
        )
        
        summary = TurnSummary(
            turn_id=self.active_turn_id,
            speaker_id=active_spk,
            start_time=self.turn_start_time,
            end_time=time.time(),
            duration_seconds=turn_duration,
            sentence_count=len(sentences_to_evaluate),
            claims_count=len([s for s in sentences_to_evaluate if s.component.label == "Claim"]),
            premises_count=len([s for s in sentences_to_evaluate if s.component.label == "Premise"]),
            fallacies_count=len([s for s in sentences_to_evaluate if s.fallacy.has_fallacy]),
            evaluation=rubric
        )
        
        self.turn_history.append(summary)
        
        # Broadcast rubric & turn completion to dashboard
        await self.broadcast("turn_ended", summary.model_dump())
        await self.broadcast("rubric_ready", rubric.model_dump())
        
        # Switch speaker and reset buffer for next turn
        next_spk = "debater_2" if active_spk == "debater_1" else "debater_1"
        self.current_speaker = next_spk
        self.active_turn_id = f"turn_{int(time.time())}_{next_spk}"
        self.turn_start_time = time.time()
        self.active_turn_sentences.clear()
        if active_spk in self.buffers:
            self.buffers[active_spk].reset_turn()
            
        logger.info(f"Turn ended for {active_spk}. Total score: {rubric.total_score}/20. Next speaker: {next_spk}")
        return summary

    async def setup_debate(
        self,
        topic: str,
        team_a_name: str,
        team_a_speaker: str,
        team_b_name: str,
        team_b_speaker: str
    ) -> Dict[str, Any]:
        """Configures the debate topic and team profiles, resetting previous state."""
        self.topic = topic.strip() or "Universal Debate Topic"
        self.team_a = {
            "name": team_a_name.strip() or "Team A (Affirmative)",
            "speaker": team_a_speaker.strip() or "Speaker 1"
        }
        self.team_b = {
            "name": team_b_name.strip() or "Team B (Negative)",
            "speaker": team_b_speaker.strip() or "Speaker 2"
        }
        self.reset_debate()
        logger.info(f"Debate initialized: Topic='{self.topic}', Team A='{self.team_a['name']}', Team B='{self.team_b['name']}'")
        state = self.get_state()
        await self.broadcast("debate_state_sync", state)
        return state

    async def run_full_analysis(self) -> Dict[str, Any]:
        """
        Runs/refreshes sentence-by-sentence LLM evaluation on all recorded sentences
        and generates a comparative text-format analysis of both teams' claims.
        """
        # Flush any buffered audio from either speaker first
        for spk_id, buffer in self.buffers.items():
            if len(buffer.audio_bytes) >= 8000:
                audio_np = buffer.get_audio_numpy()
                segments = transcription_service.transcribe_chunk(audio_np)
                for seg in segments:
                    text = seg["text"].strip()
                    if text and text not in buffer.sentences_in_turn:
                        buffer.sentences_in_turn.append(text)
                        await self.process_sentence(spk_id, text, seg["start"], seg["end"])
                buffer.clear()

        # Run per-sentence LLM evaluation in parallel (capped concurrency for speed & rate limits)
        if self.all_sentences:
            sem = asyncio.Semaphore(5)

            async def eval_one(sent: AnalyzedSentence):
                async with sem:
                    spk_label = self.team_a["name"] if sent.speaker_id == "debater_1" else self.team_b["name"]
                    sent.evaluation = await sentence_llm_service.evaluate_sentence(
                        topic=self.topic,
                        speaker_id=sent.speaker_id,
                        speaker_label=spk_label,
                        sentence_text=sent.text,
                        component_label=sent.component.label,
                        fallacy_type=sent.fallacy.fallacy_type
                    )

            await asyncio.gather(*(eval_one(s) for s in self.all_sentences))

        # Generate comparative text-format analysis of both teams
        self.full_analysis = await sentence_llm_service.analyze_full_debate(
            topic=self.topic,
            team_a=self.team_a,
            team_b=self.team_b,
            sentences=self.all_sentences
        )

        payload = {
            "full_analysis": self.full_analysis,
            "sentences": [s.model_dump() for s in self.all_sentences],
            "topic": self.topic,
            "team_a": self.team_a,
            "team_b": self.team_b,
        }
        await self.broadcast("analysis_ready", payload)
        await self.broadcast("debate_state_sync", self.get_state())
        return payload

    def get_state(self) -> Dict[str, Any]:
        return {
            "topic": self.topic,
            "team_a": self.team_a,
            "team_b": self.team_b,
            "current_speaker": self.current_speaker,
            "active_turn_id": self.active_turn_id,
            "talk_time": self.talk_time,
            "total_sentences": len(self.all_sentences),
            "total_turns": len(self.turn_history),
            "recent_sentences": [s.model_dump() for s in self.all_sentences[-50:]],
            "turn_history": [t.model_dump() for t in self.turn_history],
            "full_analysis": self.full_analysis,
            "claims": {
                "debater_1": self.claim_registry.get("debater_1", []),
                "debater_2": self.claim_registry.get("debater_2", []),
            }
        }

    def reset_debate(self):
        self.buffers = {
            "debater_1": AudioStreamBuffer("debater_1"),
            "debater_2": AudioStreamBuffer("debater_2"),
        }
        self.claim_registry = {"debater_1": [], "debater_2": []}
        self.current_speaker = "debater_1"
        self.active_turn_id = f"turn_{int(time.time())}_debater_1"
        self.turn_history.clear()
        self.all_sentences.clear()
        self.active_turn_sentences.clear()
        self.turn_start_time = time.time()
        self.talk_time = {"debater_1": 0.0, "debater_2": 0.0}
        self.full_analysis = None
        logger.info("Debate state reset.")


coordinator = DebateCoordinator()
