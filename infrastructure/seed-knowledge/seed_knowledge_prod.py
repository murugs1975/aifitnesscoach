"""Seed the knowledge-service with fitness/nutrition text documents.

Usage (production):
    python seed_knowledge_prod.py --token <INTERNAL_SERVICE_TOKEN> --url https://knowledge-service-yjrdr7yzwa-uc.a.run.app

Usage (local):
    python seed_knowledge_prod.py --url http://localhost:8008
"""
import argparse
import io
import sys
import time

import requests

# ---------------------------------------------------------------------------
# Knowledge content – authoritative fitness & nutrition text
# ---------------------------------------------------------------------------

DOCUMENTS = [
    {
        "title": "Nutrition Fundamentals and Macronutrients",
        "category": "nutrition",
        "tags": "nutrition,macros,protein,carbs,fat,diet,fundamentals",
        "content": """
Nutrition Fundamentals and Macronutrients

MACRONUTRIENTS OVERVIEW

Macronutrients are the three primary categories of nutrients that provide energy: proteins, carbohydrates, and fats. Each plays a distinct role in the body and is essential for health, performance, and recovery.

PROTEIN

Protein is composed of amino acids, which are the building blocks of muscle tissue, enzymes, hormones, and immune cells. For active individuals, protein is critical for muscle repair and growth after exercise.

Recommended intake:
- Sedentary adults: 0.8 g per kg of body weight per day
- Recreational exercisers: 1.0-1.2 g per kg per day
- Endurance athletes: 1.2-1.6 g per kg per day
- Strength/power athletes: 1.6-2.2 g per kg per day
- During caloric deficit: up to 2.3-3.1 g per kg of lean body mass per day

High-quality protein sources include lean meats (chicken breast, turkey), fish (salmon, tuna, cod), eggs, dairy (Greek yogurt, cottage cheese, whey protein), and plant-based options (tofu, tempeh, legumes, quinoa, hemp seeds).

Protein timing: Distribute protein intake evenly across 3-5 meals per day, aiming for 20-40g per meal to maximize muscle protein synthesis. Consuming protein within 2 hours after resistance training supports recovery, though total daily intake matters more than exact timing.

CARBOHYDRATES

Carbohydrates are the body's preferred energy source, especially during high-intensity exercise. They are stored as glycogen in muscles and the liver.

Recommended intake:
- Low-intensity or skill-based activities: 3-5 g per kg per day
- Moderate exercise (1 hour/day): 5-7 g per kg per day
- High-intensity endurance (1-3 hours/day): 6-10 g per kg per day
- Extreme training (4-5+ hours/day): 8-12 g per kg per day

Types of carbohydrates:
- Complex carbohydrates (whole grains, oats, brown rice, sweet potatoes, legumes) provide sustained energy and fiber.
- Simple carbohydrates (fruit, honey, sports drinks) provide quick energy and are useful around training.
- Fiber (vegetables, whole grains, legumes) supports digestive health. Aim for 25-38g per day.

Carbohydrate timing: Consume complex carbs 2-3 hours before exercise. Simple carbs can be consumed 30-60 minutes before or during prolonged exercise. Post-workout carbs help replenish glycogen stores.

FATS

Dietary fats are essential for hormone production (including testosterone), vitamin absorption (A, D, E, K), brain function, and cell membrane integrity.

Recommended intake:
- General health: 20-35% of total calories
- Athletes: 0.5-1.5 g per kg of body weight per day
- Minimum: Do not go below 0.3 g per kg per day, as this can impair hormone function

Types of fats:
- Monounsaturated fats (olive oil, avocados, almonds, cashews) support heart health.
- Polyunsaturated fats including omega-3 (salmon, walnuts, flaxseed, chia seeds) and omega-6 (vegetable oils, nuts) are essential fatty acids.
- Saturated fats (dairy, meat, coconut oil) should be limited to less than 10% of total calories.
- Trans fats (processed foods, margarine) should be avoided entirely.

MICRONUTRIENTS FOR ACTIVE INDIVIDUALS

Key vitamins and minerals for fitness:
- Vitamin D: Supports bone health and immune function. 600-2000 IU daily.
- Iron: Critical for oxygen transport. Women and endurance athletes are at higher risk of deficiency.
- Calcium: Bone health. 1000-1300 mg daily from dairy, fortified foods, or supplements.
- Magnesium: Muscle function and recovery. 310-420 mg daily.
- Zinc: Immune function and testosterone production. 8-11 mg daily.
- B vitamins: Energy metabolism. Found in whole grains, meat, eggs, and leafy greens.
- Vitamin C: Antioxidant and collagen synthesis. 75-90 mg daily.

HYDRATION

Water is essential for temperature regulation, nutrient transport, and joint lubrication.

Recommendations:
- General: 2.7-3.7 liters per day (from all beverages and food)
- During exercise: 400-800 ml per hour depending on sweat rate
- Post-exercise: Replace 150% of fluid lost through sweat
- Electrolytes (sodium, potassium, magnesium) should be replenished during prolonged exercise (>60 minutes)
- Signs of dehydration: dark urine, thirst, fatigue, dizziness, decreased performance

CALORIC BALANCE

- Weight loss: Caloric deficit of 300-500 calories per day (0.5-1 lb per week)
- Weight maintenance: Calories in equals calories out
- Weight/muscle gain: Caloric surplus of 250-500 calories per day
- Basal Metabolic Rate (BMR) can be estimated using the Mifflin-St Jeor equation
- Total Daily Energy Expenditure (TDEE) = BMR x Activity Factor (1.2 sedentary to 1.9 very active)
""",
    },
    {
        "title": "Dietary Restrictions and Special Diets",
        "category": "nutrition",
        "tags": "nutrition,vegan,vegetarian,allergies,gluten-free,dietary-restrictions",
        "content": """
Dietary Restrictions and Special Diets for Active Individuals

VEGETARIAN AND VEGAN NUTRITION

Plant-based athletes can meet all nutritional needs with proper planning.

Key considerations for vegan athletes:
- Protein: Combine plant sources (rice + beans, hummus + pita) for complete amino acid profiles. Aim for slightly higher total protein (1.4-2.0 g/kg) to account for lower digestibility.
- Complete plant protein sources: soy (tofu, tempeh, edamame), quinoa, buckwheat, hemp seeds
- Vitamin B12: Must be supplemented (2.4 mcg daily) as it's only found in animal products
- Iron: Plant-based (non-heme) iron is less bioavailable. Consume with vitamin C to enhance absorption. Good sources: lentils, spinach, fortified cereals, pumpkin seeds
- Omega-3: Algae-based DHA/EPA supplements recommended. ALA from flaxseed and walnuts has low conversion rate
- Calcium: Fortified plant milks, tofu made with calcium sulfate, kale, broccoli
- Zinc: Legumes, nuts, seeds, whole grains. May need 50% more than RDA due to phytates
- Creatine: Vegans may benefit more from supplementation as they have lower baseline stores
- Vitamin D: Supplement with D2 (plant-derived) or vegan D3 (from lichen)

FOOD ALLERGIES AND INTOLERANCES

Common food allergies and safe alternatives:
- Peanut allergy: Avoid all peanut products. Alternatives: almond butter, sunflower seed butter, tahini, cashew butter. Always check labels for cross-contamination warnings.
- Tree nut allergy: Avoid almonds, cashews, walnuts, etc. Alternatives: seeds (sunflower, pumpkin, hemp), coconut (usually safe but check with allergist)
- Dairy allergy/lactose intolerance: Alternatives: soy milk, oat milk, almond milk (if no nut allergy), rice milk. For protein: pea protein, soy protein, rice protein
- Gluten sensitivity/celiac disease: Avoid wheat, barley, rye, and contaminated oats. Safe grains: rice, quinoa, corn, certified gluten-free oats, buckwheat, millet
- Egg allergy: Alternatives for baking: flax eggs, chia eggs, applesauce, commercial egg replacers
- Soy allergy: Avoid tofu, tempeh, soy sauce, edamame. Alternatives: pea protein, hemp protein, rice protein
- Shellfish allergy: Avoid shrimp, crab, lobster. Safe fish alternatives: salmon, tuna, cod (if no fish allergy)

INTERMITTENT FASTING

Common protocols:
- 16:8 (16 hours fasting, 8 hours eating window)
- 5:2 (5 normal days, 2 days at 500-600 calories)
- Eat-Stop-Eat (24-hour fasts 1-2 times per week)

Considerations for athletes:
- May reduce training performance if training during fasted state
- Ensure adequate protein and calorie intake during eating window
- Not recommended for those with history of eating disorders
- May impair muscle gain if protein timing is suboptimal
- Can be effective for fat loss when total calories are controlled

KETOGENIC DIET

Very low carbohydrate (under 50g/day), high fat diet that shifts the body to using fat for fuel.
- May benefit ultra-endurance athletes after adaptation period (2-4 weeks)
- Generally NOT recommended for high-intensity or power sports
- Can cause initial performance decrements during adaptation
- Risk of micronutrient deficiencies if not well-planned
- May impair glycogen-dependent performance

ANTI-INFLAMMATORY DIET

Foods that reduce inflammation and support recovery:
- Include: fatty fish, berries, leafy greens, turmeric, ginger, olive oil, nuts, seeds
- Limit: processed foods, refined sugars, excessive alcohol, trans fats
- Benefits: faster recovery, reduced muscle soreness, improved immune function
""",
    },
    {
        "title": "Strength Training Fundamentals",
        "category": "training",
        "tags": "strength,resistance,training,progressive-overload,exercise,fundamentals",
        "content": """
Strength Training Fundamentals

PRINCIPLES OF RESISTANCE TRAINING

Progressive Overload: The cornerstone of strength training. Gradually increase the demands on your muscles over time through:
- Increasing weight (load)
- Increasing repetitions
- Increasing sets
- Decreasing rest periods
- Increasing training frequency
- Improving exercise technique and range of motion

Specificity: Training adaptations are specific to the exercises performed, the muscle groups trained, and the movement patterns used.

Recovery: Muscles grow during rest, not during training. Allow 48-72 hours between training the same muscle group. Sleep 7-9 hours per night for optimal recovery.

TRAINING VARIABLES

Repetition ranges and their effects:
- Strength: 1-5 reps at 85-100% of 1RM, 3-5 sets, 3-5 minutes rest
- Hypertrophy (muscle growth): 6-12 reps at 65-85% of 1RM, 3-4 sets, 60-90 seconds rest
- Muscular endurance: 12-20+ reps at 50-65% of 1RM, 2-3 sets, 30-60 seconds rest
- Power: 1-5 reps at 30-80% of 1RM with explosive intent, 3-5 sets, 2-5 minutes rest

Training frequency:
- Beginners: 2-3 full body sessions per week
- Intermediate: 3-4 sessions per week (upper/lower split or push/pull/legs)
- Advanced: 4-6 sessions per week (various splits)
- Each muscle group should be trained 2-3 times per week for optimal growth

Volume recommendations:
- Beginners: 10-12 sets per muscle group per week
- Intermediate: 12-18 sets per muscle group per week
- Advanced: 18-25+ sets per muscle group per week
- Maximum productive volume varies by individual and muscle group

ESSENTIAL COMPOUND EXERCISES

Compound exercises work multiple muscle groups simultaneously and should form the foundation of any program:

1. Squat (barbell back squat, front squat, goblet squat):
   - Primary muscles: quadriceps, glutes, hamstrings
   - Technique: feet shoulder-width apart, break at hips and knees simultaneously, chest up, knees track over toes, descend until thighs are at least parallel to floor

2. Deadlift (conventional, sumo, Romanian):
   - Primary muscles: posterior chain (hamstrings, glutes, erector spinae)
   - Technique: bar over mid-foot, hips hinge back, maintain neutral spine, drive through legs, lockout with hips

3. Bench Press (barbell, dumbbell):
   - Primary muscles: pectorals, anterior deltoids, triceps
   - Technique: retract shoulder blades, arch upper back, lower bar to mid-chest, press up and slightly back

4. Overhead Press (barbell, dumbbell):
   - Primary muscles: deltoids, triceps, upper chest
   - Technique: brace core, press weight directly overhead, full lockout, controlled descent

5. Row (barbell row, dumbbell row, cable row):
   - Primary muscles: latissimus dorsi, rhomboids, biceps, rear deltoids
   - Technique: maintain neutral spine, pull to lower chest/upper abdomen, squeeze shoulder blades

6. Pull-Up/Chin-Up:
   - Primary muscles: latissimus dorsi, biceps, forearms
   - Technique: full extension at bottom, pull until chin clears bar, controlled descent

BEGINNER PROGRAM DESIGN

For beginners (first 0-6 months):
- Start with 2-3 full-body workouts per week with at least one rest day between
- Focus on learning proper form with lighter weights
- Include 1-2 compound exercises per major movement pattern
- Begin with 2-3 sets of 8-12 reps
- Increase weight by 2.5-5 lbs when you can complete all prescribed sets and reps with good form
- Keep workouts to 45-60 minutes
- Prioritize compound movements over isolation exercises
- Include a proper warm-up (5-10 minutes light cardio + dynamic stretching)
- Include a cool-down (5 minutes static stretching)

INTERMEDIATE PROGRAM DESIGN

For intermediate lifters (6-24 months experience):
- Train 3-5 days per week
- Use periodization (vary intensity and volume over weeks/months)
- Consider split routines (upper/lower or push/pull/legs)
- Add isolation exercises to target weak points
- Implement deload weeks every 4-6 weeks (reduce volume by 40-60%)
- Track workouts and aim for progressive overload
- Consider working with a qualified coach for form checks

WARM-UP AND INJURY PREVENTION

A proper warm-up should include:
1. General warm-up: 5-10 minutes of light cardio (walking, cycling, rowing)
2. Dynamic stretching: leg swings, arm circles, hip circles, bodyweight squats
3. Movement-specific warm-up: perform the exercise with progressively heavier weights
   - Empty bar x 10, 40% x 8, 60% x 5, 80% x 3, then working sets

Common injury prevention strategies:
- Never sacrifice form for heavier weight
- Warm up thoroughly before training
- Balance push and pull exercises (1:1 ratio)
- Include mobility work 2-3 times per week
- Listen to your body and reduce intensity when fatigued
- Gradually increase training volume (no more than 10% per week)
""",
    },
    {
        "title": "Recovery Sleep and Rest",
        "category": "recovery",
        "tags": "recovery,sleep,rest,overtraining,deload,wellness",
        "content": """
Recovery, Sleep, and Rest for Optimal Performance

THE IMPORTANCE OF RECOVERY

Recovery is when the body adapts to training stress and becomes stronger. Without adequate recovery, training adaptations are impaired and injury risk increases.

The recovery process includes:
- Muscle protein synthesis (rebuilding damaged muscle fibers)
- Glycogen replenishment (restoring energy stores)
- Nervous system recovery (restoring neuromuscular function)
- Hormonal balance restoration (cortisol reduction, testosterone/growth hormone normalization)
- Tissue repair and inflammation reduction

SLEEP AND PERFORMANCE

Sleep is the single most important recovery tool. During deep sleep, the body releases growth hormone, repairs tissue, and consolidates motor learning.

Sleep recommendations for athletes:
- Adults: 7-9 hours per night (athletes may need 8-10 hours)
- Consistent sleep and wake times (even on weekends)
- Sleep quality matters as much as quantity

Sleep hygiene tips:
- Keep bedroom cool (65-68°F / 18-20°C), dark, and quiet
- Avoid screens 1 hour before bed (blue light suppresses melatonin)
- Limit caffeine after 2 PM (half-life is 5-6 hours)
- Avoid alcohol before bed (disrupts sleep architecture)
- Establish a pre-sleep routine (reading, stretching, meditation)
- Avoid heavy meals within 2-3 hours of bedtime
- Use the bedroom only for sleep (not work or entertainment)
- Consider magnesium supplementation (200-400 mg before bed)

Effects of sleep deprivation on performance:
- Reduced reaction time and decision-making
- Impaired muscle recovery and protein synthesis
- Increased injury risk (1.7x higher with less than 7 hours sleep)
- Reduced glycogen storage
- Impaired immune function
- Increased perceived exertion during exercise
- Hormonal disruption (increased cortisol, decreased testosterone)

ACTIVE RECOVERY

Active recovery involves low-intensity movement that promotes blood flow without adding significant training stress:
- Light walking (20-30 minutes)
- Easy cycling or swimming
- Yoga or gentle stretching
- Foam rolling and self-myofascial release
- Light mobility work

Benefits of active recovery vs. complete rest:
- Increases blood flow to muscles, delivering nutrients for repair
- Reduces delayed onset muscle soreness (DOMS)
- Maintains movement patterns and flexibility
- Psychological benefits (stress relief, mental freshness)

OVERTRAINING SYNDROME

Overtraining occurs when training volume and intensity exceed the body's ability to recover. Warning signs include:

Physical symptoms:
- Persistent fatigue not relieved by rest
- Decreased performance despite continued training
- Increased resting heart rate
- Frequent illness or infections
- Persistent muscle soreness
- Insomnia or disrupted sleep
- Loss of appetite or unexplained weight loss
- Elevated cortisol levels

Psychological symptoms:
- Loss of motivation to train
- Irritability and mood changes
- Difficulty concentrating
- Depression or anxiety

Prevention strategies:
- Follow periodized training programs with planned recovery weeks
- Monitor heart rate variability (HRV) and resting heart rate
- Track subjective fatigue and mood daily
- Ensure adequate nutrition (especially during heavy training phases)
- Sleep 8-10 hours per night
- Include 1-2 rest days per week minimum
- Implement deload weeks every 4-6 weeks

DELOAD WEEKS

A deload is a planned reduction in training volume or intensity to allow recovery:
- Reduce volume (sets x reps) by 40-60%
- OR reduce intensity (weight) by 40-60%
- Maintain training frequency
- Duration: typically 1 week every 4-6 weeks
- Still train but at reduced stress level
- Use the time for mobility work and technique practice

POST-WORKOUT RECOVERY PROTOCOL

Immediately after training:
1. Cool down: 5-10 minutes of light cardio and static stretching
2. Hydration: Begin replacing fluids (weigh before and after to determine sweat loss)
3. Nutrition: Consume 20-40g protein and 0.5-0.8g/kg carbohydrates within 2 hours
4. Foam rolling: 5-10 minutes targeting trained muscle groups

Within 24 hours:
- Prioritize sleep (aim for 8+ hours)
- Continue hydration throughout the day
- Eat balanced meals with adequate protein
- Consider contrast therapy (alternating hot and cold) for soreness
- Light walking or stretching if experiencing DOMS
""",
    },
    {
        "title": "Supplements and Ergogenic Aids",
        "category": "nutrition",
        "tags": "supplements,creatine,protein,caffeine,nutrition,performance",
        "content": """
Supplements and Ergogenic Aids: Evidence-Based Guide

EVIDENCE-BASED SUPPLEMENTS

The following supplements have strong scientific evidence supporting their efficacy:

1. CREATINE MONOHYDRATE
- What it does: Increases phosphocreatine stores in muscles, improving high-intensity exercise performance and promoting muscle growth
- Dosage: 3-5g per day (maintenance dose). Loading phase optional: 20g/day for 5-7 days then 3-5g/day
- Timing: Can be taken at any time of day; consistency matters more than timing
- Benefits: 5-15% improvement in strength and power output, increased lean muscle mass, improved recovery between sets, potential cognitive benefits
- Safety: One of the most studied supplements. No adverse effects in healthy individuals at recommended doses. Stay well hydrated.
- Who benefits most: Strength/power athletes, team sport athletes, vegetarians/vegans (lower baseline creatine stores)

2. PROTEIN SUPPLEMENTS
- Whey protein: Fast-absorbing, complete amino acid profile, ideal post-workout. 20-40g per serving.
- Casein protein: Slow-absorbing, ideal before bed for sustained amino acid delivery
- Plant-based protein (pea, rice, soy, hemp): Good alternative for those with dairy allergies or on plant-based diets. May need higher dose (30-40g) due to lower leucine content.
- Collagen protein: Supports joint health and skin. Not a complete protein. 10-15g daily.
- When to use: When whole food protein intake is insufficient. Supplements should not replace whole foods.

3. CAFFEINE
- What it does: Stimulates the central nervous system, reduces perceived exertion, increases fat oxidation
- Dosage: 3-6 mg per kg of body weight, 30-60 minutes before exercise
- Benefits: Improved endurance performance (2-6%), increased strength (up to 5%), enhanced focus and alertness
- Cautions: Can disrupt sleep if taken after 2 PM. Build up tolerance with regular use. Start with lower doses.
- Sources: Coffee, tea, caffeine pills, pre-workout supplements

4. OMEGA-3 FATTY ACIDS (Fish Oil)
- Dosage: 1-3g combined EPA/DHA per day
- Benefits: Reduced inflammation, improved joint health, cardiovascular protection, potential cognitive benefits
- Sources: Fish oil capsules, algae-based omega-3 (vegan option)
- Choose products tested for heavy metals and contaminants

5. VITAMIN D
- Dosage: 1000-4000 IU per day (based on blood levels; get tested)
- Benefits: Bone health, immune function, muscle function, mood regulation
- Most people in northern latitudes are deficient, especially in winter
- Take with fat for better absorption

CONDITIONALLY BENEFICIAL SUPPLEMENTS

These may help in specific situations:

- Beta-Alanine: Buffers muscle acidity. 3-6g/day. Benefits exercises lasting 1-4 minutes. May cause tingling (paresthesia).
- Citrulline Malate: Improves blood flow and reduces fatigue. 6-8g before training.
- Ashwagandha: Adaptogen that may reduce cortisol and improve recovery. 300-600mg daily.
- Melatonin: Sleep aid for jet lag or shift workers. 0.5-3mg before bed. Use short-term.
- Magnesium: Supports sleep and muscle function. 200-400mg before bed. Many people are deficient.
- Electrolytes: Important during prolonged exercise or in hot conditions. Sodium, potassium, magnesium.

SUPPLEMENTS WITH INSUFFICIENT EVIDENCE

- BCAAs (branched-chain amino acids): Unnecessary if protein intake is adequate
- Glutamine: No additional benefit for healthy individuals eating enough protein
- Testosterone boosters: Most are ineffective. Consult a doctor for hormonal concerns.
- Fat burners: Most are ineffective or rely solely on caffeine content
- Detox supplements: The liver and kidneys already handle detoxification

SUPPLEMENT SAFETY

- Choose products from reputable brands with third-party testing (NSF Certified for Sport, Informed Sport, USP Verified)
- Be wary of proprietary blends that don't disclose ingredient amounts
- More is not better — follow recommended dosages
- Supplements cannot compensate for poor diet, inadequate sleep, or inconsistent training
- Consult a healthcare provider before starting any supplement, especially if on medication
- Athletes subject to drug testing should only use third-party certified products
""",
    },
    {
        "title": "Cardiovascular and Endurance Training",
        "category": "exercise",
        "tags": "cardio,endurance,HIIT,aerobic,heart-rate,conditioning",
        "content": """
Cardiovascular and Endurance Training Guide

CARDIOVASCULAR TRAINING BASICS

Cardiovascular exercise strengthens the heart and lungs, improves oxygen delivery to muscles, supports fat metabolism, and enhances overall health.

Types of cardiovascular training:
- Steady-state (continuous) cardio: Moderate intensity for extended periods (30-60+ minutes)
- High-Intensity Interval Training (HIIT): Alternating periods of high and low intensity
- Low-Intensity Steady State (LISS): Easy, sustainable effort (walking, easy cycling)
- Moderate-Intensity Continuous Training (MICT): The traditional approach to cardio

HEART RATE ZONES

Heart rate zones help guide training intensity. Maximum Heart Rate (MHR) estimated as 220 minus age.

Zone 1 (50-60% MHR) - Recovery/Warm-up:
- Very light effort, conversational pace
- Burns primarily fat for fuel
- Used for warm-up, cool-down, and active recovery

Zone 2 (60-70% MHR) - Aerobic Base:
- Light to moderate effort, can hold a conversation
- Builds aerobic base and fat metabolism
- Should make up 70-80% of total training volume
- Improves mitochondrial density and capillary development

Zone 3 (70-80% MHR) - Tempo/Threshold:
- Moderate effort, can speak in short sentences
- Improves lactate threshold
- Used for tempo runs and sustained efforts

Zone 4 (80-90% MHR) - Threshold/VO2max:
- Hard effort, can only speak a few words
- Improves VO2max and anaerobic capacity
- Used for interval training
- Sessions: 4-8 intervals of 2-5 minutes with equal rest

Zone 5 (90-100% MHR) - Maximum Effort:
- All-out effort, cannot speak
- Develops peak power and speed
- Used sparingly: short intervals (10-30 seconds) with full recovery
- High injury risk; should be a small portion of total training

HIGH-INTENSITY INTERVAL TRAINING (HIIT)

HIIT involves short bursts of intense exercise followed by rest or low-intensity recovery.

Benefits:
- Time-efficient (20-30 minute sessions)
- Improves both aerobic and anaerobic fitness
- Higher excess post-exercise oxygen consumption (EPOC)
- Effective for fat loss while preserving muscle mass
- Improves insulin sensitivity

Common HIIT protocols:
- Tabata: 20 seconds work / 10 seconds rest x 8 rounds (4 minutes total)
- 30/30: 30 seconds work / 30 seconds rest x 10-15 rounds
- 1:1 ratio: 1 minute hard / 1 minute easy x 8-12 rounds
- Sprint intervals: 30-second all-out sprint / 2-4 minutes recovery x 4-8 rounds

Guidelines:
- Limit HIIT to 2-3 sessions per week
- Allow 48 hours between HIIT sessions
- Properly warm up for 5-10 minutes before HIIT
- HIIT should supplement, not replace, steady-state cardio
- Not recommended for beginners (build aerobic base first)

ENDURANCE TRAINING FOR BEGINNERS

Week 1-4: Walk/jog program
- Start with brisk walking (20-30 minutes, 3-4 times per week)
- Gradually add jogging intervals (jog 1 min, walk 2 min)

Week 5-8: Build running duration
- Increase jogging intervals, decrease walking
- Aim for continuous 15-20 minute jog by week 8

Week 9-12: Extend and improve
- Build to 30-minute continuous runs
- Add one longer run per week (40-50 minutes at easy pace)
- Incorporate one tempo run per week (20-30 minutes at moderate effort)

COMBINING CARDIO AND STRENGTH TRAINING

Concurrent training (doing both cardio and strength) requires careful programming:
- Separate sessions by at least 6-8 hours when possible
- If training same session: do strength first when strength is the priority
- High-volume cardio can interfere with muscle growth (interference effect)
- Low-intensity cardio (Zone 1-2) has minimal interference
- HIIT and strength training share similar recovery demands; program carefully
- For fat loss: 2-3 cardio sessions + 3-4 strength sessions per week
- For general fitness: 2 cardio + 3 strength sessions per week

ACTIVITY GUIDELINES

American Heart Association recommendations:
- 150 minutes of moderate-intensity aerobic activity per week, OR
- 75 minutes of vigorous-intensity aerobic activity per week
- Resistance training 2+ days per week targeting all major muscle groups
- Reduce sedentary time; move more throughout the day
- These are minimums; more activity provides additional benefits
""",
    },
    {
        "title": "Injury Prevention and Management",
        "category": "wellness",
        "tags": "injury,prevention,mobility,stretching,rehabilitation,safety",
        "content": """
Injury Prevention and Management for Active Individuals

COMMON EXERCISE-RELATED INJURIES

1. Muscle Strains: Overstretching or tearing of muscle fibers
   - Common sites: hamstrings, quadriceps, lower back, shoulders
   - Prevention: proper warm-up, progressive loading, adequate recovery
   - Management: RICE protocol (Rest, Ice, Compression, Elevation), gradual return to activity

2. Tendinitis/Tendinopathy: Overuse injury affecting tendons
   - Common sites: Achilles tendon, patellar tendon, rotator cuff, elbow (tennis/golfer's elbow)
   - Prevention: gradual volume increases, proper technique, adequate rest
   - Management: relative rest (not complete rest), eccentric exercises, load management

3. Joint Sprains: Ligament injuries from sudden movements
   - Common sites: ankles, knees, wrists
   - Prevention: balance training, proper footwear, strength training around joints
   - Management: RICE, bracing if needed, progressive rehabilitation

4. Lower Back Pain: Most common complaint in exercisers
   - Causes: poor form (especially during squats/deadlifts), weak core, tight hip flexors
   - Prevention: core strengthening, hip mobility work, proper lifting technique, neutral spine awareness
   - Management: gentle movement, avoid prolonged sitting, core stabilization exercises, address contributing factors

5. Shoulder Injuries: Rotator cuff issues, impingement
   - Causes: excessive overhead pressing, poor posture, muscular imbalances
   - Prevention: balanced push/pull training, rotator cuff strengthening, shoulder mobility work
   - Management: reduce overhead work, strengthen rotator cuff, address postural issues

INJURY PREVENTION STRATEGIES

1. Proper Warm-Up (10-15 minutes):
   - Light cardio to raise core temperature
   - Dynamic stretching targeting workout muscles
   - Movement-specific preparation with light loads
   - Never skip the warm-up, especially in cold weather

2. Progressive Loading:
   - Increase training volume by no more than 10% per week
   - Allow adaptation before increasing intensity
   - Include deload weeks every 4-6 weeks
   - Don't make multiple training variable changes simultaneously

3. Proper Exercise Technique:
   - Learn correct form before adding weight
   - Use mirrors or video to check form
   - Consider working with a qualified coach
   - Reduce weight when form breaks down
   - Never ego-lift (using too heavy weight with poor form)

4. Balanced Training:
   - Train opposing muscle groups equally
   - Include mobility and flexibility work
   - Don't neglect stabilizer muscles
   - Address muscular imbalances

5. Listen to Your Body:
   - Distinguish between normal training discomfort and pain
   - Sharp, sudden, or joint pain = stop immediately
   - Persistent soreness lasting more than 72 hours = needs attention
   - Fatigue affecting daily life = reduce training volume

MOBILITY AND FLEXIBILITY

Mobility is the ability to actively move a joint through its full range of motion. Flexibility is the passive range of motion.

Key mobility exercises:
- Hip circles and hip 90/90 stretches
- Thoracic spine rotations
- Ankle mobility (knee-to-wall test)
- Shoulder dislocates with band or dowel
- Cat-cow for spinal mobility
- World's greatest stretch (combines hip, thoracic, and hamstring mobility)

Stretching guidelines:
- Dynamic stretching before exercise (leg swings, arm circles, walking lunges)
- Static stretching after exercise (hold each stretch 30-60 seconds)
- Stretching should feel like gentle tension, never sharp pain
- Focus on tight areas: hip flexors, hamstrings, chest, calves
- Consistency matters more than intensity (daily 10 minutes beats weekly 60 minutes)

FOAM ROLLING AND SELF-MYOFASCIAL RELEASE

Benefits:
- Increases blood flow to muscles
- Reduces muscle tension and adhesions
- May reduce delayed onset muscle soreness
- Improves range of motion

How to foam roll:
- Roll slowly over the muscle (not over joints or bones)
- Spend 30-60 seconds per muscle group
- When you find a tender spot, hold pressure for 20-30 seconds
- Breathe deeply and try to relax into the pressure
- Can be done before training (to improve mobility) or after (for recovery)

WHEN TO SEEK MEDICAL ATTENTION

Seek immediate medical attention for:
- Severe pain that doesn't improve with rest
- Joint instability or giving way
- Significant swelling or bruising
- Inability to bear weight or move the joint
- Numbness, tingling, or weakness in limbs
- Chest pain or difficulty breathing during exercise
- Head injury or loss of consciousness
- Any injury that doesn't improve within 1-2 weeks of self-care
""",
    },
]


def upload_document(base_url: str, token: str, doc: dict) -> bool:
    """Upload a single text document to the knowledge service."""
    url = f"{base_url}/knowledge/documents"
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    # Create an in-memory text file
    content = doc["content"].strip().encode("utf-8")
    filename = doc["title"].lower().replace(" ", "-").replace("/", "-")[:60] + ".txt"
    files = {"file": (filename, io.BytesIO(content), "text/plain")}
    data = {
        "title": doc["title"],
        "category": doc["category"],
        "tags": doc["tags"],
    }

    try:
        resp = requests.post(url, headers=headers, files=files, data=data, timeout=120)
        if resp.status_code in (200, 201):
            result = resp.json()
            print(
                f"  OK: '{doc['title']}' -> id={result.get('id','?')}, "
                f"chunks={result.get('chunk_count', '?')}, "
                f"status={result.get('status','?')}"
            )
            return True
        else:
            print(f"  FAIL ({resp.status_code}): '{doc['title']}' -> {resp.text[:300]}")
            return False
    except Exception as e:
        print(f"  ERROR: '{doc['title']}' -> {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description="Seed knowledge documents")
    parser.add_argument("--url", required=True, help="Knowledge service base URL")
    parser.add_argument("--token", default="", help="Internal service token")
    args = parser.parse_args()

    base_url = args.url.rstrip("/")
    print(f"Seeding knowledge documents to: {base_url}")
    print(f"Documents to upload: {len(DOCUMENTS)}")
    print()

    success = 0
    for i, doc in enumerate(DOCUMENTS, 1):
        print(f"[{i}/{len(DOCUMENTS)}] Uploading '{doc['title']}'...")
        if upload_document(base_url, args.token, doc):
            success += 1
        time.sleep(2)  # Small delay between uploads

    print()
    print(f"Done: {success}/{len(DOCUMENTS)} documents uploaded successfully.")
    return 0 if success == len(DOCUMENTS) else 1


if __name__ == "__main__":
    sys.exit(main())
