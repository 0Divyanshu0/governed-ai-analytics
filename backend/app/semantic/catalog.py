"""Load and validate a customer-authored semantic catalog.

Catalogs are descriptive metadata. They are not database permissions and may
not contain executable SQL; a future query path must enforce access separately.
"""

from __future__ import annotations

import json
from enum import StrEnum
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Identifier = Annotated[
    str,
    StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,62}$", min_length=1),
]
PhysicalName = Annotated[
    str,
    StringConstraints(pattern=r"^[A-Za-z_][A-Za-z0-9_$]{0,62}$", min_length=1),
]


class CatalogModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class DataSource(CatalogModel):
    kind: Literal["postgres"]
    schema: PhysicalName


class Project(CatalogModel):
    id: Identifier
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=1000)


class FieldSensitivity(StrEnum):
    PUBLIC = "public"
    INTERNAL = "internal"
    RESTRICTED = "restricted"


class SemanticField(CatalogModel):
    id: Identifier
    column: PhysicalName
    description: str = Field(min_length=1, max_length=1000)
    data_type: str = Field(min_length=1, max_length=80)
    sensitivity: FieldSensitivity = FieldSensitivity.INTERNAL
    queryable: bool = True

    @model_validator(mode="after")
    def restricted_fields_are_not_queryable(self) -> "SemanticField":
        if self.sensitivity == FieldSensitivity.RESTRICTED and self.queryable:
            raise ValueError("restricted fields must set queryable to false")
        return self


class Entity(CatalogModel):
    id: Identifier
    name: str = Field(min_length=1, max_length=120)
    relation: PhysicalName
    description: str = Field(min_length=1, max_length=1000)
    grain: str = Field(min_length=1, max_length=500)
    fields: list[SemanticField] = Field(min_length=1)

    @model_validator(mode="after")
    def fields_are_unique(self) -> "Entity":
        field_ids = [item.id for item in self.fields]
        columns = [item.column.casefold() for item in self.fields]
        if len(field_ids) != len(set(field_ids)):
            raise ValueError(f"entity {self.id!r} has duplicate field ids")
        if len(columns) != len(set(columns)):
            raise ValueError(f"entity {self.id!r} maps a physical column more than once")
        return self


class Cardinality(StrEnum):
    ONE_TO_ONE = "one_to_one"
    ONE_TO_MANY = "one_to_many"
    MANY_TO_ONE = "many_to_one"
    MANY_TO_MANY = "many_to_many"


class Relationship(CatalogModel):
    id: Identifier
    from_entity: Identifier
    from_field: Identifier
    to_entity: Identifier
    to_field: Identifier
    cardinality: Cardinality
    verified: bool = False
    evidence: str = Field(default="", max_length=1000)
    queryable: bool = False

    @model_validator(mode="after")
    def queryable_relationship_has_evidence(self) -> "Relationship":
        if self.queryable and (not self.verified or not self.evidence):
            raise ValueError("queryable relationships require verification and evidence")
        return self


class Aggregation(StrEnum):
    COUNT = "count"
    COUNT_DISTINCT = "count_distinct"
    SUM = "sum"
    AVG = "avg"
    MIN = "min"
    MAX = "max"


class Metric(CatalogModel):
    id: Identifier
    name: str = Field(min_length=1, max_length=120)
    entity: Identifier
    description: str = Field(min_length=1, max_length=1000)
    aggregation: Aggregation
    field: Identifier | None = None
    grain: str = Field(min_length=1, max_length=500)
    filters: list[str] = Field(default_factory=list, max_length=20)
    status: Literal["approved", "provisional", "retired"] = "provisional"
    queryable: bool = False

    @model_validator(mode="after")
    def aggregation_field_is_consistent(self) -> "Metric":
        if self.queryable and self.status != "approved":
            raise ValueError("only approved metrics can be queryable")
        if self.aggregation == Aggregation.COUNT and self.field is not None:
            raise ValueError("count metrics count entity rows and must omit field")
        if self.aggregation != Aggregation.COUNT and self.field is None:
            raise ValueError(f"{self.aggregation.value} metrics require a field")
        return self


class Domain(CatalogModel):
    id: Identifier
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(min_length=1, max_length=1000)
    entities: list[Identifier] = Field(min_length=1)
    metrics: list[Identifier] = Field(default_factory=list)


class SemanticCatalog(CatalogModel):
    catalog_version: Literal[1]
    project: Project
    data_source: DataSource
    entities: list[Entity] = Field(min_length=1)
    relationships: list[Relationship] = Field(default_factory=list)
    metrics: list[Metric] = Field(default_factory=list)
    domains: list[Domain] = Field(min_length=1)

    @model_validator(mode="after")
    def references_are_valid(self) -> "SemanticCatalog":
        entity_by_id = _unique_index(self.entities, "entity")
        metric_by_id = _unique_index(self.metrics, "metric")
        _unique_index(self.relationships, "relationship")
        _unique_index(self.domains, "domain")

        for entity in self.entities:
            for semantic_field in entity.fields:
                if semantic_field.queryable and semantic_field.sensitivity == FieldSensitivity.RESTRICTED:
                    raise ValueError(f"restricted field {entity.id}.{semantic_field.id} cannot be queryable")

        for relationship in self.relationships:
            source = entity_by_id.get(relationship.from_entity)
            target = entity_by_id.get(relationship.to_entity)
            if source is None or target is None:
                raise ValueError(f"relationship {relationship.id!r} references an unknown entity")
            source_field = _field(source, relationship.from_field)
            target_field = _field(target, relationship.to_field)
            if source_field is None or target_field is None:
                raise ValueError(f"relationship {relationship.id!r} references an unknown field")
            if relationship.queryable and not (source_field.queryable and target_field.queryable):
                raise ValueError(f"queryable relationship {relationship.id!r} uses a non-queryable field")

        for metric in self.metrics:
            entity = entity_by_id.get(metric.entity)
            if entity is None:
                raise ValueError(f"metric {metric.id!r} references an unknown entity")
            if metric.field is not None:
                semantic_field = _field(entity, metric.field)
                if semantic_field is None:
                    raise ValueError(f"metric {metric.id!r} references an unknown field")
                if metric.queryable and not semantic_field.queryable:
                    raise ValueError(f"queryable metric {metric.id!r} uses a non-queryable field")
                if metric.queryable and semantic_field.sensitivity == FieldSensitivity.RESTRICTED:
                    raise ValueError(f"queryable metric {metric.id!r} uses a restricted field")

        for domain in self.domains:
            if len(domain.entities) != len(set(domain.entities)):
                raise ValueError(f"domain {domain.id!r} lists an entity more than once")
            if len(domain.metrics) != len(set(domain.metrics)):
                raise ValueError(f"domain {domain.id!r} lists a metric more than once")
            if any(entity_id not in entity_by_id for entity_id in domain.entities):
                raise ValueError(f"domain {domain.id!r} references an unknown entity")
            if any(metric_id not in metric_by_id for metric_id in domain.metrics):
                raise ValueError(f"domain {domain.id!r} references an unknown metric")
            if any(metric_by_id[metric_id].entity not in domain.entities for metric_id in domain.metrics):
                raise ValueError(f"domain {domain.id!r} includes a metric without its entity")

        return self


def _unique_index(items: list[CatalogModel], label: str) -> dict[str, CatalogModel]:
    indexed = {getattr(item, "id"): item for item in items}
    if len(indexed) != len(items):
        raise ValueError(f"catalog contains duplicate {label} ids")
    return indexed


def _field(entity: Entity, field_id: str) -> SemanticField | None:
    return next((item for item in entity.fields if item.id == field_id), None)


def load_catalog(path: str | Path) -> SemanticCatalog:
    """Read JSON from *path* and return a validated semantic catalog."""
    catalog_path = Path(path)
    try:
        raw = json.loads(catalog_path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ValueError(f"cannot read catalog file {catalog_path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON in {catalog_path}: {exc}") from exc
    return SemanticCatalog.model_validate(raw)


def validate_catalog_file(path: str | Path) -> str:
    """Validate a catalog file and return a concise success summary."""
    catalog = load_catalog(path)
    return (
        f"Valid catalog for {catalog.project.name}: "
        f"{len(catalog.entities)} entities, {len(catalog.relationships)} relationships, "
        f"{len(catalog.metrics)} metrics, {len(catalog.domains)} domains."
    )

