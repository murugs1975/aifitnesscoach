"""Document management API endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import async_session
from shared.libraries.db.models.knowledge import KnowledgeDocument
from src.models.documents import (
    Document,
    DocumentCategory,
    DocumentListResponse,
    DocumentStatus,
)
from src.services.ingestion_service import ingestion_service
from src.utils.auth import TokenData, require_admin_role
from src.utils.config import settings
from src.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/knowledge/documents", tags=["documents"])


@router.post(
    "",
    response_model=Document,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and ingest document",
    description="Upload a document file for processing, chunking, and indexing.",
)
async def upload_document(
    file: UploadFile = File(..., description="Document file to upload"),
    title: str = Form(..., min_length=1, max_length=500, description="Document title"),
    category: DocumentCategory = Form(
        default=DocumentCategory.GENERAL, description="Document category"
    ),
    tags: Optional[str] = Form(default=None, description="Comma-separated tags"),
    chunk_size: Optional[int] = Form(default=None, description="Chunk size in chars (100-2000)"),
    chunk_overlap: Optional[int] = Form(default=None, description="Chunk overlap in chars (0-200)"),
    current_user: TokenData = Depends(require_admin_role),
) -> Document:
    """
    Upload and ingest a document.

    Supported file types: PDF, DOCX, TXT, MD
    """
    # Validate file type
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename is required",
        )

    file_ext = file.filename.lower().split(".")[-1] if "." in file.filename else ""
    if f".{file_ext}" not in settings.allowed_file_types_list:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type: .{file_ext}. Allowed: {settings.allowed_file_types}",
        )

    # Check file size
    content = await file.read()
    if len(content) > settings.max_file_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large. Maximum size: {settings.max_file_size_mb}MB",
        )

    # Reset file position for reading
    await file.seek(0)

    # Parse tags
    tag_list = []
    if tags:
        tag_list = [t.strip() for t in tags.split(",") if t.strip()]

    logger.info(
        "Document upload initiated",
        filename=file.filename,
        content_type=file.content_type,
        size=len(content),
        category=category.value,
    )

    try:
        document = await ingestion_service.ingest_document(
            file=file.file,
            filename=file.filename,
            content_type=file.content_type or "application/octet-stream",
            title=title,
            category=category.value,
            tags=tag_list,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )
        return document

    except ValueError as e:
        logger.warning("Document ingestion validation error", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.error("Document ingestion failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process document",
        )


@router.get(
    "",
    response_model=DocumentListResponse,
    summary="List documents",
    description="List all documents with pagination and optional filtering.",
)
async def list_documents(
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    category: Optional[str] = Query(default=None, description="Filter by category"),
    status_filter: Optional[DocumentStatus] = Query(
        default=None, alias="status", description="Filter by status"
    ),
    current_user: TokenData = Depends(require_admin_role),
) -> DocumentListResponse:
    """List documents with pagination."""
    logger.debug(
        "Listing documents",
        page=page,
        page_size=page_size,
        category=category,
        status=status_filter,
    )

    try:
        async with async_session() as session:
            # Build base query
            query = select(KnowledgeDocument)
            count_query = select(func.count(KnowledgeDocument.id))

            if category:
                query = query.where(KnowledgeDocument.category == category)
                count_query = count_query.where(KnowledgeDocument.category == category)

            if status_filter:
                query = query.where(KnowledgeDocument.status == status_filter.value)
                count_query = count_query.where(KnowledgeDocument.status == status_filter.value)

            # Get total count
            total_result = await session.execute(count_query)
            total = total_result.scalar() or 0

            # Order by created_at descending and apply pagination
            offset = (page - 1) * page_size
            query = (
                query
                .order_by(KnowledgeDocument.created_at.desc())
                .offset(offset)
                .limit(page_size)
            )

            result = await session.execute(query)
            db_docs = result.scalars().all()

        documents = []
        for db_doc in db_docs:
            documents.append(Document(
                id=db_doc.id,
                title=db_doc.title,
                filename=db_doc.filename,
                content_type=db_doc.content_type,
                category=db_doc.category,
                status=db_doc.status,
                chunk_count=db_doc.chunk_count,
                file_size_bytes=db_doc.file_size_bytes or 0,
                metadata=db_doc.metadata_,
                tags=db_doc.tags or [],
                storage_path=db_doc.storage_path,
                error_message=db_doc.error_message,
                created_at=db_doc.created_at,
                updated_at=db_doc.updated_at,
                indexed_at=db_doc.indexed_at,
            ))

        has_next = offset + page_size < total

        return DocumentListResponse(
            documents=documents,
            total=total,
            page=page,
            page_size=page_size,
            has_next=has_next,
        )

    except Exception as e:
        logger.error("Failed to list documents", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve documents",
        )


@router.get(
    "/{document_id}",
    response_model=Document,
    summary="Get document details",
    description="Get detailed information about a specific document.",
)
async def get_document(
    document_id: str,
    current_user: TokenData = Depends(require_admin_role),
) -> Document:
    """Get document by ID."""
    logger.debug("Getting document", document_id=document_id)

    try:
        async with async_session() as session:
            result = await session.execute(
                select(KnowledgeDocument).where(KnowledgeDocument.id == document_id)
            )
            db_doc = result.scalar_one_or_none()

        if not db_doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Document not found: {document_id}",
            )

        return Document(
            id=db_doc.id,
            title=db_doc.title,
            filename=db_doc.filename,
            content_type=db_doc.content_type,
            category=db_doc.category,
            status=db_doc.status,
            chunk_count=db_doc.chunk_count,
            file_size_bytes=db_doc.file_size_bytes or 0,
            metadata=db_doc.metadata_,
            tags=db_doc.tags or [],
            storage_path=db_doc.storage_path,
            error_message=db_doc.error_message,
            created_at=db_doc.created_at,
            updated_at=db_doc.updated_at,
            indexed_at=db_doc.indexed_at,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get document", document_id=document_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve document",
        )


@router.get(
    "/{document_id}/chunks",
    summary="Get document chunks",
    description="Get all vector chunks for a document, including content and metadata.",
)
async def get_document_chunks(
    document_id: str,
    current_user: TokenData = Depends(require_admin_role),
):
    """Get all chunks for a document."""
    logger.debug("Getting chunks for document", document_id=document_id)

    try:
        async with async_session() as session:
            # Verify document exists
            doc_result = await session.execute(
                select(KnowledgeDocument).where(KnowledgeDocument.id == document_id)
            )
            db_doc = doc_result.scalar_one_or_none()
            if not db_doc:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Document not found: {document_id}",
                )

            # Get chunks
            from shared.libraries.db.models.knowledge import KnowledgeChunk
            chunk_result = await session.execute(
                select(KnowledgeChunk)
                .where(KnowledgeChunk.document_id == document_id)
                .order_by(KnowledgeChunk.chunk_index)
            )
            db_chunks = chunk_result.scalars().all()

        chunks = []
        for chunk in db_chunks:
            chunks.append({
                "id": chunk.id,
                "document_id": chunk.document_id,
                "content": chunk.content,
                "chunk_index": chunk.chunk_index,
                "start_char": chunk.start_char,
                "end_char": chunk.end_char,
                "has_embedding": chunk.embedding is not None,
                "metadata": chunk.metadata_,
                "created_at": chunk.created_at.isoformat() if chunk.created_at else None,
            })

        return {
            "document_id": document_id,
            "document_title": db_doc.title,
            "status": db_doc.status,
            "total_chunks": len(chunks),
            "chunk_size_used": db_doc.metadata_.get("chunk_size") if db_doc.metadata_ else None,
            "chunk_overlap_used": db_doc.metadata_.get("chunk_overlap") if db_doc.metadata_ else None,
            "chunks": chunks,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get chunks", document_id=document_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve chunks",
        )


@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete document",
    description="Delete a document and all its chunks.",
)
async def delete_document(
    document_id: str,
    current_user: TokenData = Depends(require_admin_role),
) -> None:
    """Delete document by ID."""
    logger.info("Deleting document", document_id=document_id)

    try:
        # Check if document exists
        async with async_session() as session:
            result = await session.execute(
                select(KnowledgeDocument.id).where(KnowledgeDocument.id == document_id)
            )
            exists = result.scalar_one_or_none()

        if not exists:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Document not found: {document_id}",
            )

        await ingestion_service.delete_document(document_id)

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to delete document", document_id=document_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete document",
        )


@router.post(
    "/{document_id}/reindex",
    response_model=Document,
    summary="Re-index document",
    description="Trigger re-indexing of an existing document.",
)
async def reindex_document(
    document_id: str,
    current_user: TokenData = Depends(require_admin_role),
) -> Document:
    """Re-index document by ID."""
    logger.info("Re-indexing document", document_id=document_id)

    try:
        # Check if document exists
        async with async_session() as session:
            result = await session.execute(
                select(KnowledgeDocument.id).where(KnowledgeDocument.id == document_id)
            )
            exists = result.scalar_one_or_none()

        if not exists:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Document not found: {document_id}",
            )

        document = await ingestion_service.reindex_document(document_id)
        return document

    except HTTPException:
        raise
    except ValueError as e:
        logger.warning("Re-index validation error", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.error(
            "Failed to re-index document", document_id=document_id, error=str(e)
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to re-index document",
        )
