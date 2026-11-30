"""
High-Performance Quantized ONNX Inference Engine for Logical Fallacy Detection.
Performs sub-45ms CPU inference for streaming sentence buffer.
Uses `tokenizers` (no torch/transformers dependency) for free-tier compatibility.
"""
import time
from pathlib import Path
from typing import Dict, Any, List
import numpy as np
import onnxruntime as ort

# Try lightweight `tokenizers` first (no torch), fall back to transformers if available
try:
    from tokenizers import Tokenizer as HFTokenizer

    class _LightTokenizer:
        """Wraps HuggingFace `tokenizers` to mimic transformers AutoTokenizer interface."""
        def __init__(self, tokenizer_dir: Path, max_length: int):
            self._tok = HFTokenizer.from_file(str(tokenizer_dir / "tokenizer.json"))
            self._tok.enable_padding(pad_id=0, pad_token="[PAD]", length=max_length)
            self._tok.enable_truncation(max_length=max_length)

        def __call__(self, text: str, **kwargs):
            enc = self._tok.encode(text)
            return {
                "input_ids": np.array([enc.ids], dtype=np.int64),
                "attention_mask": np.array([enc.attention_mask], dtype=np.int64),
            }

    _TOKENIZER_BACKEND = "tokenizers"
except ImportError:
    from transformers import AutoTokenizer as _HFAutoTokenizer

    class _LightTokenizer:
        def __init__(self, tokenizer_dir: Path, max_length: int):
            self._tok = _HFAutoTokenizer.from_pretrained(str(tokenizer_dir))
            self._max = max_length

        def __call__(self, text: str, **kwargs):
            return self._tok(text, max_length=self._max, padding="max_length",
                             truncation=True, return_tensors="np")

    _TOKENIZER_BACKEND = "transformers"

MODEL_DIR = Path(__file__).resolve().parent
QUANT_ONNX_PATH = MODEL_DIR / "fallacy_classifier_quantized.onnx"
SAVED_MODEL_DIR = MODEL_DIR / "saved_model"

FALLACY_LABELS = {
    0: "None",
    1: "Ad Hominem",
    2: "Slippery Slope",
    3: "Straw Man",
    4: "False Dilemma",
    5: "Hasty Generalization",
    6: "Appeal to Authority",
    7: "Circular Reasoning",
}


class FallacyClassifierONNX:
    def __init__(self, model_path: Path = QUANT_ONNX_PATH, tokenizer_dir: Path = SAVED_MODEL_DIR, max_length: int = 128):
        self.max_length = max_length
        self.tokenizer = _LightTokenizer(tokenizer_dir, max_length)
        
        sess_options = ort.SessionOptions()
        sess_options.intra_op_num_threads = 2
        sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        
        self.session = ort.InferenceSession(
            str(model_path),
            sess_options=sess_options,
            providers=["CPUExecutionProvider"]
        )

    def predict(self, text: str) -> Dict[str, Any]:
        """Detects if sentence contains a fallacy and identifies its type."""
        t0 = time.perf_counter()
        inputs = self.tokenizer(text)
        ort_inputs = {
            "input_ids": inputs["input_ids"].astype(np.int64),
            "attention_mask": inputs["attention_mask"].astype(np.int64)
        }
        logits = self.session.run(None, ort_inputs)[0][0]
        exp_logits = np.exp(logits - np.max(logits))
        probs = exp_logits / np.sum(exp_logits)
        
        pred_id = int(np.argmax(probs))
        pred_label = FALLACY_LABELS[pred_id]
        has_fallacy = pred_label != "None"
        latency_ms = (time.perf_counter() - t0) * 1000
        
        return {
            "has_fallacy": has_fallacy,
            "fallacy_type": pred_label,
            "confidence": float(probs[pred_id]),
            "latency_ms": round(latency_ms, 2)
        }
