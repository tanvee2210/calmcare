"""make_submission.py - Generates final official test predictions for all 300 test IDs."""
import sys
import json
import argparse
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parent.parent.parent
H2_DIR = PROJECT_ROOT / "H2_Discharge_Summary_to_Care_Plan"
PIPELINE_SRC = HERE.parent / "src"
sys.path.insert(0, str(PIPELINE_SRC))

from h2_pipeline import H2Pipeline

def main():
    pipeline = H2Pipeline(H2_DIR / "data" / "drug_reference.csv")
    
    # 1. Official submission output path in project root submission/
    root_sub = PROJECT_ROOT / "submission" / "H2_predictions.jsonl"
    root_sub.parent.mkdir(parents=True, exist_ok=True)

    # 2. Duplicate in H2 pack submission/ for direct verification
    h2_sub = H2_DIR / "submission" / "H2_predictions.jsonl"
    h2_sub.parent.mkdir(parents=True, exist_ok=True)

    with open(H2_DIR / "data" / "test_ids.csv") as f:
        test_ids = [line.strip() for line in f if line.strip() and line.strip() != "summary_id"]

    test_id_set = set(test_ids)
    print(f"Loaded {len(test_id_set)} target test IDs.")

    predictions = {}
    with open(H2_DIR / "data" / "summaries.jsonl", encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            sid = rec["summary_id"]
            if sid in test_id_set:
                pred = pipeline.process_summary(sid, rec["text"])
                predictions[sid] = pred

    # Write in exact order of test_ids.csv
    for target_path in (root_sub, h2_sub):
        with open(target_path, "w", encoding="utf-8") as g:
            for sid in test_ids:
                if sid in predictions:
                    g.write(json.dumps(predictions[sid], ensure_ascii=False) + "\n")
                else:
                    print(f"WARNING: Missing test ID {sid} in summaries!")

    print(f"Successfully generated {len(predictions)} test predictions at:")
    print(f"  -> {root_sub}")
    print(f"  -> {h2_sub}")

if __name__ == "__main__":
    main()
