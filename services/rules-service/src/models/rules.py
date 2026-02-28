"""
Rules Engine Data Models
AI Fitness Coach Platform - Rules Service

This module defines the data models for the Rules Engine,
including rules, conditions, actions, and evaluation results.
"""

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field, field_validator


def _utc_now() -> datetime:
    """Return timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


class RuleCategory(str, Enum):
    """Categories for organizing rules."""
    HEALTH_CONSTRAINTS = "health_constraints"
    SAFETY_RULES = "safety_rules"
    PERSONALIZATION_RULES = "personalization_rules"
    NUTRITION_RULES = "nutrition_rules"
    SAFETY = "safety"
    WELLNESS = "wellness"
    NUTRITION = "nutrition"
    PERSONALIZATION = "personalization"
    ENGAGEMENT = "engagement"
    WORKOUT = "workout"
    WORKOUT_RULES = "workout_rules"
    EXERCISE = "exercise"
    RECOVERY = "recovery"
    RECOVERY_RULES = "recovery_rules"


class RuleStatus(str, Enum):
    """Rule lifecycle status."""
    DRAFT = "draft"
    ACTIVE = "active"
    INACTIVE = "inactive"


class ConditionOperator(str, Enum):
    """Operators for condition evaluation."""
    EQ = "eq"
    NE = "ne"
    GT = "gt"
    LT = "lt"
    GTE = "gte"
    LTE = "lte"
    CONTAINS = "contains"
    NOT_CONTAINS = "not_contains"
    IN = "in"
    NOT_IN = "not_in"
    EXISTS = "exists"
    NOT_EXISTS = "not_exists"
    STARTS_WITH = "starts_with"
    ENDS_WITH = "ends_with"
    MATCHES = "matches"
    BETWEEN = "between"


class LogicalOperator(str, Enum):
    """Logical operators for combining conditions."""
    AND = "and"
    OR = "or"


class ActionType(str, Enum):
    """Types of actions a rule can trigger."""
    CONSTRAINT = "constraint"
    WARNING = "warning"
    OVERRIDE = "override"
    MODIFY = "modify"
    BLOCK = "block"
    RECOMMEND = "recommend"
    NOTIFY = "notify"
    LOG = "log"
    MULTI_ACTION = "multi_action"
    CONDITIONAL_ACTION = "conditional_action"
    NOTIFICATION = "notification"
    COACHING_OVERRIDE = "coaching_override"
    COACHING_CONTEXT = "coaching_context"
    EXERCISE_FILTER = "exercise_filter"
    PLAN_CONSTRAINT = "plan_constraint"
    PLAN_ADJUSTMENT = "plan_adjustment"
    SCHEDULE_SUGGESTION = "schedule_suggestion"
    GENERATE_SUMMARY = "generate_summary"


class RuleCondition(BaseModel):
    """
    Represents a condition or group of conditions in a rule.
    Supports nested conditions with logical operators.

    Preserves all raw fields from the database (type, attribute, metric, etc.)
    so downstream consumers (e.g. coaching-service) can interpret them.
    """
    field: Optional[str] = Field(
        None,
        description="The field path to evaluate (e.g., 'user.health.heart_rate_max')"
    )
    operator: Optional[ConditionOperator] = Field(
        None,
        description="Comparison operator"
    )
    value: Optional[Any] = Field(
        None,
        description="Value to compare against"
    )
    logical_operator: Optional[LogicalOperator] = Field(
        None,
        description="Logical operator for combining nested conditions"
    )
    conditions: Optional[List["RuleCondition"]] = Field(
        None,
        description="Nested conditions for complex logic"
    )
    # Store all raw fields from DB so they are preserved in API responses
    _raw: Dict[str, Any] = {}

    model_config = {"arbitrary_types_allowed": True}

    @field_validator("conditions", mode="before")
    @classmethod
    def validate_conditions(cls, v):
        """Ensure nested conditions are properly structured."""
        if v is None:
            return v
        if isinstance(v, list):
            return [RuleCondition(**c) if isinstance(c, dict) else c for c in v]
        return v

    def is_group(self) -> bool:
        """Check if this is a condition group (has nested conditions)."""
        return self.conditions is not None and len(self.conditions) > 0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary, preserving all original DB fields."""
        # Start with all raw fields from the original DB data
        data = dict(self._raw)
        # Overlay the typed model fields
        if self.field is not None:
            data["field"] = self.field
        if self.operator is not None:
            data["operator"] = self.operator.value
        if self.value is not None:
            data["value"] = self.value
        if self.logical_operator is not None:
            data["logical_operator"] = self.logical_operator.value
        if self.conditions is not None:
            data["conditions"] = [c.to_dict() for c in self.conditions]
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RuleCondition":
        """Create from dictionary, tolerant of seed data formats."""
        raw = dict(data)  # preserve original for to_dict()
        data = dict(data)  # working copy

        if "operator" in data and isinstance(data["operator"], str):
            op_str = data["operator"]
            # Check if it's a logical operator (AND/OR) rather than condition operator
            try:
                logical = LogicalOperator(op_str.lower())
                data["logical_operator"] = logical
                del data["operator"]
            except ValueError:
                try:
                    data["operator"] = ConditionOperator(op_str)
                except ValueError:
                    # Unknown operator — keep it in raw but remove from typed field
                    del data["operator"]
        if "logical_operator" in data and isinstance(data["logical_operator"], str):
            try:
                data["logical_operator"] = LogicalOperator(data["logical_operator"])
            except ValueError:
                del data["logical_operator"]
        if "conditions" in data:
            data["conditions"] = [cls.from_dict(c) if isinstance(c, dict) else c for c in data["conditions"]]

        # Build model from known fields only, but preserve all raw data
        known_fields = {"field", "operator", "value", "logical_operator", "conditions"}
        clean = {k: v for k, v in data.items() if k in known_fields}
        instance = cls(**clean)
        instance._raw = raw
        return instance


class RuleAction(BaseModel):
    """
    Represents an action to be taken when a rule matches.
    """
    type: ActionType = Field(
        ...,
        description="Type of action to perform"
    )
    target: Optional[str] = Field(
        None,
        description="Target field or resource for the action"
    )
    value: Any = Field(
        None,
        description="Value for the action"
    )
    message: Optional[str] = Field(
        None,
        description="Human-readable message (for warnings, notifications)"
    )
    severity: Optional[str] = Field(
        None,
        description="Severity level (info, warning, error, critical)"
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="Additional metadata for the action"
    )

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage."""
        data = {
            "type": self.type.value,
            "target": self.target,
            "value": self.value,
        }
        if self.message is not None:
            data["message"] = self.message
        if self.severity is not None:
            data["severity"] = self.severity
        if self.metadata:
            data["metadata"] = self.metadata
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RuleAction":
        """Create from dictionary, tolerant of unknown action types."""
        data = dict(data)  # don't mutate original
        if "type" in data and isinstance(data["type"], str):
            try:
                data["type"] = ActionType(data["type"])
            except ValueError:
                # Unknown action type from seed data or custom rules — default to LOG
                data["type"] = ActionType.LOG
        # Strip unknown fields that aren't in the model
        known_fields = {"type", "target", "value", "message", "severity", "metadata"}
        extra = {k: v for k, v in data.items() if k not in known_fields}
        clean = {k: v for k, v in data.items() if k in known_fields}
        # Store extra fields in metadata
        if extra:
            meta = clean.get("metadata") or {}
            meta.update(extra)
            clean["metadata"] = meta
        return cls(**clean)


class RuleVersion(BaseModel):
    """Represents a historical version of a rule."""
    version: int
    condition: Dict[str, Any]
    action: Dict[str, Any]
    updated_at: datetime
    updated_by: str
    change_notes: Optional[str] = None


class Rule(BaseModel):
    """Complete rule definition including conditions, actions, and metadata."""
    id: str = Field(..., description="Unique rule identifier")
    name: str = Field(..., min_length=1, max_length=100, description="Human-readable rule name")
    description: str = Field("", max_length=1000, description="Detailed description of the rule's purpose")
    category: RuleCategory = Field(..., description="Rule category for organization")
    condition: RuleCondition = Field(..., description="Condition(s) that trigger the rule")
    action: RuleAction = Field(..., description="Action to take when conditions match")
    priority: int = Field(default=50, ge=1, le=100, description="Rule priority (1=highest, 100=lowest)")
    status: RuleStatus = Field(default=RuleStatus.DRAFT, description="Current rule status")
    tags: List[str] = Field(default_factory=list, description="Tags for filtering and searching")
    created_at: datetime = Field(default_factory=_utc_now, description="When the rule was created")
    updated_at: datetime = Field(default_factory=_utc_now, description="When the rule was last updated")
    created_by: str = Field(..., description="User ID of the creator")
    updated_by: Optional[str] = Field(None, description="User ID of the last editor")
    version: int = Field(default=1, ge=1, description="Current version number")
    effective_from: Optional[datetime] = Field(None, description="When the rule becomes effective")
    effective_until: Optional[datetime] = Field(None, description="When the rule expires")
    version_history: List[RuleVersion] = Field(default_factory=list, description="History of previous versions")

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "category": self.category.value,
            "condition": self.condition.to_dict(),
            "action": self.action.to_dict(),
            "priority": self.priority,
            "status": self.status.value,
            "tags": self.tags,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "created_by": self.created_by,
            "updated_by": self.updated_by,
            "version": self.version,
            "effective_from": self.effective_from.isoformat() if self.effective_from else None,
            "effective_until": self.effective_until.isoformat() if self.effective_until else None,
            "version_history": [
                {
                    "version": v.version,
                    "condition": v.condition,
                    "action": v.action,
                    "updated_at": v.updated_at.isoformat(),
                    "updated_by": v.updated_by,
                    "change_notes": v.change_notes,
                }
                for v in self.version_history
            ],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Rule":
        """Create from dictionary."""
        if "category" in data and isinstance(data["category"], str):
            data["category"] = RuleCategory(data["category"])
        if "status" in data and isinstance(data["status"], str):
            data["status"] = RuleStatus(data["status"])
        if "condition" in data and isinstance(data["condition"], dict):
            data["condition"] = RuleCondition.from_dict(data["condition"])
        if "action" in data and isinstance(data["action"], dict):
            data["action"] = RuleAction.from_dict(data["action"])
        for field in ["created_at", "updated_at", "effective_from", "effective_until"]:
            if field in data and isinstance(data[field], str):
                data[field] = datetime.fromisoformat(data[field].replace("Z", "+00:00"))
        if "version_history" in data:
            data["version_history"] = [
                RuleVersion(
                    version=v["version"],
                    condition=v["condition"],
                    action=v["action"],
                    updated_at=datetime.fromisoformat(v["updated_at"].replace("Z", "+00:00")),
                    updated_by=v["updated_by"],
                    change_notes=v.get("change_notes"),
                )
                for v in data["version_history"]
            ]
        return cls(**data)


class RuleCreateRequest(BaseModel):
    """Request model for creating a new rule."""
    name: str = Field(..., min_length=1, max_length=100)
    description: str = Field("", max_length=1000)
    category: RuleCategory
    condition: RuleCondition
    action: RuleAction
    priority: int = Field(default=50, ge=1, le=100)
    tags: List[str] = Field(default_factory=list)
    effective_from: Optional[datetime] = None
    effective_until: Optional[datetime] = None


class RuleUpdateRequest(BaseModel):
    """Request model for updating an existing rule."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=1000)
    category: Optional[RuleCategory] = None
    condition: Optional[RuleCondition] = None
    action: Optional[RuleAction] = None
    priority: Optional[int] = Field(None, ge=1, le=100)
    tags: Optional[List[str]] = None
    effective_from: Optional[datetime] = None
    effective_until: Optional[datetime] = None
    change_notes: Optional[str] = None


class RuleTestRequest(BaseModel):
    """Request model for testing a rule against sample data."""
    rule_id: Optional[str] = Field(None, description="ID of existing rule to test")
    rule_definition: Optional[RuleCreateRequest] = Field(None, description="Rule definition to test")
    test_data: Dict[str, Any] = Field(..., description="Sample data to evaluate against")


class RuleEvaluationResult(BaseModel):
    """Result of evaluating a single rule."""
    rule_id: str
    rule_name: str
    matched: bool
    action_triggered: Optional[RuleAction] = None
    evaluation_time_ms: float
    condition_details: Dict[str, Any] = Field(default_factory=dict)


class RuleTestResult(BaseModel):
    """Result of testing a rule against sample data."""
    matched: bool
    rule_name: str
    condition_evaluation: Dict[str, Any]
    action_to_apply: Optional[Dict[str, Any]] = None
    evaluation_time_ms: float
    test_data_used: Dict[str, Any]
    errors: List[str] = Field(default_factory=list)


class RulesEvaluationContext(BaseModel):
    """Context data for evaluating multiple rules."""
    user_id: Optional[str] = None
    user_profile: Dict[str, Any] = Field(default_factory=dict)
    health_data: Dict[str, Any] = Field(default_factory=dict)
    workout_data: Dict[str, Any] = Field(default_factory=dict)
    nutrition_data: Dict[str, Any] = Field(default_factory=dict)
    request_context: Dict[str, Any] = Field(default_factory=dict)


class RulesEvaluationResponse(BaseModel):
    """Response from evaluating all applicable rules."""
    evaluated_rules_count: int
    matched_rules_count: int
    results: List[RuleEvaluationResult]
    actions_to_apply: List[RuleAction]
    total_evaluation_time_ms: float
    timestamp: datetime = Field(default_factory=_utc_now)


class RuleCategoryInfo(BaseModel):
    """Information about a rule category."""
    category: RuleCategory
    name: str
    description: str
    rule_count: int
    active_rule_count: int
    example_fields: List[str]


class RuleListResponse(BaseModel):
    """Response model for listing rules."""
    data: List[Rule]
    pagination: Dict[str, Any]


class RuleCategoriesResponse(BaseModel):
    """Response model for listing rule categories."""
    categories: List[RuleCategoryInfo]
