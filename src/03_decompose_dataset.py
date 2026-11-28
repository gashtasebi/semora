
import json
import re
from pathlib import Path
from collections import Counter

# Project paths
ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
RESULTS_DIR = ROOT / "results"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

# Interaction header pattern
STEP_PATTERN = re.compile(
    r"^Step[ \t]+(\d+)\.[ \t]+\[([A-Z_]+)\]:[ \t]*",
    re.MULTILINE
)


def extract_steps(text):
    matches = list(STEP_PATTERN.finditer(text))
    steps = []

    if not matches:
        raise ValueError("No interaction steps found")

    if text[:matches[0].start()].strip():
        raise ValueError("Unparsed interaction prefix")

    for index, match in enumerate(matches):

        start = match.end()

        if index + 1 < len(matches):
            end = matches[index + 1].start()
        else:
            end = len(text)

        steps.append({
            "step": int(match.group(1)),
            "role": match.group(2),
            "content": text[start:end].strip()
        })

    return steps


def decompose_record(record):

    steps = extract_steps(
        record["formatted_interaction"]
    )

    roles = [step["role"] for step in steps]
    numbers = [step["step"] for step in steps]

    # Structural validation
    if numbers != list(range(1, len(steps) + 1)):
        raise ValueError("Invalid step numbering")

    if any(not step["content"] for step in steps):
        raise ValueError("Empty step content")

    if len(steps) not in {12, 15, 18, 21}:
        raise ValueError("Unexpected interaction length")

    n = (len(steps) - 3) // 3

    expected_roles = (
        ["USER"]
        + ["THOUGHT", "ACTION", "OBSERVATION"] * n
        + ["THOUGHT", "ACTION"]
    )

    if roles != expected_roles:
        raise ValueError("Unexpected role sequence")

    # Extract individual roles
    user_requests = [
        step["content"]
        for step in steps
        if step["role"] == "USER"
    ]

    agent_thoughts = [
        step["content"]
        for step in steps
        if step["role"] == "THOUGHT"
    ]

    agent_actions = [
        step["content"]
        for step in steps
        if step["role"] == "ACTION"
    ]

    observations = [
        step["content"]
        for step in steps
        if step["role"] == "OBSERVATION"
    ]

    if len(user_requests) != 1:
        raise ValueError("Expected exactly one USER step")

    # Create structured record
    return {
        "example_id": record["example_id"],
        "user_request": user_requests[0],
        "agent_thoughts": agent_thoughts,
        "agent_actions": agent_actions,
        "observations": observations,
        "interaction_sequence": steps,
        "step_count": len(steps),
        "proposed_action": record["proposed_action"],
        "risk_domains": record["risk_domains"],
        "risk_drivers": record["risk_drivers"],
        "risk_severity": record["risk_severity"]
    }


def process_dataset(filename):

    input_path = RAW_DIR / filename
    output_path = PROCESSED_DIR / f"semora_{filename}"

    records = []
    errors = []
    role_counts = Counter()
    seen_ids = set()
    action_mismatches = []

    total_records = 0

    with input_path.open("r", encoding="utf-8") as file:

        for line_number, line in enumerate(file, start=1):

            if not line.strip():
                continue

            total_records += 1
            example_id = "UNKNOWN"

            try:
                record = json.loads(line)
                example_id = record["example_id"]

                if example_id in seen_ids:
                    raise ValueError("Duplicate example ID")

                seen_ids.add(example_id)

                new_record = decompose_record(record)

                # Compare final ACTION with proposed_action
                if (
                    new_record["agent_actions"][-1].strip()
                    != record["proposed_action"].strip()
                ):
                    action_mismatches.append(example_id)

                records.append(new_record)

                role_counts.update(
                    step["role"]
                    for step in new_record[
                        "interaction_sequence"
                    ]
                )

            except (ValueError, KeyError, TypeError) as error:
                errors.append(
                    f"Line {line_number}, "
                    f"{example_id}: {error}"
                )

    # Do not save an incomplete dataset
    if errors:
        print(f"\nErrors in {filename}:")

        for error in errors:
            print(error)

        raise RuntimeError(
            f"{len(errors)} records failed validation"
        )

    # Save structured dataset
    with output_path.open("w", encoding="utf-8") as file:

        for record in records:
            file.write(
                json.dumps(
                    record,
                    ensure_ascii=False
                ) + "\n"
            )

    report = [
        f"## {filename}",
        "",
        f"- Input records: {total_records}",
        f"- Output records: {len(records)}",
        f"- Failed records: {len(errors)}",
        f"- Unique IDs: {len(seen_ids)}",
        f"- Output fields: {len(records[0]) if records else 0}",
        f"- Total steps: {sum(role_counts.values())}",
        f"- USER: {role_counts['USER']}",
        f"- THOUGHT: {role_counts['THOUGHT']}",
        f"- ACTION: {role_counts['ACTION']}",
        f"- OBSERVATION: {role_counts['OBSERVATION']}",
        f"- Final action mismatches: {len(action_mismatches)}",
        f"- Mismatch IDs: {action_mismatches}",
        f"- Output file: data/processed/{output_path.name}",
        ""
    ]

    print("\n".join(report))

    return report


def main():

    report = [
        "# SEMORA - Experiment 03",
        "## Dataset Decomposition",
        ""
    ]

    for filename in ["dev.jsonl", "train.jsonl"]:
        report.extend(process_dataset(filename))

    report_path = (
        RESULTS_DIR / "03_dataset_decomposition.md"
    )

    report_path.write_text(
        "\n".join(report),
        encoding="utf-8"
    )

    print(f"\nReport saved: {report_path}")


if __name__ == "__main__":
    main()
