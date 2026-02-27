from functools import lru_cache

from app.core.config import get_settings
from app.db.qdrant_adapter import QdrantAdapter
from app.services.backup_restore import BackupRestoreService
from app.services.vector_manager import VectorDBManager


@lru_cache
def get_adapter() -> QdrantAdapter:
    settings = get_settings()
    return QdrantAdapter(
        host=settings.qdrant_host,
        port=settings.qdrant_port,
        api_key=settings.qdrant_api_key,
        https=settings.qdrant_https,
        timeout=settings.qdrant_timeout,
    )


@lru_cache
def get_vector_manager() -> VectorDBManager:
    return VectorDBManager(adapter=get_adapter())


@lru_cache
def get_backup_restore_service() -> BackupRestoreService:
    return BackupRestoreService(adapter=get_adapter())
