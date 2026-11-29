"""
Streaming Audio Ingestion & Transcription Service (Week 4).
Uses faster-whisper and VAD heuristics to buffer raw PCM audio, detect sentence
boundaries, and trigger turn transitions.
"""
import io
import time
import logging
import numpy as np
from typing import Dict, List, Optional, Callable, Any
from pathlib import Path

logger = logging.getLogger("debate-analyzer.audio-service")


class AudioStreamBuffer:
    """
    Maintains a rolling audio buffer for an individual debater.
    Receives binary 16kHz 16-bit mono PCM chunks from browser WebSocket.
    """
    def __init__(self, speaker_id: str, sample_rate: int = 16000, silence_threshold_sec: float = 2.5):
        self.speaker_id = speaker_id
        self.sample_rate = sample_rate
        self.silence_threshold_sec = silence_threshold_sec
        self.audio_bytes = bytearray()
        self.last_speech_time = time.time()
        self.turn_id = f"turn_{int(time.time())}_{speaker_id}"
        self.turn_start_time = time.time()
        self.sentences_in_turn: List[str] = []

    def append_audio(self, chunk: bytes):
        self.audio_bytes.extend(chunk)
        self.last_speech_time = time.time()

    def get_audio_numpy(self) -> np.ndarray:
        """Converts raw PCM16 bytearray to float32 numpy array normalized to [-1.0, 1.0]."""
        if len(self.audio_bytes) == 0:
            return np.array([], dtype=np.float32)
        int16_data = np.frombuffer(self.audio_bytes, dtype=np.int16)
        return int16_data.astype(np.float32) / 32768.0

    def clear(self):
        self.audio_bytes.clear()

    def reset_turn(self):
        self.clear()
        self.turn_id = f"turn_{int(time.time())}_{self.speaker_id}"
        self.turn_start_time = time.time()
        self.sentences_in_turn.clear()


class TranscriptionService:
    def __init__(self, model_size: str = "base.en", device: str = "cpu", compute_type: str = "int8"):
        self.model_size = model_size
        self.device = device
        self.compute_type = compute_type
        self.model = None
        self._initialize()

    def _initialize(self):
        try:
            from faster_whisper import WhisperModel
            logger.info(f"Loading faster-whisper model ({self.model_size}, {self.compute_type} on {self.device})...")
            self.model = WhisperModel(self.model_size, device=self.device, compute_type=self.compute_type)
            logger.info("faster-whisper model loaded successfully.")
        except Exception as e:
            logger.warning(f"Could not initialize faster-whisper: {e}. Transcription will use fallback.")
            self.model = None

    def transcribe_chunk(self, audio_data: np.ndarray) -> List[Dict[str, Any]]:
        """
        Transcribes a segment of audio float32 array.
        Returns list of segmented phrases: [{'text': str, 'start': float, 'end': float}].
        """
        if self.model is None or len(audio_data) < 8000:
            return []

        try:
            segments, info = self.model.transcribe(
                audio_data,
                beam_size=1,
                language="en",
                condition_on_previous_text=False,
                vad_filter=True,
                vad_parameters=dict(min_silence_duration_ms=500)
            )
            results = []
            for s in segments:
                text = s.text.strip()
                if text:
                    results.append({
                        "text": text,
                        "start": round(s.start, 2),
                        "end": round(s.end, 2)
                    })
            return results
        except Exception as e:
            logger.error(f"Whisper transcription error: {e}")
            return []


# Global audio service instances
transcription_service = TranscriptionService()
