import { apiClient } from './api-client';

export interface PlatformSettingItem {
  id: string;
  category: string;
  key: string;
  value: string;
  is_secret: boolean;
  description: string | null;
  updated_by: string | null;
  updated_at: string;
}

export interface SettingsCategoryResponse {
  category: string;
  settings: PlatformSettingItem[];
}

export interface TestConnectionResponse {
  success: boolean;
  message: string;
  details?: {
    model?: string;
    response_preview?: string;
    project_id?: string;
  };
}

export const settingsService = {
  async getSettings(category?: string): Promise<SettingsCategoryResponse> {
    if (category) {
      return apiClient.get(`/admin/settings/${category}`);
    }
    return apiClient.get('/admin/settings');
  },

  async updateSettings(category: string, settings: Record<string, string>): Promise<{ message: string; updated_keys: string[] }> {
    return apiClient.put(`/admin/settings/${category}`, { settings });
  },

  async testLLMConnection(): Promise<TestConnectionResponse> {
    return apiClient.post('/admin/settings/test-llm');
  },

  async testSTTConnection(): Promise<TestConnectionResponse> {
    return apiClient.post('/admin/settings/test-stt');
  },
};
