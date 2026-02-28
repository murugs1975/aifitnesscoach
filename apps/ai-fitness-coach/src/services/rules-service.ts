import type {
  Rule,
  RuleVersion,
  RuleTestInput,
  RuleTestResult,
  CreateRuleDto,
  UpdateRuleDto,
  RuleQueryParams,
} from '@/types/rule';
import type { PaginatedResponse } from '@/types/api';
import { apiClient } from './api-client';

/* ------------------------------------------------------------------ */
/*  Backend → Frontend mapping                                         */
/* ------------------------------------------------------------------ */

/** Map a backend rule response (snake_case) to frontend Rule (camelCase). */
function mapRule(raw: any): Rule {
  return {
    id: raw.id,
    name: raw.name,
    description: raw.description || '',
    category: raw.category,
    condition: raw.condition,
    action: raw.action,
    priority: raw.priority,
    status: raw.status,
    isActive: raw.status === 'active',
    tags: raw.tags || [],
    effectiveFrom: raw.effective_from,
    effectiveUntil: raw.effective_until,
    version: raw.version,
    createdBy: raw.created_by,
    updatedBy: raw.updated_by,
    createdAt: raw.created_at,
    updatedAt: raw.updated_at,
  };
}

/** Map backend history response to frontend RuleVersion[]. */
function mapHistory(data: any, rule?: Rule): RuleVersion[] {
  const history: any[] = data.history || [];
  return history.map((v: any) => ({
    versionNumber: v.version,
    ruleSnapshot: {
      name: rule?.name || 'Unknown',
      condition: v.condition || {},
      action: v.action || {},
      priority: rule?.priority || 50,
      isActive: false,
    },
    changeDescription: v.change_notes || `Version ${v.version}`,
    changedFields: ['*'],
    changedBy: v.updated_by || 'unknown',
    changedAt: v.updated_at || new Date().toISOString(),
  }));
}

/* ------------------------------------------------------------------ */
/*  Service methods                                                    */
/* ------------------------------------------------------------------ */

export const rulesService = {
  async getRules(params?: RuleQueryParams): Promise<PaginatedResponse<Rule>> {
    const raw: any = await apiClient.get('/admin/rules', {
      params: {
        category: params?.category,
        status: params?.status,
        search: params?.search,
        page: params?.page,
        limit: params?.limit,
        sort_by: 'priority',
        sort_order: 'asc',
      },
    });
    return {
      data: (raw.data || []).map(mapRule),
      total: raw.total || 0,
      page: raw.page || 1,
      limit: raw.limit || 20,
      totalPages: raw.totalPages || 0,
    };
  },

  async getRule(id: string): Promise<Rule> {
    const raw: any = await apiClient.get(`/admin/rules/${id}`);
    return mapRule(raw);
  },

  async createRule(data: CreateRuleDto): Promise<Rule> {
    const raw: any = await apiClient.post('/admin/rules', data);
    return mapRule(raw);
  },

  async updateRule(id: string, data: UpdateRuleDto): Promise<Rule> {
    const raw: any = await apiClient.put(`/admin/rules/${id}`, data);
    return mapRule(raw);
  },

  async deleteRule(id: string): Promise<void> {
    return apiClient.delete(`/admin/rules/${id}`);
  },

  async toggleRule(id: string): Promise<Rule> {
    const raw: any = await apiClient.post(`/admin/rules/${id}/toggle`);
    return mapRule(raw.rule || raw);
  },

  async testRule(id: string, testData: RuleTestInput): Promise<RuleTestResult> {
    return apiClient.post(`/admin/rules/${id}/test`, testData);
  },

  async getRuleHistory(id: string): Promise<RuleVersion[]> {
    const raw: any = await apiClient.get(`/admin/rules/${id}/history`);
    // Also fetch the rule to populate name/priority in version snapshots
    let rule: Rule | undefined;
    try {
      rule = await this.getRule(id);
    } catch {
      /* ignore - rule may have been deleted */
    }
    return mapHistory(raw, rule);
  },

  async rollbackRule(id: string, version: number): Promise<Rule> {
    const raw: any = await apiClient.post(`/admin/rules/${id}/rollback`, {
      target_version: version,
    });
    return mapRule(raw.rule || raw);
  },
};
