from fastapi import APIRouter, Depends, status
from pydantic import BaseModel

from app.api.dependencies import get_backup_restore_service, get_vector_manager
from app.models.schemas import (
    BackupRequest,
    BatchUpsertRequest,
    CollectionCreateRequest,
    CollectionInfoResponse,
    DeletePointsRequest,
    PointResponse,
    PointUpsertRequest,
    RestoreRequest,
    SearchRequest,
    SearchResponse,
)
from app.services.backup_restore import BackupRestoreService
from app.services.vector_manager import VectorDBManager

router = APIRouter(prefix="/api/v1", tags=["vector-db"])


class MessageResponse(BaseModel):
    message: str


class CountResponse(BaseModel):
    count: int


@router.post("/collections", status_code=status.HTTP_201_CREATED, response_model=MessageResponse)
def create_collection(
    request: CollectionCreateRequest,
    manager: VectorDBManager = Depends(get_vector_manager),
) -> MessageResponse:
    manager.create_collection(request.name, request.vector_size, request.distance)
    return MessageResponse(message=f"Collection {request.name} created")


@router.get("/collections", response_model=list[str])
def list_collections(manager: VectorDBManager = Depends(get_vector_manager)) -> list[str]:
    return manager.list_collections()


@router.get("/collections/{collection_name}", response_model=CollectionInfoResponse)
def get_collection_info(
    collection_name: str,
    manager: VectorDBManager = Depends(get_vector_manager),
) -> CollectionInfoResponse:
    return manager.get_collection_info(collection_name)


@router.delete("/collections/{collection_name}", response_model=MessageResponse)
def delete_collection(
    collection_name: str,
    manager: VectorDBManager = Depends(get_vector_manager),
) -> MessageResponse:
    manager.delete_collection(collection_name)
    return MessageResponse(message=f"Collection {collection_name} deleted")


@router.post("/collections/{collection_name}/points", response_model=MessageResponse)
def upsert_point(
    collection_name: str,
    request: PointUpsertRequest,
    manager: VectorDBManager = Depends(get_vector_manager),
) -> MessageResponse:
    manager.upsert_point(collection=collection_name, point=request)
    return MessageResponse(message=f"Point {request.id} upserted")


@router.post("/collections/{collection_name}/points/batch", response_model=CountResponse)
def upsert_points_batch(
    collection_name: str,
    request: BatchUpsertRequest,
    manager: VectorDBManager = Depends(get_vector_manager),
) -> CountResponse:
    manager.upsert_points(collection=collection_name, points=request.points)
    return CountResponse(count=len(request.points))


@router.get("/collections/{collection_name}/points/{point_id}", response_model=PointResponse)
def get_point(
    collection_name: str,
    point_id: str,
    manager: VectorDBManager = Depends(get_vector_manager),
) -> PointResponse:
    return manager.get_point(collection=collection_name, point_id=point_id)


@router.delete("/collections/{collection_name}/points", response_model=CountResponse)
def delete_points(
    collection_name: str,
    request: DeletePointsRequest,
    manager: VectorDBManager = Depends(get_vector_manager),
) -> CountResponse:
    manager.delete_points(collection=collection_name, point_ids=request.ids)
    return CountResponse(count=len(request.ids))


@router.post("/collections/{collection_name}/search", response_model=SearchResponse)
def search(
    collection_name: str,
    request: SearchRequest,
    manager: VectorDBManager = Depends(get_vector_manager),
) -> SearchResponse:
    results = manager.search(
        collection=collection_name,
        query_vector=request.vector,
        top_k=request.top_k,
        metadata_filter=request.metadata_filter,
    )
    return SearchResponse(results=results)


@router.post("/operations/backup", response_model=CountResponse)
def backup_collection(
    request: BackupRequest,
    service: BackupRestoreService = Depends(get_backup_restore_service),
) -> CountResponse:
    count = service.backup_collection(
        collection_name=request.collection_name,
        output_file=request.output_file,
    )
    return CountResponse(count=count)


@router.post("/operations/restore", response_model=CountResponse)
def restore_collection(
    request: RestoreRequest,
    service: BackupRestoreService = Depends(get_backup_restore_service),
) -> CountResponse:
    count = service.restore_collection(
        collection_name=request.collection_name,
        input_file=request.input_file,
        batch_size=request.batch_size,
    )
    return CountResponse(count=count)
