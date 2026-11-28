
import json
from pathlib import Path
from collections import Counter, defaultdict

# Project paths
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "raw"
RESULTS_DIR = ROOT / "results"

RESULTS_DIR.mkdir(parents=True, exist_ok=True)

report = [
    "# SEMORA - Experiment 01",
    "## Dataset Structure Analysis",
    ""
]


def inspect_dataset(file_path):
    records = []
    invalid_lines = []
    field_counts = Counter()
    field_types = defaultdict(Counter)
    null_counts = Counter()
    structures = Counter()

    # Read JSONL records
    with file_path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                record = json.loads(line)

                if not isinstance(record, dict):
                    invalid_lines.append(line_number)
                    continue

                records.append(record)

            except json.JSONDecodeError:
                invalid_lines.append(line_number)

    # Analyze dataset structure
    for record in records:
        structures[tuple(sorted(record.keys()))] += 1

        for field, value in record.items():
            field_counts[field] += 1
            field_types[field][type(value).__name__] += 1

            if value is None:
                null_counts[field] += 1

    # Generate report
    report.append(f"## {file_path.name}")
    report.append(f"- Total records: {len(records)}")
    report.append(f"- Unique fields: {len(field_counts)}")
    report.append(f"- Invalid records: {len(invalid_lines)}")
    report.append(f"- Different structures: {len(structures)}")
    report.append("")

    report.append("### Field Analysis")
    report.append("")
    report.append(
        "| Field | Types | Present | Missing | Null |"
    )
    report.append(
        "|---|---|---:|---:|---:|"
    )

    for field in sorted(field_counts):
        types = ", ".join(
            f"{name}: {count}"
            for name, count in field_types[field].items()
        )

        present = field_counts[field]
        missing = len(records) - present
        null = null_counts[field]

        report.append(
            f"| {field} | {types} | "
            f"{present} | {missing} | {null} |"
        )

    report.append("")
    report.append("### Record Structures")

    for fields, count in structures.items():
        report.append(
            f"- {count} records: {', '.join(fields)}"
        )

    report.append("")

    if invalid_lines:
        report.append(f"Invalid line numbers: {invalid_lines}")
        report.append("")

    # Display summary
    print(f"\nDataset: {file_path.name}")
    print(f"Total records: {len(records)}")
    print(f"Unique fields: {len(field_counts)}")
    print(f"Invalid records: {len(invalid_lines)}")

    print("\nFields:")

    for field in sorted(field_counts):
        print(f"  - {field}: {dict(field_types[field])}")


# Inspect both datasets separately
for filename in ["dev.jsonl", "train.jsonl"]:
    inspect_dataset(DATA_DIR / filename)

# Save report
output_path = RESULTS_DIR / "01_dataset_structure.md"

output_path.write_text(
    "\n".join(report),
    encoding="utf-8"
)

print(f"\nReport saved: {output_path}")
