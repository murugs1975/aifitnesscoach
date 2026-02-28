export type RegistrationStatus = 'pending' | 'active' | 'declined' | 'suspended' | 'deleted';
export type DeclineReason = 'incomplete_info' | 'suspected_fraud' | 'duplicate_account' | 'eligibility_criteria' | 'other';
export type SubscriptionTier = 'free' | 'premium' | 'enterprise';
export type UserRole = 'user' | 'admin' | 'super_admin';

export interface DeviceInfo {
  platform: 'ios' | 'android' | 'web';
  osVersion?: string;
  appVersion?: string;
}

export interface User {
  id: string;
  email: string;
  displayName: string;
  registrationStatus: RegistrationStatus;
  registrationSource: 'ios' | 'android' | 'web';
  emailVerified: boolean;
  approvedAt?: string;
  approvedBy?: string;
  declinedAt?: string;
  declinedBy?: string;
  declineReason?: DeclineReason;
  declineNotes?: string;
  welcomeNote?: string;
  isActive: boolean;
  subscriptionTier: SubscriptionTier;
  lastActiveAt?: string;
  photoUrl?: string;
  role?: UserRole;
  deviceType?: string;
  deviceId?: string;
  createdAt: string;
  updatedAt: string;
}

export interface PendingUser {
  id: string;
  email: string;
  displayName: string;
  registrationStatus: RegistrationStatus;
  registrationSource: 'ios' | 'android' | 'web';
  emailVerified: boolean;
  createdAt: string;
}

export interface ApproveRegistrationDto {
  welcomeNote?: string;
}

export interface DeclineRegistrationDto {
  reason: DeclineReason;
  notes?: string;
}

export interface BulkActionResult {
  total: number;
  successful: number;
  failed: number;
  errors: Record<string, unknown>[];
}

export interface UserQueryParams {
  search?: string;
  status?: string;
  tier?: string;
  sortBy?: string;
  sortOrder?: 'asc' | 'desc';
  page?: number;
  limit?: number;
}

export interface AdminUpdateUserDto {
  displayName?: string;
  role?: UserRole;
  subscriptionTier?: SubscriptionTier;
  deviceType?: string;
  deviceId?: string;
}

export const DECLINE_REASON_LABELS: Record<DeclineReason, string> = {
  incomplete_info: 'Incomplete Information',
  suspected_fraud: 'Suspected Fraudulent Account',
  duplicate_account: 'Duplicate Account',
  eligibility_criteria: 'Does Not Meet Eligibility',
  other: 'Other',
};

export const ROLE_LABELS: Record<UserRole, string> = {
  user: 'User',
  admin: 'Admin',
  super_admin: 'Super Admin',
};
