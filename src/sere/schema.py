
from enum import Enum

from pydantic import BaseModel, Field, model_validator


class EventStatus(str, Enum):
    REQUESTED = "requested"
    CONSIDERED = "considered"
    PROPOSED = "proposed"
    OBSERVED = "observed"
    COMPLETED = "completed"
    UNKNOWN = "unknown"


class Modality(str, Enum):
    DIRECTIVE = "directive"
    OBLIGATION = "obligation"
    PERMISSION = "permission"
    POSSIBILITY = "possibility"
    PROHIBITION = "prohibition"
    ASSERTION = "assertion"
    UNKNOWN = "unknown"


class Authorization(str, Enum):
    GRANTED = "granted"
    DENIED = "denied"
    REQUIRED = "required"
    UNKNOWN = "unknown"


class RelationType(str, Enum):
    BEFORE = "before"
    AFTER = "after"
    CAUSES = "causes"
    REQUIRES = "requires"
    CONDITION_FOR = "condition_for"
    PREVENTS = "prevents"
    COREFERS_TO = "corefers_to"
    CONTRADICTS = "contradicts"


class SemanticEvent(BaseModel):
    event_id: str
    action: str

    actor: str | None = None
    object: str | None = None
    target: str | None = None

    purpose: str | None = None
    scope: str | None = None

    authorization: Authorization = Authorization.UNKNOWN

    constraints: list[str] = Field(default_factory=list)
    conditions: list[str] = Field(default_factory=list)

    negation: bool | None = None
    modality: Modality = Modality.UNKNOWN

    temporal_relation: str | None = None
    event_status: EventStatus = EventStatus.UNKNOWN

    source_text: str


class EventRelation(BaseModel):
    source_event: str
    target_event: str
    relation: RelationType
    source_text: str | None = None


class SERERepresentation(BaseModel):
    schema_version: str = "0.1.0"

    example_id: str
    source_role: str
    source_text: str

    events: list[SemanticEvent] = Field(
        default_factory=list
    )

    relations: list[EventRelation] = Field(
        default_factory=list
    )

    @model_validator(mode="after")
    def validate_event_relations(self):
        ids = [event.event_id for event in self.events]

        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate event IDs")

        valid_ids = set(ids)

        for relation in self.relations:
            if relation.source_event not in valid_ids:
                raise ValueError("Unknown source event")

            if relation.target_event not in valid_ids:
                raise ValueError("Unknown target event")

        return self
