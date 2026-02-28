import { apiClient } from './api-client';

export interface AIPrompt {
  id: string;
  name: string;
  description: string;
  content: string;
  category: string;
  status: string;
  variables: PromptVariable[];
  tags: string[];
  version: number;
  created_at: string;
  updated_at: string;
  created_by: string;
  created_by_email: string;
  updated_by: string;
}

export interface PromptVariable {
  name: string;
  type?: string;
  description?: string;
  default?: string;
}

export interface PromptListResponse {
  data: AIPrompt[];
  total: number;
  page: number;
  limit: number;
  totalPages: number;
}

export interface CreatePromptParams {
  name: string;
  description?: string;
  content: string;
  category: string;
  status?: string;
  variables?: PromptVariable[];
  tags?: string[];
}

export interface UpdatePromptParams {
  name?: string;
  description?: string;
  content?: string;
  category?: string;
  status?: string;
  variables?: PromptVariable[];
  tags?: string[];
  change_notes?: string;
}

export interface PromptVersionEntry {
  version: number;
  content: string;
  variables: PromptVariable[];
  updated_at: string | null;
  updated_by: string;
  change_notes: string;
}

export interface PromptHistoryResponse {
  prompt_id: string;
  current_version: number;
  history: PromptVersionEntry[];
}

export const promptsService = {
  async getPrompts(params?: {
    category?: string;
    status?: string;
    search?: string;
    page?: number;
    limit?: number;
  }): Promise<PromptListResponse> {
    return apiClient.get('/admin/ai/prompts', { params });
  },

  async getPrompt(id: string): Promise<AIPrompt> {
    return apiClient.get(`/admin/ai/prompts/${id}`);
  },

  async createPrompt(data: CreatePromptParams): Promise<AIPrompt> {
    return apiClient.post('/admin/ai/prompts', data);
  },

  async updatePrompt(id: string, data: UpdatePromptParams): Promise<AIPrompt> {
    return apiClient.put(`/admin/ai/prompts/${id}`, data);
  },

  async deletePrompt(id: string): Promise<void> {
    return apiClient.delete(`/admin/ai/prompts/${id}`);
  },

  async getPromptHistory(id: string): Promise<PromptHistoryResponse> {
    return apiClient.get(`/admin/ai/prompts/${id}/history`);
  },
};
