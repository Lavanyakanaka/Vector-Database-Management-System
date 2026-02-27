from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DistanceMetric(str, Enum):
    cosine = "cosine"
    dot = "dot"
    euclidean = "euclidean"


class CollectionCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    vector_size: int = Field(gt=0, le=65536)
    distance: DistanceMetric = DistanceMetric.cosine


class CollectionInfoResponse(BaseModel):
    name: str
    vector_size: int
    distance: str
    points_count: int | None = None
    status: str | None = None


class ItemMetadata(BaseModel):
    document_id: str = Field(min_length=1, max_length=128)
    source: str = Field(min_length=1, max_length=256)
    category: str = Field(min_length=1, max_length=128)
    language: str = Field(default="en", min_length=2, max_length=8)
    tags: list[str] = Field(default_factory=list, max_length=32)
    created_at: datetime
    attributes: dict[str, Any] = Field(default_factory=dict)

    model_config = ConfigDict(extra="forbid")


class PointUpsertRequest(BaseModel):
    id: str = Field(min_length=1, max_length=256)
    vector: list[float] = Field(min_length=1)
    metadata: ItemMetadata

    @field_validator("vector")
    @classmethod
    def validate_vector_values(cls, value: list[float]) -> list[float]:
        if any(not isinstance(v, (int, float)) for v in value):
            raise ValueError("Vector must contain numeric values only")
        return [float(v) for v in value]


class BatchUpsertRequest(BaseModel):
    points: list[PointUpsertRequest] = Field(min_length=1, max_length=10000)


class PointResponse(BaseModel):
    id: str
    vector: list[float] | None
    metadata: ItemMetadata


class DeletePointsRequest(BaseModel):
    ids: list[str] = Field(min_length=1, max_length=10000)


class SearchRequest(BaseModel):
    vector: list[float] = Field(min_length=1)
    top_k: int = Field(default=10, ge=1, le=1000)
    metadata_filter: dict[str, Any] | None = None

    @field_validator("vector")
    @classmethod
    def validate_vector_values(cls, value: list[float]) -> list[float]:
        if any(not isinstance(v, (int, float)) for v in value):
            raise ValueError("Vector must contain numeric values only")
        return [float(v) for v in value]


class SearchResultItem(BaseModel):
    id: str
    score: float
    metadata: ItemMetadata


class SearchResponse(BaseModel):
    results: list[SearchResultItem]


class BackupRequest(BaseModel):
    collection_name: str = Field(min_length=1)
    output_file: str = Field(min_length=1)


class RestoreRequest(BaseModel):
    collection_name: str = Field(min_length=1)
    input_file: str = Field(min_length=1)
    batch_size: int = Field(default=256, ge=1, le=10000)
