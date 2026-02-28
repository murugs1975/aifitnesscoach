import { apiClient } from './api-client';

export async function registerUser(data: {
  display_name: string;
  device_type?: string;
  device_id?: string;
}) {
  return apiClient.post('/users', data);
}
