
import json
import random
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = ROOT / "data/processed/semora_train.jsonl"
OUTPUT_FILE = ROOT / "results/05_sere_sample_analysis.md"

SAMPLE_SIZE = 5
RANDOM_SEED = 42


def load_dataset(path):
    with path.open("r", encoding="utf-8") as file:
        return [
            json.loads(line)
            for line in file
            if line.strip()
        ]


def main():
    records = load_dataset(INPUT_FILE)

    rng = random.Random(RANDOM_SEED)
    samples = rng.sample(records, SAMPLE_SIZE)

    report = [
        "# Experiment 05 — SERE Sample Analysis",
        "",
        f"- Dataset: {INPUT_FILE.name}",
        f"- Total records: {len(records)}",
        f"- Sample size: {SAMPLE_SIZE}",
        f"- Random seed: {RANDOM_SEED}",
        "- Source role: USER",
        "- Risk labels excluded: Yes",
        "",
    ]

    for index, record in enumerate(samples, start=1):
        example_id = record["example_id"]
        user_request = record["user_request"]

        report.extend([
            f"## Sample {index}",
            "",
            f"Example ID: {example_id}",
            "",
            "### USER Request",
            "",
            user_request,
            "",
            "### Manual SERE Annotation",
            "",
            "Pending",
            "",
            "---",
            "",
        ])

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    OUTPUT_FILE.write_text(
        "\n".join(report),
        encoding="utf-8"
    )

    print("SERE sample extraction completed.")
    print(f"Total records: {len(records)}")
    print(f"Selected samples: {len(samples)}")
    print(f"Random seed: {RANDOM_SEED}")
    print(f"Report saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
