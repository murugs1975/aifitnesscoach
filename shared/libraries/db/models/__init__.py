"""
SQLAlchemy ORM Models - AI Fitness Coach

Exports all models for use by backend services and Alembic migrations.
"""

from shared.libraries.db.models.user import User, UserDevice, UserPreference
from shared.libraries.db.models.health import HealthMetric, HealthSummary, HealthSyncJob
from shared.libraries.db.models.chat import ChatSession, ChatMessage
from shared.libraries.db.models.workout import WorkoutPlan, WorkoutSession
from shared.libraries.db.models.nutrition import NutritionPlan, NutritionEntry
from shared.libraries.db.models.goal import Goal
from shared.libraries.db.models.rule import Rule, RuleHistory
from shared.libraries.db.models.audit import AuditLog, AIInteraction
from shared.libraries.db.models.knowledge import KnowledgeDocument, KnowledgeChunk
from shared.libraries.db.models.prompt import AIPrompt, AIPromptVersion
from shared.libraries.db.models.settings import PlatformSetting
from shared.libraries.db.models.coaching import CoachingRecommendation
from shared.libraries.db.models.prediction import PredictionAuditLog
from shared.libraries.db.models.recovery import RecoveryPlan
from shared.libraries.db.models.device import (
    IngestionSource, DeviceType, UserDeviceLink,
    DailyActivity, HourlyActivity, MinuteActivity,
    SleepDaily, SleepMinute, Heartrate, WeightLog,
)

__all__ = [
    "User", "UserDevice", "UserPreference",
    "HealthMetric", "HealthSummary", "HealthSyncJob",
    "ChatSession", "ChatMessage",
    "WorkoutPlan", "WorkoutSession",
    "NutritionPlan", "NutritionEntry",
    "Goal",
    "Rule", "RuleHistory",
    "AuditLog", "AIInteraction",
    "KnowledgeDocument", "KnowledgeChunk",
    "AIPrompt", "AIPromptVersion",
    "PlatformSetting",
    "CoachingRecommendation",
    "PredictionAuditLog",
    "RecoveryPlan",
    "IngestionSource", "DeviceType", "UserDeviceLink",
    "DailyActivity", "HourlyActivity", "MinuteActivity",
    "SleepDaily", "SleepMinute", "Heartrate", "WeightLog",
]
