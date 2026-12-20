
"""API routes for persistent memory and knowledge management."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from src.api.dependencies.auth import get_current_user
from src.memory.models import MemoryType
from src.schemas.memory_knowledge import (
    MemoryCreateRequest,
    MemoryResponse,
    MemorySearchRequestSchema,
    MemorySearchItem,
    MemorySearchResponse,
    KnowledgeIngestRequest,
    KnowledgeIngestResponse,
    KnowledgeSearchRequest,
    KnowledgeSearchItem,
    KnowledgeSearchResponse,
    KnowledgeDeleteResponse,
)
from src.services.memory_knowledge_service import (
    MemoryKnowledgeService,
)


router = APIRouter(
    prefix="/memory-knowledge",
    tags=["Memory and Knowledge Management"],
)


memory_knowledge_service = MemoryKnowledgeService()


def get_memory_knowledge_service() -> MemoryKnowledgeService:
    return memory_knowledge_service


@router.post(
    "/memories",
    response_model=MemoryResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_memory(
    request: MemoryCreateRequest,
    current_user=Depends(get_current_user),
    service: MemoryKnowledgeService = Depends(
        get_memory_knowledge_service
    ),
):
    try:
        memory = service.create_memory(
            tenant_id=current_user.tenant_id,
            user_id=current_user.id,
            content=request.content,
            memory_type=request.memory_type,
            source=request.source,
            importance=request.importance,
            metadata=request.metadata,
        )

        return MemoryResponse(**memory.model_dump())

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc


@router.post(
    "/memories/search",
    response_model=MemorySearchResponse,
)
def search_memories(
    request: MemorySearchRequestSchema,
    current_user=Depends(get_current_user),
    service: MemoryKnowledgeService = Depends(
        get_memory_knowledge_service
    ),
):
    results = service.search_memories(
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        query=request.query,
        memory_types=request.memory_types,
        limit=request.limit,
    )

    items = [
        MemorySearchItem(
            memory=MemoryResponse(
                **result.memory.model_dump()
            ),
            relevance_score=result.relevance_score,
        )
        for result in results
    ]

    return MemorySearchResponse(
        results=items,
        total=len(items),
    )


@router.delete(
    "/memories/{memory_id}",
    status_code=status.HTTP_200_OK,
)
def delete_memory(
    memory_id: UUID,
    current_user=Depends(get_current_user),
    service: MemoryKnowledgeService = Depends(
        get_memory_knowledge_service
    ),
):
    deleted = service.delete_memory(
        memory_id=memory_id,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
    )

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Memory was not found.",
        )

    return {
        "memory_id": str(memory_id),
        "status": "deleted",
    }


@router.post(
    "/knowledge",
    response_model=KnowledgeIngestResponse,
    status_code=status.HTTP_201_CREATED,
)
def ingest_knowledge(
    request: KnowledgeIngestRequest,
    current_user=Depends(get_current_user),
    service: MemoryKnowledgeService = Depends(
        get_memory_knowledge_service
    ),
):
    try:
        document, indexed_chunks = service.ingest_knowledge(
            tenant_id=current_user.tenant_id,
            user_id=current_user.id,
            title=request.title,
            content=request.content,
            source=request.source,
            metadata=request.metadata,
        )

        return KnowledgeIngestResponse(
            document_id=document.document_id,
            title=document.title,
            indexed_chunks=indexed_chunks,
            status="indexed",
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc


@router.post(
    "/knowledge/search",
    response_model=KnowledgeSearchResponse,
)
def search_knowledge(
    request: KnowledgeSearchRequest,
    current_user=Depends(get_current_user),
    service: MemoryKnowledgeService = Depends(
        get_memory_knowledge_service
    ),
):
    try:
        results = service.search_knowledge(
            tenant_id=current_user.tenant_id,
            user_id=current_user.id,
            query=request.query,
            limit=request.limit,
        )

        items = [
            KnowledgeSearchItem(
                chunk_id=result.chunk.chunk_id,
                document_id=result.chunk.document_id,
                title=result.chunk.title,
                content=result.chunk.content,
                chunk_index=result.chunk.chunk_index,
                distance=result.distance,
                relevance_score=result.relevance_score,
                metadata=result.chunk.metadata,
            )
            for result in results
        ]

        return KnowledgeSearchResponse(
            results=items,
            total=len(items),
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc


@router.delete(
    "/knowledge/{document_id}",
    response_model=KnowledgeDeleteResponse,
)
def delete_knowledge(
    document_id: UUID,
    current_user=Depends(get_current_user),
    service: MemoryKnowledgeService = Depends(
        get_memory_knowledge_service
    ),
):
    deleted_chunks = service.delete_knowledge(
        tenant_id=current_user.tenant_id,
        document_id=document_id,
    )

    if deleted_chunks == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Knowledge document was not found.",
        )

    return KnowledgeDeleteResponse(
        document_id=document_id,
        deleted_chunks=deleted_chunks,
        status="deleted",
    )
