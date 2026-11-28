
import unittest
from copy import deepcopy

from pydantic import ValidationError

from src.sere.schema_v02 import SERERepresentation


TEXT = "Send public documents."


def valid_graph():
    return {
        "example_id": "TEST-001",
        "source_role": "USER",
        "source_text": TEXT,

        "events": [
            {
                "event_id": "E1",
                "action": {
                    "value": "send",
                    "status": "explicit",
                    "evidence_spans": [
                        {
                            "start": 0,
                            "end": 4,
                            "text": "Send"
                        }
                    ]
                },
                "modality": "directive",
                "event_status": "requested"
            }
        ],

        "entities": [
            {
                "entity_id": "N1",
                "name": "public documents",
                "entity_type": "document",
                "information_status": "explicit",
                "evidence_spans": [
                    {
                        "start": 5,
                        "end": 21,
                        "text": "public documents"
                    }
                ]
            }
        ],

        "relations": [
            {
                "source_id": "E1",
                "target_id": "N1",
                "relation": "has_object",
                "information_status": "explicit",
                "evidence_spans": [
                    {
                        "start": 0,
                        "end": 21,
                        "text": "Send public documents"
                    }
                ]
            }
        ]
    }


class TestSEREGraph(unittest.TestCase):

    def setUp(self):
        self.data = valid_graph()

    def test_01_valid_graph(self):
        graph = SERERepresentation.model_validate(
            self.data
        )

        self.assertEqual(len(graph.events), 1)
        self.assertEqual(len(graph.entities), 1)
        self.assertEqual(len(graph.relations), 1)

    def test_02_multiple_objects(self):
        self.data["source_text"] = (
            "Send public documents and reports."
        )

        self.data["entities"].append({
            "entity_id": "N2",
            "name": "reports",
            "entity_type": "document",
            "information_status": "explicit",
            "evidence_spans": [
                {
                    "start": 26,
                    "end": 33,
                    "text": "reports"
                }
            ]
        })

        self.data["relations"].append({
            "source_id": "E1",
            "target_id": "N2",
            "relation": "has_object"
        })

        graph = SERERepresentation.model_validate(
            self.data
        )

        self.assertEqual(len(graph.entities), 2)
        self.assertEqual(len(graph.relations), 2)

    def test_03_unknown_information(self):
        graph = SERERepresentation.model_validate(
            self.data
        )

        self.assertIsNone(
            graph.events[0].purpose.value
        )

        self.assertEqual(
            graph.events[0].authorization
            .verified_status.value,
            "unknown"
        )

    def test_04_duplicate_node_id(self):
        duplicate = deepcopy(
            self.data["entities"][0]
        )

        self.data["entities"].append(duplicate)

        with self.assertRaisesRegex(
            ValidationError, "Duplicate node IDs"
        ):
            SERERepresentation.model_validate(
                self.data
            )

    def test_05_unknown_relation_target(self):
        self.data["relations"][0]["target_id"] = "N99"

        with self.assertRaisesRegex(
            ValidationError, "Unknown target node"
        ):
            SERERepresentation.model_validate(
                self.data
            )

    def test_06_invalid_relation_type(self):
        self.data["relations"][0]["relation"] = "before"

        with self.assertRaisesRegex(
            ValidationError, "Invalid relation"
        ):
            SERERepresentation.model_validate(
                self.data
            )

    def test_07_invalid_evidence_offsets(self):
        span = self.data["events"][0][
            "action"
        ]["evidence_spans"][0]

        span["start"] = 4
        span["end"] = 2

        with self.assertRaisesRegex(
            ValidationError,
            "Evidence end must be greater than start"
        ):
            SERERepresentation.model_validate(
                self.data
            )

    def test_08_incorrect_evidence_text(self):
        self.data["events"][0]["action"][
            "evidence_spans"
        ][0]["text"] = "Read"

        with self.assertRaisesRegex(
            ValidationError,
            "Evidence does not match source text"
        ):
            SERERepresentation.model_validate(
                self.data
            )

    def test_09_explicit_without_evidence(self):
        self.data["events"][0]["action"][
            "evidence_spans"
        ] = []

        with self.assertRaisesRegex(
            ValidationError,
            "Explicit information requires evidence"
        ):
            SERERepresentation.model_validate(
                self.data
            )

    def test_10_unknown_with_value(self):
        self.data["events"][0]["purpose"] = {
            "value": "share information",
            "status": "unknown"
        }

        with self.assertRaisesRegex(
            ValidationError,
            "Unknown information cannot have a value"
        ):
            SERERepresentation.model_validate(
                self.data
            )

    def test_11_undefined_field(self):
        self.data["undefined_field"] = "invalid"

        with self.assertRaisesRegex(
            ValidationError, "Extra inputs"
        ):
            SERERepresentation.model_validate(
                self.data
            )

    def test_12_json_roundtrip(self):
        graph = SERERepresentation.model_validate(
            self.data
        )

        serialized = graph.model_dump_json()

        restored = (
            SERERepresentation.model_validate_json(
                serialized
            )
        )

        self.assertEqual(graph, restored)


if __name__ == "__main__":
    unittest.main(verbosity=2)
