import axios from 'axios';
import { apiClient } from './api-client';
import { getApiBaseUrl } from './api-config';

const API_BASE_URL = getApiBaseUrl();

export interface KnowledgeDocument {
  id: string;
  title: string;
  filename: string;
  content_type: string;
  category: string;
  status: string;
  chunk_count: number;
  file_size_bytes: number;
  tags: string[];
  metadata?: Record<string, any>;
  error_message?: string;
  created_at: string;
  updated_at: string;
  indexed_at?: string;
}

export interface DocumentListResponse {
  documents: KnowledgeDocument[];
  total: number;
  page: number;
  page_size: number;
  has_next: boolean;
}

export interface DocumentChunk {
  id: string;
  document_id: string;
  content: string;
  chunk_index: number;
  start_char: number;
  end_char: number;
  has_embedding: boolean;
  metadata: Record<string, any> | null;
  created_at: string | null;
}

export interface DocumentChunksResponse {
  document_id: string;
  document_title: string;
  status: string;
  total_chunks: number;
  chunk_size_used: number | null;
  chunk_overlap_used: number | null;
  chunks: DocumentChunk[];
}

export interface UploadDocumentParams {
  file: File;
  title: string;
  category?: string;
  tags?: string;
  chunk_size?: number;
  chunk_overlap?: number;
}

export const knowledgeService = {
  async getDocuments(params?: { category?: string; status?: string; search?: string; page?: number; limit?: number }): Promise<DocumentListResponse> {
    return apiClient.get('/admin/knowledge/documents', { params });
  },

  async getDocument(id: string): Promise<KnowledgeDocument> {
    return apiClient.get(`/admin/knowledge/documents/${id}`);
  },

  async getDocumentChunks(id: string): Promise<DocumentChunksResponse> {
    return apiClient.get(`/admin/knowledge/documents/${id}/chunks`);
  },

  async uploadDocument({ file, title, category, tags, chunk_size, chunk_overlap }: UploadDocumentParams): Promise<KnowledgeDocument> {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('title', title);
    if (category) formData.append('category', category);
    if (tags) formData.append('tags', tags);
    if (chunk_size != null) formData.append('chunk_size', String(chunk_size));
    if (chunk_overlap != null) formData.append('chunk_overlap', String(chunk_overlap));

    // Use raw axios for multipart since apiClient sets Content-Type: application/json
    const { auth } = await import('@/config/firebase');
    const token = await auth.currentUser?.getIdToken();

    const response = await axios.post(`${API_BASE_URL}/admin/knowledge/documents`, formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      timeout: 60000,
    });
    return response.data;
  },

  async deleteDocument(id: string): Promise<void> {
    return apiClient.delete(`/admin/knowledge/documents/${id}`);
  },
};
