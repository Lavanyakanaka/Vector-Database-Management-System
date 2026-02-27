from typing import Any

from fastapi import HTTPException, status
from qdrant_client.http.exceptions import UnexpectedResponse

from app.db.base import VectorDBAdapter
from app.models.schemas import (
    CollectionInfoResponse,
    DistanceMetric,
    PointResponse,
    PointUpsertRequest,
    SearchResultItem,
)


class VectorDBManager:
    def __init__(self, adapter: VectorDBAdapter) -> None:
        self.adapter = adapter

    def create_collection(self, name: str, vector_size: int, distance: DistanceMetric) -> None:
        try:
            self.adapter.create_collection(name=name, vector_size=vector_size, distance=distance)
        except UnexpectedResponse as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    def list_collections(self) -> list[str]:
        return self.adapter.list_collections()

    def get_collection_info(self, name: str) -> CollectionInfoResponse:
        try:
            return self.adapter.get_collection_info(name)
        except UnexpectedResponse as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    def delete_collection(self, name: str) -> None:
        try:
            self.adapter.delete_collection(name)
        except UnexpectedResponse as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    def upsert_point(self, collection: str, point: PointUpsertRequest) -> None:
        try:
            self.adapter.upsert_point(collection=collection, point=point)
        except UnexpectedResponse as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    def upsert_points(self, collection: str, points: list[PointUpsertRequest]) -> None:
        try:
            self.adapter.upsert_points(collection=collection, points=points)
        except UnexpectedResponse as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    def get_point(self, collection: str, point_id: str) -> PointResponse:
        try:
            point = self.adapter.get_point(collection=collection, point_id=point_id)
        except UnexpectedResponse as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

        if point is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Point {point_id} not found in {collection}",
            )

        point_id_response, vector, metadata = point
        return PointResponse(id=point_id_response, vector=vector, metadata=metadata)

    def delete_points(self, collection: str, point_ids: list[str]) -> None:
        try:
            self.adapter.delete_points(collection=collection, point_ids=point_ids)
        except UnexpectedResponse as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    def search(
        self,
        collection: str,
        query_vector: list[float],
        top_k: int,
        metadata_filter: dict[str, Any] | None = None,
    ) -> list[SearchResultItem]:
        try:
            return self.adapter.search(
                collection=collection,
                query_vector=query_vector,
                top_k=top_k,
                metadata_filter=metadata_filter,
            )
        except UnexpectedResponse as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
