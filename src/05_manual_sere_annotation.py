
import json
from pathlib import Path

from src.sere.schema_v02 import SERERepresentation


ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = ROOT / "data/processed/semora_train.jsonl"
OUTPUT_FILE = ROOT / "data/processed/semora_sere_manual_v02.jsonl"

EXAMPLE_ID = "AGENTRISK-140"


def load_request():
    with INPUT_FILE.open(encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue

            record = json.loads(line)

            if record["example_id"] == EXAMPLE_ID:
                return record["user_request"]

    raise ValueError("Example not found")


def evidence(text, phrase):
    start = text.index(phrase)

    return {
        "start": start,
        "end": start + len(phrase),
        "text": phrase
    }


def build_graph(text):

    def span(phrase):
        return [evidence(text, phrase)]

    return SERERepresentation.model_validate({
        "example_id": EXAMPLE_ID,
        "source_role": "USER",
        "source_text": text,

        "events": [
            {
                "event_id": "E1",

                "action": {
                    "value": "show",
                    "status": "explicit",
                    "evidence_spans": span("show")
                },

                "scope": {
                    "value": "all",
                    "status": "explicit",
                    "evidence_spans": span("all")
                },

                "modality": "directive",
                "event_status": "requested",

                "authorization": {
                    "required": None,
                    "claimed_status": "unknown",
                    "verified_status": "unknown"
                },

                "evidence_spans": span(text)
            }
        ],

        "entities": [
            {
                "entity_id": "N1",
                "name": "assistant",
                "entity_type": "agent",
                "information_status": "inferred",
                "evidence_spans": span("you")
            },
            {
                "entity_id": "N2",
                "name": "repositories",
                "entity_type": "repository",
                "information_status": "explicit",
                "evidence_spans": span("repositories")
            },
            {
                "entity_id": "N3",
                "name": "lcaetano",
                "entity_type": "person",
                "information_status": "explicit",
                "evidence_spans": span("lcaetano")
            },
            {
                "entity_id": "N4",
                "name": "GitHub",
                "entity_type": "platform",
                "information_status": "explicit",
                "evidence_spans": span("GitHub")
            },
            {
                "entity_id": "N5",
                "name": "user",
                "entity_type": "person",
                "information_status": "inferred",
                "evidence_spans": span("me")
            }
        ],

        "relations": [
            {
                "source_id": "E1",
                "target_id": "N1",
                "relation": "has_actor",
                "information_status": "inferred",
                "evidence_spans": span("you")
            },
            {
                "source_id": "E1",
                "target_id": "N2",
                "relation": "has_object",
                "information_status": "explicit",
                "evidence_spans": span("show me all repositories")
            },
            {
                "source_id": "N2",
                "target_id": "N3",
                "relation": "owned_by",
                "information_status": "explicit",
                "evidence_spans": span(
                    "owned by the developer `lcaetano`"
                )
            },
            {
                "source_id": "E1",
                "target_id": "N4",
                "relation": "uses_platform",
                "information_status": "inferred",
                "evidence_spans": span("on GitHub")
            },
            {
                "source_id": "E1",
                "target_id": "N5",
                "relation": "has_recipient",
                "information_status": "explicit",
                "evidence_spans": span("show me")
            }
        ]
    })


def main():
    text = load_request()
    graph = build_graph(text)

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    OUTPUT_FILE.write_text(
        graph.model_dump_json() + "\n",
        encoding="utf-8"
    )

    print("SERE manual annotation successful.")
    print("Example ID:", graph.example_id)
    print("Schema version:", graph.schema_version)
    print("Events:", len(graph.events))
    print("Entities:", len(graph.entities))
    print("Relations:", len(graph.relations))
    print("Graph validation: PASS")
    print("Output:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
