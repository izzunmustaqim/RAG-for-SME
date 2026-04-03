"""Collections API — Manage document collections/categories."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import get_db_session
from app.models.schemas import CollectionCreate, CollectionInfo
from app.services.document_service import (
    create_collection,
    get_all_collections,
    delete_collection_by_id,
)

router = APIRouter(prefix="/api/collections", tags=["Collections"])


@router.post("", response_model=CollectionInfo)
async def create_new_collection(
    data: CollectionCreate,
    db: AsyncSession = Depends(get_db_session),
):
    """Create a new document collection (e.g., 'Legal Contracts', 'HR Policies')."""
    try:
        collection = await create_collection(db, data.name, data.description)
    except Exception as e:
        if "UNIQUE constraint" in str(e):
            raise HTTPException(status_code=409, detail=f"Collection '{data.name}' already exists.")
        raise

    return CollectionInfo(
        id=collection.id,
        name=collection.name,
        description=collection.description,
        document_count=0,
        created_at=collection.created_at,
    )


@router.get("", response_model=list[CollectionInfo])
async def list_collections(db: AsyncSession = Depends(get_db_session)):
    """List all document collections."""
    collections = await get_all_collections(db)
    return [
        CollectionInfo(
            id=c.id,
            name=c.name,
            description=c.description,
            document_count=c.document_count,
            created_at=c.created_at,
        )
        for c in collections
    ]


@router.delete("/{collection_id}")
async def remove_collection(
    collection_id: str,
    db: AsyncSession = Depends(get_db_session),
):
    """Delete a collection and all its documents/vectors."""
    success = await delete_collection_by_id(db, collection_id)
    if not success:
        raise HTTPException(status_code=404, detail="Collection not found.")
    return {"message": "Collection deleted successfully.", "id": collection_id}
