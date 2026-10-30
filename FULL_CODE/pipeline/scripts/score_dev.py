"""score_dev.py - Runs H2 pipeline on dev set and scores against official evaluate.py."""
import sys
import json
import argparse
from pathlib import Path

# Add pipeline src to path
HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parent.parent.parent
H2_DIR = PROJECT_ROOT / "H2_Discharge_Summary_to_Care_Plan"
PIPELINE_SRC = HERE.parent / "src"
sys.path.insert(0, str(PIPELINE_SRC))

from h2_pipeline import H2Pipeline

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(H2_DIR / "dev_calmcare_predictions.jsonl"))
    a = ap.parse_args()

    pipeline = H2Pipeline(H2_DIR / "data" / "drug_reference.csv")
    out_path = Path(a.out)

    with open(H2_DIR / "data" / "dev_ids.csv") as f:
        dev_ids = {line.strip() for line in f if line.strip() and line.strip() != "summary_id"}

    n = 0
    with open(H2_DIR / "data" / "summaries.jsonl", encoding="utf-8") as f, open(out_path, "w", encoding="utf-8") as g:
        for line in f:
            rec = json.loads(line)
            sid = rec["summary_id"]
            if sid not in dev_ids:
                continue
            pred = pipeline.process_summary(sid, rec["text"])
            g.write(json.dumps(pred, ensure_ascii=False) + "\n")
            n += 1

    print(f"Generated {n} dev predictions in {out_path}")

if __name__ == "__main__":
    main()
