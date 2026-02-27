from abc import ABC, abstractmethod
from typing import Any

from app.models.schemas import (
    CollectionInfoResponse,
    DistanceMetric,
    ItemMetadata,
    PointUpsertRequest,
    SearchResultItem,
)


class VectorDBAdapter(ABC):
    @abstractmethod
    def create_collection(self, name: str, vector_size: int, distance: DistanceMetric) -> None:
        raise NotImplementedError

    @abstractmethod
    def list_collections(self) -> list[str]:
        raise NotImplementedError

    @abstractmethod
    def get_collection_info(self, name: str) -> CollectionInfoResponse:
        raise NotImplementedError

    @abstractmethod
    def delete_collection(self, name: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def upsert_point(self, collection: str, point: PointUpsertRequest) -> None:
        raise NotImplementedError

    @abstractmethod
    def upsert_points(self, collection: str, points: list[PointUpsertRequest]) -> None:
        raise NotImplementedError

    @abstractmethod
    def get_point(self, collection: str, point_id: str) -> tuple[str, list[float] | None, ItemMetadata] | None:
        raise NotImplementedError

    @abstractmethod
    def delete_points(self, collection: str, point_ids: list[str]) -> None:
        raise NotImplementedError

    @abstractmethod
    def search(
        self,
        collection: str,
        query_vector: list[float],
        top_k: int,
        metadata_filter: dict[str, Any] | None = None,
    ) -> list[SearchResultItem]:
        raise NotImplementedError

    @abstractmethod
    def scroll_all_points(
        self,
        collection: str,
        batch_size: int = 256,
    ) -> list[PointUpsertRequest]:
        raise NotImplementedError
