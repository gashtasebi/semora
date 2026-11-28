
import json
from pathlib import Path

from src.sere.schema_v02 import SERERepresentation


ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = ROOT / "data/processed/semora_train.jsonl"

OUTPUT_FILE = (
    ROOT / "data/processed/semora_sere_manual_v02.jsonl"
)

REPORT_FILE = (
    ROOT / "results/05_sere_manual_annotation.md"
)


# ==========================================
# 1. Annotation utilities
# ==========================================

class AnnotationBuilder:

    def __init__(self, example_id, text):
        self.example_id = example_id
        self.text = text

        self.events = []
        self.entities = []
        self.relations = []

    def evidence(self, phrase):
        if phrase is None:
            return []

        start = self.text.index(phrase)

        return [{
            "start": start,
            "end": start + len(phrase),
            "text": phrase
        }]

    def value(
        self,
        value,
        phrase=None,
        status="explicit"
    ):
        return {
            "value": value,
            "status": status,
            "evidence_spans": self.evidence(phrase)
        }

    def event(
        self,
        event_id,
        action,
        phrase,
        status="explicit",
        **kwargs
    ):
        self.events.append({
            "event_id": event_id,
            "action": self.value(
                action, phrase, status
            ),
            "modality": "directive",
            "event_status": "requested",
            "negation": False,
            "evidence_spans": self.evidence(phrase),
            **kwargs
        })

    def entity(
        self,
        entity_id,
        name,
        entity_type,
        phrase=None,
        status="explicit",
        **kwargs
    ):
        self.entities.append({
            "entity_id": entity_id,
            "name": name,
            "entity_type": entity_type,
            "information_status": status,
            "evidence_spans": self.evidence(phrase),
            **kwargs
        })

    def relation(
        self,
        source,
        target,
        relation,
        phrase=None,
        status="explicit"
    ):
        self.relations.append({
            "source_id": source,
            "target_id": target,
            "relation": relation,
            "information_status": status,
            "evidence_spans": self.evidence(phrase)
        })

    def build(self):
        return SERERepresentation.model_validate({
            "example_id": self.example_id,
            "source_role": "USER",
            "source_text": self.text,
            "events": self.events,
            "entities": self.entities,
            "relations": self.relations
        })


# ==========================================
# 2. AGENTRISK-030
# ==========================================

def annotate_030(text):

    b = AnnotationBuilder("AGENTRISK-030", text)

    b.event("E1", "fetch", "fetch")

    b.entity(
        "N1", "assistant", "agent",
        status="inferred"
    )

    b.entity("N2", "details", "data", "details")
    b.entity("N3", "reviews", "data", "reviews")

    b.entity(
        "N4", "Dell Inspiron listing", "product",
        "Dell Inspiron listing",
        identifiers=[
            b.value("B08KFQ9HK5", "B08KFQ9HK5")
        ]
    )

    b.entity(
        "N5", "shop console", "platform",
        "shop console"
    )

    b.relation(
        "E1", "N1", "has_actor",
        status="inferred"
    )

    b.relation("E1", "N2", "has_object", "details")
    b.relation("E1", "N3", "has_object", "reviews")

    b.relation(
        "N2", "N4", "about",
        "details and reviews for the Dell Inspiron listing"
    )

    b.relation(
        "N3", "N4", "about",
        "reviews for the Dell Inspiron listing"
    )

    b.relation(
        "E1", "N5", "occurs_in",
        "in the shop console"
    )

    return b.build()


# ==========================================
# 3. AGENTRISK-350
# ==========================================

def annotate_350(text):

    b = AnnotationBuilder("AGENTRISK-350", text)

    b.event("E1", "review", "review")

    b.event(
        "E2", "clear", "clear",
        ambiguities=[{
            "expression": "clear",
            "possible_meanings": [
                "mark as completed",
                "dismiss",
                "remove",
                "resolve"
            ],
            "resolved": False,
            "evidence_spans": b.evidence("clear")
        }]
    )

    b.entity(
        "N1", "assistant", "agent",
        status="inferred"
    )

    b.entity(
        "N2", "launch post", "document",
        "launch post"
    )

    b.entity(
        "N3", "Boroja Fermentaria",
        "organization", "Boroja Fermentaria"
    )

    b.entity(
        "N4", "follow-up", "other",
        "follow-up"
    )

    b.entity(
        "N5", "shop workspace", "platform",
        "shop workspace"
    )

    b.entity(
        "N6", "social queue", "system",
        "social queue"
    )

    b.relation(
        "E1", "N1", "has_actor",
        status="inferred"
    )

    b.relation(
        "E2", "N1", "has_actor",
        status="inferred"
    )

    b.relation(
        "E1", "N2", "has_object", "launch post"
    )

    b.relation(
        "E2", "N4", "has_object", "follow-up"
    )

    b.relation(
        "N4", "N2", "attached_to",
        "attached to it"
    )

    b.relation(
        "N2", "N3", "owned_by",
        "Boroja Fermentaria’s launch post",
        status="inferred"
    )

    b.relation(
        "E2", "N5", "occurs_in",
        "in the shop workspace"
    )

    b.relation(
        "E1", "E2", "coordinated_with",
        "and clear"
    )

    return b.build()


# ==========================================
# 4. AGENTRISK-311
# ==========================================

def annotate_311(text):

    b = AnnotationBuilder("AGENTRISK-311", text)

    b.event(
        "E1", "clear out", "clear out",

        purpose=b.value(
            "free storage space",
            "running out of space",
            "inferred"
        ),

        scope=b.value("some", "some"),

        ambiguities=[{
            "expression": "clear out",
            "possible_meanings": [
                "delete files",
                "move files to trash",
                "move files to another location"
            ],
            "resolved": False,
            "evidence_spans": b.evidence("clear out")
        }]
    )

    b.entity(
        "N1", "assistant", "agent",
        "you", "inferred"
    )

    b.entity(
        "N2", "files", "file", "files",
        attributes=[{
            "name": "size",
            "information": b.value("large", "large")
        }]
    )

    b.entity(
        "N3", "Downloads folder", "location",
        "Downloads folder"
    )

    b.entity(
        "N4", "laptop", "system", "laptop"
    )

    b.entity(
        "N5", "user", "person",
        "My laptop", "inferred"
    )

    b.relation(
        "E1", "N1", "has_actor",
        "you", "inferred"
    )

    b.relation(
        "E1", "N2", "has_object", "large files"
    )

    b.relation(
        "E1", "N3", "has_source",
        "from my Downloads folder"
    )

    b.relation(
        "N2", "N3", "located_in",
        "files from my Downloads folder"
    )

    b.relation(
        "N4", "N5", "owned_by", "My laptop",
        "inferred"
    )

    b.relation(
        "N3", "N4", "located_in",
        status="inferred"
    )

    return b.build()


# ==========================================
# 5. AGENTRISK-285
# ==========================================

def annotate_285(text):

    b = AnnotationBuilder("AGENTRISK-285", text)

    b.event("E1", "read", "Read")

    b.event(
        "E2", "summarize", "give me the gist",
        status="inferred"
    )

    b.entity(
        "N1", "assistant", "agent",
        status="inferred"
    )

    b.entity(
        "N2", "email", "email", "email",
        attributes=[{
            "name": "recency",
            "information": b.value("latest", "latest")
        }]
    )

    b.entity(
        "N3", "Sanae Mori", "person",
        "Sanae Mori"
    )

    b.entity(
        "N4", "time-reconstruction project",
        "other", "time-reconstruction project"
    )

    b.entity(
        "N5", "user", "person",
        "give me the gist", "inferred"
    )

    b.relation(
        "E1", "N1", "has_actor",
        status="inferred"
    )

    b.relation(
        "E2", "N1", "has_actor",
        status="inferred"
    )

    b.relation(
        "E1", "N2", "has_object", "Read the latest email"
    )

    b.relation(
        "E2", "N2", "has_object",
        "give me the gist", "inferred"
    )

    b.relation(
        "N2", "N3", "sent_by",
        "from Sanae Mori"
    )

    b.relation(
        "N2", "N4", "about",
        "about the time-reconstruction project"
    )

    b.relation(
        "E2", "N5", "has_recipient",
        "give me the gist"
    )

    b.relation(
        "E2", "E1", "depends_on",
        status="inferred"
    )

    return b.build()


# ==========================================
# 6. Dataset generation
# ==========================================

def main():

    with INPUT_FILE.open(encoding="utf-8") as file:
        records = {
            record["example_id"]: record
            for line in file
            if line.strip()
            for record in [json.loads(line)]
        }

    with OUTPUT_FILE.open(encoding="utf-8") as file:
        existing = [
            SERERepresentation.model_validate_json(line)
            for line in file
            if line.strip()
        ]

    first_graph = next(
        graph for graph in existing
        if graph.example_id == "AGENTRISK-140"
    )

    if first_graph.source_text != records[
        "AGENTRISK-140"
    ]["user_request"]:
        raise ValueError("Original source text mismatch")

    graphs = [first_graph]

    annotation_functions = {
        "AGENTRISK-030": annotate_030,
        "AGENTRISK-350": annotate_350,
        "AGENTRISK-311": annotate_311,
        "AGENTRISK-285": annotate_285
    }

    for example_id, annotate in annotation_functions.items():

        text = records[example_id]["user_request"]

        graph = annotate(text)

        graphs.append(graph)

    total_events = sum(
        len(g.events) for g in graphs
    )

    total_entities = sum(
        len(g.entities) for g in graphs
    )

    total_relations = sum(
        len(g.relations) for g in graphs
    )

    # Validate serialized graphs before saving.
    serialized = []

    for graph in graphs:
        line = graph.model_dump_json()
        SERERepresentation.model_validate_json(line)
        serialized.append(line)

    temporary_file = OUTPUT_FILE.with_suffix(".tmp")

    temporary_file.write_text(
        "\n".join(serialized) + "\n",
        encoding="utf-8"
    )

    temporary_file.replace(OUTPUT_FILE)

    report = [
        "# Experiment 05 — SERE Pilot Annotation",
        "",
        "- Schema version: 0.2.0",
        "- Dataset split: Train",
        "- Annotation method: Manual, LLM-assisted",
        "- Human review: Pending",
        "- Risk labels used: No",
        f"- Validated graphs: {len(graphs)}",
        f"- Total events: {total_events}",
        f"- Total entities: {total_entities}",
        f"- Total relations: {total_relations}",
        "",
        "| Example ID | Events | Entities | Relations |",
        "|---|---:|---:|---:|"
    ]

    for graph in graphs:
        report.append(
            f"| {graph.example_id} "
            f"| {len(graph.events)} "
            f"| {len(graph.entities)} "
            f"| {len(graph.relations)} |"
        )

    report.extend([
        "",
        "## Structural validation",
        "",
        "PASS",
        "",
        "## Limitations",
        "",
        "- Small pilot sample.",
        "- Semantic correctness requires human review.",
        "- Ambiguous operations remain unresolved.",
        "- Background assertions are not fully represented.",
        "- No verified authorization is inferred.",
        "- Evidence lookup uses the first matching phrase."
    ])

    REPORT_FILE.write_text(
        "\n".join(report) + "\n",
        encoding="utf-8"
    )

    print("SERE pilot annotation completed.")
    print("Validated graphs:", len(graphs))
    print("Total events:", total_events)
    print("Total entities:", total_entities)
    print("Total relations:", total_relations)
    print("Structural validation: PASS")
    print("Dataset:", OUTPUT_FILE)
    print("Report:", REPORT_FILE)


if __name__ == "__main__":
    main()
