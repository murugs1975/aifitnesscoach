"""
Insert extended rules and AI prompt templates via the Rules Service and Admin Service APIs.

This script complements the SQL-based seeding by inserting data through the
service APIs, which is useful when:
- Services are running but direct DB access is not available
- You want to validate the API endpoints work correctly
- Running in a Cloud Run environment without DB shell access

Usage:
    python insert_extended_data.py                          # Local dev (Firebase emulator)
    python insert_extended_data.py --production --token=<JWT>  # Production
"""

import argparse
import json
import os
import sys

import requests

RULES_SERVICE_URL = os.getenv("RULES_SERVICE_URL", "http://localhost:8009")
ADMIN_SERVICE_URL = os.getenv("ADMIN_SERVICE_URL", "http://localhost:8007")
FIREBASE_EMULATOR_URL = os.getenv(
    "FIREBASE_AUTH_EMULATOR_URL",
    "http://localhost:9099/identitytoolkit.googleapis.com/v1",
)

ADMIN_EMAIL = "admin@fitness.coach"
ADMIN_PASSWORD = "FitCoach!Dev2026"


def get_admin_token_from_emulator() -> str:
    """Get admin JWT from Firebase Auth Emulator."""
    url = f"{FIREBASE_EMULATOR_URL}/accounts:signInWithPassword?key=fake-api-key"
    resp = requests.post(
        url,
        json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD,
            "returnSecureToken": True,
        },
        timeout=10,
    )
    if resp.status_code != 200:
        print(f"Failed to get admin token: {resp.status_code} {resp.text[:200]}")
        sys.exit(1)
    return resp.json()["idToken"]


# ─── Extended Rules ──────────────────────────────────────────

EXTENDED_RULES = [
    {
        "name": "Senior Exercise Safety Protocol",
        "description": "For users aged 65+, enforce lower intensity, longer warm-ups, exclude high-impact exercises, include balance training.",
        "category": "safety",
        "condition": {"field": "age", "operator": "gte", "value": 65},
        "action": {
            "type": "coaching_context",
            "message": "User is 65+. Prioritize low-impact exercises, balance training, and longer warm-up/cool-down periods. Include chair-based alternatives.",
            "modifications": {"max_intensity": "moderate", "include_balance": True, "warmup_minutes": 10},
        },
        "priority": 92,
        "status": "active",
        "tags": ["safety", "senior", "age", "low_impact"],
    },
    {
        "name": "Youth Exercise Safety Protocol",
        "description": "For users under 16, restrict heavy weights, limit session to 45 min, emphasize bodyweight and form.",
        "category": "safety",
        "condition": {"field": "age", "operator": "lt", "value": 16},
        "action": {
            "type": "coaching_context",
            "message": "User is under 16. Focus on bodyweight exercises, proper form, and fun. No maximal lifts. Max 45-minute sessions.",
            "modifications": {"max_session_minutes": 45, "no_maximal_lifts": True, "emphasize_form": True},
        },
        "priority": 93,
        "status": "active",
        "tags": ["safety", "youth", "age", "bodyweight"],
    },
    {
        "name": "Pregnancy and Postpartum Exercise Modifications",
        "description": "Apply exercise modifications for pregnant or postpartum users.",
        "category": "health_constraints",
        "condition": {
            "logical_operator": "or",
            "conditions": [
                {"field": "is_pregnant", "operator": "eq", "value": True},
                {"field": "is_postpartum", "operator": "eq", "value": True},
            ],
        },
        "action": {
            "type": "coaching_override",
            "message": "User is pregnant or postpartum. Avoid supine exercises after first trimester. No high-impact activities. Include pelvic floor exercises. Recommend consulting OB-GYN.",
            "modifications": {"max_intensity": "moderate", "include_pelvic_floor": True},
        },
        "priority": 98,
        "status": "active",
        "tags": ["safety", "pregnancy", "postpartum", "medical"],
    },
    {
        "name": "Heart Rate Zone Training Guidance",
        "description": "Provide zone-specific coaching based on heart rate during exercise.",
        "category": "coaching",
        "condition": {"field": "has_heart_rate_data", "operator": "eq", "value": True},
        "action": {
            "type": "coaching_context",
            "message": "Provide heart rate zone guidance: Zone 1 (50-60%) warm-up, Zone 2 (60-70%) fat burn, Zone 3 (70-80%) aerobic, Zone 4 (80-90%) threshold, Zone 5 (90-100%) max effort.",
        },
        "priority": 50,
        "status": "active",
        "tags": ["coaching", "heart_rate", "zones", "training"],
    },
    {
        "name": "Progressive Overload Scheduling",
        "description": "For consistent intermediate/advanced users, suggest progressive overload.",
        "category": "personalization_rules",
        "condition": {
            "logical_operator": "and",
            "conditions": [
                {"field": "fitness_level", "operator": "in", "value": ["intermediate", "advanced"]},
                {"field": "workout_completion_rate_21d", "operator": "gt", "value": 0.8},
            ],
        },
        "action": {
            "type": "coaching_context",
            "message": "User is consistent and ready for progression. Suggest increasing weight by 5% or adding 1-2 reps per set.",
            "modifications": {"increment_pct": 5},
        },
        "priority": 55,
        "status": "active",
        "tags": ["personalization", "progressive_overload", "strength"],
    },
    {
        "name": "Deload Week Scheduling",
        "description": "After 4+ consecutive training weeks, schedule a deload with reduced volume.",
        "category": "safety_rules",
        "condition": {"field": "consecutive_training_weeks", "operator": "gte", "value": 4},
        "action": {
            "type": "coaching_context",
            "message": "4+ weeks of consistent training. Schedule deload: reduce volume 40%, intensity 30%. Focus on mobility and technique.",
            "modifications": {"reduce_volume_pct": 40, "reduce_intensity_pct": 30},
        },
        "priority": 65,
        "status": "active",
        "tags": ["safety", "deload", "recovery", "periodization"],
    },
    {
        "name": "Warm-Up and Cool-Down Enforcement",
        "description": "Enforce minimum 5-minute warm-up and cool-down in all workout plans.",
        "category": "safety",
        "condition": {"field": "workout_plan_generated", "operator": "eq", "value": True},
        "action": {
            "type": "coaching_context",
            "message": "Every workout must include at least 5 min warm-up (dynamic stretching) and 5 min cool-down (static stretching). Non-negotiable for injury prevention.",
            "modifications": {"min_warmup_minutes": 5, "min_cooldown_minutes": 5},
        },
        "priority": 75,
        "status": "active",
        "tags": ["safety", "warmup", "cooldown", "injury_prevention"],
    },
    {
        "name": "Maximum Workout Session Duration",
        "description": "Cap session duration by fitness level: beginner 45min, intermediate 75min, advanced 120min.",
        "category": "safety",
        "condition": {"field": "workout_plan_generated", "operator": "eq", "value": True},
        "action": {
            "type": "coaching_context",
            "message": "Apply session duration limits: beginners 45 min, intermediate 75 min, advanced 120 min.",
        },
        "priority": 70,
        "status": "active",
        "tags": ["safety", "duration", "session_limit"],
    },
    {
        "name": "Personalized Hydration Guidance",
        "description": "Calculate hydration targets based on body weight and exercise intensity.",
        "category": "wellness",
        "condition": {
            "logical_operator": "or",
            "conditions": [
                {"field": "workout_started", "operator": "eq", "value": True},
                {"field": "daily_plan_generated", "operator": "eq", "value": True},
            ],
        },
        "action": {
            "type": "coaching_context",
            "message": "Hydration target: body_weight_lbs * 0.5 = oz/day at rest. Add 16-24 oz per 30 min exercise. In heat (>85F), increase 25%.",
        },
        "priority": 42,
        "status": "active",
        "tags": ["wellness", "hydration", "personalized"],
    },
    {
        "name": "Weather and Temperature Exercise Safety",
        "description": "Safety guidance for outdoor exercise in extreme heat (>95F), cold (<20F), or poor air quality.",
        "category": "safety",
        "condition": {
            "logical_operator": "and",
            "conditions": [
                {"field": "workout_planned", "operator": "eq", "value": True},
                {"field": "workout_location", "operator": "eq", "value": "outdoor"},
            ],
        },
        "action": {
            "type": "coaching_override",
            "message": "Outdoor workout planned. Check weather: >95F reduce intensity 50% or go indoors; <20F extend warm-up, layer up; AQI>150 exercise indoors.",
        },
        "priority": 85,
        "status": "active",
        "tags": ["safety", "weather", "temperature", "outdoor"],
    },
]

# ─── Extended AI Prompts ─────────────────────────────────────

EXTENDED_PROMPTS = [
    {
        "name": "Nutrition Plan Generator",
        "description": "Generates personalized daily nutrition plans based on user goals, dietary restrictions, and activity level.",
        "category": "nutrition",
        "status": "active",
        "content": "Generate a personalized nutrition plan based on: fitness level, goals, weight, dietary restrictions, and activity level. Include 3 meals, 2 snacks, macros, and a shopping list.",
        "variables": [
            {"name": "fitness_level", "type": "string", "required": True},
            {"name": "fitness_goals", "type": "string", "required": True},
            {"name": "current_weight", "type": "string", "required": True},
            {"name": "dietary_restrictions", "type": "string", "required": False, "default": "None"},
        ],
        "tags": ["nutrition", "meal_plan", "generation"],
    },
    {
        "name": "Recovery and Stretching Routine Generator",
        "description": "Creates personalized recovery routines with stretching, foam rolling, and mobility work.",
        "category": "recovery",
        "status": "active",
        "content": "Create a recovery routine based on recent workout, soreness areas, sleep quality, and injuries. Include foam rolling, dynamic mobility, static stretching, and breathing.",
        "variables": [
            {"name": "last_workout_type", "type": "string", "required": False, "default": "General"},
            {"name": "soreness_areas", "type": "string", "required": False, "default": "None"},
            {"name": "injuries", "type": "string", "required": False, "default": "None"},
        ],
        "tags": ["recovery", "stretching", "mobility"],
    },
    {
        "name": "Goal Progress Assessment",
        "description": "Analyzes progress toward fitness goals with trajectory prediction and adjustments.",
        "category": "coaching",
        "status": "active",
        "content": "Analyze goal progress: calculate percentage achieved, project on-track status, identify strengths and areas for improvement, suggest adjustments.",
        "variables": [
            {"name": "goals_summary", "type": "string", "required": True},
            {"name": "current_metrics", "type": "string", "required": True},
        ],
        "tags": ["goals", "progress", "assessment"],
    },
    {
        "name": "Weekly Review and Plan Adjustment",
        "description": "Weekly review of activity, health trends, and plan adjustments.",
        "category": "coaching",
        "status": "active",
        "content": "Generate weekly review: summarize achievements, identify trends, suggest next-week adjustments, address health concerns, provide motivation.",
        "variables": [
            {"name": "workouts_completed", "type": "number", "required": False, "default": "0"},
            {"name": "weight_trend", "type": "string", "required": False, "default": "No data"},
        ],
        "tags": ["weekly", "review", "adjustment"],
    },
    {
        "name": "Injury Rehabilitation Guidance",
        "description": "Rehabilitation exercises and return-to-activity guidance. Always recommends medical consultation.",
        "category": "safety",
        "status": "active",
        "content": "Provide rehab guidance: acute phase, gentle mobility, progressive strengthening, return to activity. Always include medical disclaimer.",
        "variables": [
            {"name": "injury_type", "type": "string", "required": True},
            {"name": "pain_level", "type": "number", "required": False, "default": "Not reported"},
        ],
        "tags": ["injury", "rehabilitation", "safety"],
    },
    {
        "name": "Mental Health and Motivation Coach",
        "description": "Motivational coaching, stress management, and mental health awareness.",
        "category": "wellness",
        "status": "active",
        "content": "Provide motivational support: acknowledge feelings, suggest small action steps, include stress-management techniques, celebrate past achievements.",
        "variables": [
            {"name": "current_mood", "type": "string", "required": False, "default": "Not specified"},
            {"name": "adherence_rate", "type": "string", "required": False, "default": "Unknown"},
        ],
        "tags": ["motivation", "mental_health", "wellness"],
    },
    {
        "name": "Sleep Optimization Advisor",
        "description": "Personalized sleep hygiene recommendations based on sleep data.",
        "category": "wellness",
        "status": "active",
        "content": "Analyze sleep data: duration, quality, consistency. Provide sleep hygiene recommendations, optimal schedule, and correlation with performance.",
        "variables": [
            {"name": "sleep_data_7d", "type": "string", "required": True},
            {"name": "training_schedule", "type": "string", "required": False, "default": "Not specified"},
        ],
        "tags": ["sleep", "optimization", "wellness"],
    },
    {
        "name": "Beginner Onboarding Guide",
        "description": "Comprehensive onboarding for new beginner users with education and first-week plan.",
        "category": "coaching",
        "status": "active",
        "content": "Create beginner onboarding: welcome, fitness terminology, safety rules, gentle first-week plan (3 sessions), form tips, common concerns.",
        "variables": [
            {"name": "fitness_goals", "type": "string", "required": True},
            {"name": "available_equipment", "type": "string", "required": False, "default": "Bodyweight only"},
        ],
        "tags": ["beginner", "onboarding", "education"],
    },
    {
        "name": "Progress Analysis and Feedback",
        "description": "Comprehensive progress analysis including body metrics, strength, and endurance trends.",
        "category": "coaching",
        "status": "active",
        "content": "Analyze overall progress: body composition, strength gains, endurance, health markers. Highlight improvements, identify plateaus, suggest next milestones.",
        "variables": [
            {"name": "weight_history", "type": "string", "required": False, "default": "No data"},
            {"name": "strength_progress", "type": "string", "required": False, "default": "No data"},
        ],
        "tags": ["progress", "analysis", "feedback"],
    },
    {
        "name": "Supplement Information and Safety Guide",
        "description": "Evidence-based supplement info with safety considerations. Always recommends consulting healthcare provider.",
        "category": "nutrition",
        "status": "active",
        "content": "Provide evidence-based supplement info: what it does, dosage, timing, side effects, interactions, food alternatives. Always include medical disclaimer.",
        "variables": [
            {"name": "supplement_name", "type": "string", "required": True},
            {"name": "medical_conditions", "type": "string", "required": False, "default": "None reported"},
        ],
        "tags": ["supplements", "safety", "nutrition"],
    },
]


def main():
    parser = argparse.ArgumentParser(description="Insert extended rules and prompts via APIs")
    parser.add_argument("--production", action="store_true", help="Use production auth")
    parser.add_argument("--token", type=str, help="Admin JWT token (production)")
    parser.add_argument("--rules-only", action="store_true", help="Only insert rules")
    parser.add_argument("--prompts-only", action="store_true", help="Only insert prompts")
    args = parser.parse_args()

    # Get auth token
    if args.production:
        if not args.token:
            print("Production mode requires --token=<JWT>")
            sys.exit(1)
        token = args.token
    else:
        print("Getting admin token from Firebase emulator...")
        token = get_admin_token_from_emulator()
        print("Admin token obtained")

    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    # Insert rules
    if not args.prompts_only:
        print(f"\n{'=' * 60}")
        print(f"Inserting {len(EXTENDED_RULES)} extended rules...")
        print(f"{'=' * 60}")

        rules_ok = 0
        rules_fail = 0
        for rule in EXTENDED_RULES:
            resp = requests.post(
                f"{RULES_SERVICE_URL}/rules",
                headers=headers,
                json=rule,
                timeout=10,
            )
            if resp.status_code in (200, 201):
                data = resp.json()
                print(f'  OK: [{rule["priority"]}] {rule["name"]} -> id={data.get("id", "?")}')
                rules_ok += 1
            elif resp.status_code == 409:
                print(f'  SKIP (exists): {rule["name"]}')
                rules_ok += 1
            else:
                print(f'  FAIL ({resp.status_code}): {rule["name"]} -> {resp.text[:200]}')
                rules_fail += 1

        print(f"\nRules: {rules_ok} OK, {rules_fail} failed")

    # Insert prompts
    if not args.rules_only:
        print(f"\n{'=' * 60}")
        print(f"Inserting {len(EXTENDED_PROMPTS)} extended AI prompts...")
        print(f"{'=' * 60}")

        prompts_ok = 0
        prompts_fail = 0
        for prompt in EXTENDED_PROMPTS:
            resp = requests.post(
                f"{ADMIN_SERVICE_URL}/admin/prompts",
                headers=headers,
                json=prompt,
                timeout=10,
            )
            if resp.status_code in (200, 201):
                data = resp.json()
                print(f'  OK: {prompt["name"]} -> id={data.get("id", "?")}')
                prompts_ok += 1
            elif resp.status_code == 409:
                print(f'  SKIP (exists): {prompt["name"]}')
                prompts_ok += 1
            else:
                print(f'  FAIL ({resp.status_code}): {prompt["name"]} -> {resp.text[:200]}')
                prompts_fail += 1

        print(f"\nPrompts: {prompts_ok} OK, {prompts_fail} failed")


if __name__ == "__main__":
    main()
