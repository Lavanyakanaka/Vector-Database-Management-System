from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone

import httpx


def assert_status(response: httpx.Response, expected: int, step: str) -> None:
    if response.status_code != expected:
        raise RuntimeError(
            f"{step} failed: expected {expected}, got {response.status_code}, body={response.text}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run end-to-end API smoke check")
    parser.add_argument("--base-url", default="http://localhost:8000", help="API base URL")
    parser.add_argument("--collection", default="smoke_collection", help="Temporary collection name")
    args = parser.parse_args()

    base = args.base_url.rstrip("/")
    collection = args.collection

    with httpx.Client(timeout=30.0) as client:
        health = client.get(f"{base}/health")
        assert_status(health, 200, "Health check")

        existing = client.get(f"{base}/api/v1/collections")
        assert_status(existing, 200, "List collections")
        if collection in existing.json():
            cleanup = client.delete(f"{base}/api/v1/collections/{collection}")
            if cleanup.status_code not in {200, 404}:
                raise RuntimeError(f"Pre-cleanup failed: {cleanup.status_code} {cleanup.text}")

        create_payload = {"name": collection, "vector_size": 4, "distance": "cosine"}
        created = client.post(f"{base}/api/v1/collections", json=create_payload)
        assert_status(created, 201, "Create collection")

        point_1 = {
            "id": "demo-1",
            "vector": [0.1, 0.2, 0.3, 0.4],
            "metadata": {
                "document_id": "doc-1",
                "source": "smoke",
                "category": "demo",
                "language": "en",
                "tags": ["smoke", "single"],
                "created_at": datetime.now(timezone.utc).isoformat(),
                "attributes": {"group": "A"},
            },
        }
        upsert_single = client.post(f"{base}/api/v1/collections/{collection}/points", json=point_1)
        assert_status(upsert_single, 200, "Single upsert")

        batch_payload = {
            "points": [
                {
                    "id": "demo-2",
                    "vector": [0.15, 0.25, 0.35, 0.45],
                    "metadata": {
                        "document_id": "doc-2",
                        "source": "smoke",
                        "category": "demo",
                        "language": "en",
                        "tags": ["smoke", "batch"],
                        "created_at": datetime.now(timezone.utc).isoformat(),
                        "attributes": {"group": "A"},
                    },
                },
                {
                    "id": "demo-3",
                    "vector": [0.9, 0.1, 0.1, 0.1],
                    "metadata": {
                        "document_id": "doc-3",
                        "source": "smoke",
                        "category": "other",
                        "language": "en",
                        "tags": ["smoke", "batch"],
                        "created_at": datetime.now(timezone.utc).isoformat(),
                        "attributes": {"group": "B"},
                    },
                },
            ]
        }
        upsert_batch = client.post(f"{base}/api/v1/collections/{collection}/points/batch", json=batch_payload)
        assert_status(upsert_batch, 200, "Batch upsert")

        fetched = client.get(f"{base}/api/v1/collections/{collection}/points/demo-1")
        assert_status(fetched, 200, "Get point by ID")

        search_payload = {"vector": [0.1, 0.2, 0.3, 0.4], "top_k": 3}
        search = client.post(f"{base}/api/v1/collections/{collection}/search", json=search_payload)
        assert_status(search, 200, "Similarity search")

        filtered_payload = {
            "vector": [0.1, 0.2, 0.3, 0.4],
            "top_k": 3,
            "metadata_filter": {"must": [{"key": "category", "match": {"value": "demo"}}]},
        }
        filtered = client.post(f"{base}/api/v1/collections/{collection}/search", json=filtered_payload)
        assert_status(filtered, 200, "Filtered search")

        backup_req = {
            "collection_name": collection,
            "output_file": "backups/smoke_collection.jsonl",
        }
        backup = client.post(f"{base}/api/v1/operations/backup", json=backup_req)
        assert_status(backup, 200, "Backup")

        delete_points = client.request(
            "DELETE",
            f"{base}/api/v1/collections/{collection}/points",
            json={"ids": ["demo-1", "demo-2", "demo-3"]},
        )
        assert_status(delete_points, 200, "Delete points")

        restore_req = {
            "collection_name": collection,
            "input_file": "backups/smoke_collection.jsonl",
            "batch_size": 100,
        }
        restore = client.post(f"{base}/api/v1/operations/restore", json=restore_req)
        assert_status(restore, 200, "Restore")

        final_delete = client.delete(f"{base}/api/v1/collections/{collection}")
        assert_status(final_delete, 200, "Delete collection")

    result = {
        "status": "ok",
        "message": "Smoke check passed for collection management, CRUD, search, backup, and restore.",
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
