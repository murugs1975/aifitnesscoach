import 'dart:math';

class MockChatResponses {
  static final Random _random = Random();

  static String getResponse(String userMessage) {
    final lowerMessage = userMessage.toLowerCase();

    // Workout/Exercise related
    if (lowerMessage.contains('workout') ||
        lowerMessage.contains('exercise') ||
        lowerMessage.contains('train')) {
      return _pickRandom(_workoutResponses);
    }

    // Diet/Nutrition related
    if (lowerMessage.contains('diet') ||
        lowerMessage.contains('eat') ||
        lowerMessage.contains('food') ||
        lowerMessage.contains('nutrition') ||
        lowerMessage.contains('protein') ||
        lowerMessage.contains('meal')) {
      return _pickRandom(_nutritionResponses);
    }

    // Recovery/Rest related
    if (lowerMessage.contains('tired') ||
        lowerMessage.contains('sore') ||
        lowerMessage.contains('pain') ||
        lowerMessage.contains('rest') ||
        lowerMessage.contains('recovery')) {
      return _pickRandom(_recoveryResponses);
    }

    // Motivation related
    if (lowerMessage.contains('motivat') ||
        lowerMessage.contains('encourage') ||
        lowerMessage.contains('hard') ||
        lowerMessage.contains('give up')) {
      return _pickRandom(_motivationResponses);
    }

    // Progress/Weight tracking
    if (lowerMessage.contains('weight') ||
        lowerMessage.contains('progress') ||
        lowerMessage.contains('goal') ||
        lowerMessage.contains('track')) {
      return _pickRandom(_progressResponses);
    }

    // Sleep related
    if (lowerMessage.contains('sleep')) {
      return _pickRandom(_sleepResponses);
    }

    // Greetings
    if (lowerMessage.contains('hello') ||
        lowerMessage.contains('hi') ||
        lowerMessage.contains('hey')) {
      return _pickRandom(_greetingResponses);
    }

    // Thanks
    if (lowerMessage.contains('thanks') ||
        lowerMessage.contains('thank')) {
      return _pickRandom(_thanksResponses);
    }

    // Default response
    return _pickRandom(_defaultResponses);
  }

  static String _pickRandom(List<String> responses) {
    return responses[_random.nextInt(responses.length)];
  }

  static final List<String> _workoutResponses = [
    "I'd recommend a 45-minute strength session focusing on compound movements like squats, deadlifts, and bench press. These exercises work multiple muscle groups and give you the best results for your time invested.",
    "Based on your progress, a cardio session would be great today! How about 30 minutes of interval running? Alternate between 2 minutes of moderate pace and 1 minute of high intensity to really boost your cardiovascular fitness.",
    "How about trying a new HIIT workout? Here's a quick one: 30 seconds of burpees, 30 seconds rest, 30 seconds mountain climbers, 30 seconds rest, 30 seconds squat jumps, 30 seconds rest. Repeat 4 times!",
    "Your workout schedule looks good! For today, I'd suggest an upper body strength session. Start with bench press, follow with pull-ups or lat pulldowns, then finish with shoulder press and some arm isolation work. Don't forget to warm up properly!",
  ];

  static final List<String> _nutritionResponses = [
    "For your goals, aim for about 2,000 calories daily with a balance of 40% carbs, 30% protein, and 30% healthy fats. This will support your workouts while helping you reach your fitness goals.",
    "Make sure you're getting enough protein - aim for 1.6g per kg of body weight. That's about 120g daily for your weight. Great sources include chicken, fish, eggs, Greek yogurt, and legumes.",
    "Here's a balanced meal idea: Grilled chicken breast with quinoa and roasted vegetables, drizzled with olive oil. This gives you quality protein, complex carbs, and essential nutrients. Add a piece of fruit for dessert!",
    "Nutrition timing matters! Try to eat a meal with protein and carbs 2-3 hours before your workout, and have a protein-rich snack within 30 minutes after training to maximize recovery and muscle growth.",
  ];

  static final List<String> _recoveryResponses = [
    "It's important to listen to your body. If you're feeling sore, consider taking a rest day or doing some light active recovery like walking or gentle yoga. Your muscles grow during rest, not during workouts!",
    "Recovery is when your muscles actually grow and adapt. Make sure you're getting 7-9 hours of quality sleep, staying hydrated, and eating enough protein. Consider adding some stretching or foam rolling to your routine.",
    "Try some gentle stretching or foam rolling for those sore muscles. Focus on the areas that feel tight. Also, make sure you're staying hydrated and getting enough sleep - these are crucial for recovery!",
    "Muscle soreness is normal, especially after trying new exercises or increasing intensity. It should improve in 24-48 hours. If the pain is sharp or doesn't improve, consider seeing a healthcare professional. Otherwise, light movement and proper nutrition will help!",
  ];

  static final List<String> _motivationResponses = [
    "You've been making amazing progress! Look at how far you've come since you started. Every workout is a step toward your goals. Keep pushing - you're stronger than you think!",
    "Remember, consistency beats perfection every time. Even on days when you don't feel your best, showing up is what matters. You're building not just a better body, but unbreakable discipline!",
    "Every workout counts, even the ones that feel tough. Those difficult days are actually when you're making the most progress - you're teaching your mind and body to push through challenges. That's real strength!",
    "Progress isn't always linear, but you're moving in the right direction! Don't compare yourself to others; compare yourself to who you were yesterday. You're becoming a stronger, healthier version of yourself with each passing day. Keep it up!",
  ];

  static final List<String> _progressResponses = [
    "Your weight trend is looking positive! You've been maintaining consistency, and it's paying off. Remember, the scale is just one metric - pay attention to how your clothes fit and how you feel too!",
    "You're making steady progress toward your goals! I can see improvement in your workout performance and consistency. Keep tracking your metrics - what gets measured gets improved!",
    "Let's review your stats from this week: You completed 4 out of 5 planned workouts, maintained your calorie targets, and improved your strength on several exercises. That's excellent progress! Small wins add up to big results.",
    "Based on your tracking data, you're right on pace to reach your goal! Your consistency with workouts and nutrition is impressive. Consider taking progress photos and measurements - sometimes the changes we can't see on the scale are the most meaningful!",
  ];

  static final List<String> _sleepResponses = [
    "Quality sleep is crucial for recovery and muscle growth. During deep sleep, your body releases growth hormone and repairs muscle tissue. Aim for 7-9 hours consistently.",
    "Aim for 7-9 hours of sleep per night. Sleep is when your body does most of its recovery work. Poor sleep can negatively impact your workouts, hunger hormones, and progress. Make it a priority!",
    "Try to maintain a consistent sleep schedule - going to bed and waking up at the same time, even on weekends. This helps regulate your body's internal clock and improves sleep quality. Consider limiting screen time an hour before bed too!",
  ];

  static final List<String> _greetingResponses = [
    "Hey there! Ready for a great workout today? I'm here to help you crush your fitness goals!",
    "Hi! How are you feeling today? Whether you're ready to train hard or need some guidance, I'm here to support you!",
    "Hello! What can I help you with today? Looking for a workout plan, nutrition advice, or just some motivation?",
  ];

  static final List<String> _thanksResponses = [
    "You're welcome! Keep up the great work! Remember, I'm here whenever you need guidance or motivation.",
    "Happy to help! Let me know if you need anything else. You're doing awesome!",
    "Anytime! That's what I'm here for. Keep crushing those workouts!",
  ];

  static final List<String> _defaultResponses = [
    "That's a great question! Based on your fitness profile, I'd suggest focusing on consistency with your workouts and nutrition. Small, sustainable changes lead to lasting results. What specific aspect of your fitness journey would you like to explore?",
    "Let me help you with that. Here's what I recommend: Stay consistent with your training schedule, ensure you're eating enough to support your goals, and don't forget the importance of recovery. Is there a particular area where you'd like more specific guidance?",
    "I understand. Let me give you some personalized advice based on your goals and current progress. The key to success is finding a sustainable routine that fits your lifestyle. Would you like to discuss your workout plan, nutrition strategy, or recovery practices?",
    "Great to hear from you! Remember, fitness is a journey, not a destination. Focus on progress, not perfection. How can I help you move forward today? Whether it's workout planning, nutrition tips, or motivation, I'm here for you!",
  ];
}
