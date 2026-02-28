export type RuleCategory = 'health_constraints' | 'safety_rules' | 'personalization_rules' | 'nutrition_rules' | 'safety' | 'wellness' | 'nutrition' | 'personalization' | 'engagement';

// Backend ActionType enum values
export type ActionType = 'constraint' | 'warning' | 'override' | 'modify' | 'block' | 'recommend' | 'notify' | 'log';

export type ConditionOperator = 'eq' | 'ne' | 'gt' | 'gte' | 'lt' | 'lte' | 'in' | 'contains';

// UI-only types — stored as tags (e.g., "type:threshold") since backend doesn't have these fields
export type RuleType = 'threshold' | 'validation' | 'feature_flag' | 'rate_limit' | 'content_filter';
export type RuleScope = 'global' | 'service' | 'user_segment';

export interface RuleCondition {
  field: string;
  operator: ConditionOperator;
  value: unknown;
}

export interface RuleAction {
  type: ActionType;
  target: string;
  value: unknown;
  message?: string;
  severity?: string;
  metadata?: Record<string, unknown>;
}

export interface Rule {
  id: string;
  name: string;
  description: string;
  category: RuleCategory;
  condition: RuleCondition;
  action: RuleAction;
  priority: number;
  status: string;
  isActive: boolean;
  tags: string[];
  effectiveFrom?: string;
  effectiveUntil?: string;
  version: number;
  createdBy: string;
  updatedBy: string;
  createdAt: string;
  updatedAt: string;
}

export interface RuleVersion {
  versionNumber: number;
  ruleSnapshot: {
    name: string;
    condition: RuleCondition;
    action: RuleAction;
    priority: number;
    isActive: boolean;
  };
  changeDescription?: string;
  changedFields: string[];
  changedBy: string;
  changedAt: string;
}

export interface RuleTestInput {
  test_data: Record<string, unknown>;
}

export interface RuleTestResult {
  matched: boolean;
  rule_name: string;
  condition_evaluation: Record<string, unknown>;
  action_to_apply: Record<string, unknown> | null;
  evaluation_time_ms: number;
  test_data_used: Record<string, unknown>;
  errors: string[];
}

export interface CreateRuleDto {
  name: string;
  description: string;
  category: RuleCategory;
  condition: RuleCondition;
  action: RuleAction;
  priority: number;
  tags?: string[];
  effective_from?: string | null;
  effective_until?: string | null;
}

export type UpdateRuleDto = Partial<CreateRuleDto> & {
  change_notes?: string;
};

export interface RuleQueryParams {
  category?: RuleCategory;
  type?: RuleType;
  status?: 'active' | 'inactive';
  search?: string;
  page?: number;
  limit?: number;
}

export const RULE_CATEGORY_LABELS: Record<RuleCategory, string> = {
  health_constraints: 'Health Constraints',
  safety_rules: 'Safety Rules',
  personalization_rules: 'Personalization Rules',
  nutrition_rules: 'Nutrition Rules',
  safety: 'Safety',
  wellness: 'Wellness',
  nutrition: 'Nutrition',
  personalization: 'Personalization',
  engagement: 'Engagement',
};

export const RULE_TYPE_LABELS: Record<RuleType, string> = {
  threshold: 'Threshold',
  validation: 'Validation',
  feature_flag: 'Feature Flag',
  rate_limit: 'Rate Limit',
  content_filter: 'Content Filter',
};

export const OPERATOR_LABELS: Record<ConditionOperator, string> = {
  eq: 'Equals',
  ne: 'Not Equals',
  gt: 'Greater Than',
  gte: 'Greater Than or Equal',
  lt: 'Less Than',
  lte: 'Less Than or Equal',
  in: 'In',
  contains: 'Contains',
};

export const ACTION_TYPE_LABELS: Record<ActionType, string> = {
  constraint: 'Constraint',
  warning: 'Warning',
  override: 'Override',
  modify: 'Modify',
  block: 'Block',
  recommend: 'Recommend',
  notify: 'Notify',
  log: 'Log',
};
