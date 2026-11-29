"""
Argument Classification Service for FastAPI.
Provides real-time sentence classification using quantized ONNX runtime.
"""
import logging
from pathlib import Path
from typing import Dict, Any, Optional

from backend.app.schemas.debate import ComponentClassification
from models.argument_classifier.infer_onnx import ArgumentClassifierONNX

logger = logging.getLogger("debate-analyzer.argument-service")

MODEL_DIR = Path(__file__).resolve().parent.parent.parent.parent / "models" / "argument_classifier"
QUANT_ONNX_PATH = MODEL_DIR / "argument_classifier_quantized.onnx"
SAVED_MODEL_DIR = MODEL_DIR / "saved_model"


class ArgumentClassificationService:
    def __init__(self):
        self.engine: Optional[ArgumentClassifierONNX] = None
        self._initialize()

    def _initialize(self):
        try:
            if QUANT_ONNX_PATH.exists() and SAVED_MODEL_DIR.exists():
                self.engine = ArgumentClassifierONNX(
                    model_path=QUANT_ONNX_PATH,
                    tokenizer_dir=SAVED_MODEL_DIR
                )
                logger.info("ArgumentClassifierONNX initialized successfully.")
            else:
                logger.warning(f"Quantized model not found at {QUANT_ONNX_PATH}. Running in fallback mode.")
        except Exception as e:
            logger.error(f"Failed to initialize ArgumentClassifierONNX: {e}")
            self.engine = None

    def classify_sentence(self, text: str) -> ComponentClassification:
        """Classifies a sentence into Claim, Premise, or Neither."""
        if not self.engine:
            # Fallback heuristic if ONNX engine not yet trained
            from evaluation.baselines.zero_shot_baseline import heuristic_zero_shot_argument
            label = heuristic_zero_shot_argument(text)
            return ComponentClassification(
                label=label,
                confidence=0.75,
                probabilities={label: 0.75}
            )
            
        res = self.engine.predict(text)
        return ComponentClassification(
            label=res["label"],
            confidence=res["confidence"],
            probabilities=res["probabilities"]
        )


# Singleton instance
argument_service = ArgumentClassificationService()
