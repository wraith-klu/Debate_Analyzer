"""
High-Performance Quantized ONNX Inference Engine for Logical Fallacy Detection.
Performs sub-45ms CPU inference for streaming sentence buffer.
"""
import time
from pathlib import Path
from typing import Dict, Any, List
import numpy as np
from transformers import AutoTokenizer
import onnxruntime as ort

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
        self.tokenizer = AutoTokenizer.from_pretrained(str(tokenizer_dir))
        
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
        inputs = self.tokenizer(
            text,
            max_length=self.max_length,
            padding="max_length",
            truncation=True,
            return_tensors="np"
        )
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
