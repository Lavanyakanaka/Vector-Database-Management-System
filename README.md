# Vector Database Management System

Production-ready backend service that provides an abstract interface for managing and interacting with a vector database. This implementation uses **Python + FastAPI + Qdrant + Pydantic** and supports collection management, CRUD operations, filtered semantic search, backup/restore workflows, integration tests, and performance benchmarking.

## Features

- **Collection management**
  - Create collection with vector size and distance metric (`cosine`, `dot`, `euclidean`)
  - List collections
  - Get collection status/config (points count, distance, vector size, status)
  - Delete collection
- **Data operations (CRUD)**
  - Upsert single point
  - Batch upsert points
  - Retrieve point by ID (vector + metadata)
  - Batch delete by IDs
- **Advanced search**
  - Top-K similarity search
  - Metadata pre-filtering (Qdrant filter syntax)
  - Returns ID, score, and metadata
- **Operations**
  - Logical backup to JSONL
  - Restore from JSONL using batch upserts
- **Validation**
  - Strict metadata schema with Pydantic (`extra="forbid"`)
- **Containerization**
  - `docker-compose.yml` for local Qdrant + API runtime

## Architecture

The project uses an adapter pattern to decouple business logic from the database SDK:

- `app/db/base.py`: abstract vector database adapter interface
- `app/db/qdrant_adapter.py`: Qdrant-specific adapter implementation
- `app/services/vector_manager.py`: application-level manager exposing generic vector DB operations
- `app/services/backup_restore.py`: operational backup/restore logic
- `app/api/routes.py`: FastAPI REST endpoints

This design allows swapping Qdrant with another provider by implementing a new adapter.

## Project Structure

```text
app/
  api/
    dependencies.py
    routes.py
  core/
    config.py
  db/
    base.py
    qdrant_adapter.py
  models/
    schemas.py
  services/
    backup_restore.py
    vector_manager.py
  main.py
scripts/
  backup_collection.py
  restore_collection.py
  benchmark.py
tests/
  integration/
    test_vector_db_integration.py
docs/
  benchmark_report.md
Dockerfile
docker-compose.yml
requirements.txt
.env.example
README.md
```

## Metadata Schema (Strict)

Each point metadata payload must follow:

- `document_id: str`
- `source: str`
- `category: str`
- `language: str`
- `tags: list[str]`
- `created_at: datetime`
- `attributes: dict[str, Any]`

Unknown fields are rejected.

## Quick Start

### 1) Clone and configure

```bash
cp .env.example .env
```

### 2) Start with Docker Compose

```bash
docker compose up --build -d
```

Services:
- API: `http://localhost:8000`
- Qdrant: `http://localhost:6333`
- API docs: `http://localhost:8000/docs`

### 3) Run locally without Docker (optional)

```bash
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## API Endpoints

Base path: `/api/v1`

### Collection Management

- `POST /collections`
- `GET /collections`
- `GET /collections/{collection_name}`
- `DELETE /collections/{collection_name}`

Create collection example:

```json
{
  "name": "articles",
  "vector_size": 384,
  "distance": "cosine"
}
```

### CRUD Operations

- `POST /collections/{collection_name}/points`
- `POST /collections/{collection_name}/points/batch`
- `GET /collections/{collection_name}/points/{point_id}`
- `DELETE /collections/{collection_name}/points`

Single upsert example:

```json
{
  "id": "item-1",
  "vector": [0.12, 0.98, 0.33, 0.22],
  "metadata": {
    "document_id": "doc-1",
    "source": "kb",
    "category": "tech",
    "language": "en",
    "tags": ["rag", "vector"],
    "created_at": "2026-02-24T10:00:00Z",
    "attributes": {"author": "team-a"}
  }
}
```

Delete points example:

```json
{
  "ids": ["item-1", "item-2", "item-3"]
}
```

### Search with Metadata Filtering

- `POST /collections/{collection_name}/search`

Search body example:

```json
{
  "vector": [0.12, 0.98, 0.33, 0.22],
  "top_k": 5,
  "metadata_filter": {
    "must": [
      {"key": "category", "match": {"value": "tech"}},
      {"key": "attributes.author", "match": {"value": "team-a"}}
    ]
  }
}
```

Response includes:
- `id`
- `score`
- `metadata`

### Operational Endpoints

- `POST /operations/backup`
- `POST /operations/restore`

Backup request:

```json
{
  "collection_name": "articles",
  "output_file": "backups/articles.jsonl"
}
```

Restore request:

```json
{
  "collection_name": "articles",
  "input_file": "backups/articles.jsonl",
  "batch_size": 256
}
```

## CLI Scripts

Backup:

```bash
python scripts/backup_collection.py --collection articles --output backups/articles.jsonl
```

Restore:

```bash
python scripts/restore_collection.py --collection articles --input backups/articles.jsonl --batch-size 256
```

Benchmark:

```bash
python scripts/benchmark.py --collection benchmark_collection --vector-size 128 --points 10000 --batch-size 256 --search-runs 100
```

## Testing

Run integration tests (requires running Qdrant):

```bash
pytest tests/integration -v
```

Run full API smoke check (collection lifecycle, CRUD, search, backup, restore):

```bash
python scripts/smoke_check.py --base-url http://localhost:8000
```

## Benchmark Report

See `docs/benchmark_report.md` for methodology, metrics, and analysis template.
Requirement-to-implementation mapping is available in `docs/requirements_coverage.md`.

Latest local benchmark snapshot (10,000 vectors, dim=128, batch=256, 100 searches):
- Ingest time: `11.2334s`
- Throughput: `890.20 vectors/s`
- Search without filter: `p50=19.543ms`, `avg=25.441ms`, `p95=48.771ms`
- Search with filter: `p50=30.304ms`, `avg=32.964ms`, `p95=46.660ms`

## Production Considerations

- Keep secrets and credentials in environment variables.
- Use authentication/authorization at the API gateway or service level.
- Add structured logging and metrics (e.g., Prometheus) for observability.
- Tune batch size and index settings based on workload patterns.
- Configure backup schedule and storage retention policies.
