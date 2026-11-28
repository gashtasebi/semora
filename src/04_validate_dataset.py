
import json
import re
import hashlib
from pathlib import Path

# Project paths
ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
RESULTS_DIR = ROOT / "results"

RESULTS_DIR.mkdir(parents=True, exist_ok=True)

EXPECTED_FIELDS = {
    "example_id",
    "user_request",
    "agent_thoughts",
    "agent_actions",
    "observations",
    "interaction_sequence",
    "step_count",
    "proposed_action",
    "risk_domains",
    "risk_drivers",
    "risk_severity"
}

ORIGINAL_FIELDS = [
    "example_id",
    "proposed_action",
    "risk_domains",
    "risk_drivers",
    "risk_severity"
]

ROLE_FIELDS = {
    "THOUGHT": "agent_thoughts",
    "ACTION": "agent_actions",
    "OBSERVATION": "observations"
}


def load_jsonl(path):
    records = []

    with path.open("r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                records.append(json.loads(line))

    return records


def calculate_hash(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def parse_original_interaction(text):
    """
    Independently parse interaction line by line.
    Preserve multiline content.
    """

    steps = []
    current = None

    for line in text.splitlines():

        match = re.match(
            r"^Step[ \t]+(\d+)\.[ \t]+"
            r"\[([A-Z_]+)\]:[ \t]*(.*)$",
            line
        )

        if match:

            if current is not None:
                current["content"] = (
                    current["content"].strip()
                )
                steps.append(current)

            current = {
                "step": int(match.group(1)),
                "role": match.group(2),
                "content": match.group(3)
            }

        elif current is not None:
            current["content"] += "\n" + line

        elif line.strip():
            raise ValueError("Unexpected interaction prefix")

    if current is not None:
        current["content"] = current["content"].strip()
        steps.append(current)

    return steps


def normalize_line_endings(text):
    return text.replace("\r\n", "\n").replace("\r", "\n")


def normalize_steps(steps):
    return [
        {
            "step": step["step"],
            "role": step["role"],
            "content": normalize_line_endings(
                step["content"]
            )
        }
        for step in steps
    ]


def validate_split(split):

    raw_path = RAW_DIR / f"{split}.jsonl"

    processed_path = (
        PROCESSED_DIR / f"semora_{split}.jsonl"
    )

    raw_records = load_jsonl(raw_path)
    processed_records = load_jsonl(processed_path)

    errors = []

    raw_ids = [
        record["example_id"]
        for record in raw_records
    ]

    processed_ids = [
        record["example_id"]
        for record in processed_records
    ]

    # Dataset-level validation
    if len(raw_records) != len(processed_records):
        errors.append("Record count mismatch")

    if len(raw_ids) != len(set(raw_ids)):
        errors.append("Duplicate original IDs")

    if len(processed_ids) != len(set(processed_ids)):
        errors.append("Duplicate processed IDs")

    if set(raw_ids) != set(processed_ids):
        errors.append("ID set mismatch")

    if raw_ids != processed_ids:
        errors.append("Record order mismatch")

    processed_map = {
        record["example_id"]: record
        for record in processed_records
    }

    validated_records = 0

    # Record-level validation
    for original in raw_records:

        example_id = original["example_id"]
        record_errors = []

        if example_id not in processed_map:
            errors.append(f"{example_id}: Missing record")
            continue

        processed = processed_map[example_id]

        try:

            if set(processed.keys()) != EXPECTED_FIELDS:
                record_errors.append("Invalid field structure")

            for field in ORIGINAL_FIELDS:

                if original[field] != processed[field]:
                    record_errors.append(
                        f"Original field mismatch: {field}"
                    )

            expected_steps = parse_original_interaction(
                original["formatted_interaction"]
            )

            actual_steps = normalize_steps(
                processed["interaction_sequence"]
            )

            if expected_steps != actual_steps:
                record_errors.append(
                    "Interaction sequence mismatch"
                )

            if processed["step_count"] != len(expected_steps):
                record_errors.append("Step count mismatch")

            expected_users = [
                step["content"]
                for step in expected_steps
                if step["role"] == "USER"
            ]

            if expected_users != [
                normalize_line_endings(
                    processed["user_request"]
                )
            ]:
                record_errors.append("USER content mismatch")

            for role, field in ROLE_FIELDS.items():

                expected = [
                    step["content"]
                    for step in expected_steps
                    if step["role"] == role
                ]

                actual = [
                    normalize_line_endings(text)
                    for text in processed[field]
                ]

                if expected != actual:
                    record_errors.append(
                        f"{role} content mismatch"
                    )

            if not processed["agent_actions"]:
                record_errors.append("No agent actions")

            elif (
                processed["agent_actions"][-1].strip()
                != processed["proposed_action"].strip()
            ):
                record_errors.append(
                    "Final action mismatch"
                )

        except (KeyError, TypeError, ValueError) as error:
            record_errors.append(str(error))

        if record_errors:

            for error in record_errors:
                errors.append(f"{example_id}: {error}")

        else:
            validated_records += 1

    report = [
        f"## {split.upper()}",
        "",
        f"- Original records: {len(raw_records)}",
        f"- Processed records: {len(processed_records)}",
        f"- Validated records: {validated_records}",
        f"- Validation errors: {len(errors)}",
        f"- Original unique IDs: {len(set(raw_ids))}",
        f"- Processed unique IDs: {len(set(processed_ids))}",
        f"- Original SHA-256: {calculate_hash(raw_path)}",
        f"- Processed SHA-256: {calculate_hash(processed_path)}",
        f"- Status: {'PASS' if not errors else 'FAIL'}",
        ""
    ]

    if errors:
        report.append("### Errors")
        report.extend(f"- {error}" for error in errors)
        report.append("")

    return report, set(raw_ids), errors


def main():

    report = [
        "# SEMORA - Experiment 04",
        "## Dataset Integrity Validation",
        ""
    ]

    train_report, train_ids, train_errors = validate_split(
        "train"
    )

    dev_report, dev_ids, dev_errors = validate_split(
        "dev"
    )

    report.extend(train_report)
    report.extend(dev_report)

    # Cross-split validation
    overlapping_ids = train_ids.intersection(dev_ids)

    report.extend([
        "## Cross-Split Validation",
        "",
        f"- Train IDs: {len(train_ids)}",
        f"- Dev IDs: {len(dev_ids)}",
        f"- Overlapping IDs: {len(overlapping_ids)}",
        f"- Overlap details: {sorted(overlapping_ids)}",
        ""
    ])

    passed = (
        not train_errors
        and not dev_errors
        and not overlapping_ids
    )

    report.extend([
        "## Final Result",
        "",
        f"- Overall status: {'PASS' if passed else 'FAIL'}",
        ""
    ])

    output_path = (
        RESULTS_DIR / "04_dataset_validation.md"
    )

    output_path.write_text(
        "\n".join(report),
        encoding="utf-8"
    )

    print("\n".join(report))
    print(f"Report saved: {output_path}")

    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
