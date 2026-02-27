from typing import Any
from uuid import NAMESPACE_URL, uuid5

from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels

from app.db.base import VectorDBAdapter
from app.models.schemas import (
    CollectionInfoResponse,
    DistanceMetric,
    ItemMetadata,
    PointUpsertRequest,
    SearchResultItem,
)


DISTANCE_MAP = {
    DistanceMetric.cosine: qmodels.Distance.COSINE,
    DistanceMetric.dot: qmodels.Distance.DOT,
    DistanceMetric.euclidean: qmodels.Distance.EUCLID,
}


class QdrantAdapter(VectorDBAdapter):
    def __init__(
        self,
        host: str,
        port: int,
        api_key: str | None = None,
        https: bool = False,
        timeout: float = 30.0,
    ) -> None:
        self.client = QdrantClient(
            host=host,
            port=port,
            api_key=api_key,
            https=https,
            timeout=timeout,
        )

    @staticmethod
    def _to_internal_id(external_id: str) -> str:
        return str(uuid5(NAMESPACE_URL, external_id))

    @staticmethod
    def _prepare_payload(metadata: ItemMetadata, external_id: str) -> dict[str, Any]:
        payload = metadata.model_dump(mode="json")
        payload["__external_id"] = external_id
        return payload

    @staticmethod
    def _extract_external_id(payload: dict[str, Any] | None, fallback_internal_id: Any) -> str:
        if payload and "__external_id" in payload:
            return str(payload["__external_id"])
        return str(fallback_internal_id)

    @staticmethod
    def _extract_metadata(payload: dict[str, Any] | None) -> ItemMetadata:
        cleaned_payload = dict(payload or {})
        cleaned_payload.pop("__external_id", None)
        return ItemMetadata.model_validate(cleaned_payload)

    def create_collection(self, name: str, vector_size: int, distance: DistanceMetric) -> None:
        self.client.create_collection(
            collection_name=name,
            vectors_config=qmodels.VectorParams(
                size=vector_size,
                distance=DISTANCE_MAP[distance],
            ),
        )

    def list_collections(self) -> list[str]:
        collections = self.client.get_collections()
        return [collection.name for collection in collections.collections]

    def get_collection_info(self, name: str) -> CollectionInfoResponse:
        info = self.client.get_collection(name)
        vectors_config = info.config.params.vectors

        if isinstance(vectors_config, qmodels.VectorParams):
            vector_size = vectors_config.size
            distance = vectors_config.distance.value
        else:
            first_vector = next(iter(vectors_config.values()))
            vector_size = first_vector.size
            distance = first_vector.distance.value

        return CollectionInfoResponse(
            name=name,
            vector_size=vector_size,
            distance=distance,
            points_count=info.points_count,
            status=info.status.value if info.status else None,
        )

    def delete_collection(self, name: str) -> None:
        self.client.delete_collection(collection_name=name)

    def upsert_point(self, collection: str, point: PointUpsertRequest) -> None:
        self.upsert_points(collection=collection, points=[point])

    def upsert_points(self, collection: str, points: list[PointUpsertRequest]) -> None:
        qdrant_points = [
            qmodels.PointStruct(
                id=self._to_internal_id(point.id),
                vector=point.vector,
                payload=self._prepare_payload(point.metadata, point.id),
            )
            for point in points
        ]
        self.client.upsert(collection_name=collection, points=qdrant_points, wait=True)

    def get_point(self, collection: str, point_id: str) -> tuple[str, list[float] | None, ItemMetadata] | None:
        records, _ = self.client.scroll(
            collection_name=collection,
            scroll_filter=qmodels.Filter(
                must=[qmodels.FieldCondition(key="__external_id", match=qmodels.MatchValue(value=point_id))]
            ),
            limit=1,
            with_payload=True,
            with_vectors=True,
        )
        if not records:
            return None

        record = records[0]
        metadata = self._extract_metadata(record.payload)
        vector: list[float] | None
        if record.vector is None:
            vector = None
        elif isinstance(record.vector, list):
            vector = [float(v) for v in record.vector]
        else:
            first_vector = next(iter(record.vector.values()))
            vector = [float(v) for v in first_vector]

        external_id = self._extract_external_id(record.payload, record.id)
        return external_id, vector, metadata

    def delete_points(self, collection: str, point_ids: list[str]) -> None:
        should_conditions = [
            qmodels.FieldCondition(key="__external_id", match=qmodels.MatchValue(value=point_id))
            for point_id in point_ids
        ]
        self.client.delete(
            collection_name=collection,
            points_selector=qmodels.FilterSelector(filter=qmodels.Filter(should=should_conditions)),
            wait=True,
        )

    def search(
        self,
        collection: str,
        query_vector: list[float],
        top_k: int,
        metadata_filter: dict[str, Any] | None = None,
    ) -> list[SearchResultItem]:
        query_filter = None
        if metadata_filter:
            query_filter = qmodels.Filter.model_validate(metadata_filter)

        search_result = self.client.query_points(
            collection_name=collection,
            query=query_vector,
            query_filter=query_filter,
            limit=top_k,
            with_payload=True,
            with_vectors=False,
        )

        return [
            SearchResultItem(
                id=self._extract_external_id(item.payload, item.id),
                score=float(item.score),
                metadata=self._extract_metadata(item.payload),
            )
            for item in search_result.points
        ]

    def scroll_all_points(
        self,
        collection: str,
        batch_size: int = 256,
    ) -> list[PointUpsertRequest]:
        all_points: list[PointUpsertRequest] = []
        offset = None

        while True:
            records, offset = self.client.scroll(
                collection_name=collection,
                limit=batch_size,
                offset=offset,
                with_payload=True,
                with_vectors=True,
            )
            if not records:
                break

            for record in records:
                if record.vector is None:
                    continue

                if isinstance(record.vector, list):
                    vector = [float(v) for v in record.vector]
                else:
                    first_vector = next(iter(record.vector.values()))
                    vector = [float(v) for v in first_vector]

                all_points.append(
                    PointUpsertRequest(
                        id=self._extract_external_id(record.payload, record.id),
                        vector=vector,
                        metadata=self._extract_metadata(record.payload),
                    )
                )

            if offset is None:
                break

        return all_points
