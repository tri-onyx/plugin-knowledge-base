from __future__ import annotations

from datetime import datetime, timezone
from secrets import token_hex

from pydantic import BaseModel, model_validator


class ExternalSource(BaseModel):
    type: str = "url"
    ref: str
    accessed: datetime | None = None
    snapshot_hash: str | None = None


class NodeFrontmatter(BaseModel):
    id: str
    created: datetime
    last_verified: datetime
    verification_due: datetime
    decay_days: int = 30
    status: str = "valid"
    node_type: str = "leaf"
    supports: list[str] = []
    supported_by: list[str] = []
    external_sources: list[ExternalSource] = []
    tags: list[str] = []
    language: str = "en"
    query_origin: str | None = None

    @model_validator(mode="after")
    def check_node_type_constraints(self) -> NodeFrontmatter:
        if self.node_type == "leaf":
            if self.supported_by:
                raise ValueError("Leaf nodes must not have supported_by references")
            if not self.external_sources:
                raise ValueError("Leaf nodes must have at least one external source")
        elif self.node_type == "synthesis":
            if self.external_sources:
                raise ValueError("Synthesis nodes must not have external sources")
            if not self.supported_by:
                raise ValueError("Synthesis nodes must have at least one supported_by reference")
        else:
            raise ValueError(f"Invalid node_type: {self.node_type}")
        return self


class Node(BaseModel):
    frontmatter: NodeFrontmatter
    title: str
    body: str = ""


def generate_node_id(existing_ids: set[str] | None = None) -> str:
    existing = existing_ids or set()
    for _ in range(100):
        node_id = f"n_{token_hex(3)}"
        if node_id not in existing:
            return node_id
    raise RuntimeError("Failed to generate unique node ID after 100 attempts")
