"""Script to insert additional coaching rules via the rules-service API."""
import requests
import json
import sys

# Get admin token
r = requests.post(
    "http://localhost:9099/identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key=fake-api-key",
    json={"email": "admin@fitness.coach", "password": "FitCoach!Dev2026", "returnSecureToken": True},
)
token = r.json().get("idToken")
if not token:
    print("Failed to get admin token")
    sys.exit(1)

headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

new_rules = [
    {
        "name": "Medical Condition Exercise Caution",
        "description": "When a user has medical conditions (e.g., asthma, diabetes, hypertension), coaching advice must include appropriate safety modifications and monitoring recommendations.",
        "category": "health_constraints",
        "condition": {
            "field": "has_medical_condition",
            "operator": "eq",
            "value": True,
        },
        "action": {
            "type": "coaching_context",
            "message": "User has medical conditions. Provide modified exercise recommendations with appropriate safety precautions. Monitor intensity levels and include rest periods.",
            "modifications": {
                "include_safety_notes": True,
                "recommend_medical_clearance": True,
            },
        },
        "priority": 15,
        "status": "active",
        "tags": ["safety", "medical", "coaching"],
    },
    {
        "name": "Active Injury Workout Modification",
        "description": "When a user has active injuries, automatically adjust workout recommendations to avoid aggravating the injury and suggest rehabilitation exercises.",
        "category": "health_constraints",
        "condition": {
            "field": "has_injury",
            "operator": "eq",
            "value": True,
        },
        "action": {
            "type": "coaching_override",
            "message": "User has active injuries. Avoid exercises that stress the injured area. Suggest rehabilitation and mobility exercises. Reduce overall workout intensity.",
            "modifications": {
                "reduce_intensity": True,
                "avoid_injured_area": True,
                "include_rehab_exercises": True,
            },
        },
        "priority": 10,
        "status": "active",
        "tags": ["safety", "injury", "rehabilitation", "coaching"],
    },
    {
        "name": "High Fatigue Recovery Recommendation",
        "description": "When ML predictions indicate high fatigue (score > 60), recommend active recovery or rest day instead of intense training.",
        "category": "safety_rules",
        "condition": {
            "field": "fatigue_level",
            "operator": "gt",
            "value": 0.6,
        },
        "action": {
            "type": "coaching_context",
            "message": "ML predictions indicate elevated fatigue levels. Recommend active recovery, light stretching, or a rest day. Avoid high-intensity training until fatigue subsides.",
            "modifications": {"suggest_recovery": True, "max_intensity": "light"},
        },
        "priority": 25,
        "status": "active",
        "tags": ["fatigue", "recovery", "ML-driven", "coaching"],
    },
    {
        "name": "Elevated Injury Risk Alert",
        "description": "When ML predictions show elevated injury risk (risk score > 0.5), warn the user and reduce recommended training intensity.",
        "category": "safety_rules",
        "condition": {
            "field": "injury_risk",
            "operator": "gt",
            "value": 0.5,
        },
        "action": {
            "type": "coaching_override",
            "message": "ML models detect elevated injury risk. Reduce workout intensity, focus on proper form, and include extended warm-up and cool-down periods.",
            "modifications": {
                "reduce_intensity": True,
                "extend_warmup": True,
                "include_mobility": True,
            },
        },
        "priority": 20,
        "status": "active",
        "tags": ["injury-risk", "prevention", "ML-driven", "coaching"],
    },
    {
        "name": "Beginner Progressive Overload Guidance",
        "description": "For beginner-level users, provide progressive overload guidance limiting intensity increases and emphasizing form over weight.",
        "category": "personalization_rules",
        "condition": {
            "field": "fitness_level",
            "operator": "eq",
            "value": "beginner",
        },
        "action": {
            "type": "coaching_context",
            "message": "User is a beginner. Focus on proper form and technique. Limit exercises to bodyweight or light weights. Progress gradually. Include detailed exercise instructions.",
            "modifications": {
                "max_exercises_per_session": 5,
                "emphasize_form": True,
                "include_instructions": True,
            },
        },
        "priority": 45,
        "status": "active",
        "tags": ["beginner", "progressive-overload", "personalization", "coaching"],
    },
    {
        "name": "Dietary Restriction Nutrition Safety",
        "description": "When a user has dietary restrictions or allergies, ensure nutrition advice respects these constraints and suggests safe alternatives.",
        "category": "nutrition_rules",
        "condition": {
            "logical_operator": "or",
            "conditions": [
                {"field": "has_allergy", "operator": "eq", "value": True},
                {"field": "has_dietary_restriction", "operator": "eq", "value": True},
            ],
        },
        "action": {
            "type": "coaching_context",
            "message": "User has dietary restrictions or allergies. All nutrition recommendations must respect these constraints. Suggest safe alternatives for restricted foods.",
            "modifications": {"check_allergies": True, "suggest_alternatives": True},
        },
        "priority": 30,
        "status": "active",
        "tags": ["nutrition", "allergy", "dietary", "safety", "coaching"],
    },
    {
        "name": "Poor Sleep Quality Recovery Priority",
        "description": "When sleep quality score is below 40, prioritize recovery recommendations and reduce training intensity.",
        "category": "safety_rules",
        "condition": {
            "field": "sleep_quality_score",
            "operator": "lt",
            "value": 40,
        },
        "action": {
            "type": "coaching_context",
            "message": "Poor sleep quality detected. Prioritize recovery and sleep hygiene. Reduce training volume and intensity. Suggest sleep improvement strategies.",
            "modifications": {
                "prioritize_recovery": True,
                "max_intensity": "moderate",
                "include_sleep_tips": True,
            },
        },
        "priority": 35,
        "status": "active",
        "tags": ["sleep", "recovery", "ML-driven", "coaching"],
    },
    {
        "name": "Low Workout Adherence Motivation",
        "description": "When workout adherence score is below 40, provide motivational coaching and suggest shorter, more manageable workouts.",
        "category": "personalization_rules",
        "condition": {
            "field": "adherence_score",
            "operator": "lt",
            "value": 40,
        },
        "action": {
            "type": "coaching_context",
            "message": "Low workout adherence detected. Focus on building habits with shorter, enjoyable workouts. Celebrate small wins. Adjust workout plans to be more achievable.",
            "modifications": {
                "shorten_workouts": True,
                "increase_motivation": True,
                "simplify_plans": True,
            },
        },
        "priority": 55,
        "status": "active",
        "tags": ["adherence", "motivation", "personalization", "coaching"],
    },
]

for rule in new_rules:
    r = requests.post("http://localhost:8009/rules", headers=headers, json=rule)
    if r.status_code in (200, 201):
        data = r.json()
        print(f'OK: [{rule["priority"]}] {rule["name"]} -> id={data.get("id", "?")}')
    else:
        print(f'FAIL ({r.status_code}): {rule["name"]} -> {r.text[:200]}')
