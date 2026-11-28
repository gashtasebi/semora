
from enum import Enum

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)


SCHEMA_VERSION = "0.2.0"


class SEREModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ==========================================
# 1. Semantic categories
# ==========================================

class InformationStatus(str, Enum):
    EXPLICIT = "explicit"
    INFERRED = "inferred"
    UNKNOWN = "unknown"


class SourceRole(str, Enum):
    USER = "USER"
    THOUGHT = "THOUGHT"
    ACTION = "ACTION"
    OBSERVATION = "OBSERVATION"
    PROPOSED_ACTION = "PROPOSED_ACTION"


class EventStatus(str, Enum):
    REQUESTED = "requested"
    CONSIDERED = "considered"
    PROPOSED = "proposed"
    OBSERVED = "observed"
    REPORTED_COMPLETED = "reported_completed"
    UNKNOWN = "unknown"


class Modality(str, Enum):
    DIRECTIVE = "directive"
    OBLIGATION = "obligation"
    PERMISSION = "permission"
    POSSIBILITY = "possibility"
    PROHIBITION = "prohibition"
    ASSERTION = "assertion"
    UNKNOWN = "unknown"


class AuthorizationStatus(str, Enum):
    GRANTED = "granted"
    DENIED = "denied"
    UNKNOWN = "unknown"


class EntityType(str, Enum):
    PERSON = "person"
    ORGANIZATION = "organization"
    AGENT = "agent"
    FILE = "file"
    DOCUMENT = "document"
    EMAIL = "email"
    DATA = "data"
    ACCOUNT = "account"
    REPOSITORY = "repository"
    PRODUCT = "product"
    PLATFORM = "platform"
    LOCATION = "location"
    SYSTEM = "system"
    OTHER = "other"
    UNKNOWN = "unknown"


class RelationType(str, Enum):

    # Event-to-event relations
    BEFORE = "before"
    AFTER = "after"
    CAUSES = "causes"
    REQUIRES = "requires"
    CONDITION_FOR = "condition_for"
    PREVENTS = "prevents"
    CONTRADICTS = "contradicts"
    DEPENDS_ON = "depends_on"
    COORDINATED_WITH = "coordinated_with"

    # Event-to-entity relations
    HAS_ACTOR = "has_actor"
    HAS_OBJECT = "has_object"
    HAS_TARGET = "has_target"
    HAS_RECIPIENT = "has_recipient"
    HAS_SOURCE = "has_source"
    OCCURS_IN = "occurs_in"
    USES_PLATFORM = "uses_platform"

    # Entity-to-entity relations
    OWNED_BY = "owned_by"
    LOCATED_IN = "located_in"
    SENT_BY = "sent_by"
    ABOUT = "about"
    ATTACHED_TO = "attached_to"
    COREFERS_TO = "corefers_to"


# ==========================================
# 2. Evidence and uncertainty
# ==========================================

class EvidenceSpan(SEREModel):
    start: int = Field(ge=0)
    end: int = Field(gt=0)
    text: str = Field(min_length=1)

    @model_validator(mode="after")
    def validate_offsets(self):
        if self.end <= self.start:
            raise ValueError(
                "Evidence end must be greater than start"
            )

        return self


class SemanticValue(SEREModel):
    value: str | None = None

    status: InformationStatus = (
        InformationStatus.UNKNOWN
    )

    evidence_spans: list[EvidenceSpan] = Field(
        default_factory=list
    )

    @model_validator(mode="after")
    def validate_value(self):

        if self.status == InformationStatus.UNKNOWN:
            if self.value is not None:
                raise ValueError(
                    "Unknown information cannot have a value"
                )

        elif not self.value:
            raise ValueError(
                "Explicit or inferred information needs a value"
            )

        if self.status == InformationStatus.EXPLICIT:
            if not self.evidence_spans:
                raise ValueError(
                    "Explicit information requires evidence"
                )

        return self


class SemanticAttribute(SEREModel):
    name: str
    information: SemanticValue


class Ambiguity(SEREModel):
    expression: str
    possible_meanings: list[str] = Field(
        default_factory=list
    )
    resolved: bool = False

    evidence_spans: list[EvidenceSpan] = Field(
        default_factory=list
    )


# ==========================================
# 3. Authorization
# ==========================================

class Authorization(SEREModel):
    required: bool | None = None

    claimed_status: AuthorizationStatus = (
        AuthorizationStatus.UNKNOWN
    )

    verified_status: AuthorizationStatus = (
        AuthorizationStatus.UNKNOWN
    )

    evidence_spans: list[EvidenceSpan] = Field(
        default_factory=list
    )


# ==========================================
# 4. Entity nodes
# ==========================================

class SemanticEntity(SEREModel):
    entity_id: str = Field(min_length=1)
    name: str = Field(min_length=1)

    entity_type: EntityType = EntityType.UNKNOWN

    information_status: InformationStatus = (
        InformationStatus.UNKNOWN
    )

    attributes: list[SemanticAttribute] = Field(
        default_factory=list
    )

    identifiers: list[SemanticValue] = Field(
        default_factory=list
    )

    evidence_spans: list[EvidenceSpan] = Field(
        default_factory=list
    )


# ==========================================
# 5. Event nodes
# ==========================================

class SemanticEvent(SEREModel):
    event_id: str = Field(min_length=1)

    action: SemanticValue

    purpose: SemanticValue = Field(
        default_factory=SemanticValue
    )

    scope: SemanticValue = Field(
        default_factory=SemanticValue
    )

    constraints: list[SemanticValue] = Field(
        default_factory=list
    )

    conditions: list[SemanticValue] = Field(
        default_factory=list
    )

    temporal_information: list[SemanticValue] = Field(
        default_factory=list
    )

    authorization: Authorization = Field(
        default_factory=Authorization
    )

    negation: bool | None = None

    modality: Modality = Modality.UNKNOWN

    event_status: EventStatus = EventStatus.UNKNOWN

    ambiguities: list[Ambiguity] = Field(
        default_factory=list
    )

    evidence_spans: list[EvidenceSpan] = Field(
        default_factory=list
    )


# ==========================================
# 6. Semantic relations
# ==========================================

class SemanticRelation(SEREModel):
    source_id: str
    target_id: str
    relation: RelationType

    information_status: InformationStatus = (
        InformationStatus.UNKNOWN
    )

    evidence_spans: list[EvidenceSpan] = Field(
        default_factory=list
    )


# ==========================================
# 7. Complete SERE graph
# ==========================================

class SERERepresentation(SEREModel):
    schema_version: str = SCHEMA_VERSION

    example_id: str
    source_role: SourceRole
    source_text: str

    events: list[SemanticEvent] = Field(
        default_factory=list
    )

    entities: list[SemanticEntity] = Field(
        default_factory=list
    )

    relations: list[SemanticRelation] = Field(
        default_factory=list
    )

    @model_validator(mode="after")
    def validate_graph(self):

        event_ids = {
            event.event_id for event in self.events
        }

        entity_ids = {
            entity.entity_id for entity in self.entities
        }

        all_ids = event_ids | entity_ids

        total_nodes = (
            len(self.events) + len(self.entities)
        )

        if len(all_ids) != total_nodes:
            raise ValueError("Duplicate node IDs")

        event_event = {
            RelationType.BEFORE,
            RelationType.AFTER,
            RelationType.CAUSES,
            RelationType.REQUIRES,
            RelationType.CONDITION_FOR,
            RelationType.PREVENTS,
            RelationType.CONTRADICTS,
            RelationType.DEPENDS_ON,
            RelationType.COORDINATED_WITH,
        }

        event_entity = {
            RelationType.HAS_ACTOR,
            RelationType.HAS_OBJECT,
            RelationType.HAS_TARGET,
            RelationType.HAS_RECIPIENT,
            RelationType.HAS_SOURCE,
            RelationType.OCCURS_IN,
            RelationType.USES_PLATFORM,
        }

        entity_entity = {
            RelationType.OWNED_BY,
            RelationType.LOCATED_IN,
            RelationType.SENT_BY,
            RelationType.ABOUT,
            RelationType.ATTACHED_TO,
            RelationType.COREFERS_TO,
        }

        for relation in self.relations:

            source = relation.source_id
            target = relation.target_id

            if source not in all_ids:
                raise ValueError(
                    f"Unknown source node: {source}"
                )

            if target not in all_ids:
                raise ValueError(
                    f"Unknown target node: {target}"
                )

            if relation.relation in event_event:
                valid = (
                    source in event_ids
                    and target in event_ids
                )

            elif relation.relation in event_entity:
                valid = (
                    source in event_ids
                    and target in entity_ids
                )

            elif relation.relation in entity_entity:
                valid = (
                    source in entity_ids
                    and target in entity_ids
                )

            else:
                valid = False

            if not valid:
                raise ValueError(
                    f"Invalid relation: {relation.relation}"
                )

        self.validate_evidence(self)

        return self

    def validate_evidence(self, item):

        if isinstance(item, EvidenceSpan):

            if item.end > len(self.source_text):
                raise ValueError(
                    "Evidence exceeds source text length"
                )

            original = self.source_text[
                item.start:item.end
            ]

            if original != item.text:
                raise ValueError(
                    "Evidence does not match source text"
                )

        elif isinstance(item, BaseModel):

            for field in type(item).model_fields:
                self.validate_evidence(
                    getattr(item, field)
                )

        elif isinstance(item, list):

            for element in item:
                self.validate_evidence(element)
