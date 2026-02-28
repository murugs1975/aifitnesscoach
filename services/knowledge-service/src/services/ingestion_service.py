"""Document ingestion service for processing and storing documents."""

import hashlib
import io
import uuid
from datetime import datetime, timezone
from typing import Any, BinaryIO, Dict, List, Optional

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import async_session
from shared.libraries.db.models.knowledge import KnowledgeChunk, KnowledgeDocument
from src.models.documents import Document, DocumentChunk, DocumentStatus
from src.services.embedding_service import embedding_service
from src.services.event_publisher import event_publisher
from src.utils.config import settings
from src.utils.logging import get_logger

logger = get_logger(__name__)


class IngestionService:
    """Service for ingesting, processing, and indexing documents."""

    def __init__(self) -> None:
        """Initialize the ingestion service."""
        pass

    async def ingest_document(
        self,
        file: BinaryIO,
        filename: str,
        content_type: str,
        title: str,
        category: str,
        metadata: Optional[Dict[str, Any]] = None,
        tags: Optional[List[str]] = None,
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None,
    ) -> Document:
        """
        Main entry point for document ingestion.

        Args:
            file: File-like object containing the document.
            filename: Original filename.
            content_type: MIME type of the document.
            title: Document title.
            category: Document category.
            metadata: Optional additional metadata.
            tags: Optional tags for the document.

        Returns:
            Created Document object.
        """
        doc_id = uuid.uuid4().hex
        file_content = file.read()
        file_size = len(file_content)

        logger.info(
            "Starting document ingestion",
            doc_id=doc_id,
            filename=filename,
            content_type=content_type,
            file_size=file_size,
        )

        # Resolve chunk settings (use provided or fall back to global config)
        effective_chunk_size = chunk_size or settings.chunk_size
        effective_chunk_overlap = chunk_overlap or settings.chunk_overlap

        # Create initial document record (store chunk settings in metadata)
        doc_metadata = metadata or {}
        doc_metadata["chunk_size"] = effective_chunk_size
        doc_metadata["chunk_overlap"] = effective_chunk_overlap

        document = Document(
            id=doc_id,
            title=title,
            filename=filename,
            content_type=content_type,
            category=category,
            status=DocumentStatus.PROCESSING,
            chunk_count=0,
            file_size_bytes=file_size,
            metadata=doc_metadata,
            tags=tags or [],
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )

        # Store initial document record
        async with async_session() as session:
            await self._store_document(session, document)

        # Publish upload event
        event_publisher.publish_event("knowledge.document.uploaded", {
            "documentId": doc_id,
            "filename": filename,
            "contentType": content_type,
            "category": category,
            "fileSize": file_size,
        })

        try:
            # Upload to GCS if bucket is configured
            storage_path = None
            if settings.gcs_bucket:
                storage_path = await self._upload_to_storage(
                    file_content, doc_id, filename
                )
                document.storage_path = storage_path

            # Extract text content
            text_content = await self.extract_text(
                io.BytesIO(file_content), filename, content_type
            )

            if not text_content or not text_content.strip():
                raise ValueError("No text content could be extracted from document")

            # Chunk the text using the effective settings
            chunks = await self.chunk_text(
                text_content, doc_id,
                chunk_size=effective_chunk_size,
                chunk_overlap=effective_chunk_overlap,
            )

            if not chunks:
                raise ValueError("No chunks created from document")

            # Generate embeddings and store chunks
            async with async_session() as session:
                await self.store_chunks(session, chunks, doc_id)

            # Update document status
            document.status = DocumentStatus.INDEXED
            document.chunk_count = len(chunks)
            document.indexed_at = datetime.now(timezone.utc)
            document.updated_at = datetime.now(timezone.utc)
            document.storage_path = storage_path

            async with async_session() as session:
                await self._update_document(session, document)

            logger.info(
                "Document ingestion completed",
                doc_id=doc_id,
                chunk_count=len(chunks),
            )

            # Publish indexed event
            event_publisher.publish_event("knowledge.document.indexed", {
                "documentId": doc_id,
                "chunkCount": len(chunks),
                "indexingTimeMs": int(
                    (datetime.now(timezone.utc) - document.created_at).total_seconds() * 1000
                ),
            })

            # Invalidate retrieval cache so new chunks are discoverable
            from src.services.retrieval_service import retrieval_service
            retrieval_service._invalidate_cache(category)

            return document

        except Exception as e:
            logger.error(
                "Document ingestion failed",
                doc_id=doc_id,
                error=str(e),
            )
            document.status = DocumentStatus.FAILED
            document.error_message = str(e)
            document.updated_at = datetime.now(timezone.utc)
            async with async_session() as session:
                await self._update_document(session, document)
            raise

    async def extract_text(
        self, file: BinaryIO, filename: str, content_type: str
    ) -> str:
        """
        Extract text content from various document formats.

        Args:
            file: File-like object.
            filename: Original filename for extension detection.
            content_type: MIME type of the document.

        Returns:
            Extracted text content.
        """
        file_ext = filename.lower().split(".")[-1] if "." in filename else ""

        logger.debug(
            "Extracting text",
            filename=filename,
            content_type=content_type,
            extension=file_ext,
        )

        try:
            if file_ext == "pdf" or content_type == "application/pdf":
                return await self._extract_from_pdf(file)
            elif file_ext == "docx" or content_type in [
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            ]:
                return await self._extract_from_docx(file)
            elif file_ext in ["txt", "md"] or content_type.startswith("text/"):
                return await self._extract_from_text(file)
            else:
                raise ValueError(f"Unsupported file type: {file_ext} ({content_type})")

        except Exception as e:
            logger.error(
                "Text extraction failed",
                filename=filename,
                error=str(e),
            )
            raise

    async def _extract_from_pdf(self, file: BinaryIO) -> str:
        """Extract text from PDF file."""
        try:
            from pypdf import PdfReader

            reader = PdfReader(file)
            text_parts = []

            for page_num, page in enumerate(reader.pages):
                try:
                    text = page.extract_text()
                    if text:
                        text_parts.append(text)
                except Exception as e:
                    logger.warning(
                        "Failed to extract text from PDF page",
                        page=page_num,
                        error=str(e),
                    )

            return "\n\n".join(text_parts)

        except Exception as e:
            logger.error("PDF extraction failed", error=str(e))
            raise

    async def _extract_from_docx(self, file: BinaryIO) -> str:
        """Extract text from DOCX file."""
        try:
            from docx import Document as DocxDocument

            doc = DocxDocument(file)
            text_parts = []

            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_parts.append(paragraph.text)

            # Also extract from tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                    if row_text:
                        text_parts.append(" | ".join(row_text))

            return "\n\n".join(text_parts)

        except Exception as e:
            logger.error("DOCX extraction failed", error=str(e))
            raise

    async def _extract_from_text(self, file: BinaryIO) -> str:
        """Extract text from plain text file."""
        try:
            content = file.read()
            if isinstance(content, bytes):
                # Try UTF-8 first, then fall back to latin-1
                try:
                    return content.decode("utf-8")
                except UnicodeDecodeError:
                    return content.decode("latin-1")
            return content

        except Exception as e:
            logger.error("Text extraction failed", error=str(e))
            raise

    async def chunk_text(
        self,
        text: str,
        doc_id: str,
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None,
    ) -> List[DocumentChunk]:
        """
        Split text into overlapping chunks.

        Args:
            text: Full text content.
            doc_id: Document ID for the chunks.
            chunk_size: Size of each chunk in characters.
            chunk_overlap: Overlap between chunks.

        Returns:
            List of DocumentChunk objects (without embeddings yet).
        """
        chunk_size = chunk_size or settings.chunk_size
        chunk_overlap = chunk_overlap or settings.chunk_overlap

        logger.debug(
            "Chunking text",
            text_length=len(text),
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )

        chunks: List[DocumentChunk] = []

        # Clean the text
        text = text.strip()
        if not text:
            return chunks

        # Split into sentences for more natural boundaries
        sentences = self._split_into_sentences(text)

        current_chunk = ""
        current_start = 0
        char_position = 0

        for sentence in sentences:
            # If adding this sentence would exceed chunk size
            if current_chunk and len(current_chunk) + len(sentence) > chunk_size:
                # Save current chunk
                chunk_id = self._generate_chunk_id(doc_id, len(chunks))
                chunks.append(
                    DocumentChunk(
                        id=chunk_id,
                        document_id=doc_id,
                        content=current_chunk.strip(),
                        chunk_index=len(chunks),
                        start_char=current_start,
                        end_char=char_position,
                        created_at=datetime.now(timezone.utc),
                    )
                )

                # Check max chunks limit
                if len(chunks) >= settings.max_chunks_per_document:
                    logger.warning(
                        "Max chunks limit reached",
                        doc_id=doc_id,
                        max_chunks=settings.max_chunks_per_document,
                    )
                    break

                # Start new chunk with overlap
                overlap_text = self._get_overlap_text(current_chunk, chunk_overlap)
                current_chunk = overlap_text + sentence
                current_start = char_position - len(overlap_text)
            else:
                current_chunk += sentence

            char_position += len(sentence)

        # Don't forget the last chunk
        if current_chunk.strip() and len(chunks) < settings.max_chunks_per_document:
            chunk_id = self._generate_chunk_id(doc_id, len(chunks))
            chunks.append(
                DocumentChunk(
                    id=chunk_id,
                    document_id=doc_id,
                    content=current_chunk.strip(),
                    chunk_index=len(chunks),
                    start_char=current_start,
                    end_char=char_position,
                    created_at=datetime.now(timezone.utc),
                )
            )

        logger.info(
            "Text chunking completed",
            doc_id=doc_id,
            total_chunks=len(chunks),
            avg_chunk_size=sum(len(c.content) for c in chunks) // len(chunks) if chunks else 0,
        )

        return chunks

    def _split_into_sentences(self, text: str) -> List[str]:
        """Split text into sentences, preserving sentence endings."""
        import re

        # Simple sentence splitting - split on common sentence endings
        # Keep the delimiter with the preceding text
        sentences = re.split(r"(?<=[.!?])\s+", text)

        # Ensure no empty sentences and add space back
        result = []
        for s in sentences:
            s = s.strip()
            if s:
                result.append(s + " ")

        return result

    def _get_overlap_text(self, text: str, overlap_size: int) -> str:
        """Get the overlap text from the end of a chunk."""
        if overlap_size <= 0 or not text:
            return ""

        # Try to get overlap at word boundaries
        words = text.split()
        overlap_text = ""

        for word in reversed(words):
            if len(overlap_text) + len(word) + 1 <= overlap_size:
                overlap_text = word + " " + overlap_text
            else:
                break

        return overlap_text.strip() + " " if overlap_text else ""

    def _generate_chunk_id(self, doc_id: str, chunk_index: int) -> str:
        """Generate a unique chunk ID."""
        content = f"{doc_id}:{chunk_index}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]

    async def store_chunks(
        self, session: AsyncSession, chunks: List[DocumentChunk], doc_id: str
    ) -> None:
        """
        Generate embeddings and store chunks in PostgreSQL.

        Args:
            session: SQLAlchemy async session.
            chunks: List of document chunks (without embeddings).
            doc_id: Parent document ID.
        """
        if not chunks:
            return

        logger.info(
            "Storing chunks with embeddings",
            doc_id=doc_id,
            chunk_count=len(chunks),
        )

        # Generate embeddings in batch
        texts = [chunk.content for chunk in chunks]
        embeddings = await embedding_service.batch_generate_embeddings(texts)

        # Store each chunk with its embedding via SQLAlchemy
        for chunk, embedding in zip(chunks, embeddings):
            chunk.embedding = embedding
            db_chunk = KnowledgeChunk(
                id=chunk.id,
                document_id=chunk.document_id,
                content=chunk.content,
                chunk_index=chunk.chunk_index,
                start_char=chunk.start_char,
                end_char=chunk.end_char,
                embedding=embedding,
                metadata_={},
                created_at=chunk.created_at,
            )
            session.add(db_chunk)

        await session.commit()

        logger.info(
            "Chunks stored successfully",
            doc_id=doc_id,
            chunk_count=len(chunks),
        )

    async def _store_document(self, session: AsyncSession, document: Document) -> None:
        """Store a new document record in PostgreSQL."""
        db_doc = KnowledgeDocument(
            id=document.id,
            title=document.title,
            filename=document.filename,
            content_type=document.content_type,
            category=document.category,
            status=document.status.value if isinstance(document.status, DocumentStatus) else document.status,
            chunk_count=document.chunk_count,
            file_size_bytes=document.file_size_bytes,
            metadata_=document.metadata,
            tags=document.tags,
            storage_path=document.storage_path,
            error_message=document.error_message,
            created_at=document.created_at,
            updated_at=document.updated_at,
            indexed_at=document.indexed_at,
        )
        session.add(db_doc)
        await session.commit()

    async def _update_document(self, session: AsyncSession, document: Document) -> None:
        """Update an existing document record in PostgreSQL."""
        stmt = (
            update(KnowledgeDocument)
            .where(KnowledgeDocument.id == document.id)
            .values(
                title=document.title,
                filename=document.filename,
                content_type=document.content_type,
                category=document.category,
                status=document.status.value if isinstance(document.status, DocumentStatus) else document.status,
                chunk_count=document.chunk_count,
                file_size_bytes=document.file_size_bytes,
                metadata_=document.metadata,
                tags=document.tags,
                storage_path=document.storage_path,
                error_message=document.error_message,
                updated_at=document.updated_at,
                indexed_at=document.indexed_at,
            )
        )
        await session.execute(stmt)
        await session.commit()

    async def _upload_to_storage(
        self, content: bytes, doc_id: str, filename: str
    ) -> str:
        """Upload document to Cloud Storage."""
        try:
            from google.cloud import storage

            client = storage.Client(project=settings.gcp_project_id)
            bucket = client.bucket(settings.gcs_bucket)
            blob_path = f"{settings.gcs_documents_prefix}{doc_id}/{filename}"
            blob = bucket.blob(blob_path)
            blob.upload_from_string(content)

            logger.debug(
                "Document uploaded to storage",
                doc_id=doc_id,
                path=blob_path,
            )

            return blob_path

        except Exception as e:
            logger.error(
                "Failed to upload to storage",
                doc_id=doc_id,
                error=str(e),
            )
            raise

    async def delete_document(self, doc_id: str) -> bool:
        """
        Delete a document and its chunks.

        Args:
            doc_id: Document ID to delete.

        Returns:
            True if deletion was successful.
        """
        logger.info("Deleting document", doc_id=doc_id)

        try:
            async with async_session() as session:
                # Fetch the document first (to get storage_path before deletion)
                result = await session.execute(
                    select(KnowledgeDocument).where(KnowledgeDocument.id == doc_id)
                )
                db_doc = result.scalar_one_or_none()

                if not db_doc:
                    raise ValueError(f"Document not found: {doc_id}")

                storage_path = db_doc.storage_path

                # Delete chunks first (CASCADE should handle this, but be explicit)
                await session.execute(
                    delete(KnowledgeChunk).where(KnowledgeChunk.document_id == doc_id)
                )

                # Delete from GCS if exists
                if storage_path and settings.gcs_bucket:
                    try:
                        from google.cloud import storage

                        client = storage.Client(project=settings.gcp_project_id)
                        bucket = client.bucket(settings.gcs_bucket)
                        blob = bucket.blob(storage_path)
                        blob.delete()
                    except Exception as e:
                        logger.warning(
                            "Failed to delete from storage",
                            doc_id=doc_id,
                            error=str(e),
                        )

                # Delete document record
                await session.execute(
                    delete(KnowledgeDocument).where(KnowledgeDocument.id == doc_id)
                )
                await session.commit()

            logger.info("Document deleted successfully", doc_id=doc_id)

            # Publish deleted event
            event_publisher.publish_event("knowledge.document.deleted", {
                "documentId": doc_id,
            })

            # Invalidate retrieval cache since chunks have been removed
            from src.services.retrieval_service import retrieval_service
            retrieval_service._invalidate_cache()

            return True

        except Exception as e:
            logger.error("Failed to delete document", doc_id=doc_id, error=str(e))
            raise

    async def reindex_document(self, doc_id: str) -> Document:
        """
        Re-index an existing document.

        Args:
            doc_id: Document ID to re-index.

        Returns:
            Updated Document object.
        """
        logger.info("Re-indexing document", doc_id=doc_id)

        # Get existing document
        async with async_session() as session:
            result = await session.execute(
                select(KnowledgeDocument).where(KnowledgeDocument.id == doc_id)
            )
            db_doc = result.scalar_one_or_none()

        if not db_doc:
            raise ValueError(f"Document not found: {doc_id}")

        document = Document(
            id=db_doc.id,
            title=db_doc.title,
            filename=db_doc.filename,
            content_type=db_doc.content_type,
            category=db_doc.category,
            status=db_doc.status,
            chunk_count=db_doc.chunk_count,
            file_size_bytes=db_doc.file_size_bytes,
            metadata=db_doc.metadata_,
            tags=db_doc.tags or [],
            storage_path=db_doc.storage_path,
            error_message=db_doc.error_message,
            created_at=db_doc.created_at,
            updated_at=db_doc.updated_at,
            indexed_at=db_doc.indexed_at,
        )

        # Update status to processing
        document.status = DocumentStatus.PROCESSING
        document.updated_at = datetime.now(timezone.utc)
        async with async_session() as session:
            await self._update_document(session, document)

        try:
            # Delete existing chunks
            async with async_session() as session:
                await session.execute(
                    delete(KnowledgeChunk).where(KnowledgeChunk.document_id == doc_id)
                )
                await session.commit()

            # Get content from storage
            if not document.storage_path or not settings.gcs_bucket:
                raise ValueError("Document content not available for re-indexing")

            from google.cloud import storage

            client = storage.Client(project=settings.gcp_project_id)
            bucket = client.bucket(settings.gcs_bucket)
            blob = bucket.blob(document.storage_path)
            content = blob.download_as_bytes()

            # Re-extract and re-chunk
            text_content = await self.extract_text(
                io.BytesIO(content),
                document.filename,
                document.content_type,
            )

            chunks = await self.chunk_text(text_content, doc_id)
            async with async_session() as session:
                await self.store_chunks(session, chunks, doc_id)

            # Update document
            document.status = DocumentStatus.INDEXED
            document.chunk_count = len(chunks)
            document.indexed_at = datetime.now(timezone.utc)
            document.updated_at = datetime.now(timezone.utc)
            document.error_message = None

            async with async_session() as session:
                await self._update_document(session, document)

            logger.info(
                "Document re-indexed successfully",
                doc_id=doc_id,
                chunk_count=len(chunks),
            )

            return document

        except Exception as e:
            logger.error("Re-indexing failed", doc_id=doc_id, error=str(e))
            document.status = DocumentStatus.FAILED
            document.error_message = str(e)
            document.updated_at = datetime.now(timezone.utc)
            async with async_session() as session:
                await self._update_document(session, document)
            raise


# Global singleton instance
ingestion_service = IngestionService()
