"""API tests for document endpoints."""

import io
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import status
from fastapi.testclient import TestClient

from src.models.documents import Document, DocumentStatus


class TestUploadDocument:
    """Tests for the document upload endpoint."""

    @pytest.fixture
    def client(self, mock_firebase, mock_vertex_ai, mock_firestore, mock_storage):
        """Create test client with mocked dependencies."""
        from src.main import app
        with TestClient(app) as test_client:
            yield test_client

    def test_upload_document_success(self, client, mock_ingestion_service):
        """Test successful document upload."""
        file_content = b"This is test document content."
        files = {
            "file": ("test.txt", io.BytesIO(file_content), "text/plain"),
        }
        data = {
            "title": "Test Document",
            "category": "exercise",
            "tags": "fitness,workout",
        }

        response = client.post("/knowledge/documents", files=files, data=data)

        assert response.status_code == status.HTTP_201_CREATED
        response_data = response.json()
        assert response_data["title"] == "Test Document"
        assert response_data["status"] == "indexed"

    def test_upload_document_pdf(self, client, mock_ingestion_service):
        """Test uploading a PDF document."""
        file_content = b"%PDF-1.4 fake pdf content"
        files = {
            "file": ("document.pdf", io.BytesIO(file_content), "application/pdf"),
        }
        data = {
            "title": "PDF Document",
            "category": "nutrition",
        }

        response = client.post("/knowledge/documents", files=files, data=data)

        assert response.status_code == status.HTTP_201_CREATED

    def test_upload_document_docx(self, client, mock_ingestion_service):
        """Test uploading a DOCX document."""
        file_content = b"PK fake docx content"
        files = {
            "file": (
                "document.docx",
                io.BytesIO(file_content),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            ),
        }
        data = {
            "title": "Word Document",
            "category": "training",
        }

        response = client.post("/knowledge/documents", files=files, data=data)

        assert response.status_code == status.HTTP_201_CREATED

    def test_upload_document_unsupported_type(self, client):
        """Test uploading unsupported file type returns error."""
        file_content = b"fake image content"
        files = {
            "file": ("image.jpg", io.BytesIO(file_content), "image/jpeg"),
        }
        data = {
            "title": "Image File",
            "category": "general",
        }

        with patch("src.api.documents.settings") as mock_settings:
            mock_settings.allowed_file_types_list = [".pdf", ".txt", ".docx", ".md"]
            mock_settings.max_file_size_bytes = 50 * 1024 * 1024

            response = client.post("/knowledge/documents", files=files, data=data)

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "Unsupported file type" in response.json()["detail"]

    def test_upload_document_no_filename(self, client):
        """Test upload without filename returns error."""
        file_content = b"content"
        files = {
            "file": ("", io.BytesIO(file_content), "text/plain"),
        }
        data = {
            "title": "Test",
            "category": "general",
        }

        response = client.post("/knowledge/documents", files=files, data=data)

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_upload_document_file_too_large(self, client):
        """Test upload of file exceeding size limit."""
        # Create content larger than max size
        file_content = b"x" * (51 * 1024 * 1024)  # 51 MB
        files = {
            "file": ("large.txt", io.BytesIO(file_content), "text/plain"),
        }
        data = {
            "title": "Large File",
            "category": "general",
        }

        with patch("src.api.documents.settings") as mock_settings:
            mock_settings.allowed_file_types_list = [".pdf", ".txt", ".docx", ".md"]
            mock_settings.max_file_size_bytes = 50 * 1024 * 1024
            mock_settings.max_file_size_mb = 50

            response = client.post("/knowledge/documents", files=files, data=data)

        assert response.status_code == status.HTTP_413_REQUEST_ENTITY_TOO_LARGE

    def test_upload_document_missing_title(self, client):
        """Test upload without title returns error."""
        file_content = b"content"
        files = {
            "file": ("test.txt", io.BytesIO(file_content), "text/plain"),
        }
        data = {
            "category": "general",
        }

        response = client.post("/knowledge/documents", files=files, data=data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_upload_document_default_category(self, client, mock_ingestion_service):
        """Test upload uses default category when not specified."""
        file_content = b"content"
        files = {
            "file": ("test.txt", io.BytesIO(file_content), "text/plain"),
        }
        data = {
            "title": "Test Document",
            # category not specified - should default to "general"
        }

        response = client.post("/knowledge/documents", files=files, data=data)

        assert response.status_code == status.HTTP_201_CREATED

    def test_upload_document_with_tags(self, client, mock_ingestion_service):
        """Test upload with comma-separated tags."""
        file_content = b"content"
        files = {
            "file": ("test.txt", io.BytesIO(file_content), "text/plain"),
        }
        data = {
            "title": "Test Document",
            "category": "exercise",
            "tags": "tag1, tag2, tag3",
        }

        response = client.post("/knowledge/documents", files=files, data=data)

        assert response.status_code == status.HTTP_201_CREATED


class TestListDocuments:
    """Tests for the document list endpoint."""

    @pytest.fixture
    def client(self, mock_firebase, mock_vertex_ai, mock_firestore, mock_storage):
        """Create test client with mocked dependencies."""
        from src.main import app
        with TestClient(app) as test_client:
            yield test_client

    def test_list_documents_success(self, client, mock_firestore):
        """Test listing documents with default pagination."""
        # Setup mock documents
        mock_doc1 = MagicMock()
        mock_doc1.to_dict.return_value = {
            "id": "doc-1",
            "title": "Document 1",
            "filename": "doc1.pdf",
            "content_type": "application/pdf",
            "category": "exercise",
            "status": "indexed",
            "chunk_count": 5,
            "file_size_bytes": 1024,
            "metadata": {},
            "tags": [],
            "created_at": "2024-01-01T00:00:00",
            "updated_at": "2024-01-01T00:00:00",
        }

        mock_query = MagicMock()
        mock_query.order_by.return_value = mock_query
        mock_query.stream.return_value = [mock_doc1]
        mock_firestore.collection.return_value = mock_query

        with patch("src.api.documents.get_firestore_client", return_value=mock_firestore):
            with patch("src.api.documents.settings") as mock_settings:
                mock_settings.firestore_documents_collection = "documents"

                response = client.get("/knowledge/documents")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "documents" in data
        assert "total" in data
        assert "page" in data
        assert "page_size" in data
        assert "has_next" in data

    def test_list_documents_with_pagination(self, client, mock_firestore):
        """Test listing documents with custom pagination."""
        mock_docs = []
        for i in range(25):
            mock_doc = MagicMock()
            mock_doc.to_dict.return_value = {
                "id": f"doc-{i}",
                "title": f"Document {i}",
                "filename": f"doc{i}.pdf",
                "content_type": "application/pdf",
                "category": "exercise",
                "status": "indexed",
                "chunk_count": 5,
                "file_size_bytes": 1024,
                "metadata": {},
                "tags": [],
                "created_at": "2024-01-01T00:00:00",
                "updated_at": "2024-01-01T00:00:00",
            }
            mock_docs.append(mock_doc)

        mock_query = MagicMock()
        mock_query.order_by.return_value = mock_query
        mock_query.stream.return_value = mock_docs
        mock_firestore.collection.return_value = mock_query

        with patch("src.api.documents.get_firestore_client", return_value=mock_firestore):
            with patch("src.api.documents.settings") as mock_settings:
                mock_settings.firestore_documents_collection = "documents"

                response = client.get("/knowledge/documents?page=2&page_size=10")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["page"] == 2
        assert data["page_size"] == 10
        assert len(data["documents"]) == 10
        assert data["has_next"] is True

    def test_list_documents_filter_by_category(self, client, mock_firestore):
        """Test listing documents filtered by category."""
        mock_doc = MagicMock()
        mock_doc.to_dict.return_value = {
            "id": "doc-1",
            "title": "Exercise Doc",
            "filename": "doc.pdf",
            "content_type": "application/pdf",
            "category": "exercise",
            "status": "indexed",
            "chunk_count": 5,
            "file_size_bytes": 1024,
            "metadata": {},
            "tags": [],
            "created_at": "2024-01-01T00:00:00",
            "updated_at": "2024-01-01T00:00:00",
        }

        mock_query = MagicMock()
        mock_query.where.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.stream.return_value = [mock_doc]
        mock_firestore.collection.return_value = mock_query

        with patch("src.api.documents.get_firestore_client", return_value=mock_firestore):
            with patch("src.api.documents.settings") as mock_settings:
                mock_settings.firestore_documents_collection = "documents"

                response = client.get("/knowledge/documents?category=exercise")

        assert response.status_code == status.HTTP_200_OK

    def test_list_documents_filter_by_status(self, client, mock_firestore):
        """Test listing documents filtered by status."""
        mock_doc = MagicMock()
        mock_doc.to_dict.return_value = {
            "id": "doc-1",
            "title": "Indexed Doc",
            "filename": "doc.pdf",
            "content_type": "application/pdf",
            "category": "general",
            "status": "indexed",
            "chunk_count": 5,
            "file_size_bytes": 1024,
            "metadata": {},
            "tags": [],
            "created_at": "2024-01-01T00:00:00",
            "updated_at": "2024-01-01T00:00:00",
        }

        mock_query = MagicMock()
        mock_query.where.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.stream.return_value = [mock_doc]
        mock_firestore.collection.return_value = mock_query

        with patch("src.api.documents.get_firestore_client", return_value=mock_firestore):
            with patch("src.api.documents.settings") as mock_settings:
                mock_settings.firestore_documents_collection = "documents"

                response = client.get("/knowledge/documents?status=indexed")

        assert response.status_code == status.HTTP_200_OK

    def test_list_documents_empty_result(self, client, mock_firestore):
        """Test listing when no documents exist."""
        mock_query = MagicMock()
        mock_query.order_by.return_value = mock_query
        mock_query.stream.return_value = []
        mock_firestore.collection.return_value = mock_query

        with patch("src.api.documents.get_firestore_client", return_value=mock_firestore):
            with patch("src.api.documents.settings") as mock_settings:
                mock_settings.firestore_documents_collection = "documents"

                response = client.get("/knowledge/documents")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["documents"] == []
        assert data["total"] == 0


class TestGetDocumentById:
    """Tests for getting a specific document by ID."""

    @pytest.fixture
    def client(self, mock_firebase, mock_vertex_ai, mock_firestore, mock_storage):
        """Create test client with mocked dependencies."""
        from src.main import app
        with TestClient(app) as test_client:
            yield test_client

    def test_get_document_success(self, client, mock_firestore):
        """Test getting a document by ID."""
        mock_doc_data = MagicMock()
        mock_doc_data.exists = True
        mock_doc_data.to_dict.return_value = {
            "id": "doc-123",
            "title": "Test Document",
            "filename": "test.pdf",
            "content_type": "application/pdf",
            "category": "exercise",
            "status": "indexed",
            "chunk_count": 10,
            "file_size_bytes": 5000,
            "metadata": {"author": "Test Author"},
            "tags": ["test"],
            "created_at": "2024-01-01T00:00:00",
            "updated_at": "2024-01-01T00:00:00",
        }

        mock_doc_ref = MagicMock()
        mock_doc_ref.get.return_value = mock_doc_data
        mock_collection = MagicMock()
        mock_collection.document.return_value = mock_doc_ref
        mock_firestore.collection.return_value = mock_collection

        with patch("src.api.documents.get_firestore_client", return_value=mock_firestore):
            with patch("src.api.documents.settings") as mock_settings:
                mock_settings.firestore_documents_collection = "documents"

                response = client.get("/knowledge/documents/doc-123")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["id"] == "doc-123"
        assert data["title"] == "Test Document"
        assert data["chunk_count"] == 10

    def test_get_document_not_found(self, client, mock_firestore):
        """Test getting non-existent document returns 404."""
        mock_doc_data = MagicMock()
        mock_doc_data.exists = False

        mock_doc_ref = MagicMock()
        mock_doc_ref.get.return_value = mock_doc_data
        mock_collection = MagicMock()
        mock_collection.document.return_value = mock_doc_ref
        mock_firestore.collection.return_value = mock_collection

        with patch("src.api.documents.get_firestore_client", return_value=mock_firestore):
            with patch("src.api.documents.settings") as mock_settings:
                mock_settings.firestore_documents_collection = "documents"

                response = client.get("/knowledge/documents/nonexistent-id")

        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "not found" in response.json()["detail"].lower()


class TestDeleteDocument:
    """Tests for the document deletion endpoint."""

    @pytest.fixture
    def client(self, mock_firebase, mock_vertex_ai, mock_firestore, mock_storage):
        """Create test client with mocked dependencies."""
        from src.main import app
        with TestClient(app) as test_client:
            yield test_client

    def test_delete_document_success(self, client, mock_firestore, mock_ingestion_service):
        """Test successful document deletion."""
        mock_doc_data = MagicMock()
        mock_doc_data.exists = True
        mock_doc_data.to_dict.return_value = {"id": "doc-123"}

        mock_doc_ref = MagicMock()
        mock_doc_ref.get.return_value = mock_doc_data
        mock_collection = MagicMock()
        mock_collection.document.return_value = mock_doc_ref
        mock_firestore.collection.return_value = mock_collection

        with patch("src.api.documents.get_firestore_client", return_value=mock_firestore):
            with patch("src.api.documents.settings") as mock_settings:
                mock_settings.firestore_documents_collection = "documents"

                response = client.delete("/knowledge/documents/doc-123")

        assert response.status_code == status.HTTP_204_NO_CONTENT

    def test_delete_document_not_found(self, client, mock_firestore):
        """Test deleting non-existent document returns 404."""
        mock_doc_data = MagicMock()
        mock_doc_data.exists = False

        mock_doc_ref = MagicMock()
        mock_doc_ref.get.return_value = mock_doc_data
        mock_collection = MagicMock()
        mock_collection.document.return_value = mock_doc_ref
        mock_firestore.collection.return_value = mock_collection

        with patch("src.api.documents.get_firestore_client", return_value=mock_firestore):
            with patch("src.api.documents.settings") as mock_settings:
                mock_settings.firestore_documents_collection = "documents"

                response = client.delete("/knowledge/documents/nonexistent-id")

        assert response.status_code == status.HTTP_404_NOT_FOUND


class TestReindexDocument:
    """Tests for the document reindex endpoint."""

    @pytest.fixture
    def client(self, mock_firebase, mock_vertex_ai, mock_firestore, mock_storage):
        """Create test client with mocked dependencies."""
        from src.main import app
        with TestClient(app) as test_client:
            yield test_client

    def test_reindex_document_success(self, client, mock_firestore, mock_ingestion_service):
        """Test successful document re-indexing."""
        mock_doc_data = MagicMock()
        mock_doc_data.exists = True
        mock_doc_data.to_dict.return_value = {
            "id": "doc-123",
            "title": "Test Document",
            "filename": "test.pdf",
            "content_type": "application/pdf",
            "category": "exercise",
            "status": "indexed",
            "chunk_count": 5,
            "file_size_bytes": 1024,
            "storage_path": "docs/doc-123/test.pdf",
            "metadata": {},
            "tags": [],
            "created_at": "2024-01-01T00:00:00",
            "updated_at": "2024-01-01T00:00:00",
        }

        mock_doc_ref = MagicMock()
        mock_doc_ref.get.return_value = mock_doc_data
        mock_collection = MagicMock()
        mock_collection.document.return_value = mock_doc_ref
        mock_firestore.collection.return_value = mock_collection

        # Mock reindex to return updated document
        mock_ingestion_service.reindex_document = AsyncMock(
            return_value=Document(
                id="doc-123",
                title="Test Document",
                filename="test.pdf",
                content_type="application/pdf",
                category="exercise",
                status=DocumentStatus.INDEXED,
                chunk_count=8,  # Updated chunk count
                file_size_bytes=1024,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
                indexed_at=datetime.utcnow(),
            )
        )

        with patch("src.api.documents.get_firestore_client", return_value=mock_firestore):
            with patch("src.api.documents.settings") as mock_settings:
                mock_settings.firestore_documents_collection = "documents"

                response = client.post("/knowledge/documents/doc-123/reindex")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["status"] == "indexed"

    def test_reindex_document_not_found(self, client, mock_firestore):
        """Test re-indexing non-existent document returns 404."""
        mock_doc_data = MagicMock()
        mock_doc_data.exists = False

        mock_doc_ref = MagicMock()
        mock_doc_ref.get.return_value = mock_doc_data
        mock_collection = MagicMock()
        mock_collection.document.return_value = mock_doc_ref
        mock_firestore.collection.return_value = mock_collection

        with patch("src.api.documents.get_firestore_client", return_value=mock_firestore):
            with patch("src.api.documents.settings") as mock_settings:
                mock_settings.firestore_documents_collection = "documents"

                response = client.post("/knowledge/documents/nonexistent-id/reindex")

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_reindex_document_validation_error(self, client, mock_firestore, mock_ingestion_service):
        """Test re-indexing with validation error returns 400."""
        mock_doc_data = MagicMock()
        mock_doc_data.exists = True
        mock_doc_data.to_dict.return_value = {"id": "doc-123"}

        mock_doc_ref = MagicMock()
        mock_doc_ref.get.return_value = mock_doc_data
        mock_collection = MagicMock()
        mock_collection.document.return_value = mock_doc_ref
        mock_firestore.collection.return_value = mock_collection

        # Mock reindex to raise ValueError
        mock_ingestion_service.reindex_document = AsyncMock(
            side_effect=ValueError("Document content not available")
        )

        with patch("src.api.documents.get_firestore_client", return_value=mock_firestore):
            with patch("src.api.documents.settings") as mock_settings:
                mock_settings.firestore_documents_collection = "documents"

                response = client.post("/knowledge/documents/doc-123/reindex")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
