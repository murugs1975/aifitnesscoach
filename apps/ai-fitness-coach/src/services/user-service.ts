import type {
  User,
  PendingUser,
  ApproveRegistrationDto,
  DeclineRegistrationDto,
  BulkActionResult,
  UserQueryParams,
} from '@/types/user';
import type { PaginatedResponse } from '@/types/api';
import { apiClient } from './api-client';

export const userService = {
  async getUsers(params?: UserQueryParams): Promise<PaginatedResponse<User>> {
    return apiClient.get('/admin/users', {
      params: {
        page: params?.page,
        limit: params?.limit,
        status: params?.status,
        role: params?.tier,
        search: params?.search,
      },
    });
  },

  async getUser(id: string): Promise<User> {
    return apiClient.get(`/admin/users/${id}`);
  },

  async updateUser(id: string, data: Partial<User>): Promise<User> {
    return apiClient.put(`/admin/users/${id}`, data);
  },

  async deleteUser(id: string): Promise<void> {
    return apiClient.delete(`/admin/users/${id}`);
  },

  async hardDeleteUser(id: string): Promise<void> {
    return apiClient.delete(`/admin/users/${id}/permanent`);
  },

  async getPendingRegistrations(params?: { page?: number; limit?: number }): Promise<PaginatedResponse<PendingUser>> {
    return apiClient.get('/admin/users/pending', {
      params: {
        page: params?.page,
        limit: params?.limit,
      },
    });
  },

  async approveRegistration(id: string, data?: ApproveRegistrationDto): Promise<User> {
    return apiClient.post(`/admin/users/${id}/approve`, data);
  },

  async declineRegistration(id: string, data: DeclineRegistrationDto): Promise<User> {
    return apiClient.post(`/admin/users/${id}/decline`, data);
  },

  async bulkApprove(userIds: string[]): Promise<BulkActionResult> {
    return apiClient.post('/admin/users/bulk-approve', { userIds });
  },

  async bulkDecline(userIds: string[], reason: string): Promise<BulkActionResult> {
    return apiClient.post('/admin/users/bulk-decline', { userIds, reason });
  },

  async reapproveRegistration(id: string): Promise<User> {
    return apiClient.post(`/admin/users/${id}/approve`);
  },

  async getPendingCount(): Promise<number> {
    return apiClient.get('/admin/users/pending/count');
  },

};
