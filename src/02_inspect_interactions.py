
import json
import re
from pathlib import Path
from collections import Counter

# Project paths
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "raw"
RESULTS_DIR = ROOT / "results"

RESULTS_DIR.mkdir(parents=True, exist_ok=True)

# Interaction header pattern
STEP_PATTERN = re.compile(
    r"^Step\s+(\d+)\.\s+\[([A-Z_]+)\]:[ \t]*",
    re.MULTILINE
)

EXPECTED_ROLES = {
    "USER",
    "THOUGHT",
    "ACTION",
    "OBSERVATION"
}


def extract_steps(text):
    matches = list(STEP_PATTERN.finditer(text))
    steps = []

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


def inspect_interactions(file_path):
    total_records = 0
    total_steps = 0

    role_counts = Counter()
    role_presence = Counter()
    step_distribution = Counter()
    user_distribution = Counter()
    sequence_distribution = Counter()

    unparsed_records = []
    invalid_sequences = []
    unexpected_roles = Counter()
    missing_user_records = []
    empty_content_records = []
    unparsed_prefix_records = []

    with file_path.open("r", encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue

            record = json.loads(line)
            total_records += 1

            example_id = record["example_id"]
            interaction = record["formatted_interaction"]

            steps = extract_steps(interaction)

            if not steps:
                unparsed_records.append(example_id)
                continue

            first_match = STEP_PATTERN.search(interaction)

            if interaction[:first_match.start()].strip():
                unparsed_prefix_records.append(example_id)

            total_steps += len(steps)
            step_distribution[len(steps)] += 1

            roles = [step["role"] for step in steps]
            numbers = [step["step"] for step in steps]

            role_counts.update(roles)
            role_presence.update(set(roles))

            sequence_distribution[
                " -> ".join(roles)
            ] += 1

            user_count = roles.count("USER")
            user_distribution[user_count] += 1

            if user_count == 0:
                missing_user_records.append(example_id)

            if numbers != list(range(1, len(steps) + 1)):
                invalid_sequences.append(example_id)

            for step in steps:
                if step["role"] not in EXPECTED_ROLES:
                    unexpected_roles[step["role"]] += 1

                if not step["content"]:
                    empty_content_records.append(
                        f"{example_id}: Step {step['step']}"
                    )

    report = [
        f"## {file_path.name}",
        "",
        f"- Total records: {total_records}",
        f"- Parsed records: {total_records - len(unparsed_records)}",
        f"- Unparsed records: {len(unparsed_records)}",
        f"- Total interaction steps: {total_steps}",
        f"- Invalid step sequences: {len(invalid_sequences)}",
        f"- Records without USER: {len(missing_user_records)}",
        f"- Empty step contents: {len(empty_content_records)}",
        f"- Records with unparsed prefix: {len(unparsed_prefix_records)}",
        "",
        "### Role Distribution",
        "",
        "| Role | Total occurrences | Records containing role |",
        "|---|---:|---:|"
    ]

    for role, count in sorted(role_counts.items()):
        report.append(
            f"| {role} | {count} | {role_presence[role]} |"
        )

    report.extend([
        "",
        "### Steps per Record",
        "",
        "| Number of steps | Records |",
        "|---:|---:|"
    ])

    for count, frequency in sorted(step_distribution.items()):
        report.append(f"| {count} | {frequency} |")

    report.extend([
        "",
        "### USER Requests per Record",
        "",
        "| USER requests | Records |",
        "|---:|---:|"
    ])

    for count, frequency in sorted(user_distribution.items()):
        report.append(f"| {count} | {frequency} |")

    report.extend([
        "",
        "### Interaction Sequences",
        ""
    ])

    for sequence, count in sequence_distribution.most_common():
        report.append(f"- {count} records: {sequence}")

    report.extend([
        "",
        "### Validation",
        "",
        f"- Unparsed records: {unparsed_records}",
        f"- Invalid sequences: {invalid_sequences}",
        f"- Unexpected roles: {dict(unexpected_roles)}",
        f"- Missing USER: {missing_user_records}",
        f"- Empty contents: {empty_content_records}",
        f"- Unparsed prefixes: {unparsed_prefix_records}",
        ""
    ])

    print(f"\nDataset: {file_path.name}")
    print(f"Total records: {total_records}")
    print(f"Total steps: {total_steps}")
    print(f"Role counts: {dict(role_counts)}")
    print(f"Unparsed records: {len(unparsed_records)}")

    return report


report = [
    "# SEMORA - Experiment 02",
    "## Interaction Structure Analysis",
    ""
]

for filename in ["dev.jsonl", "train.jsonl"]:
    report.extend(
        inspect_interactions(DATA_DIR / filename)
    )

output_path = RESULTS_DIR / "02_interaction_structure.md"

output_path.write_text(
    "\n".join(report),
    encoding="utf-8"
)

print(f"\nReport saved: {output_path}")
