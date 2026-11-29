"""
Training and ONNX Export Pipeline for Logical Fallacy Classifier (Week 3).
Classes: 8 debate fallacy categories:
0: None
1: Ad Hominem
2: Slippery Slope
3: Straw Man
4: False Dilemma
5: Hasty Generalization
6: Appeal to Authority
7: Circular Reasoning
"""
import os
import json
import time
import argparse
from pathlib import Path
from typing import Dict, Any, List

import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from transformers import AutoTokenizer, AutoModelForSequenceClassification, get_linear_schedule_with_warmup
from sklearn.metrics import classification_report, f1_score, precision_score, recall_score
import onnxruntime as ort
from onnxruntime.quantization import quantize_dynamic, QuantType

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "processed"
OUTPUT_DIR = Path(__file__).resolve().parent / "saved_model"
ONNX_DIR = Path(__file__).resolve().parent

FALLACY_LABELS = {
    "None": 0,
    "Ad Hominem": 1,
    "Slippery Slope": 2,
    "Straw Man": 3,
    "False Dilemma": 4,
    "Hasty Generalization": 5,
    "Appeal to Authority": 6,
    "Circular Reasoning": 7,
}
ID2FALLACY = {v: k for k, v in FALLACY_LABELS.items()}


class FallacyDataset(Dataset):
    def __init__(self, jsonl_path: Path, tokenizer, max_length: int = 128):
        self.samples = []
        with open(jsonl_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    self.samples.append(json.loads(line))
        self.tokenizer = tokenizer
        self.max_length = max_length

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        item = self.samples[idx]
        encoding = self.tokenizer(
            item["text"],
            truncation=True,
            padding="max_length",
            max_length=self.max_length,
            return_tensors="pt"
        )
        label_id = FALLACY_LABELS.get(item["fallacy_type"], 0)
        return {
            "input_ids": encoding["input_ids"].squeeze(0),
            "attention_mask": encoding["attention_mask"].squeeze(0),
            "label": torch.tensor(label_id, dtype=torch.long)
        }


def evaluate_fallacy_model(model, dataloader, device) -> Dict[str, Any]:
    model.eval()
    all_preds = []
    all_targets = []
    
    with torch.no_grad():
        for batch in dataloader:
            input_ids = batch["input_ids"].to(device)
            attention_mask = batch["attention_mask"].to(device)
            labels = batch["label"].to(device)
            
            outputs = model(input_ids=input_ids, attention_mask=attention_mask)
            preds = torch.argmax(outputs.logits, dim=-1)
            
            all_preds.extend(preds.cpu().numpy())
            all_targets.extend(labels.cpu().numpy())
            
    target_names = [ID2FALLACY[i] for i in range(len(FALLACY_LABELS))]
    macro_f1 = f1_score(all_targets, all_preds, average="macro", zero_division=0)
    weighted_f1 = f1_score(all_targets, all_preds, average="weighted", zero_division=0)
    report = classification_report(
        all_targets, all_preds,
        target_names=target_names,
        output_dict=True,
        zero_division=0
    )
    return {
        "macro_f1": float(macro_f1),
        "weighted_f1": float(weighted_f1),
        "report": report
    }


def export_to_onnx(model, tokenizer, onnx_path: Path, max_length: int = 128):
    model.eval()
    inputs = tokenizer(
        "Sample sentence to validate fallacy ONNX graph.",
        max_length=max_length,
        padding="max_length",
        truncation=True,
        return_tensors="pt"
    )
    try:
        torch.onnx.export(
            model,
            (inputs["input_ids"], inputs["attention_mask"]),
            str(onnx_path),
            input_names=["input_ids", "attention_mask"],
            output_names=["logits"],
            dynamic_axes={
                "input_ids": {0: "batch_size", 1: "sequence_length"},
                "attention_mask": {0: "batch_size", 1: "sequence_length"},
                "logits": {0: "batch_size"}
            },
            opset_version=14,
            do_constant_folding=True,
            dynamo=False
        )
    except TypeError:
        torch.onnx.export(
            model,
            (inputs["input_ids"], inputs["attention_mask"]),
            str(onnx_path),
            input_names=["input_ids", "attention_mask"],
            output_names=["logits"],
            dynamic_axes={
                "input_ids": {0: "batch_size", 1: "sequence_length"},
                "attention_mask": {0: "batch_size", 1: "sequence_length"},
                "logits": {0: "batch_size"}
            },
            opset_version=14,
            do_constant_folding=True
        )
    raw_mb = onnx_path.stat().st_size / (1024 * 1024)
    print(f"Exported raw ONNX model to {onnx_path} ({raw_mb:.2f} MB)")


def quantize_onnx(raw_path: Path, quant_path: Path):
    quantize_dynamic(
        model_input=str(raw_path),
        model_output=str(quant_path),
        weight_type=QuantType.QInt8
    )
    raw_mb = raw_path.stat().st_size / (1024 * 1024)
    quant_mb = quant_path.stat().st_size / (1024 * 1024)
    print(f"Quantized fallacy model to {quant_path} ({quant_mb:.2f} MB vs {raw_mb:.2f} MB, {((raw_mb-quant_mb)/raw_mb)*100:.1f}% reduction)")


def benchmark_fallacy_onnx(quant_path: Path, tokenizer, test_samples: List[str], max_length: int = 128):
    session = ort.InferenceSession(str(quant_path), providers=["CPUExecutionProvider"])
    latencies = []
    dummy = tokenizer("Warmup sentence for fallacy ONNX engine", padding="max_length", max_length=max_length, return_tensors="np")
    for _ in range(5):
        session.run(None, {"input_ids": dummy["input_ids"], "attention_mask": dummy["attention_mask"]})
        
    for text in test_samples:
        inp = tokenizer(text, padding="max_length", max_length=max_length, truncation=True, return_tensors="np")
        t0 = time.perf_counter()
        session.run(None, {"input_ids": inp["input_ids"], "attention_mask": inp["attention_mask"]})
        latencies.append((time.perf_counter() - t0) * 1000)
        
    latencies.sort()
    p50 = latencies[len(latencies) // 2]
    p95 = latencies[int(len(latencies) * 0.95)]
    print(f"Fallacy ONNX Quantized Latency: Median (p50) = {p50:.2f} ms | p95 = {p95:.2f} ms")
    return p50, p95


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base_model", type=str, default="huawei-noah/TinyBERT_General_4L_312D")
    parser.add_argument("--epochs", type=int, default=6)
    parser.add_argument("--batch_size", type=int, default=16)
    parser.add_argument("--lr", type=float, default=4e-5)
    parser.add_argument("--max_length", type=int, default=128)
    args = parser.parse_args()
    
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"=== Training Fallacy Classifier on {device} ===")
    print(f"Base model: {args.base_model} | Epochs: {args.epochs} | Classes: {len(FALLACY_LABELS)}")
    
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    tokenizer = AutoTokenizer.from_pretrained(args.base_model)
    model = AutoModelForSequenceClassification.from_pretrained(
        args.base_model,
        num_labels=len(FALLACY_LABELS),
        id2label=ID2FALLACY,
        label2id=FALLACY_LABELS
    ).to(device)
    
    train_dataset = FallacyDataset(DATA_DIR / "fallacies_train.jsonl", tokenizer, args.max_length)
    val_dataset = FallacyDataset(DATA_DIR / "fallacies_val.jsonl", tokenizer, args.max_length)
    test_dataset = FallacyDataset(DATA_DIR / "fallacies_test.jsonl", tokenizer, args.max_length)
    
    train_loader = DataLoader(train_dataset, batch_size=args.batch_size, shuffle=True)
    val_loader = DataLoader(val_dataset, batch_size=args.batch_size)
    test_loader = DataLoader(test_dataset, batch_size=args.batch_size)
    
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.01)
    total_steps = len(train_loader) * args.epochs
    scheduler = get_linear_schedule_with_warmup(optimizer, num_warmup_steps=int(total_steps * 0.1), num_training_steps=total_steps)
    criterion = nn.CrossEntropyLoss()
    
    best_val_f1 = 0.0
    for epoch in range(1, args.epochs + 1):
        model.train()
        total_loss = 0.0
        for batch in train_loader:
            optimizer.zero_grad()
            input_ids = batch["input_ids"].to(device)
            attention_mask = batch["attention_mask"].to(device)
            labels = batch["label"].to(device)
            
            outputs = model(input_ids=input_ids, attention_mask=attention_mask)
            loss = criterion(outputs.logits, labels)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            optimizer.step()
            scheduler.step()
            total_loss += loss.item()
            
        val_metrics = evaluate_fallacy_model(model, val_loader, device)
        avg_loss = total_loss / len(train_loader)
        print(f"Epoch {epoch}/{args.epochs} - Loss: {avg_loss:.4f} - Val Macro F1: {val_metrics['macro_f1']:.4f} (Weighted: {val_metrics['weighted_f1']:.4f})")
        
        if val_metrics["macro_f1"] >= best_val_f1:
            best_val_f1 = val_metrics["macro_f1"]
            model.save_pretrained(OUTPUT_DIR)
            tokenizer.save_pretrained(OUTPUT_DIR)
            
    print(f"\nFallacy Training Complete. Best Val Macro F1: {best_val_f1:.4f}")
    
    best_model = AutoModelForSequenceClassification.from_pretrained(OUTPUT_DIR).to(device)
    test_metrics = evaluate_fallacy_model(best_model, test_loader, device)
    print(f"Test Macro F1: {test_metrics['macro_f1']:.4f} | Weighted F1: {test_metrics['weighted_f1']:.4f}")
    print(json.dumps(test_metrics["report"], indent=2))
    
    raw_onnx_path = ONNX_DIR / "fallacy_classifier.onnx"
    quant_onnx_path = ONNX_DIR / "fallacy_classifier_quantized.onnx"
    export_to_onnx(best_model.cpu(), tokenizer, raw_onnx_path, args.max_length)
    quantize_onnx(raw_onnx_path, quant_onnx_path)
    
    test_texts = [s["text"] for s in test_dataset.samples]
    p50, p95 = benchmark_fallacy_onnx(quant_onnx_path, tokenizer, test_texts, args.max_length)
    
    raw_mb = raw_onnx_path.stat().st_size / (1024 * 1024)
    quant_mb = quant_onnx_path.stat().st_size / (1024 * 1024)
    
    report_data = {
        "model_architecture": "TinyBERT (4 layers, 312 hidden, 8 classes)",
        "quantization": "INT8 Dynamic",
        "raw_size_mb": round(raw_mb, 2),
        "quantized_size_mb": round(quant_mb, 2),
        "test_macro_f1": test_metrics["macro_f1"],
        "test_weighted_f1": test_metrics["weighted_f1"],
        "p50_latency_ms": round(p50, 2),
        "p95_latency_ms": round(p95, 2),
        "target_latency_achieved": p95 < 45.0,
        "classification_report": test_metrics["report"]
    }
    with open(ONNX_DIR / "evaluation_metrics.json", "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2)
    print(f"Saved fallacy evaluation metrics to {ONNX_DIR / 'evaluation_metrics.json'}")


if __name__ == "__main__":
    main()
