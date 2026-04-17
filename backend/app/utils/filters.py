from __future__ import annotations

from uuid import uuid4

from app.api.schemas.common import FilterParams, MetaEnvelope


def filters_to_dict(filters: FilterParams | dict) -> dict:
    if isinstance(filters, FilterParams):
        return filters.model_dump(mode="json")
    return filters


def build_meta(filters: FilterParams | dict, backend_mode: str) -> MetaEnvelope:
    return MetaEnvelope(
        request_id=str(uuid4()),
        filters=filters_to_dict(filters),
        generated_at=__import__("datetime").datetime.utcnow(),
        backend_mode=backend_mode,
    )
