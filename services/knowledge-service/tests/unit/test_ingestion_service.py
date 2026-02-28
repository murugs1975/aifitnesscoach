"""Unit tests for the ingestion service."""

import io
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.models.documents import Document, DocumentChunk, DocumentStatus
from src.services.ingestion_service import IngestionService


class TestTextExtraction:
    """Tests for text extraction from different file types."""

    @pytest.fixture
    def ingestion_service(self):
        """Create an IngestionService instance."""
        with patch("src.services.ingestion_service.firestore"):
            with patch("src.services.ingestion_service.storage"):
                service = IngestionService()
                yield service

    @pytest.mark.asyncio
    async def test_extract_text_from_txt_file(self, ingestion_service):
        """Test text extraction from plain text file."""
        content = b"This is a plain text file content.\nWith multiple lines."
        file = io.BytesIO(content)

        result = await ingestion_service.extract_text(
            file, "test.txt", "text/plain"
        )

        assert result == "This is a plain text file content.\nWith multiple lines."

    @pytest.mark.asyncio
    async def test_extract_text_from_md_file(self, ingestion_service):
        """Test text extraction from markdown file."""
        content = b"# Heading\n\nThis is **markdown** content."
        file = io.BytesIO(content)

        result = await ingestion_service.extract_text(
            file, "readme.md", "text/markdown"
        )

        assert "# Heading" in result
        assert "**markdown**" in result

    @pytest.mark.asyncio
    async def test_extract_text_from_txt_with_utf8(self, ingestion_service):
        """Test text extraction with UTF-8 encoding."""
        content = "Unicode content: \u00e9\u00e0\u00fc\u00f1".encode("utf-8")
        file = io.BytesIO(content)

        result = await ingestion_service.extract_text(
            file, "unicode.txt", "text/plain"
        )

        assert "\u00e9\u00e0\u00fc\u00f1" in result

    @pytest.mark.asyncio
    async def test_extract_text_from_txt_with_latin1(self, ingestion_service):
        """Test text extraction falls back to latin-1 encoding."""
        # Create bytes that are valid latin-1 but not UTF-8
        content = bytes([0xe9, 0xe0, 0xfc, 0xf1])  # latin-1 encoded
        file = io.BytesIO(content)

        result = await ingestion_service.extract_text(
            file, "latin.txt", "text/plain"
        )

        assert result is not None
        assert len(result) == 4

    @pytest.mark.asyncio
    async def test_extract_text_from_pdf(self, ingestion_service):
        """Test text extraction from PDF file."""
        with patch("src.services.ingestion_service.PdfReader") as mock_pdf:
            mock_page = MagicMock()
            mock_page.extract_text.return_value = "PDF content here"
            mock_reader = MagicMock()
            mock_reader.pages = [mock_page]
            mock_pdf.return_value = mock_reader

            file = io.BytesIO(b"fake pdf content")

            result = await ingestion_service.extract_text(
                file, "document.pdf", "application/pdf"
            )

            assert result == "PDF content here"

    @pytest.mark.asyncio
    async def test_extract_text_from_pdf_multiple_pages(self, ingestion_service):
        """Test text extraction from multi-page PDF."""
        with patch("src.services.ingestion_service.PdfReader") as mock_pdf:
            mock_page1 = MagicMock()
            mock_page1.extract_text.return_value = "Page 1 content"
            mock_page2 = MagicMock()
            mock_page2.extract_text.return_value = "Page 2 content"
            mock_reader = MagicMock()
            mock_reader.pages = [mock_page1, mock_page2]
            mock_pdf.return_value = mock_reader

            file = io.BytesIO(b"fake pdf content")

            result = await ingestion_service.extract_text(
                file, "multipage.pdf", "application/pdf"
            )

            assert "Page 1 content" in result
            assert "Page 2 content" in result

    @pytest.mark.asyncio
    async def test_extract_text_from_pdf_handles_page_error(self, ingestion_service):
        """Test PDF extraction handles individual page errors."""
        with patch("src.services.ingestion_service.PdfReader") as mock_pdf:
            mock_page1 = MagicMock()
            mock_page1.extract_text.return_value = "Good page"
            mock_page2 = MagicMock()
            mock_page2.extract_text.side_effect = Exception("Page error")
            mock_page3 = MagicMock()
            mock_page3.extract_text.return_value = "Another good page"
            mock_reader = MagicMock()
            mock_reader.pages = [mock_page1, mock_page2, mock_page3]
            mock_pdf.return_value = mock_reader

            file = io.BytesIO(b"fake pdf content")

            result = await ingestion_service.extract_text(
                file, "error.pdf", "application/pdf"
            )

            assert "Good page" in result
            assert "Another good page" in result

    @pytest.mark.asyncio
    async def test_extract_text_from_docx(self, ingestion_service):
        """Test text extraction from DOCX file."""
        with patch("src.services.ingestion_service.DocxDocument") as mock_docx:
            mock_para1 = MagicMock()
            mock_para1.text = "First paragraph"
            mock_para2 = MagicMock()
            mock_para2.text = "Second paragraph"
            mock_doc = MagicMock()
            mock_doc.paragraphs = [mock_para1, mock_para2]
            mock_doc.tables = []
            mock_docx.return_value = mock_doc

            file = io.BytesIO(b"fake docx content")

            result = await ingestion_service.extract_text(
                file,
                "document.docx",
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )

            assert "First paragraph" in result
            assert "Second paragraph" in result

    @pytest.mark.asyncio
    async def test_extract_text_from_docx_with_tables(self, ingestion_service):
        """Test text extraction from DOCX with tables."""
        with patch("src.services.ingestion_service.DocxDocument") as mock_docx:
            mock_para = MagicMock()
            mock_para.text = "Main content"

            mock_cell1 = MagicMock()
            mock_cell1.text = "Cell 1"
            mock_cell2 = MagicMock()
            mock_cell2.text = "Cell 2"
            mock_row = MagicMock()
            mock_row.cells = [mock_cell1, mock_cell2]
            mock_table = MagicMock()
            mock_table.rows = [mock_row]

            mock_doc = MagicMock()
            mock_doc.paragraphs = [mock_para]
            mock_doc.tables = [mock_table]
            mock_docx.return_value = mock_doc

            file = io.BytesIO(b"fake docx content")

            result = await ingestion_service.extract_text(
                file, "with_table.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            )

            assert "Main content" in result
            assert "Cell 1" in result
            assert "Cell 2" in result

    @pytest.mark.asyncio
    async def test_extract_text_unsupported_file_type(self, ingestion_service):
        """Test extraction raises error for unsupported file type."""
        file = io.BytesIO(b"some content")

        with pytest.raises(ValueError, match="Unsupported file type"):
            await ingestion_service.extract_text(
                file, "image.jpg", "image/jpeg"
            )


class TestChunkText:
    """Tests for text chunking functionality."""

    @pytest.fixture
    def ingestion_service(self):
        """Create an IngestionService instance."""
        with patch("src.services.ingestion_service.firestore"):
            with patch("src.services.ingestion_service.storage"):
                service = IngestionService()
                yield service

    @pytest.mark.asyncio
    async def test_chunk_text_basic(self, ingestion_service):
        """Test basic text chunking."""
        text = "This is sentence one. This is sentence two. This is sentence three."
        doc_id = "test-doc-123"

        with patch("src.services.ingestion_service.settings") as mock_settings:
            mock_settings.chunk_size = 100
            mock_settings.chunk_overlap = 20
            mock_settings.max_chunks_per_document = 1000

            chunks = await ingestion_service.chunk_text(text, doc_id)

        assert len(chunks) >= 1
        assert all(isinstance(c, DocumentChunk) for c in chunks)
        assert all(c.document_id == doc_id for c in chunks)

    @pytest.mark.asyncio
    async def test_chunk_text_with_small_chunk_size(self, ingestion_service):
        """Test chunking with small chunk size creates multiple chunks."""
        text = "First sentence here. Second sentence here. Third sentence here. Fourth sentence here."
        doc_id = "test-doc"

        with patch("src.services.ingestion_service.settings") as mock_settings:
            mock_settings.chunk_size = 30
            mock_settings.chunk_overlap = 5
            mock_settings.max_chunks_per_document = 1000

            chunks = await ingestion_service.chunk_text(text, doc_id)

        assert len(chunks) > 1
        # Verify chunk indices are sequential
        for i, chunk in enumerate(chunks):
            assert chunk.chunk_index == i

    @pytest.mark.asyncio
    async def test_chunk_text_empty_text(self, ingestion_service):
        """Test chunking with empty text returns empty list."""
        with patch("src.services.ingestion_service.settings") as mock_settings:
            mock_settings.chunk_size = 500
            mock_settings.chunk_overlap = 50
            mock_settings.max_chunks_per_document = 1000

            chunks = await ingestion_service.chunk_text("", "doc-id")

        assert chunks == []

    @pytest.mark.asyncio
    async def test_chunk_text_whitespace_only(self, ingestion_service):
        """Test chunking with whitespace-only text returns empty list."""
        with patch("src.services.ingestion_service.settings") as mock_settings:
            mock_settings.chunk_size = 500
            mock_settings.chunk_overlap = 50
            mock_settings.max_chunks_per_document = 1000

            chunks = await ingestion_service.chunk_text("   \n\t   ", "doc-id")

        assert chunks == []

    @pytest.mark.asyncio
    async def test_chunk_text_single_chunk(self, ingestion_service):
        """Test that short text creates single chunk."""
        text = "Short text."
        doc_id = "test-doc"

        with patch("src.services.ingestion_service.settings") as mock_settings:
            mock_settings.chunk_size = 500
            mock_settings.chunk_overlap = 50
            mock_settings.max_chunks_per_document = 1000

            chunks = await ingestion_service.chunk_text(text, doc_id)

        assert len(chunks) == 1
        assert chunks[0].content == "Short text."
        assert chunks[0].chunk_index == 0

    @pytest.mark.asyncio
    async def test_chunk_text_custom_sizes(self, ingestion_service):
        """Test chunking with custom chunk size and overlap."""
        text = "A" * 100 + ". " + "B" * 100 + ". " + "C" * 100 + "."
        doc_id = "test-doc"

        chunks = await ingestion_service.chunk_text(
            text, doc_id, chunk_size=150, chunk_overlap=30
        )

        assert len(chunks) > 1

    @pytest.mark.asyncio
    async def test_chunk_text_respects_max_chunks(self, ingestion_service):
        """Test that chunking respects max_chunks_per_document."""
        text = ". ".join(["Sentence " + str(i) for i in range(100)])
        doc_id = "test-doc"

        with patch("src.services.ingestion_service.settings") as mock_settings:
            mock_settings.chunk_size = 30
            mock_settings.chunk_overlap = 5
            mock_settings.max_chunks_per_document = 5

            chunks = await ingestion_service.chunk_text(text, doc_id)

        assert len(chunks) <= 5

    @pytest.mark.asyncio
    async def test_chunk_text_has_unique_ids(self, ingestion_service):
        """Test that each chunk has a unique ID."""
        text = "Sentence one. Sentence two. Sentence three. Sentence four. Sentence five."
        doc_id = "test-doc"

        with patch("src.services.ingestion_service.settings") as mock_settings:
            mock_settings.chunk_size = 20
            mock_settings.chunk_overlap = 5
            mock_settings.max_chunks_per_document = 1000

            chunks = await ingestion_service.chunk_text(text, doc_id)

        chunk_ids = [c.id for c in chunks]
        assert len(chunk_ids) == len(set(chunk_ids))  # All unique


class TestChunkOverlap:
    """Tests for chunk overlap functionality."""

    @pytest.fixture
    def ingestion_service(self):
        """Create an IngestionService instance."""
        with patch("src.services.ingestion_service.firestore"):
            with patch("src.services.ingestion_service.storage"):
                service = IngestionService()
                yield service

    def test_get_overlap_text_basic(self, ingestion_service):
        """Test basic overlap text extraction."""
        text = "word1 word2 word3 word4 word5"
        overlap_size = 15

        result = ingestion_service._get_overlap_text(text, overlap_size)

        # Should get last few words that fit in overlap_size
        assert len(result) <= overlap_size + 1  # +1 for trailing space
        assert "word5" in result or "word4" in result

    def test_get_overlap_text_zero_overlap(self, ingestion_service):
        """Test overlap with zero overlap size."""
        text = "Some text here"
        result = ingestion_service._get_overlap_text(text, 0)

        assert result == ""

    def test_get_overlap_text_empty_text(self, ingestion_service):
        """Test overlap with empty text."""
        result = ingestion_service._get_overlap_text("", 50)

        assert result == ""

    def test_get_overlap_text_negative_overlap(self, ingestion_service):
        """Test overlap with negative overlap size."""
        text = "Some text"
        result = ingestion_service._get_overlap_text(text, -10)

        assert result == ""

    @pytest.mark.asyncio
    async def test_chunk_overlap_content_continuity(self, ingestion_service):
        """Test that chunk overlap provides content continuity."""
        text = "Alpha beta gamma. Delta epsilon zeta. Eta theta iota."
        doc_id = "test-doc"

        with patch("src.services.ingestion_service.settings") as mock_settings:
            mock_settings.chunk_size = 25
            mock_settings.chunk_overlap = 10
            mock_settings.max_chunks_per_document = 1000

            chunks = await ingestion_service.chunk_text(text, doc_id)

        # With overlap, some content should appear in multiple chunks
        if len(chunks) > 1:
            # Check that chunks have overlapping positions
            for i in range(len(chunks) - 1):
                current_end = chunks[i].end_char
                next_start = chunks[i + 1].start_char
                # With overlap, next chunk should start before current chunk ends
                assert next_start < current_end


class TestStoreChunks:
    """Tests for storing chunks in Firestore."""

    @pytest.fixture
    def ingestion_service(self):
        """Create an IngestionService with mocked clients."""
        mock_firestore = MagicMock()
        mock_storage = MagicMock()

        with patch("src.services.ingestion_service.firestore.Client", return_value=mock_firestore):
            with patch("src.services.ingestion_service.storage.Client", return_value=mock_storage):
                service = IngestionService()
                yield service, mock_firestore

    @pytest.fixture
    def sample_chunks(self):
        """Create sample chunks for testing."""
        return [
            DocumentChunk(
                id="chunk-1",
                document_id="doc-123",
                content="First chunk content",
                chunk_index=0,
            ),
            DocumentChunk(
                id="chunk-2",
                document_id="doc-123",
                content="Second chunk content",
                chunk_index=1,
            ),
        ]

    @pytest.mark.asyncio
    async def test_store_chunks_generates_embeddings(self, ingestion_service, sample_chunks):
        """Test that store_chunks generates embeddings for each chunk."""
        service, mock_firestore = ingestion_service

        mock_batch = MagicMock()
        mock_firestore.batch.return_value = mock_batch
        mock_collection = MagicMock()
        mock_firestore.collection.return_value = mock_collection

        with patch("src.services.ingestion_service.embedding_service") as mock_embed:
            mock_embed.batch_generate_embeddings = AsyncMock(
                return_value=[[0.1] * 768, [0.2] * 768]
            )
            with patch("src.services.ingestion_service.settings") as mock_settings:
                mock_settings.firestore_chunks_collection = "test_chunks"

                await service.store_chunks(sample_chunks, "doc-123")

        mock_embed.batch_generate_embeddings.assert_called_once()
        call_args = mock_embed.batch_generate_embeddings.call_args[0][0]
        assert len(call_args) == 2
        assert "First chunk content" in call_args
        assert "Second chunk content" in call_args

    @pytest.mark.asyncio
    async def test_store_chunks_commits_batch(self, ingestion_service, sample_chunks):
        """Test that store_chunks commits batch to Firestore."""
        service, mock_firestore = ingestion_service

        mock_batch = MagicMock()
        mock_firestore.batch.return_value = mock_batch
        mock_collection = MagicMock()
        mock_firestore.collection.return_value = mock_collection

        with patch("src.services.ingestion_service.embedding_service") as mock_embed:
            mock_embed.batch_generate_embeddings = AsyncMock(
                return_value=[[0.1] * 768, [0.2] * 768]
            )
            with patch("src.services.ingestion_service.settings") as mock_settings:
                mock_settings.firestore_chunks_collection = "test_chunks"

                await service.store_chunks(sample_chunks, "doc-123")

        mock_batch.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_store_chunks_empty_list(self, ingestion_service):
        """Test store_chunks with empty list does nothing."""
        service, mock_firestore = ingestion_service

        with patch("src.services.ingestion_service.embedding_service") as mock_embed:
            await service.store_chunks([], "doc-123")

        mock_embed.batch_generate_embeddings.assert_not_called()
        mock_firestore.batch.assert_not_called()

    @pytest.mark.asyncio
    async def test_store_chunks_sets_embeddings_on_chunks(self, ingestion_service, sample_chunks):
        """Test that embeddings are set on chunk objects."""
        service, mock_firestore = ingestion_service

        mock_batch = MagicMock()
        mock_firestore.batch.return_value = mock_batch
        mock_collection = MagicMock()
        mock_firestore.collection.return_value = mock_collection

        embeddings = [[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]]

        with patch("src.services.ingestion_service.embedding_service") as mock_embed:
            mock_embed.batch_generate_embeddings = AsyncMock(return_value=embeddings)
            with patch("src.services.ingestion_service.settings") as mock_settings:
                mock_settings.firestore_chunks_collection = "test_chunks"

                await service.store_chunks(sample_chunks, "doc-123")

        assert sample_chunks[0].embedding == [0.1, 0.2, 0.3]
        assert sample_chunks[1].embedding == [0.4, 0.5, 0.6]


class TestDocumentIngestion:
    """Tests for complete document ingestion workflow."""

    @pytest.fixture
    def ingestion_service(self):
        """Create an IngestionService with all mocked dependencies."""
        mock_firestore = MagicMock()
        mock_storage = MagicMock()
        mock_bucket = MagicMock()
        mock_blob = MagicMock()
        mock_storage.bucket.return_value = mock_bucket
        mock_bucket.blob.return_value = mock_blob

        with patch("src.services.ingestion_service.firestore.Client", return_value=mock_firestore):
            with patch("src.services.ingestion_service.storage.Client", return_value=mock_storage):
                service = IngestionService()
                yield service, mock_firestore, mock_storage

    @pytest.mark.asyncio
    async def test_ingest_document_success(self, ingestion_service):
        """Test successful document ingestion."""
        service, mock_firestore, mock_storage = ingestion_service

        file_content = b"This is test document content. With multiple sentences."
        file = io.BytesIO(file_content)

        mock_collection = MagicMock()
        mock_doc_ref = MagicMock()
        mock_firestore.collection.return_value = mock_collection
        mock_collection.document.return_value = mock_doc_ref

        mock_batch = MagicMock()
        mock_firestore.batch.return_value = mock_batch

        with patch("src.services.ingestion_service.embedding_service") as mock_embed:
            mock_embed.batch_generate_embeddings = AsyncMock(
                return_value=[[0.1] * 768]
            )
            with patch("src.services.ingestion_service.settings") as mock_settings:
                mock_settings.gcs_bucket = "test-bucket"
                mock_settings.gcs_documents_prefix = "docs/"
                mock_settings.chunk_size = 500
                mock_settings.chunk_overlap = 50
                mock_settings.max_chunks_per_document = 1000
                mock_settings.firebase_project = "test-project"
                mock_settings.gcp_project_id = "test-project"
                mock_settings.firestore_documents_collection = "documents"
                mock_settings.firestore_chunks_collection = "chunks"

                result = await service.ingest_document(
                    file=file,
                    filename="test.txt",
                    content_type="text/plain",
                    title="Test Document",
                    category="general",
                    metadata={"author": "Test"},
                    tags=["test"],
                )

        assert isinstance(result, Document)
        assert result.title == "Test Document"
        assert result.category == "general"
        assert result.status == DocumentStatus.INDEXED
        assert result.chunk_count > 0

    @pytest.mark.asyncio
    async def test_ingest_document_no_text_extracted(self, ingestion_service):
        """Test ingestion fails when no text can be extracted."""
        service, mock_firestore, mock_storage = ingestion_service

        file = io.BytesIO(b"")  # Empty file

        mock_collection = MagicMock()
        mock_doc_ref = MagicMock()
        mock_firestore.collection.return_value = mock_collection
        mock_collection.document.return_value = mock_doc_ref

        with patch("src.services.ingestion_service.settings") as mock_settings:
            mock_settings.gcs_bucket = ""
            mock_settings.firebase_project = "test-project"
            mock_settings.gcp_project_id = "test-project"
            mock_settings.firestore_documents_collection = "documents"

            with pytest.raises(ValueError, match="No text content"):
                await service.ingest_document(
                    file=file,
                    filename="empty.txt",
                    content_type="text/plain",
                    title="Empty Document",
                    category="general",
                )


class TestDocumentDeletion:
    """Tests for document deletion."""

    @pytest.fixture
    def ingestion_service(self):
        """Create an IngestionService with mocked dependencies."""
        mock_firestore = MagicMock()
        mock_storage = MagicMock()

        with patch("src.services.ingestion_service.firestore.Client", return_value=mock_firestore):
            with patch("src.services.ingestion_service.storage.Client", return_value=mock_storage):
                service = IngestionService()
                yield service, mock_firestore, mock_storage

    @pytest.mark.asyncio
    async def test_delete_document_success(self, ingestion_service):
        """Test successful document deletion."""
        service, mock_firestore, mock_storage = ingestion_service

        # Mock chunk deletion
        mock_chunk_doc = MagicMock()
        mock_chunk_doc.reference = MagicMock()
        mock_chunks_query = MagicMock()
        mock_chunks_query.stream.return_value = [mock_chunk_doc]

        # Mock document data
        mock_doc_data = MagicMock()
        mock_doc_data.exists = True
        mock_doc_data.to_dict.return_value = {
            "storage_path": "docs/test-doc/file.txt"
        }

        mock_doc_ref = MagicMock()
        mock_doc_ref.get.return_value = mock_doc_data

        mock_collection = MagicMock()
        mock_collection.where.return_value = mock_chunks_query
        mock_collection.document.return_value = mock_doc_ref

        mock_firestore.collection.return_value = mock_collection

        mock_bucket = MagicMock()
        mock_blob = MagicMock()
        mock_storage.bucket.return_value = mock_bucket
        mock_bucket.blob.return_value = mock_blob

        with patch("src.services.ingestion_service.settings") as mock_settings:
            mock_settings.gcs_bucket = "test-bucket"
            mock_settings.firebase_project = "test-project"
            mock_settings.firestore_documents_collection = "documents"
            mock_settings.firestore_chunks_collection = "chunks"

            result = await service.delete_document("test-doc-123")

        assert result is True
        mock_chunk_doc.reference.delete.assert_called_once()
        mock_doc_ref.delete.assert_called_once()
        mock_blob.delete.assert_called_once()

    @pytest.mark.asyncio
    async def test_delete_document_without_storage(self, ingestion_service):
        """Test deletion when document has no storage path."""
        service, mock_firestore, mock_storage = ingestion_service

        mock_chunks_query = MagicMock()
        mock_chunks_query.stream.return_value = []

        mock_doc_data = MagicMock()
        mock_doc_data.exists = True
        mock_doc_data.to_dict.return_value = {}  # No storage_path

        mock_doc_ref = MagicMock()
        mock_doc_ref.get.return_value = mock_doc_data

        mock_collection = MagicMock()
        mock_collection.where.return_value = mock_chunks_query
        mock_collection.document.return_value = mock_doc_ref

        mock_firestore.collection.return_value = mock_collection

        with patch("src.services.ingestion_service.settings") as mock_settings:
            mock_settings.gcs_bucket = "test-bucket"
            mock_settings.firebase_project = "test-project"
            mock_settings.firestore_documents_collection = "documents"
            mock_settings.firestore_chunks_collection = "chunks"

            result = await service.delete_document("test-doc-123")

        assert result is True
        mock_storage.bucket.assert_not_called()


class TestSentenceSplitting:
    """Tests for sentence splitting helper."""

    @pytest.fixture
    def ingestion_service(self):
        """Create an IngestionService instance."""
        with patch("src.services.ingestion_service.firestore"):
            with patch("src.services.ingestion_service.storage"):
                service = IngestionService()
                yield service

    def test_split_into_sentences_basic(self, ingestion_service):
        """Test basic sentence splitting."""
        text = "First sentence. Second sentence. Third sentence."

        sentences = ingestion_service._split_into_sentences(text)

        assert len(sentences) == 3
        assert "First sentence." in sentences[0]
        assert "Second sentence." in sentences[1]
        assert "Third sentence." in sentences[2]

    def test_split_into_sentences_with_question_marks(self, ingestion_service):
        """Test splitting with question marks."""
        text = "What is this? This is a test! And another."

        sentences = ingestion_service._split_into_sentences(text)

        assert len(sentences) == 3

    def test_split_into_sentences_preserves_content(self, ingestion_service):
        """Test that splitting preserves all content."""
        text = "Hello world. How are you? I am fine!"

        sentences = ingestion_service._split_into_sentences(text)
        combined = "".join(sentences).strip()

        assert combined == text

    def test_split_into_sentences_empty_text(self, ingestion_service):
        """Test splitting empty text."""
        sentences = ingestion_service._split_into_sentences("")

        assert sentences == []


class TestChunkIdGeneration:
    """Tests for chunk ID generation."""

    @pytest.fixture
    def ingestion_service(self):
        """Create an IngestionService instance."""
        with patch("src.services.ingestion_service.firestore"):
            with patch("src.services.ingestion_service.storage"):
                service = IngestionService()
                yield service

    def test_generate_chunk_id_deterministic(self, ingestion_service):
        """Test that chunk ID generation is deterministic."""
        doc_id = "doc-123"
        chunk_index = 5

        id1 = ingestion_service._generate_chunk_id(doc_id, chunk_index)
        id2 = ingestion_service._generate_chunk_id(doc_id, chunk_index)

        assert id1 == id2

    def test_generate_chunk_id_unique_for_different_indices(self, ingestion_service):
        """Test that different chunk indices produce different IDs."""
        doc_id = "doc-123"

        id1 = ingestion_service._generate_chunk_id(doc_id, 0)
        id2 = ingestion_service._generate_chunk_id(doc_id, 1)

        assert id1 != id2

    def test_generate_chunk_id_unique_for_different_docs(self, ingestion_service):
        """Test that different document IDs produce different chunk IDs."""
        chunk_index = 0

        id1 = ingestion_service._generate_chunk_id("doc-1", chunk_index)
        id2 = ingestion_service._generate_chunk_id("doc-2", chunk_index)

        assert id1 != id2

    def test_generate_chunk_id_length(self, ingestion_service):
        """Test that chunk ID has expected length."""
        chunk_id = ingestion_service._generate_chunk_id("doc-123", 0)

        assert len(chunk_id) == 16
