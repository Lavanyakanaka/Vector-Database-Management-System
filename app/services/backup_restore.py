import json
from pathlib import Path

from fastapi import HTTPException, status

from app.db.base import VectorDBAdapter
from app.models.schemas import PointUpsertRequest


class BackupRestoreService:
    def __init__(self, adapter: VectorDBAdapter) -> None:
        self.adapter = adapter

    def backup_collection(self, collection_name: str, output_file: str) -> int:
        points = self.adapter.scroll_all_points(collection=collection_name)

        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with output_path.open("w", encoding="utf-8") as file:
            for point in points:
                file.write(json.dumps(point.model_dump(mode="json")) + "\n")

        return len(points)

    def restore_collection(self, collection_name: str, input_file: str, batch_size: int = 256) -> int:
        input_path = Path(input_file)
        if not input_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Backup file not found: {input_file}",
            )

        total_restored = 0
        batch: list[PointUpsertRequest] = []

        with input_path.open("r", encoding="utf-8") as file:
            for line in file:
                line = line.strip()
                if not line:
                    continue

                point = PointUpsertRequest.model_validate(json.loads(line))
                batch.append(point)

                if len(batch) >= batch_size:
                    self.adapter.upsert_points(collection=collection_name, points=batch)
                    total_restored += len(batch)
                    batch.clear()

        if batch:
            self.adapter.upsert_points(collection=collection_name, points=batch)
            total_restored += len(batch)

        return total_restored
