from datetime import datetime, timezone

import pytest
from qdrant_client.http import models as qmodels

from app.api.dependencies import get_adapter, get_vector_manager
from app.models.schemas import DistanceMetric, PointUpsertRequest

TEST_COLLECTION = "integration_test_collection"


@pytest.fixture(scope="module")
def manager():
    return get_vector_manager()


@pytest.fixture(scope="module")
def adapter():
    return get_adapter()


def test_collection_lifecycle(manager):
    collections = manager.list_collections()
    if TEST_COLLECTION in collections:
        manager.delete_collection(TEST_COLLECTION)

    manager.create_collection(TEST_COLLECTION, 4, DistanceMetric.cosine)
    assert TEST_COLLECTION in manager.list_collections()

    info = manager.get_collection_info(TEST_COLLECTION)
    assert info.name == TEST_COLLECTION
    assert info.vector_size == 4


def test_upsert_get_search_delete(manager):
    point = PointUpsertRequest(
        id="p1",
        vector=[0.1, 0.2, 0.3, 0.4],
        metadata={
            "document_id": "doc-1",
            "source": "test",
            "category": "news",
            "language": "en",
            "tags": ["a", "b"],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "attributes": {"region": "us"},
        },
    )
    manager.upsert_point(TEST_COLLECTION, point)

    fetched = manager.get_point(TEST_COLLECTION, "p1")
    assert fetched.id == "p1"
    assert fetched.metadata.category == "news"

    result = manager.search(TEST_COLLECTION, [0.1, 0.2, 0.3, 0.4], top_k=5)
    assert len(result) >= 1
    assert result[0].id == "p1"

    filtered = manager.search(
        TEST_COLLECTION,
        [0.1, 0.2, 0.3, 0.4],
        top_k=5,
        metadata_filter={
            "must": [
                {
                    "key": "category",
                    "match": {"value": "news"},
                }
            ]
        },
    )
    assert len(filtered) >= 1

    manager.delete_points(TEST_COLLECTION, ["p1"])
    with pytest.raises(Exception):
        manager.get_point(TEST_COLLECTION, "p1")


def test_batch_upsert(manager):
    batch = []
    for i in range(5):
        batch.append(
            PointUpsertRequest(
                id=f"batch-{i}",
                vector=[float(i), 0.1, 0.2, 0.3],
                metadata={
                    "document_id": f"doc-{i}",
                    "source": "batch",
                    "category": "bulk",
                    "language": "en",
                    "tags": ["bulk"],
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "attributes": {"idx": i},
                },
            )
        )

    manager.upsert_points(TEST_COLLECTION, batch)

    for i in range(5):
        found = manager.get_point(TEST_COLLECTION, f"batch-{i}")
        assert found.id == f"batch-{i}"


def test_cleanup_collection(manager, adapter):
    adapter.client.delete(
        collection_name=TEST_COLLECTION,
        points_selector=qmodels.FilterSelector(
            filter=qmodels.Filter(
                must=[qmodels.FieldCondition(key="category", match=qmodels.MatchValue(value="bulk"))]
            )
        ),
        wait=True,
    )

    manager.delete_collection(TEST_COLLECTION)
    assert TEST_COLLECTION not in manager.list_collections()
