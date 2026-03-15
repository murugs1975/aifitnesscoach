"""
Rules Engine Service

This module provides the rules engine for evaluating health constraints and safety rules.
Rules are fetched from the Rules Service via HTTP. Health constraints are read from
PostgreSQL users table directly.
"""

import logging
import os
import re
import time
from typing import Any, Dict, List, Optional

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.connection import async_session
from shared.libraries.db.models.user import User as UserModel

from src.models.ai_models import (
    Constraint,
    ConstraintType,
    ContextType,
    Rule,
    RulesResult,
    RuleSeverity,
)
from src.utils.config import settings

logger = logging.getLogger(__name__)

# Rules service configuration
RULES_SERVICE_URL = getattr(settings, "RULES_SERVICE_URL", "http://rules-service:8009")
RULES_SERVICE_TIMEOUT = 10.0
INTERNAL_SERVICE_TOKEN = os.getenv("INTERNAL_SERVICE_TOKEN", getattr(settings, "INTERNAL_SERVICE_TOKEN", ""))


class RulesEngineError(Exception):
    """Exception raised when rules engine encounters an error."""

    pass


class RulesEngine:
    """
    Rules engine for evaluating health constraints and safety rules.

    Fetches rules from the Rules Service via HTTP and evaluates them
    against user context to determine applicable constraints and safety warnings.
    Health constraints are still read directly from the users table.
    """

    def __init__(self):
        """Initialize the rules engine."""
        self._rules_cache: Dict[str, List[Rule]] = {}
        self._cache_ttl_seconds: int = 300  # 5 minutes cache
        self._cache_timestamps: Dict[str, float] = {}
        self._http_client: Optional[httpx.AsyncClient] = None

    @property
    def http_client(self) -> httpx.AsyncClient:
        """Lazy-initialize the HTTP client for rules-service calls."""
        if self._http_client is None or self._http_client.is_closed:
            headers = {}
            if INTERNAL_SERVICE_TOKEN:
                headers["Authorization"] = f"Bearer {INTERNAL_SERVICE_TOKEN}"
            self._http_client = httpx.AsyncClient(
                base_url=RULES_SERVICE_URL,
                timeout=httpx.Timeout(RULES_SERVICE_TIMEOUT),
                headers=headers,
            )
        return self._http_client

    async def evaluate_rules(
        self,
        user_id: str,
        context: Dict[str, Any],
    ) -> RulesResult:
        """
        Evaluate all applicable rules for a user and context.

        Args:
            user_id: The user identifier
            context: Context dictionary containing relevant information

        Returns:
            RulesResult containing constraints, triggered rules, and warnings
        """
        start_time = time.time()
        logger.info(f"Evaluating rules for user {user_id}")

        try:
            # Determine context type
            context_type = context.get("context_type", ContextType.GENERAL)
            if isinstance(context_type, str):
                context_type = ContextType(context_type)

            # Get user constraints and safety rules in parallel
            constraints = await self.get_health_constraints(user_id)
            safety_rules = await self.get_safety_rules(context_type.value)

            # Evaluate rules against context
            triggered_rules: List[Rule] = []
            safety_warnings: List[str] = []
            blocked_actions: List[str] = []
            modifications: Dict[str, Any] = {}
            evaluation_reasons: Dict[str, str] = {}

            # Evaluate each safety rule
            for rule in safety_rules:
                triggered, reason = self._evaluate_rule_condition(rule, context, constraints)
                evaluation_reasons[rule.id] = reason
                if triggered:
                    triggered_rules.append(rule)

                    if rule.severity == RuleSeverity.CRITICAL:
                        blocked_actions.append(rule.action)
                        safety_warnings.append(rule.message)
                    elif rule.severity == RuleSeverity.WARNING:
                        safety_warnings.append(rule.message)
                        modifications[rule.id] = rule.action

            # Add constraint-based warnings
            for constraint in constraints:
                if constraint.severity == RuleSeverity.CRITICAL:
                    safety_warnings.append(
                        f"Health constraint: {constraint.name} - {constraint.description or 'Please be cautious.'}"
                    )

            evaluation_time_ms = (time.time() - start_time) * 1000
            logger.info(
                f"Rules evaluation completed for user {user_id} in {evaluation_time_ms:.2f}ms. "
                f"Triggered {len(triggered_rules)} rules, {len(safety_warnings)} warnings."
            )

            return RulesResult(
                constraints=constraints,
                triggered_rules=triggered_rules,
                all_evaluated_rules=safety_rules,
                safety_warnings=safety_warnings,
                blocked_actions=blocked_actions,
                modifications=modifications,
                evaluation_reasons=evaluation_reasons,
                evaluation_time_ms=evaluation_time_ms,
            )

        except Exception as e:
            logger.error(f"Error evaluating rules for user {user_id}: {e}")
            # Return empty result on error (graceful degradation)
            return self._get_fallback_result(time.time() - start_time)

    async def get_health_constraints(self, user_id: str) -> List[Constraint]:
        """
        Fetch health constraints for a user from the PostgreSQL users table.

        This reads directly from the users table (NOT from rules-service).

        Args:
            user_id: The user identifier

        Returns:
            List of applicable health constraints
        """
        logger.debug(f"Fetching health constraints for user {user_id}")

        try:
            async with async_session() as session:
                stmt = select(UserModel).where(UserModel.id == user_id)
                result = await session.execute(stmt)
                user = result.scalar_one_or_none()

                if not user:
                    return []

                constraints = []

                # Map medical conditions from user profile
                if user.medical_conditions:
                    for condition in user.medical_conditions:
                        constraints.append(Constraint(
                            id=f"mc_{condition}",
                            type=ConstraintType.MEDICAL_CONDITION,
                            name=condition,
                            description=f"Medical condition: {condition}",
                            severity=RuleSeverity.WARNING,
                        ))

                # Map injuries from user profile
                if user.injuries:
                    for injury in user.injuries:
                        constraints.append(Constraint(
                            id=f"inj_{injury}",
                            type=ConstraintType.INJURY,
                            name=injury,
                            description=f"Active injury: {injury}",
                            severity=RuleSeverity.CRITICAL,
                        ))

                # Map allergies from user profile
                if user.allergies:
                    for allergy in user.allergies:
                        constraints.append(Constraint(
                            id=f"allg_{allergy}",
                            type=ConstraintType.ALLERGY,
                            name=allergy,
                            description=f"Allergy: {allergy}",
                            severity=RuleSeverity.WARNING,
                        ))

                # Map dietary restrictions from user profile
                if user.dietary_restrictions:
                    for restriction in user.dietary_restrictions:
                        constraints.append(Constraint(
                            id=f"diet_{restriction}",
                            type=ConstraintType.DIETARY_RESTRICTION,
                            name=restriction,
                            description=f"Dietary restriction: {restriction}",
                            severity=RuleSeverity.INFO,
                        ))

                return constraints

        except Exception as e:
            logger.error(f"Error fetching health constraints for user {user_id}: {e}")
            return []

    async def get_safety_rules(self, context_type: str) -> List[Rule]:
        """
        Fetch active rules from the Rules Service via HTTP.

        Replaces the previous direct PostgreSQL query. Uses a 5-minute TTL cache
        on the HTTP response. Falls back to default safety rules if rules-service
        is unavailable.

        Args:
            context_type: The type of context (workout, nutrition, etc.)

        Returns:
            List of applicable safety rules
        """
        logger.debug(f"Fetching safety rules for context type: {context_type}")

        # Check cache first
        cache_key = f"safety_rules_{context_type}"
        if self._is_cache_valid(cache_key):
            logger.debug(f"Using cached safety rules for {context_type}")
            return self._rules_cache.get(cache_key, [])

        try:
            # Call rules-service evaluate endpoint or list active rules
            response = await self.http_client.get(
                "/rules",
                params={"status": "active", "limit": 100, "sort_by": "priority", "sort_order": "asc"},
            )
            response.raise_for_status()
            data = response.json()

            rule_list = data.get("data", [])
            all_rules = []
            for row in rule_list:
                # Map rules-service format to coaching Rule model
                action = row.get("action", {})
                if not isinstance(action, dict):
                    action = {}

                condition = row.get("condition", {})

                rule = Rule(
                    id=row.get("id", ""),
                    name=row.get("name", ""),
                    description=row.get("description", ""),
                    severity=self._map_severity(row.get("priority", 50)),
                    context_types=self._map_context_types(row.get("category", "")),
                    condition=condition,
                    action=action.get("type", "log"),
                    message=action.get("message", row.get("description", "")),
                    is_active=True,
                )
                all_rules.append(rule)

            # Filter by context type
            filtered = [
                r for r in all_rules
                if any(ct.value == context_type for ct in r.context_types)
                or not r.context_types
            ]

            # Cache the results
            self._rules_cache[cache_key] = filtered
            self._cache_timestamps[cache_key] = time.time()
            return filtered

        except Exception as e:
            logger.error(f"Error fetching rules from rules-service: {e}")
            return self._get_default_safety_rules(context_type)

    def _evaluate_rule_condition(
        self,
        rule: Rule,
        context: Dict[str, Any],
        constraints: List[Constraint],
    ) -> tuple:
        """
        Evaluate rule conditions using structured evaluation matching admin-service operators.

        Supports both structured conditions (dict format from admin-service) and
        legacy string-based condition matching.

        Returns:
            Tuple of (triggered: bool, reason: str)
        """
        try:
            condition = rule.condition

            # Direct dict evaluation (structured conditions from rules-service)
            if isinstance(condition, dict):
                return self._evaluate_structured_condition(condition, context, constraints)

            # String condition — try to parse as dict first, then fall back to legacy
            if isinstance(condition, str):
                try:
                    import ast
                    parsed = ast.literal_eval(condition)
                    if isinstance(parsed, dict):
                        return self._evaluate_structured_condition(parsed, context, constraints)
                except (ValueError, SyntaxError):
                    pass
                # Legacy string-based matching
                return self._evaluate_string_condition(condition, context, constraints)

            return False, "Condition could not be parsed"

        except Exception as e:
            logger.warning(f"Error evaluating rule condition '{rule.condition}': {e}")
            return False, f"Condition could not be evaluated: {e}"

    # Operator mapping from rules-service DB format to internal format
    _OPERATOR_MAP = {
        "equals": "eq", "equal": "eq", "eq": "eq",
        "not_equals": "ne", "not_equal": "ne", "ne": "ne",
        "greater_than": "gt", "gt": "gt",
        "greater_than_or_equal": "gte", "gte": "gte",
        "less_than": "lt", "lt": "lt",
        "less_than_or_equal": "lte", "lte": "lte",
        "in": "in", "not_in": "not_in",
        "contains": "contains", "not_contains": "not_contains",
        "contains_any": "contains_any", "not_contains_any": "not_contains_any",
        "is_not_empty": "exists", "is_empty": "not_exists",
        "exists": "exists", "not_exists": "not_exists",
        "between": "between",
        "starts_with": "starts_with", "ends_with": "ends_with",
        "regex": "regex",
    }

    # Mapping from rules-service user_attribute names to context fields
    _ATTRIBUTE_TO_FIELD = {
        "injuries": "has_injury",
        "medical_conditions": "has_medical_condition",
        "allergies": "has_allergy",
        "dietary_restrictions": "has_dietary_restriction",
        "fitness_level": "fitness_level",
    }

    def _normalize_condition(self, condition: dict) -> dict:
        """
        Normalize a condition from the rules-service DB format to
        the internal field/operator/value format.

        The rules-service stores conditions as:
          {"type": "user_attribute", "attribute": "injuries", "operator": "is_not_empty"}
          {"type": "threshold", "metric": "heart_rate", "operator": "greater_than", "value": 190}
          {"type": "streak", "metric": "consecutive_workout_days", "operator": "gte", "value": 3}
          {"type": "compound", "operator": "OR", "conditions": [...]}

        The internal format expects:
          {"field": "has_injury", "operator": "exists", "value": null}
        """
        cond_type = condition.get("type", "")

        # Always-true condition
        if cond_type == "always":
            return {"_always": True}

        # Already in internal format (has 'field' key)
        if "field" in condition:
            return condition

        if cond_type == "user_attribute":
            attr = condition.get("attribute", "")
            raw_op = condition.get("operator", "equals")
            op = self._OPERATOR_MAP.get(raw_op, raw_op)
            # For list operators, use the raw attribute name so the actual list
            # is looked up in context (not the boolean has_* flag).
            if op in ("contains_any", "not_contains_any"):
                field = attr
            else:
                field = self._ATTRIBUTE_TO_FIELD.get(attr, attr)
            return {"field": field, "operator": op, "value": condition.get("value")}

        if cond_type in ("threshold", "streak", "aggregate", "daily_metric"):
            metric = condition.get("metric", "")
            raw_op = condition.get("operator", "gt")
            op = self._OPERATOR_MAP.get(raw_op, raw_op)
            value = condition.get("value", condition.get("fallback_value"))
            return {"field": metric, "operator": op, "value": value}

        if cond_type == "compound":
            raw_op = condition.get("operator", "AND")
            return {
                "logical_operator": raw_op.lower(),
                "conditions": condition.get("conditions", []),
            }

        # Schedule and event types don't apply to coaching queries
        if cond_type in ("schedule", "event", "time_of_day"):
            return {"_skip": True}

        # Fallback: pass through
        return condition

    def _evaluate_structured_condition(
        self,
        condition: dict,
        context: Dict[str, Any],
        constraints: List[Constraint],
    ) -> tuple:
        """Evaluate structured conditions from admin-service or rules-service DB format. Returns (bool, reason)."""
        # Normalize from rules-service DB format if needed
        condition = self._normalize_condition(condition)

        # Skip non-applicable condition types (schedule, event)
        if condition.get("_skip"):
            return False, "Condition type (schedule/event) not applicable to coaching"

        # Always-true condition
        if condition.get("_always"):
            return True, "Always-active rule"

        conditions = condition.get('conditions', [])

        if not conditions:
            field = condition.get('field', '')
            op = condition.get('operator', 'eq')
            value = condition.get('value')
            return self._eval_single_condition(field, op, value, context, constraints)

        logical_op = condition.get('logical_operator', 'and')
        if logical_op == 'and':
            sub_results = [
                self._evaluate_structured_condition(c, context, constraints)
                for c in conditions
            ]
            if all(r for r, _ in sub_results):
                return True, f"All {len(sub_results)} conditions met"
            failed = [reason for result, reason in sub_results if not result]
            return False, f"Failed: {failed[0]}" if len(failed) == 1 else f"Failed {len(failed)} of {len(sub_results)} conditions: {'; '.join(failed)}"
        elif logical_op == 'or':
            sub_results = [
                self._evaluate_structured_condition(c, context, constraints)
                for c in conditions
            ]
            passed = [reason for result, reason in sub_results if result]
            if passed:
                return True, passed[0]
            all_reasons = [reason for _, reason in sub_results]
            return False, f"None of {len(sub_results)} conditions met: {'; '.join(all_reasons)}"

        return False, "Unknown logical operator"

    # Human-readable operator labels for reason strings
    _OP_LABELS = {
        "eq": "=", "ne": "!=", "gt": ">", "gte": ">=",
        "lt": "<", "lte": "<=", "in": "in", "not_in": "not in",
        "contains": "contains", "not_contains": "does not contain",
        "contains_any": "contains any of", "not_contains_any": "does not contain any of",
        "starts_with": "starts with", "ends_with": "ends with",
        "regex": "matches pattern", "exists": "exists", "not_exists": "does not exist",
        "between": "between",
    }

    def _eval_single_condition(
        self,
        field: str,
        op: str,
        value: Any,
        context: Dict[str, Any],
        constraints: List[Constraint],
    ) -> tuple:
        """Evaluate a single condition against context and constraints. Returns (bool, reason)."""
        actual = context.get(field)
        source = "context"

        if actual is None:
            if field == 'has_injury':
                actual = any(c.type == ConstraintType.INJURY for c in constraints)
                source = "user constraints"
            elif field == 'has_medical_condition':
                actual = any(c.type == ConstraintType.MEDICAL_CONDITION for c in constraints)
                source = "user constraints"
            elif field == 'has_allergy':
                actual = any(c.type == ConstraintType.ALLERGY for c in constraints)
                source = "user constraints"
            elif field == 'has_dietary_restriction':
                actual = any(c.type == ConstraintType.DIETARY_RESTRICTION for c in constraints)
                source = "user constraints"
            elif op in ('exists', 'not_exists'):
                pass
            else:
                return False, f"Field '{field}' not available in current context"

        op_label = self._OP_LABELS.get(op, op)

        try:
            if op == 'eq':
                result = actual == value
                return result, f"'{field}' = {actual} {'==' if result else '!='} {value}"
            elif op == 'ne':
                result = actual != value
                return result, f"'{field}' = {actual} {'!=' if result else '=='} {value}"
            elif op == 'gt':
                result = float(actual) > float(value)
                return result, f"'{field}' = {actual} {'>' if result else '<='} {value}"
            elif op == 'gte':
                result = float(actual) >= float(value)
                return result, f"'{field}' = {actual} {'>=' if result else '<'} {value}"
            elif op == 'lt':
                result = float(actual) < float(value)
                return result, f"'{field}' = {actual} {'<' if result else '>='} {value}"
            elif op == 'lte':
                result = float(actual) <= float(value)
                return result, f"'{field}' = {actual} {'<=' if result else '>'} {value}"
            elif op == 'in':
                vals = value if isinstance(value, (list, tuple)) else [value]
                result = actual in vals
                return result, f"'{field}' = {actual} {'in' if result else 'not in'} {vals}"
            elif op == 'not_in':
                vals = value if isinstance(value, (list, tuple)) else [value]
                result = actual not in vals
                return result, f"'{field}' = {actual} {'not in' if result else 'in'} {vals}"
            elif op == 'contains':
                result = value in str(actual)
                return result, f"'{field}' {'contains' if result else 'does not contain'} '{value}'"
            elif op == 'not_contains':
                result = value not in str(actual)
                return result, f"'{field}' {'does not contain' if result else 'contains'} '{value}'"
            elif op == 'starts_with':
                result = str(actual).startswith(str(value))
                return result, f"'{field}' {'starts' if result else 'does not start'} with '{value}'"
            elif op == 'ends_with':
                result = str(actual).endswith(str(value))
                return result, f"'{field}' {'ends' if result else 'does not end'} with '{value}'"
            elif op == 'regex':
                result = bool(re.search(str(value), str(actual)))
                return result, f"'{field}' {'matches' if result else 'does not match'} pattern '{value}'"
            elif op == 'exists':
                result = actual is not None
                return result, f"'{field}' {'is' if result else 'is not'} present ({source})"
            elif op == 'not_exists':
                result = actual is None
                return result, f"'{field}' {'is not' if result else 'is'} present ({source})"
            elif op == 'contains_any':
                vals = value if isinstance(value, (list, tuple)) else [value]
                if isinstance(actual, (list, tuple)):
                    actual_lower = [str(v).lower() for v in actual]
                    matched = [v for v in vals if str(v).lower() in actual_lower]
                    result = len(matched) > 0
                    return result, f"'{field}' {'contains' if result else 'does not contain'} any of {vals} (has: {list(actual)})"
                return False, f"'{field}' is not a list (got {type(actual).__name__})"
            elif op == 'not_contains_any':
                vals = value if isinstance(value, (list, tuple)) else [value]
                if isinstance(actual, (list, tuple)):
                    actual_lower = [str(v).lower() for v in actual]
                    matched = [v for v in vals if str(v).lower() in actual_lower]
                    result = len(matched) == 0
                    return result, f"'{field}' {'does not contain' if result else 'contains'} any of {vals}"
                return True, f"'{field}' is not a list, so contains_any is vacuously false"
            elif op == 'between':
                if isinstance(value, (list, tuple)) and len(value) == 2:
                    result = float(value[0]) <= float(actual) <= float(value[1])
                    return result, f"'{field}' = {actual} {'is' if result else 'is not'} between {value[0]} and {value[1]}"
                return False, f"'{field}' between requires [low, high] range"
        except (ValueError, TypeError) as e:
            logger.warning(f"Error evaluating condition {field} {op} {value}: {e}")
            return False, f"Error comparing '{field}': {e}"

        return False, f"Unknown operator '{op}'"

    def _evaluate_string_condition(
        self,
        condition: str,
        context: Dict[str, Any],
        constraints: List[Constraint],
    ) -> tuple:
        """Evaluate legacy string-based rule conditions. Returns (bool, reason)."""
        try:
            condition_lower = condition.lower()

            if condition_lower == "always":
                return True, "Always-active rule"

            if "has_injury" in condition_lower:
                has_injury = any(c.type == ConstraintType.INJURY for c in constraints)
                if has_injury:
                    return True, "User has active injury"
                return False, "User has no active injury"

            if "has_medical_condition" in condition_lower:
                has_medical = any(c.type == ConstraintType.MEDICAL_CONDITION for c in constraints)
                if has_medical:
                    return True, "User has medical condition"
                return False, "User has no medical condition"

            if "high_intensity" in condition_lower:
                intensity = context.get("intensity", 0)
                if intensity > 0.8:
                    return True, f"Intensity = {intensity} > 0.8"
                return False, f"Intensity = {intensity} <= 0.8"

            if "fatigue_high" in condition_lower:
                fatigue_level = context.get("fatigue_level", 0)
                if fatigue_level > 0.7:
                    return True, f"Fatigue level = {fatigue_level} > 0.7"
                return False, f"Fatigue level = {fatigue_level} <= 0.7"

            if "injury_risk_high" in condition_lower:
                injury_risk = context.get("injury_risk", 0)
                if injury_risk > 0.6:
                    return True, f"Injury risk = {injury_risk} > 0.6"
                return False, f"Injury risk = {injury_risk} <= 0.6"

            return False, f"No matching condition pattern for '{condition}'"

        except Exception as e:
            logger.warning(f"Error evaluating string condition '{condition}': {e}")
            return False, f"Error evaluating condition: {e}"

    # ML-dependent condition fields that require prediction data
    _ML_DEPENDENT_FIELDS = {"fatigue_level", "injury_risk", "sleep_quality_score", "adherence_score"}

    async def evaluate_ml_dependent_rules(
        self,
        context: Dict[str, Any],
        constraints: List[Constraint],
    ) -> tuple:
        """
        Re-evaluate rules whose conditions depend on ML prediction values.

        Called after ML predictions are available so threshold-based rules
        (fatigue > 0.6, injury_risk > 0.5, etc.) can actually trigger.

        Returns:
            Tuple of (triggered_rules, safety_warnings)
        """
        triggered_rules: List[Rule] = []
        safety_warnings: List[str] = []

        try:
            # Get cached rules (already fetched in Stage 1)
            context_type = context.get("context_type")
            if hasattr(context_type, "value"):
                context_type = context_type.value
            cache_key = f"safety_rules_{context_type}"
            rules = self._rules_cache.get(cache_key, [])

            for rule in rules:
                # Only re-evaluate rules with ML-dependent conditions
                if not self._is_ml_dependent(rule.condition):
                    continue
                triggered, _reason = self._evaluate_rule_condition(rule, context, constraints)
                if triggered:
                    triggered_rules.append(rule)
                    if rule.severity == RuleSeverity.CRITICAL:
                        safety_warnings.append(rule.message)
                    elif rule.severity == RuleSeverity.WARNING:
                        safety_warnings.append(rule.message)

        except Exception as e:
            logger.warning(f"Error in ML-dependent rules evaluation: {e}")

        if triggered_rules:
            logger.info(f"ML re-evaluation triggered {len(triggered_rules)} additional rules")

        return triggered_rules, safety_warnings

    def _is_ml_dependent(self, condition) -> bool:
        """Check if a rule condition depends on ML prediction fields."""
        if isinstance(condition, dict):
            field = condition.get("field", "")
            if field in self._ML_DEPENDENT_FIELDS:
                return True
            # Check compound conditions
            for sub in condition.get("conditions", []):
                if self._is_ml_dependent(sub):
                    return True
        elif isinstance(condition, str):
            condition_lower = condition.lower()
            return any(f in condition_lower for f in ("fatigue", "injury_risk", "sleep_quality", "adherence"))
        return False

    def _is_cache_valid(self, cache_key: str) -> bool:
        """Check if cache entry is still valid."""
        if cache_key not in self._cache_timestamps:
            return False
        return (time.time() - self._cache_timestamps[cache_key]) < self._cache_ttl_seconds

    def _get_fallback_result(self, elapsed_time: float) -> RulesResult:
        """Return a fallback result when rules evaluation fails."""
        return RulesResult(
            constraints=[],
            triggered_rules=[],
            safety_warnings=[
                "Unable to evaluate all safety rules. Please consult a healthcare professional "
                "before starting any new exercise or nutrition program."
            ],
            blocked_actions=[],
            modifications={},
            evaluation_time_ms=elapsed_time * 1000,
        )

    def _map_severity(self, priority: int) -> RuleSeverity:
        """Map admin-service priority number (1-100, 1=highest) to RuleSeverity enum."""
        if priority <= 25:
            return RuleSeverity.CRITICAL
        elif priority <= 60:
            return RuleSeverity.WARNING
        return RuleSeverity.INFO

    def _map_context_types(self, category: str) -> List[ContextType]:
        """Map admin-service RuleCategory value to list of ContextType enums."""
        ALL_TYPES = [
            ContextType.WORKOUT, ContextType.NUTRITION,
            ContextType.RECOVERY, ContextType.GENERAL,
        ]
        mapping = {
            'health_constraints': ALL_TYPES,
            'safety_rules': ALL_TYPES,
            'safety': ALL_TYPES,
            'personalization_rules': ALL_TYPES,
            'personalization': ALL_TYPES,
            'wellness': ALL_TYPES,
            'engagement': ALL_TYPES,
            'nutrition_rules': [ContextType.NUTRITION],
            'nutrition': [ContextType.NUTRITION, ContextType.GENERAL],
            'workout': [ContextType.WORKOUT],
            'workout_rules': [ContextType.WORKOUT],
            'exercise': [ContextType.WORKOUT],
            'recovery': [ContextType.RECOVERY],
            'recovery_rules': [ContextType.RECOVERY],
        }
        return mapping.get(category, ALL_TYPES)

    def _get_default_safety_rules(self, context_type: str) -> List[Rule]:
        """Return default safety rules for a context type."""
        default_rules = []

        universal_rules = [
            Rule(
                id="rule_medical_disclaimer",
                name="Medical Disclaimer",
                description="Always include medical disclaimer",
                severity=RuleSeverity.INFO,
                context_types=[ContextType.WORKOUT, ContextType.NUTRITION, ContextType.GENERAL],
                condition="always",
                action="include_disclaimer",
                message="Consult with a healthcare professional before starting any new fitness or nutrition program.",
            ),
            Rule(
                id="rule_injury_check",
                name="Injury Check",
                description="Check for active injuries",
                severity=RuleSeverity.WARNING,
                context_types=[ContextType.WORKOUT],
                condition="has_injury",
                action="modify_intensity",
                message="You have an active injury. Exercise recommendations have been modified for safety.",
            ),
            Rule(
                id="rule_high_fatigue",
                name="High Fatigue Warning",
                description="Warn when fatigue is high",
                severity=RuleSeverity.WARNING,
                context_types=[ContextType.WORKOUT],
                condition="fatigue_high",
                action="recommend_rest",
                message="Your fatigue level is high. Consider a rest day or light recovery workout.",
            ),
            Rule(
                id="rule_injury_risk",
                name="Injury Risk Alert",
                description="Alert when injury risk is elevated",
                severity=RuleSeverity.CRITICAL,
                context_types=[ContextType.WORKOUT],
                condition="injury_risk_high",
                action="reduce_intensity",
                message="Your injury risk is elevated. Please reduce workout intensity.",
            ),
        ]

        for rule in universal_rules:
            ctx_type = ContextType(context_type) if context_type else ContextType.GENERAL
            if ctx_type in rule.context_types or rule.condition == "always":
                default_rules.append(rule)

        return default_rules


# Singleton instance
_rules_engine: Optional[RulesEngine] = None


def get_rules_engine() -> RulesEngine:
    """Get or create the rules engine singleton."""
    global _rules_engine
    if _rules_engine is None:
        _rules_engine = RulesEngine()
    return _rules_engine
