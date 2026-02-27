# Performance Benchmark Report

## Scope
This report analyzes ingestion and query latency for the Vector Database Management System implemented with FastAPI and Qdrant.

## Methodology
- Dataset: synthetic dense vectors with strict metadata schema
- Vector size: 128
- Data volume: 10,000 points
- Upsert mode: batch upsert
- Similarity: cosine distance
- Query modes:
  - vector search without metadata pre-filter
  - vector search with metadata pre-filter (`category=perf` and `attributes.group=A`)

Benchmark command:

```bash
python scripts/benchmark.py --collection benchmark_collection --vector-size 128 --points 10000 --batch-size 256 --search-runs 100
```

## Metrics Captured
- Total ingestion time
- Ingestion throughput (vectors/sec)
- Search latency without filter (`p50`, `avg`, `p95`)
- Search latency with filter (`p50`, `avg`, `p95`)

## Results (Local Run)
Environment: local Dockerized Qdrant on Windows, Python 3.13 virtual environment.

| Metric | Result |
|---|---|
| Total ingestion time (10,000 vectors) | 11.2334 s |
| Ingestion throughput (vectors/sec) | 890.20 |
| Search no-filter p50 (ms) | 19.543 |
| Search no-filter avg (ms) | 25.441 |
| Search no-filter p95 (ms) | 48.771 |
| Search with-filter p50 (ms) | 30.304 |
| Search with-filter avg (ms) | 32.964 |
| Search with-filter p95 (ms) | 46.660 |

### Expected Behavior
- Observed ingest throughput (~890 vectors/s) is stable for batch size 256 in this local environment.
- Filtered queries have higher median latency than unfiltered queries, indicating pre-filter overhead in this workload.
- p95 for filtered queries is slightly below unfiltered p95 in this run, likely due to reduced candidate set from selective filtering.
- In production, p95 remains the primary SLO indicator and should be measured under realistic concurrent load.

## Tuning Recommendations
- Use `batch_size` between 128 and 512 for balanced throughput and memory usage.
- Keep metadata keys consistent and low-cardinality where possible for efficient filtering.
- Warm up the index before latency-sensitive workloads.
- Separate benchmark environments from production clusters.
