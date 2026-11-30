"""
High-Performance Quantized ONNX Inference Engine for Argument Classification.
Performs sub-40ms CPU inference for streaming sentence buffer.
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
QUANT_ONNX_PATH = MODEL_DIR / "argument_classifier_quantized.onnx"
SAVED_MODEL_DIR = MODEL_DIR / "saved_model"

ID2LABEL = {0: "Neither", 1: "Premise", 2: "Claim"}


class ArgumentClassifierONNX:
    def __init__(self, model_path: Path = QUANT_ONNX_PATH, tokenizer_dir: Path = SAVED_MODEL_DIR, max_length: int = 128):
        self.max_length = max_length
        self.tokenizer = _LightTokenizer(tokenizer_dir, max_length)
        
        # Configure ONNX Runtime session for low-latency CPU inference
        sess_options = ort.SessionOptions()
        sess_options.intra_op_num_threads = 2
        sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        
        self.session = ort.InferenceSession(
            str(model_path),
            sess_options=sess_options,
            providers=["CPUExecutionProvider"]
        )

    def predict(self, text: str) -> Dict[str, Any]:
        """Classifies a single sentence. Returns label, confidence, and class probabilities."""
        t0 = time.perf_counter()
        inputs = self.tokenizer(text)
        
        ort_inputs = {
            "input_ids": inputs["input_ids"].astype(np.int64),
            "attention_mask": inputs["attention_mask"].astype(np.int64)
        }
        
        logits = self.session.run(None, ort_inputs)[0][0]
        # Softmax
        exp_logits = np.exp(logits - np.max(logits))
        probs = exp_logits / np.sum(exp_logits)
        
        pred_id = int(np.argmax(probs))
        pred_label = ID2LABEL[pred_id]
        latency_ms = (time.perf_counter() - t0) * 1000
        
        return {
            "label": pred_label,
            "confidence": float(probs[pred_id]),
            "probabilities": {ID2LABEL[i]: float(probs[i]) for i in range(len(probs))},
            "latency_ms": round(latency_ms, 2)
        }

    def predict_batch(self, texts: List[str]) -> List[Dict[str, Any]]:
        return [self.predict(t) for t in texts]


if __name__ == "__main__":
    classifier = ArgumentClassifierONNX()
    test_sentence = "A carbon pricing mechanism reduces industrial emissions while spurring technological innovation."
    result = classifier.predict(test_sentence)
    print(f"Sample prediction: '{test_sentence}'")
    print(f"Result: {result}")
