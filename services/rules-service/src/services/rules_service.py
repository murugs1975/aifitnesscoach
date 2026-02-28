"""
Rules Engine Service
AI Fitness Coach Platform - Rules Service

This module provides the business logic for managing rules,
including CRUD operations, evaluation, testing, and version management.
Uses SQLAlchemy async sessions against PostgreSQL.
"""

import re
import time
import uuid
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import select, func, or_, and_, case
from sqlalchemy.ext.asyncio import AsyncSession

from shared.libraries.db.models.rule import Rule as RuleDB, RuleHistory
from src.models.rules import (
    ActionType,
    ConditionOperator,
    LogicalOperator,
    Rule,
    RuleAction,
    RuleCategory,
    RuleCategoryInfo,
    RuleCondition,
    RuleCreateRequest,
    RuleEvaluationResult,
    RuleStatus,
    RuleTestRequest,
    RuleTestResult,
    RuleUpdateRequest,
    RuleVersion,
    RulesEvaluationContext,
    RulesEvaluationResponse,
)

logger = logging.getLogger(__name__)


def _utc_now() -> datetime:
    """Return timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


# =============================================================================
# Category metadata
# =============================================================================

CATEGORY_METADATA: Dict[RuleCategory, Dict[str, Any]] = {
    RuleCategory.HEALTH_CONSTRAINTS: {
        "name": "Health Constraints",
        "description": "Rules that enforce health-based limitations on workout recommendations.",
        "example_fields": [
            "user.health.heart_rate_max",
            "user.health.blood_pressure",
            "user.health.injuries",
            "user.health.conditions",
        ],
    },
    RuleCategory.SAFETY_RULES: {
        "name": "Safety Rules",
        "description": "Rules that ensure workouts remain safe for the user.",
        "example_fields": [
            "workout.intensity",
            "workout.duration",
            "workout.rest_period",
            "user.fitness_level",
        ],
    },
    RuleCategory.PERSONALIZATION_RULES: {
        "name": "Personalization Rules",
        "description": "Rules that customize workout recommendations based on preferences.",
        "example_fields": [
            "user.preferences.equipment",
            "user.preferences.workout_time",
            "user.preferences.goals",
            "user.profile.experience",
        ],
    },
    RuleCategory.NUTRITION_RULES: {
        "name": "Nutrition Rules",
        "description": "Rules governing nutrition recommendations and dietary constraints.",
        "example_fields": [
            "user.nutrition.allergies",
            "user.nutrition.dietary_restrictions",
            "user.nutrition.caloric_target",
            "user.nutrition.macros",
        ],
    },
    RuleCategory.WORKOUT: {
        "name": "Workout",
        "description": "Rules specific to workout planning and exercise recommendations.",
        "example_fields": [
            "workout.intensity",
            "workout.exercises",
            "user.fitness_level",
            "user.health.injuries",
        ],
    },
    RuleCategory.WORKOUT_RULES: {
        "name": "Workout Rules",
        "description": "Rules that govern workout-specific safety and progression.",
        "example_fields": [
            "workout.intensity",
            "workout.volume",
            "user.training_experience",
        ],
    },
    RuleCategory.EXERCISE: {
        "name": "Exercise",
        "description": "Rules for filtering and adapting specific exercises.",
        "example_fields": [
            "exercise.type",
            "exercise.muscle_groups",
            "user.health.injuries",
        ],
    },
    RuleCategory.RECOVERY: {
        "name": "Recovery",
        "description": "Rules governing recovery and rest recommendations.",
        "example_fields": [
            "user.recovery.sleep_quality",
            "user.recovery.rest_days",
            "user.fatigue_level",
        ],
    },
    RuleCategory.RECOVERY_RULES: {
        "name": "Recovery Rules",
        "description": "Rules that enforce recovery periods and rest protocols.",
        "example_fields": [
            "user.recovery.consecutive_days",
            "user.recovery.fatigue_score",
        ],
    },
}


# =============================================================================
# Condition evaluation helpers
# =============================================================================


def _resolve_field(data: Dict[str, Any], field_path: str) -> Any:
    """
    Resolve a dotted field path against a nested dictionary.

    Example: _resolve_field({"user": {"health": {"hr": 75}}}, "user.health.hr") -> 75
    """
    parts = field_path.split(".")
    current = data
    for part in parts:
        if isinstance(current, dict):
            if part not in current:
                return _MISSING
            current = current[part]
        else:
            return _MISSING
    return current


class _MissingSentinel:
    """Sentinel to distinguish missing fields from None values."""
    pass


_MISSING = _MissingSentinel()


def _evaluate_single_condition(
    condition: RuleCondition,
    data: Dict[str, Any],
) -> Tuple[bool, Dict[str, Any]]:
    """
    Evaluate a single (non-group) condition against the supplied data.

    Returns:
        (matched, details_dict)
    """
    field_path = condition.field
    operator = condition.operator
    expected = condition.value

    actual = _resolve_field(data, field_path)

    details: Dict[str, Any] = {
        "field": field_path,
        "operator": operator.value if operator else None,
        "expected": expected,
        "actual": None if isinstance(actual, _MissingSentinel) else actual,
        "field_found": not isinstance(actual, _MissingSentinel),
    }

    # Existence checks
    if operator == ConditionOperator.EXISTS:
        matched = not isinstance(actual, _MissingSentinel)
        details["matched"] = matched
        return matched, details
    if operator == ConditionOperator.NOT_EXISTS:
        matched = isinstance(actual, _MissingSentinel)
        details["matched"] = matched
        return matched, details

    # If field missing for non-existence operators -> no match
    if isinstance(actual, _MissingSentinel):
        details["matched"] = False
        return False, details

    # Comparison operators
    try:
        matched = _compare(actual, operator, expected)
    except Exception as exc:
        logger.warning(f"Condition evaluation error: {exc}")
        matched = False
        details["error"] = str(exc)

    details["matched"] = matched
    return matched, details


def _compare(actual: Any, operator: ConditionOperator, expected: Any) -> bool:
    """Perform the comparison for a given operator."""
    if operator == ConditionOperator.EQ:
        return actual == expected
    if operator == ConditionOperator.NE:
        return actual != expected
    if operator == ConditionOperator.GT:
        return actual > expected
    if operator == ConditionOperator.LT:
        return actual < expected
    if operator == ConditionOperator.GTE:
        return actual >= expected
    if operator == ConditionOperator.LTE:
        return actual <= expected
    if operator == ConditionOperator.CONTAINS:
        if isinstance(actual, str):
            return str(expected) in actual
        if isinstance(actual, (list, tuple, set)):
            return expected in actual
        return False
    if operator == ConditionOperator.NOT_CONTAINS:
        if isinstance(actual, str):
            return str(expected) not in actual
        if isinstance(actual, (list, tuple, set)):
            return expected not in actual
        return True
    if operator == ConditionOperator.IN:
        if isinstance(expected, (list, tuple, set)):
            return actual in expected
        return False
    if operator == ConditionOperator.NOT_IN:
        if isinstance(expected, (list, tuple, set)):
            return actual not in expected
        return True
    if operator == ConditionOperator.STARTS_WITH:
        return isinstance(actual, str) and actual.startswith(str(expected))
    if operator == ConditionOperator.ENDS_WITH:
        return isinstance(actual, str) and actual.endswith(str(expected))
    if operator == ConditionOperator.MATCHES:
        return isinstance(actual, str) and bool(re.search(str(expected), actual))
    if operator == ConditionOperator.BETWEEN:
        if isinstance(expected, (list, tuple)) and len(expected) == 2:
            return expected[0] <= actual <= expected[1]
        return False
    return False


def _evaluate_condition(
    condition: RuleCondition,
    data: Dict[str, Any],
) -> Tuple[bool, Dict[str, Any]]:
    """
    Recursively evaluate a condition (may be a group with nested conditions).
    """
    if condition.is_group():
        logical = condition.logical_operator or LogicalOperator.AND
        child_results = []
        for child in condition.conditions:
            child_matched, child_details = _evaluate_condition(child, data)
            child_results.append({"matched": child_matched, **child_details})

        if logical == LogicalOperator.AND:
            matched = all(r["matched"] for r in child_results)
        else:
            matched = any(r["matched"] for r in child_results)

        return matched, {
            "logical_operator": logical.value,
            "matched": matched,
            "conditions": child_results,
        }

    return _evaluate_single_condition(condition, data)


# =============================================================================
# Database <-> Pydantic mapping helpers
# =============================================================================


def _safe_category(cat: str | None) -> RuleCategory:
    """Convert category string to enum, with fallback for unknown values."""
    if not cat:
        return RuleCategory.HEALTH_CONSTRAINTS
    try:
        return RuleCategory(cat)
    except ValueError:
        return RuleCategory.HEALTH_CONSTRAINTS


def _db_to_pydantic(row: RuleDB) -> Rule:
    """Convert a SQLAlchemy Rule row to a Pydantic Rule model."""
    version_history = []
    if row.version_history:
        raw_history = row.version_history if isinstance(row.version_history, list) else []
        for entry in raw_history:
            version_history.append(
                RuleVersion(
                    version=entry.get("version", 0),
                    condition=entry.get("condition", {}),
                    action=entry.get("action", {}),
                    updated_at=datetime.fromisoformat(
                        entry["updated_at"].replace("Z", "+00:00")
                    )
                    if isinstance(entry.get("updated_at"), str)
                    else entry.get("updated_at", _utc_now()),
                    updated_by=entry.get("updated_by", ""),
                    change_notes=entry.get("change_notes"),
                )
            )

    return Rule(
        id=row.id,
        name=row.name,
        description=row.description or "",
        category=_safe_category(row.category),
        condition=RuleCondition.from_dict(row.condition) if isinstance(row.condition, dict) else RuleCondition(),
        action=RuleAction.from_dict(row.action) if isinstance(row.action, dict) else RuleAction(type=ActionType.LOG, target="", value=""),
        priority=row.priority or 50,
        status=RuleStatus(row.status) if row.status else RuleStatus.DRAFT,
        tags=row.tags or [],
        created_at=row.created_at,
        updated_at=row.updated_at,
        created_by=row.created_by or "",
        updated_by=row.updated_by,
        version=row.version or 1,
        effective_from=row.effective_from,
        effective_until=row.effective_until,
        version_history=version_history,
    )


# =============================================================================
# RulesService
# =============================================================================


class RulesService:
    """Business logic for the Rules Engine."""

    # --------------------------------------------------------------------- #
    # CRUD helpers
    # --------------------------------------------------------------------- #

    async def list_rules(
        self,
        session: AsyncSession,
        category: Optional[RuleCategory] = None,
        status: Optional[RuleStatus] = None,
        tags: Optional[List[str]] = None,
        search: Optional[str] = None,
        page: int = 1,
        limit: int = 20,
        sort_by: str = "priority",
        sort_order: str = "asc",
    ) -> Tuple[List[Rule], int]:
        """List rules with filtering, pagination, and sorting."""
        query = select(RuleDB)
        count_query = select(func.count()).select_from(RuleDB)

        # Filters
        filters = []
        if category:
            filters.append(RuleDB.category == category.value)
        if status:
            filters.append(RuleDB.status == status.value)
        if tags:
            for tag in tags:
                filters.append(RuleDB.tags.any(tag))
        if search:
            pattern = f"%{search}%"
            filters.append(
                or_(
                    RuleDB.name.ilike(pattern),
                    RuleDB.description.ilike(pattern),
                )
            )

        if filters:
            query = query.where(and_(*filters))
            count_query = count_query.where(and_(*filters))

        # Sort
        sort_col = getattr(RuleDB, sort_by, RuleDB.priority)
        if sort_order.lower() == "desc":
            query = query.order_by(sort_col.desc())
        else:
            query = query.order_by(sort_col.asc())

        # Pagination
        offset = (page - 1) * limit
        query = query.offset(offset).limit(limit)

        result = await session.execute(query)
        rows = result.scalars().all()

        count_result = await session.execute(count_query)
        total = count_result.scalar() or 0

        rules = [_db_to_pydantic(r) for r in rows]
        return rules, total

    async def get_rule(self, rule_id: str, session: AsyncSession) -> Optional[Rule]:
        """Get a single rule by its ID."""
        result = await session.execute(select(RuleDB).where(RuleDB.id == rule_id))
        row = result.scalar_one_or_none()
        if row is None:
            return None
        return _db_to_pydantic(row)

    async def create_rule(
        self,
        data: RuleCreateRequest,
        created_by: str,
        session: AsyncSession,
    ) -> Rule:
        """Create a new rule."""
        rule_id = f"rule_{uuid.uuid4().hex[:12]}"
        now = _utc_now()

        db_rule = RuleDB(
            id=rule_id,
            name=data.name,
            description=data.description,
            category=data.category.value,
            condition=data.condition.to_dict(),
            action=data.action.to_dict(),
            priority=data.priority,
            status=RuleStatus.DRAFT.value,
            tags=data.tags,
            version=1,
            version_history=[],
            effective_from=data.effective_from,
            effective_until=data.effective_until,
            created_by=created_by,
            updated_by=created_by,
            created_at=now,
            updated_at=now,
        )

        session.add(db_rule)
        await session.commit()
        await session.refresh(db_rule)

        logger.info(f"Rule created: {rule_id}")
        return _db_to_pydantic(db_rule)

    async def update_rule(
        self,
        rule_id: str,
        data: RuleUpdateRequest,
        updated_by: str,
        session: AsyncSession,
    ) -> Optional[Rule]:
        """Update an existing rule and record version history."""
        result = await session.execute(select(RuleDB).where(RuleDB.id == rule_id))
        row = result.scalar_one_or_none()
        if row is None:
            return None

        now = _utc_now()

        # Save current state to version history
        history = row.version_history if isinstance(row.version_history, list) else []
        history.append({
            "version": row.version,
            "condition": row.condition,
            "action": row.action,
            "updated_at": row.updated_at.isoformat() if row.updated_at else now.isoformat(),
            "updated_by": row.updated_by or "",
            "change_notes": data.change_notes,
        })

        # Apply updates
        if data.name is not None:
            row.name = data.name
        if data.description is not None:
            row.description = data.description
        if data.category is not None:
            row.category = data.category.value
        if data.condition is not None:
            row.condition = data.condition.to_dict()
        if data.action is not None:
            row.action = data.action.to_dict()
        if data.priority is not None:
            row.priority = data.priority
        if data.tags is not None:
            row.tags = data.tags
        if data.effective_from is not None:
            row.effective_from = data.effective_from
        if data.effective_until is not None:
            row.effective_until = data.effective_until

        row.version = (row.version or 1) + 1
        row.version_history = history
        row.updated_by = updated_by
        row.updated_at = now

        # Also record in the history table
        history_id = f"rh_{uuid.uuid4().hex[:12]}"
        history_row = RuleHistory(
            id=history_id,
            rule_id=rule_id,
            version=row.version,
            change_data={
                "condition": row.condition,
                "action": row.action,
                "change_notes": data.change_notes,
            },
            changed_by=updated_by,
            changed_at=now,
        )
        session.add(history_row)

        await session.commit()
        await session.refresh(row)

        logger.info(f"Rule updated: {rule_id} -> version {row.version}")
        return _db_to_pydantic(row)

    async def delete_rule(
        self,
        rule_id: str,
        deleted_by: str,
        session: AsyncSession,
    ) -> bool:
        """Hard-delete a rule from the database."""
        result = await session.execute(select(RuleDB).where(RuleDB.id == rule_id))
        row = result.scalar_one_or_none()
        if row is None:
            return False

        await session.delete(row)
        await session.commit()
        logger.info(f"Rule deleted by {deleted_by}: {rule_id}")
        return True

    async def activate_rule(
        self,
        rule_id: str,
        activated_by: str,
        session: AsyncSession,
    ) -> Optional[Rule]:
        """Set rule status to active."""
        result = await session.execute(select(RuleDB).where(RuleDB.id == rule_id))
        row = result.scalar_one_or_none()
        if row is None:
            return None

        row.status = RuleStatus.ACTIVE.value
        row.updated_by = activated_by
        row.updated_at = _utc_now()

        await session.commit()
        await session.refresh(row)
        return _db_to_pydantic(row)

    async def deactivate_rule(
        self,
        rule_id: str,
        deactivated_by: str,
        session: AsyncSession,
    ) -> Optional[Rule]:
        """Set rule status to inactive."""
        result = await session.execute(select(RuleDB).where(RuleDB.id == rule_id))
        row = result.scalar_one_or_none()
        if row is None:
            return None

        row.status = RuleStatus.INACTIVE.value
        row.updated_by = deactivated_by
        row.updated_at = _utc_now()

        await session.commit()
        await session.refresh(row)
        return _db_to_pydantic(row)

    # --------------------------------------------------------------------- #
    # Categories
    # --------------------------------------------------------------------- #

    async def get_categories(self, session: AsyncSession) -> List[RuleCategoryInfo]:
        """Return metadata and rule counts for each category."""
        categories = []
        for cat in RuleCategory:
            meta = CATEGORY_METADATA.get(cat, {})

            count_result = await session.execute(
                select(func.count()).select_from(RuleDB).where(RuleDB.category == cat.value)
            )
            total_count = count_result.scalar() or 0

            active_result = await session.execute(
                select(func.count())
                .select_from(RuleDB)
                .where(
                    and_(
                        RuleDB.category == cat.value,
                        RuleDB.status == RuleStatus.ACTIVE.value,
                    )
                )
            )
            active_count = active_result.scalar() or 0

            categories.append(
                RuleCategoryInfo(
                    category=cat,
                    name=meta.get("name", cat.value),
                    description=meta.get("description", ""),
                    rule_count=total_count,
                    active_rule_count=active_count,
                    example_fields=meta.get("example_fields", []),
                )
            )
        return categories

    # --------------------------------------------------------------------- #
    # Evaluation
    # --------------------------------------------------------------------- #

    async def evaluate_rules(
        self,
        context: RulesEvaluationContext,
        session: AsyncSession,
    ) -> RulesEvaluationResponse:
        """
        Evaluate all active rules against the given context.

        The context data is flattened into a single dict for field resolution:
            {
              "user": { ...user_profile, "health": health_data },
              "workout": workout_data,
              "nutrition": nutrition_data,
              **request_context,
            }
        """
        start = time.perf_counter()

        # Fetch active rules ordered by priority
        result = await session.execute(
            select(RuleDB)
            .where(RuleDB.status == RuleStatus.ACTIVE.value)
            .order_by(RuleDB.priority.asc())
        )
        rows = result.scalars().all()
        rules = [_db_to_pydantic(r) for r in rows]

        # Build flat data dict
        data: Dict[str, Any] = {
            "user": {
                **context.user_profile,
                "health": context.health_data,
            },
            "workout": context.workout_data,
            "nutrition": context.nutrition_data,
            **context.request_context,
        }
        if context.user_id:
            data.setdefault("user", {})["id"] = context.user_id

        results: List[RuleEvaluationResult] = []
        actions: List[RuleAction] = []

        for rule in rules:
            # Check effective date window
            now = _utc_now()
            if rule.effective_from and now < rule.effective_from:
                continue
            if rule.effective_until and now > rule.effective_until:
                continue

            rule_start = time.perf_counter()
            matched, details = _evaluate_condition(rule.condition, data)
            rule_elapsed = (time.perf_counter() - rule_start) * 1000

            eval_result = RuleEvaluationResult(
                rule_id=rule.id,
                rule_name=rule.name,
                matched=matched,
                action_triggered=rule.action if matched else None,
                evaluation_time_ms=round(rule_elapsed, 3),
                condition_details=details,
            )
            results.append(eval_result)

            if matched:
                actions.append(rule.action)

        total_elapsed = (time.perf_counter() - start) * 1000

        return RulesEvaluationResponse(
            evaluated_rules_count=len(results),
            matched_rules_count=len(actions),
            results=results,
            actions_to_apply=actions,
            total_evaluation_time_ms=round(total_elapsed, 3),
        )

    # --------------------------------------------------------------------- #
    # Testing
    # --------------------------------------------------------------------- #

    async def test_rule(
        self,
        request: RuleTestRequest,
        session: AsyncSession,
    ) -> RuleTestResult:
        """
        Test a rule (by ID or inline definition) against sample data.
        """
        start = time.perf_counter()
        errors: List[str] = []

        # Determine the rule to test
        rule: Optional[Rule] = None
        if request.rule_id:
            rule = await self.get_rule(request.rule_id, session)
            if rule is None:
                elapsed = (time.perf_counter() - start) * 1000
                return RuleTestResult(
                    matched=False,
                    rule_name="unknown",
                    condition_evaluation={},
                    evaluation_time_ms=round(elapsed, 3),
                    test_data_used=request.test_data,
                    errors=[f"Rule '{request.rule_id}' not found"],
                )
        elif request.rule_definition:
            # Build a temporary Rule from the definition
            rule = Rule(
                id="test_rule_temp",
                name=request.rule_definition.name,
                description=request.rule_definition.description,
                category=request.rule_definition.category,
                condition=request.rule_definition.condition,
                action=request.rule_definition.action,
                priority=request.rule_definition.priority,
                tags=request.rule_definition.tags,
                created_by="test",
            )
        else:
            elapsed = (time.perf_counter() - start) * 1000
            return RuleTestResult(
                matched=False,
                rule_name="unknown",
                condition_evaluation={},
                evaluation_time_ms=round(elapsed, 3),
                test_data_used=request.test_data,
                errors=["Either rule_id or rule_definition must be provided"],
            )

        # Evaluate
        try:
            matched, details = _evaluate_condition(rule.condition, request.test_data)
        except Exception as exc:
            errors.append(str(exc))
            matched = False
            details = {"error": str(exc)}

        elapsed = (time.perf_counter() - start) * 1000

        return RuleTestResult(
            matched=matched,
            rule_name=rule.name,
            condition_evaluation=details,
            action_to_apply=rule.action.to_dict() if matched else None,
            evaluation_time_ms=round(elapsed, 3),
            test_data_used=request.test_data,
            errors=errors,
        )


# Global service instance
rules_service = RulesService()
