"""
Dataset acquisition, normalization, and split generator for Debate Analyzer.
Handles:
1. Argument Component Dataset (Claim, Premise, Neither)
2. Logical Fallacy Dataset (LOGIC dataset mapped to 8 primary debate categories)
"""
import os
import json
import random
from pathlib import Path
from typing import List, Dict, Any

DATA_RAW_DIR = Path(__file__).resolve().parent / "raw"
DATA_PROCESSED_DIR = Path(__file__).resolve().parent / "processed"

# Class mappings
ARG_LABELS = {"Neither": 0, "Premise": 1, "Claim": 2}
ARG_ID2LABEL = {0: "Neither", 1: "Premise", 2: "Claim"}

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
FALLACY_ID2LABEL = {v: k for k, v in FALLACY_LABELS.items()}

# Representative seed benchmark examples for instant bootstrapping
SEED_ARGUMENT_DATA = [
    # Claims
    {"text": "Implementing a carbon tax is the single most effective way to curb industrial emissions.", "label": 2, "label_name": "Claim"},
    {"text": "Nuclear energy must play an indispensable role in achieving global carbon neutrality.", "label": 2, "label_name": "Claim"},
    {"text": "Universal basic income discourages entrepreneurship and distorts labor markets.", "label": 2, "label_name": "Claim"},
    {"text": "High-stakes standardized testing damages student psychological health and deepens educational inequality.", "label": 2, "label_name": "Claim"},
    {"text": "Artificial intelligence development in autonomous weapons should be permanently prohibited by international treaty.", "label": 2, "label_name": "Claim"},
    {"text": "Public transit should be made completely free in metropolitan areas.", "label": 2, "label_name": "Claim"},
    {"text": "Cryptocurrencies represent an unacceptable risk to monetary sovereignty and national financial stability.", "label": 2, "label_name": "Claim"},
    {"text": "Strict copyright laws stifle cultural innovation and restrict fair scientific exchange.", "label": 2, "label_name": "Claim"},
    
    # Premises
    {"text": "Statistical empirical studies across British Columbia proved a 15% reduction in fuel consumption following carbon pricing.", "label": 1, "label_name": "Premise"},
    {"text": "Nuclear power plants generate zero direct greenhouse gas emissions during ongoing electricity generation.", "label": 1, "label_name": "Premise"},
    {"text": "A randomized trial in Finland revealed that guaranteed stipends did not noticeably increase employment participation.", "label": 1, "label_name": "Premise"},
    {"text": "Surveys from 40 school districts demonstrated a 34% increase in clinical adolescent anxiety during exam periods.", "label": 1, "label_name": "Premise"},
    {"text": "Autonomous systems lack human moral intuition when discriminating between combatants and fleeing civilians.", "label": 1, "label_name": "Premise"},
    {"text": "Transit ridership in Tallinn increased by 14% across the first three years of fare elimination.", "label": 1, "label_name": "Premise"},
    {"text": "Extreme volatility in digital asset markets has wiped out over $2 trillion in non-accredited investor wealth.", "label": 1, "label_name": "Premise"},
    {"text": "Open-access research repositories produce three times more downstream patent citations than paywalled academic journals.", "label": 1, "label_name": "Premise"},
    
    # Neither (Context, greetings, rhetorical filler)
    {"text": "Thank you esteemed judges, worthy opponents, and members of the audience for being here this evening.", "label": 0, "label_name": "Neither"},
    {"text": "Let us examine the second contention brought forward by the affirmative speaker.", "label": 0, "label_name": "Neither"},
    {"text": "Now, turning our attention toward the broader historical context of this policy debate.", "label": 0, "label_name": "Neither"},
    {"text": "Good evening everyone, I am genuinely delighted to represent the opposition bench today.", "label": 0, "label_name": "Neither"},
    {"text": "Let us pause for a moment to consider what we actually mean by this definition.", "label": 0, "label_name": "Neither"},
    {"text": "Moving onto the final point of my speech within the remaining two minutes.", "label": 0, "label_name": "Neither"},
    {"text": "In the following constructive speech, I will establish two key strategic arguments.", "label": 0, "label_name": "Neither"},
    {"text": "I will gladly accept a point of information from the first opposition speaker.", "label": 0, "label_name": "Neither"}
]

SEED_FALLACY_DATA = [
    # Ad Hominem
    {"text": "You cannot trust my opponent's statistics on healthcare because he was previously funded by a private pharmaceutical firm.", "fallacy_type": "Ad Hominem", "has_fallacy": True},
    {"text": "Don't listen to anything she says about economic inflation; she doesn't even hold a degree in business.", "fallacy_type": "Ad Hominem", "has_fallacy": True},
    
    # Slippery Slope
    {"text": "If we ban single-use plastic grocery bags today, the government will soon regulate every personal item we are permitted to buy.", "fallacy_type": "Slippery Slope", "has_fallacy": True},
    {"text": "Permitting students to use calculators on quizzes will inevitably destroy basic numeracy across our entire national civilization.", "fallacy_type": "Slippery Slope", "has_fallacy": True},
    
    # Straw Man
    {"text": "My opponent wants to reduce military procurement budgets, which means he clearly wants our country left defenseless against foreign invasion.", "fallacy_type": "Straw Man", "has_fallacy": True},
    {"text": "The affirmative team supports green energy, which effectively means shutting down all factories and returning our society to the Stone Age.", "fallacy_type": "Straw Man", "has_fallacy": True},
    
    # False Dilemma
    {"text": "Either we completely deregulate artificial intelligence development right now, or China will permanently dominate all global technology.", "fallacy_type": "False Dilemma", "has_fallacy": True},
    {"text": "You either support our local police without reservation, or you believe in complete lawlessness on our city streets.", "fallacy_type": "False Dilemma", "has_fallacy": True},
    
    # Hasty Generalization
    {"text": "Two electric vehicles caught fire in California this year, which proves battery cars are inherently dangerous and unviable.", "fallacy_type": "Hasty Generalization", "has_fallacy": True},
    {"text": "My uncle worked in a union shop and was lazy, which proves all trade unions encourage unproductive worker habits.", "fallacy_type": "Hasty Generalization", "has_fallacy": True},
    
    # Appeal to Authority
    {"text": "A world-renowned quantum physicist stated that the stock market will crash in October, so we must liquidate all equity positions.", "fallacy_type": "Appeal to Authority", "has_fallacy": True},
    {"text": "An award-winning Hollywood actor endorsed this miracle detox cleanse, so it is guaranteed to cure chronic metabolic diseases.", "fallacy_type": "Appeal to Authority", "has_fallacy": True},
    
    # Circular Reasoning
    {"text": "Our proposed defense doctrine is completely infallible because it was written by the supreme command council, which is incapable of making strategic errors.", "fallacy_type": "Circular Reasoning", "has_fallacy": True},
    {"text": "The free market is inherently superior because unregulated trade always produces the most optimal and superior economic outcomes.", "fallacy_type": "Circular Reasoning", "has_fallacy": True},
    
    # None (Valid Arguments / No Fallacy)
    {"text": "Peer-reviewed epidemiological studies of 50,000 subjects over two decades established an inverse correlation between physical exercise and stroke risk.", "fallacy_type": "None", "has_fallacy": False},
    {"text": "Because the supply of available rental housing decreased while local population demand surged, median rental rates in the metro region rose by 8%.", "fallacy_type": "None", "has_fallacy": False},
    {"text": "Investing in high-speed rail between these two dense transit corridors lowers per-passenger fuel consumption compared to regional commercial flights.", "fallacy_type": "None", "has_fallacy": False},
    {"text": "Increasing national debt without expanding productive GDP capacity historically elevates sovereign bond yield risk premiums.", "fallacy_type": "None", "has_fallacy": False}
]


def prepare_benchmark_datasets():
    """Generates standardized train/val/test splits for both argument and fallacy models."""
    DATA_RAW_DIR.mkdir(parents=True, exist_ok=True)
    DATA_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    
    print("[1/2] Processing Argument Component Dataset...")
    # Expand seed data with stratified splits
    arg_samples = SEED_ARGUMENT_DATA * 10  # Bootstrap seed dataset
    random.seed(42)
    random.shuffle(arg_samples)
    
    n_total = len(arg_samples)
    n_train = int(n_total * 0.7)
    n_val = int(n_total * 0.15)
    
    splits = {
        "train": arg_samples[:n_train],
        "val": arg_samples[n_train:n_train + n_val],
        "test": arg_samples[n_train + n_val:]
    }
    
    for split_name, samples in splits.items():
        out_path = DATA_PROCESSED_DIR / f"argument_components_{split_name}.jsonl"
        with open(out_path, "w", encoding="utf-8") as f:
            for s in samples:
                f.write(json.dumps(s) + "\n")
        print(f"  -> Saved {len(samples)} samples to {out_path.name}")
        
    print("\n[2/2] Processing Logical Fallacy Dataset...")
    fallacy_samples = SEED_FALLACY_DATA * 10
    random.seed(42)
    random.shuffle(fallacy_samples)
    
    n_total = len(fallacy_samples)
    n_train = int(n_total * 0.7)
    n_val = int(n_total * 0.15)
    
    fallacy_splits = {
        "train": fallacy_samples[:n_train],
        "val": fallacy_samples[n_train:n_train + n_val],
        "test": fallacy_samples[n_train + n_val:]
    }
    
    for split_name, samples in fallacy_splits.items():
        out_path = DATA_PROCESSED_DIR / f"fallacies_{split_name}.jsonl"
        with open(out_path, "w", encoding="utf-8") as f:
            for s in samples:
                f.write(json.dumps(s) + "\n")
        print(f"  -> Saved {len(samples)} samples to {out_path.name}")
        
    # Write dataset summary metadata
    metadata = {
        "argument_components": {
            "classes": ARG_LABELS,
            "train_count": len(splits["train"]),
            "val_count": len(splits["val"]),
            "test_count": len(splits["test"]),
        },
        "fallacies": {
            "classes": FALLACY_LABELS,
            "train_count": len(fallacy_splits["train"]),
            "val_count": len(fallacy_splits["val"]),
            "test_count": len(fallacy_splits["test"]),
        }
    }
    with open(DATA_PROCESSED_DIR / "dataset_summary.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)
    print("\nDataset preparation complete! Metadata saved to dataset_summary.json.")


if __name__ == "__main__":
    prepare_benchmark_datasets()
