"""
Fallacy Classification Service for FastAPI.
Provides real-time fallacy detection using quantized ONNX runtime.
"""
import logging
from pathlib import Path
from typing import Dict, Any, Optional

from backend.app.schemas.debate import FallacyDetection
from models.fallacy_classifier.infer_onnx import FallacyClassifierONNX

logger = logging.getLogger("debate-analyzer.fallacy-service")

MODEL_DIR = Path(__file__).resolve().parent.parent.parent.parent / "models" / "fallacy_classifier"
QUANT_ONNX_PATH = MODEL_DIR / "fallacy_classifier_quantized.onnx"
SAVED_MODEL_DIR = MODEL_DIR / "saved_model"


class FallacyClassificationService:
    def __init__(self):
        self.engine: Optional[FallacyClassifierONNX] = None
        self._initialize()

    def _initialize(self):
        try:
            if QUANT_ONNX_PATH.exists() and SAVED_MODEL_DIR.exists():
                self.engine = FallacyClassifierONNX(
                    model_path=QUANT_ONNX_PATH,
                    tokenizer_dir=SAVED_MODEL_DIR
                )
                logger.info("FallacyClassifierONNX initialized successfully.")
            else:
                logger.warning(f"Quantized fallacy model not found at {QUANT_ONNX_PATH}. Running in fallback mode.")
        except Exception as e:
            logger.error(f"Failed to initialize FallacyClassifierONNX: {e}")
            self.engine = None

    def detect_fallacy(self, text: str) -> FallacyDetection:
        """Detects if a sentence contains a debate fallacy."""
        if not self.engine:
            from evaluation.baselines.zero_shot_baseline import heuristic_zero_shot_fallacy
            f_type = heuristic_zero_shot_fallacy(text)
            has_f = f_type != "None"
            return FallacyDetection(
                has_fallacy=has_f,
                fallacy_type=f_type,
                confidence=0.85 if has_f else 0.95
            )
            
        res = self.engine.predict(text)
        return FallacyDetection(
            has_fallacy=res["has_fallacy"],
            fallacy_type=res["fallacy_type"],
            confidence=res["confidence"]
        )


fallacy_service = FallacyClassificationService()
