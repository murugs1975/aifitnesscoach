class MockChatResponses {
  static String getResponse(String message) {
    final lower = message.toLowerCase();

    // Workout-related
    if (_matchesAny(lower, ['workout', 'exercise', 'training', 'lift', 'gym'])) {
      return _randomFrom(_workoutResponses);
    }

    // Nutrition/diet
    if (_matchesAny(lower, ['nutrition', 'diet', 'food', 'eat', 'meal', 'protein', 'calorie', 'carb'])) {
      return _randomFrom(_nutritionResponses);
    }

    // Weight/body
    if (_matchesAny(lower, ['weight', 'lose', 'gain', 'fat', 'lean', 'bulk', 'cut'])) {
      return _randomFrom(_weightResponses);
    }

    // Motivation
    if (_matchesAny(lower, ['motivat', 'tired', 'lazy', 'can\'t', 'hard', 'give up', 'quit', 'skip'])) {
      return _randomFrom(_motivationResponses);
    }

    // Recovery/rest
    if (_matchesAny(lower, ['rest', 'recover', 'sore', 'pain', 'injury', 'hurt', 'sleep'])) {
      return _randomFrom(_recoveryResponses);
    }

    // Running/cardio
    if (_matchesAny(lower, ['run', 'cardio', 'jog', 'sprint', 'endurance', 'stamina'])) {
      return _randomFrom(_cardioResponses);
    }

    // Stretching/flexibility
    if (_matchesAny(lower, ['stretch', 'flex', 'yoga', 'mobility', 'warm up', 'cool down'])) {
      return _randomFrom(_flexibilityResponses);
    }

    // Progress
    if (_matchesAny(lower, ['progress', 'improve', 'better', 'results', 'plateau', 'stuck'])) {
      return _randomFrom(_progressResponses);
    }

    // Goals
    if (_matchesAny(lower, ['goal', 'target', 'plan', 'schedule', 'routine'])) {
      return _randomFrom(_goalResponses);
    }

    // Supplements
    if (_matchesAny(lower, ['supplement', 'creatine', 'whey', 'vitamin', 'bcaa'])) {
      return _randomFrom(_supplementResponses);
    }

    // Hydration
    if (_matchesAny(lower, ['water', 'hydrat', 'drink', 'thirst'])) {
      return _randomFrom(_hydrationResponses);
    }

    // Greeting
    if (_matchesAny(lower, ['hello', 'hi', 'hey', 'good morning', 'good evening'])) {
      return _randomFrom(_greetingResponses);
    }

    // Thank you
    if (_matchesAny(lower, ['thank', 'thanks', 'appreciate'])) {
      return _randomFrom(_thankYouResponses);
    }

    // Default
    return _randomFrom(_defaultResponses);
  }

  static bool _matchesAny(String text, List<String> keywords) {
    return keywords.any((k) => text.contains(k));
  }

  static int _responseIndex = 0;

  static String _randomFrom(List<String> responses) {
    final response = responses[_responseIndex % responses.length];
    _responseIndex++;
    return response;
  }

  static const _workoutResponses = [
    "Great question about workouts! I'd recommend starting with compound movements like squats, deadlifts, and bench press. These engage multiple muscle groups and give you the most bang for your buck. Aim for 3-4 sets of 8-12 reps for muscle building.",
    "For an effective workout routine, try splitting your training into push/pull/legs. This gives each muscle group adequate rest. On push days, focus on chest, shoulders, and triceps. Pull days target back and biceps. Leg days cover quads, hamstrings, and glutes.",
    "I'd suggest incorporating progressive overload into your workouts. This means gradually increasing weight, reps, or sets over time. Even small increases of 2.5-5 lbs each week add up to significant strength gains over months.",
    "Don't forget to warm up before your workout! 5-10 minutes of light cardio followed by dynamic stretches will prepare your muscles and joints, reducing injury risk and improving performance.",
    "Try to vary your exercises every 4-6 weeks to prevent plateaus and keep your body adapting. You don't need to change everything - even swapping grip widths or angles can make a difference.",
  ];

  static const _nutritionResponses = [
    "Nutrition is key to your fitness goals! Focus on getting enough protein - aim for about 0.7-1g per pound of body weight daily. Good sources include chicken, fish, eggs, Greek yogurt, and legumes.",
    "For meal planning, try the plate method: fill half your plate with vegetables, a quarter with lean protein, and a quarter with complex carbohydrates. This simple approach ensures balanced nutrition without counting every calorie.",
    "Pre-workout nutrition matters! Try eating a balanced meal 2-3 hours before training, or a light snack like a banana with peanut butter 30-60 minutes before. Post-workout, prioritize protein and carbs within 2 hours.",
    "Don't skip breakfast if you're trying to build muscle or improve performance. A good breakfast with protein, complex carbs, and healthy fats sets the tone for your entire day and fuels your morning workouts.",
    "Consider tracking your meals for a week to understand your eating patterns. You don't need to count calories forever, but a brief tracking period can reveal surprising habits and help you make informed adjustments.",
  ];

  static const _weightResponses = [
    "For healthy weight loss, aim for 0.5-1 lb per week. This requires a modest caloric deficit of 250-500 calories per day. Combine reduced intake with increased activity for the best, most sustainable results.",
    "If you're looking to gain lean muscle, you'll need a slight caloric surplus - about 200-300 calories above maintenance. Pair this with consistent resistance training and adequate protein (1g per pound of body weight).",
    "Remember, the scale doesn't tell the whole story! If you're exercising regularly, you might be gaining muscle while losing fat. Track measurements, how your clothes fit, and take progress photos alongside weighing yourself.",
    "Crash diets might show quick results, but they're unsustainable and can lead to muscle loss. Instead, focus on making small, permanent changes to your eating habits. Consistency beats intensity when it comes to weight management.",
  ];

  static const _motivationResponses = [
    "I understand it's tough sometimes, but remember why you started! Every workout, no matter how small, is progress. Even a 10-minute walk is better than nothing. You've got this!",
    "Motivation is temporary, but habits are permanent. Try to make exercise a non-negotiable part of your day, like brushing your teeth. Start small - even 5 minutes counts. The hardest part is showing up.",
    "When you're feeling low on motivation, try the 10-minute rule: commit to just 10 minutes of exercise. If you still want to stop after 10 minutes, that's okay. Most of the time, you'll want to keep going!",
    "Don't compare your Chapter 1 to someone else's Chapter 20. Everyone starts somewhere, and your fitness journey is uniquely yours. Celebrate small wins - they add up to big transformations.",
    "Remember, rest days are part of the plan, not a sign of weakness. If you're truly exhausted, taking a day off helps your body recover and come back stronger. Listen to your body.",
  ];

  static const _recoveryResponses = [
    "Recovery is just as important as the workout itself! Make sure you're getting 7-9 hours of sleep, staying hydrated, and eating enough protein. Your muscles grow during rest, not during the workout.",
    "If you're feeling sore, try active recovery like walking, gentle yoga, or swimming. This promotes blood flow to help clear metabolic waste and deliver nutrients to healing muscles.",
    "For persistent pain (not regular soreness), consider taking a few days off and applying the RICE method: Rest, Ice, Compression, Elevation. If pain continues beyond a week, consider seeing a healthcare professional.",
    "Foam rolling can really help with recovery! Spend 10-15 minutes after your workout rolling out major muscle groups. Focus on tender spots and hold pressure for 30-60 seconds.",
    "Don't underestimate the power of a good night's sleep for recovery. During deep sleep, your body releases growth hormone which is essential for muscle repair. Create a consistent sleep schedule for best results.",
  ];

  static const _cardioResponses = [
    "For improving cardiovascular fitness, aim for 150 minutes of moderate-intensity cardio per week. This could be brisk walking, cycling, swimming, or any activity that gets your heart rate up to 60-70% of your max.",
    "If you want to improve your running, try the 80/20 rule: 80% of your runs should be at an easy, conversational pace, and 20% at higher intensity. This builds an aerobic base while avoiding overtraining.",
    "Interval training is one of the most efficient forms of cardio. Try alternating 30 seconds of high intensity with 90 seconds of recovery for 20 minutes. You'll burn more calories in less time than steady-state cardio.",
    "Consider adding variety to your cardio routine. Different activities work different muscles and prevent boredom. Mix running with cycling, swimming, or rowing for a well-rounded cardiovascular program.",
  ];

  static const _flexibilityResponses = [
    "Flexibility work is often overlooked but crucial for injury prevention. Try to stretch for 10-15 minutes after every workout when your muscles are warm. Hold each stretch for 20-30 seconds without bouncing.",
    "Yoga is an excellent way to improve both flexibility and strength! Even 15-20 minutes of yoga 2-3 times per week can dramatically improve your range of motion and help with workout recovery.",
    "Dynamic stretches are best before workouts (leg swings, arm circles), while static stretches are ideal after workouts (hold positions for 20-30 seconds). This approach prepares and then recovers your muscles.",
    "Focus on stretching your hip flexors, hamstrings, and shoulders - these are the most commonly tight areas, especially if you sit at a desk. Improved flexibility here can enhance your squat depth and overhead pressing.",
  ];

  static const _progressResponses = [
    "Plateaus are a normal part of fitness! To break through, try changing your workout variables: increase weight, adjust rep ranges, try new exercises, or modify your rest periods. Sometimes a small change is all you need.",
    "Track your progress beyond just weight and appearance. Record your lifts, running times, how you feel during workouts, and your energy levels. These metrics often improve before visible changes appear.",
    "If you've been making consistent progress, that's fantastic! Make sure you're also incorporating deload weeks every 4-6 weeks where you reduce intensity by 40-50%. This allows full recovery and often leads to new breakthroughs.",
    "Patience is key to lasting results. Real, sustainable changes take time. Focus on the process - consistent training, good nutrition, adequate sleep - and the results will follow. Trust the journey!",
  ];

  static const _goalResponses = [
    "Setting SMART goals is key! Make them Specific, Measurable, Achievable, Relevant, and Time-bound. Instead of 'get fit', try 'complete 3 workouts per week for the next 4 weeks'. This clarity drives action.",
    "I recommend breaking your big goals into smaller milestones. If your goal is to run a 5K, start with being able to run for 10 minutes straight, then 20, then 30. Each milestone gives you a sense of achievement.",
    "Your workout schedule should align with your goals. For strength, aim for 3-4 days per week. For weight loss, 4-5 days mixing cardio and resistance. For general fitness, 3 days of varied training works great.",
    "Let's review your goals together! Based on your current profile, I'd suggest focusing on consistency first. Getting into a regular routine is the foundation that makes all other goals achievable.",
  ];

  static const _supplementResponses = [
    "The most evidence-backed supplements are: creatine monohydrate (5g daily for strength), whey protein (if you struggle to hit protein goals through food), vitamin D (especially if you're indoors a lot), and fish oil for overall health.",
    "Before investing in supplements, make sure your nutrition basics are covered. No supplement can replace a well-balanced diet. Think of supplements as the icing on the cake, not the cake itself.",
    "Creatine is one of the most researched and effective supplements. It helps with strength, power, and muscle recovery. 5g of creatine monohydrate daily is the standard dosage - no loading phase needed.",
  ];

  static const _hydrationResponses = [
    "Hydration is crucial for performance! Aim for at least 8 glasses (2 liters) of water daily, more if you're exercising. A good rule of thumb: drink half your body weight in ounces.",
    "During workouts, sip water every 15-20 minutes. For sessions longer than 60 minutes, consider an electrolyte drink to replace sodium and potassium lost through sweat.",
    "Check your hydration status by the color of your urine - pale yellow means well-hydrated, darker color means you need more water. Staying hydrated improves energy, performance, and recovery.",
  ];

  static const _greetingResponses = [
    "Hey there! I'm your AI fitness coach. How can I help you today? Whether it's workout planning, nutrition advice, or just some motivation, I'm here for you!",
    "Hello! Great to see you! Ready to crush some fitness goals today? Tell me what you need help with - workouts, nutrition, recovery, or anything else fitness-related!",
    "Hi! Welcome back! I hope you're having a great day. What would you like to work on today? I can help with workout plans, answer nutrition questions, or help track your progress.",
  ];

  static const _thankYouResponses = [
    "You're welcome! That's what I'm here for. Don't hesitate to ask if you have more questions. Keep up the great work!",
    "Happy to help! Remember, consistency is key. You're doing great by staying engaged with your fitness journey. Let me know if you need anything else!",
    "Anytime! Your dedication to improving your health is inspiring. Keep pushing forward, and I'll be right here whenever you need guidance or encouragement!",
  ];

  static const _defaultResponses = [
    "That's a great question! While I'm specialized in fitness and nutrition, I can try to help. Could you tell me a bit more about what you're looking for? I can assist with workout plans, nutrition advice, recovery tips, and motivation.",
    "I'd love to help you with that! I'm best at answering questions about exercise, nutrition, recovery, and fitness goals. Could you provide a bit more detail so I can give you the most helpful response?",
    "Interesting question! Let me think about how I can best help you. My expertise covers workout programming, nutritional guidance, recovery strategies, and goal setting. What area would you like to explore?",
    "I appreciate you reaching out! I'm your AI fitness coach, so I'm most helpful with workout advice, nutrition tips, and helping you stay on track with your fitness goals. What specific area can I help with?",
  ];

  static List<String> get suggestedQuestions => const [
    "What workout should I do today?",
    "How can I improve my running?",
    "What should I eat before a workout?",
    "I'm feeling unmotivated, help!",
    "How much protein do I need?",
    "Tips for better sleep?",
    "How to break a plateau?",
    "Best exercises for core strength?",
  ];
}
