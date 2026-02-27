import argparse
import random
import statistics
import time
from datetime import datetime, timezone

from app.api.dependencies import get_vector_manager
from app.models.schemas import DistanceMetric, PointUpsertRequest


def random_vector(size: int) -> list[float]:
    return [random.uniform(-1.0, 1.0) for _ in range(size)]


def build_point(point_id: str, vector_size: int) -> PointUpsertRequest:
    return PointUpsertRequest(
        id=point_id,
        vector=random_vector(vector_size),
        metadata={
            "document_id": f"doc-{point_id}",
            "source": "benchmark",
            "category": "perf",
            "language": "en",
            "tags": ["benchmark", "synthetic"],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "attributes": {"group": "A" if int(point_id.split('-')[-1]) % 2 == 0 else "B"},
        },
    )


def run_benchmark(collection: str, vector_size: int, total_points: int, batch_size: int, search_runs: int) -> None:
    manager = get_vector_manager()

    if collection in manager.list_collections():
        manager.delete_collection(collection)

    manager.create_collection(collection, vector_size, DistanceMetric.cosine)

    points = [build_point(f"p-{idx}", vector_size) for idx in range(total_points)]

    start_ingest = time.perf_counter()
    for i in range(0, total_points, batch_size):
        manager.upsert_points(collection, points[i : i + batch_size])
    ingest_total = time.perf_counter() - start_ingest

    query_vector = random_vector(vector_size)

    no_filter_times = []
    for _ in range(search_runs):
        t0 = time.perf_counter()
        manager.search(collection, query_vector=query_vector, top_k=10, metadata_filter=None)
        no_filter_times.append((time.perf_counter() - t0) * 1000)

    filter_payload = {
        "must": [
            {
                "key": "category",
                "match": {"value": "perf"},
            },
            {
                "key": "attributes.group",
                "match": {"value": "A"},
            },
        ]
    }

    filter_times = []
    for _ in range(search_runs):
        t0 = time.perf_counter()
        manager.search(collection, query_vector=query_vector, top_k=10, metadata_filter=filter_payload)
        filter_times.append((time.perf_counter() - t0) * 1000)

    print("=== Benchmark Results ===")
    print(f"Collection: {collection}")
    print(f"Vectors inserted: {total_points}")
    print(f"Vector size: {vector_size}")
    print(f"Batch size: {batch_size}")
    print(f"Total ingest time: {ingest_total:.4f}s")
    print(f"Ingest throughput: {total_points / ingest_total:.2f} vectors/s")
    print(
        "Search latency without filter (ms): "
        f"p50={statistics.median(no_filter_times):.3f}, "
        f"avg={statistics.mean(no_filter_times):.3f}, "
        f"p95={sorted(no_filter_times)[int(0.95 * (len(no_filter_times) - 1))]:.3f}"
    )
    print(
        "Search latency with filter (ms): "
        f"p50={statistics.median(filter_times):.3f}, "
        f"avg={statistics.mean(filter_times):.3f}, "
        f"p95={sorted(filter_times)[int(0.95 * (len(filter_times) - 1))]:.3f}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark vector DB performance")
    parser.add_argument("--collection", default="benchmark_collection")
    parser.add_argument("--vector-size", type=int, default=128)
    parser.add_argument("--points", type=int, default=10000)
    parser.add_argument("--batch-size", type=int, default=256)
    parser.add_argument("--search-runs", type=int, default=100)
    args = parser.parse_args()

    run_benchmark(
        collection=args.collection,
        vector_size=args.vector_size,
        total_points=args.points,
        batch_size=args.batch_size,
        search_runs=args.search_runs,
    )


if __name__ == "__main__":
    main()
