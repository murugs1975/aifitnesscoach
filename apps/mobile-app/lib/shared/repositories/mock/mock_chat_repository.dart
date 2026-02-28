import 'dart:async';
import 'dart:math';
import '../../models/chat_message.dart';
import '../../models/recommendation.dart';
import '../../models/ai_context.dart';
import '../chat_repository.dart';

class MockChatRepository implements ChatRepository {
  final List<ChatMessage> _messages = [];
  final StreamController<ChatMessage> _messageStreamController =
      StreamController<ChatMessage>.broadcast();
  final Random _random = Random();

  MockChatRepository() {
    _initializeMessages();
  }

  void _initializeMessages() {
    final now = DateTime.now();

    _messages.addAll([
      ChatMessage(
        id: 'msg-1',
        isUser: false,
        content: "Hi! I'm your AI fitness coach. How can I help you today?",
        timestamp: now.subtract(const Duration(hours: 2)),
        status: MessageStatus.sent,
      ),
      ChatMessage(
        id: 'msg-2',
        isUser: true,
        content: "What should I focus on this week?",
        timestamp: now.subtract(const Duration(hours: 2, minutes: -1)),
        status: MessageStatus.sent,
      ),
      ChatMessage(
        id: 'msg-3',
        isUser: false,
        content: "Based on your goals, I recommend 3 strength sessions and 2 cardio sessions this week. Your weight trend is looking good - down 1.5kg in the last month! Let's keep that momentum going.",
        timestamp: now.subtract(const Duration(hours: 2, minutes: -2)),
        status: MessageStatus.sent,
      ),
      ChatMessage(
        id: 'msg-4',
        isUser: true,
        content: "What about my diet?",
        timestamp: now.subtract(const Duration(hours: 1, minutes: 45)),
        status: MessageStatus.sent,
      ),
      ChatMessage(
        id: 'msg-5',
        isUser: false,
        content: "Great question! For your weight loss goals, aim for about 2,000 calories daily with at least 120g of protein. Try to eat protein with every meal and increase your vegetable intake.",
        timestamp: now.subtract(const Duration(hours: 1, minutes: 44)),
        status: MessageStatus.sent,
      ),
      ChatMessage(
        id: 'msg-6',
        isUser: true,
        content: "I'm feeling sore from yesterday",
        timestamp: now.subtract(const Duration(hours: 1, minutes: 30)),
        status: MessageStatus.sent,
      ),
      ChatMessage(
        id: 'msg-7',
        isUser: false,
        content: "Muscle soreness is normal after strength training. Make sure you're getting enough sleep and staying hydrated. I'd recommend some light stretching or yoga today instead of another intense session.",
        timestamp: now.subtract(const Duration(hours: 1, minutes: 29)),
        status: MessageStatus.sent,
      ),
      ChatMessage(
        id: 'msg-8',
        isUser: true,
        content: "Can you suggest a quick workout?",
        timestamp: now.subtract(const Duration(minutes: 45)),
        status: MessageStatus.sent,
      ),
      ChatMessage(
        id: 'msg-9',
        isUser: false,
        content: "Here's a 20-minute HIIT circuit you can do at home:\n\n1. Jumping Jacks - 45s\n2. Push-ups - 45s\n3. Squats - 45s\n4. Burpees - 45s\n5. Mountain Climbers - 45s\n\nRest 15s between exercises. Repeat 3 rounds!",
        timestamp: now.subtract(const Duration(minutes: 44)),
        status: MessageStatus.sent,
      ),
      ChatMessage(
        id: 'msg-10',
        isUser: true,
        content: "Thanks!",
        timestamp: now.subtract(const Duration(minutes: 43)),
        status: MessageStatus.sent,
      ),
    ]);
  }

  String _generateAIResponse(String userMessage) {
    final lowerMessage = userMessage.toLowerCase();

    // Workout/Exercise responses
    if (lowerMessage.contains('workout') || lowerMessage.contains('exercise')) {
      final workoutResponses = [
        "I'd recommend a balanced routine this week. Try mixing strength training with cardio. For strength, focus on compound movements like squats, deadlifts, and bench press. For cardio, aim for 30-45 minutes of moderate intensity.",
        "Let's build a workout plan that fits your schedule. How about upper body on Monday, lower body on Wednesday, and a full-body HIIT session on Friday? This gives you proper recovery time between sessions.",
        "Based on your recent activity, I suggest focusing on progressive overload. Increase your weights by 5% this week while maintaining good form. Don't forget to warm up properly!",
        "Try this 4-week progression: Week 1 - Build base with moderate weights, Week 2 - Increase volume, Week 3 - Peak intensity, Week 4 - Deload for recovery. This approach prevents burnout and promotes steady gains.",
      ];
      return workoutResponses[_random.nextInt(workoutResponses.length)];
    }

    // Diet/Nutrition responses
    if (lowerMessage.contains('diet') || lowerMessage.contains('eat') ||
        lowerMessage.contains('food') || lowerMessage.contains('nutrition') ||
        lowerMessage.contains('protein')) {
      final nutritionResponses = [
        "For optimal results, focus on whole foods: lean proteins (chicken, fish, tofu), complex carbs (brown rice, oats, sweet potato), and healthy fats (avocado, nuts, olive oil). Aim for 5-6 smaller meals throughout the day.",
        "Your protein intake is crucial for muscle recovery. Target 1.6-2.2g per kg of body weight. Great sources include: eggs, Greek yogurt, lean meats, legumes, and protein shakes post-workout.",
        "Nutrition timing matters! Have a protein-rich breakfast within an hour of waking. Pre-workout: light carbs 1-2 hours before. Post-workout: protein + carbs within 30 minutes. Stay hydrated with 3-4 liters of water daily.",
        "Let's track your macros: For your goals, try a 40% carbs, 30% protein, 30% fat split. Use a food tracking app for the first few weeks until portion sizes become intuitive. Don't forget your vegetables - aim for 5 servings daily!",
      ];
      return nutritionResponses[_random.nextInt(nutritionResponses.length)];
    }

    // Recovery/Soreness responses
    if (lowerMessage.contains('tired') || lowerMessage.contains('sore') ||
        lowerMessage.contains('pain') || lowerMessage.contains('rest')) {
      final recoveryResponses = [
        "Listen to your body - rest is when the magic happens! Try active recovery like a gentle walk or swimming. Get 7-9 hours of sleep, stay hydrated, and consider foam rolling or massage to ease soreness.",
        "Muscle soreness (DOMS) typically peaks 24-48 hours post-workout. To manage it: light stretching, gentle movement, adequate protein intake, and proper hydration. If pain is sharp or persistent, take an extra rest day.",
        "Recovery is part of training! Today, focus on mobility work: 10 minutes of dynamic stretching, 15 minutes of yoga, and maybe an Epsom salt bath. Your muscles need time to repair and grow stronger.",
        "Quality sleep is your secret weapon. Aim for 7-9 hours with consistent sleep/wake times. Also consider: cold therapy after intense workouts, regular massage or foam rolling, and ensuring you're eating enough to support recovery.",
      ];
      return recoveryResponses[_random.nextInt(recoveryResponses.length)];
    }

    // Motivation responses
    if (lowerMessage.contains('motivat') || lowerMessage.contains('give up') ||
        lowerMessage.contains('hard')) {
      final motivationResponses = [
        "You're doing amazing! Remember why you started. Every workout, every healthy meal, every good decision compounds over time. Small consistent actions lead to massive results. You've got this!",
        "Progress isn't always linear - there will be ups and downs. What matters is showing up consistently. You're already ahead of everyone who's still on the couch. Keep pushing, the results WILL come!",
        "Think about how far you've already come! Every rep, every mile, every healthy choice is an investment in yourself. Future you will thank present you for not giving up. Let's keep building that momentum!",
        "Difficult roads often lead to beautiful destinations. Your effort today is creating the body and health you'll enjoy tomorrow. Stay focused on your goals, trust the process, and remember - I'm here to support you every step of the way!",
      ];
      return motivationResponses[_random.nextInt(motivationResponses.length)];
    }

    // Weight/Progress responses
    if (lowerMessage.contains('weight') || lowerMessage.contains('progress') ||
        lowerMessage.contains('goal')) {
      final progressResponses = [
        "Let's review your progress! Your consistency with workouts is excellent. Weight changes can fluctuate daily due to water retention, so focus on weekly averages. Are your clothes fitting differently? That's often a better indicator than the scale!",
        "Remember, the scale doesn't tell the whole story. You might be building muscle while losing fat, which is ideal! Track measurements, progress photos, and how you feel. Strength gains? Energy levels? These all matter more than just numbers.",
        "You're making great progress! Stay patient - sustainable weight loss is typically 0.5-1kg per week. Faster than that often means losing muscle, not just fat. Keep up with your training and nutrition, and trust the process.",
        "Progress comes in many forms: lifting heavier weights, running faster/longer, better sleep, more energy, improved mood. Don't get fixated on just the scale. Celebrate all your wins, no matter how small they seem!",
      ];
      return progressResponses[_random.nextInt(progressResponses.length)];
    }

    // Sleep responses
    if (lowerMessage.contains('sleep')) {
      final sleepResponses = [
        "Sleep is crucial for fitness results! Aim for 7-9 hours nightly. Tips: Keep room cool (18-20°C), avoid screens 1 hour before bed, establish a bedtime routine, avoid caffeine after 2pm. Your body repairs and builds muscle during sleep!",
        "Poor sleep can sabotage your fitness goals by increasing hunger hormones and decreasing recovery. Create a sleep sanctuary: dark room, comfortable temperature, consistent schedule. Consider magnesium supplementation if needed.",
        "Quality sleep enhances performance, recovery, and fat loss. Try this: wind down routine starting 1 hour before bed, avoid late meals, limit alcohol, keep consistent sleep/wake times even on weekends. Your workouts will feel much better!",
      ];
      return sleepResponses[_random.nextInt(sleepResponses.length)];
    }

    // Stretching/Warmup responses
    if (lowerMessage.contains('stretch') || lowerMessage.contains('warm')) {
      final stretchResponses = [
        "Great thinking! Always warm up before training: 5-10 minutes of light cardio followed by dynamic stretches. After your workout, do 10 minutes of static stretching. This prevents injury and improves flexibility!",
        "Proper warmup is essential: Start with 5 minutes of light movement to increase blood flow, then dynamic stretches (leg swings, arm circles, bodyweight squats). Save static stretching for after your workout when muscles are warm.",
        "Flexibility work is often overlooked! Dedicate 15-20 minutes daily to stretching. Try yoga or a structured stretching routine. Better flexibility improves exercise form, reduces injury risk, and enhances recovery.",
      ];
      return stretchResponses[_random.nextInt(stretchResponses.length)];
    }

    // Default general responses
    final generalResponses = [
      "That's a great question! I'm here to help you with your fitness journey. Whether it's workout planning, nutrition advice, or motivation - just ask. What specific aspect would you like to focus on?",
      "I'm here to support your fitness goals! Feel free to ask me about workouts, nutrition, recovery, or any challenges you're facing. Together, we'll create a sustainable plan that works for your lifestyle.",
      "Every fitness journey is unique! Let's work together to find what works best for you. I can help with workout programming, diet planning, tracking progress, and staying motivated. What would you like to tackle first?",
      "Great to hear from you! Remember, consistency beats perfection. Small daily actions compound into amazing results. How can I help you make progress today?",
    ];
    return generalResponses[_random.nextInt(generalResponses.length)];
  }

  @override
  Future<ChatMessage> sendMessage(String content,
      {String contentType = 'text'}) async {
    // Add user message immediately with sending status
    final userMessageId = 'msg-${DateTime.now().millisecondsSinceEpoch}';
    final userMessage = ChatMessage(
      id: userMessageId,
      isUser: true,
      content: content,
      timestamp: DateTime.now(),
      status: MessageStatus.sending,
    );
    _messages.add(userMessage);
    _messageStreamController.add(userMessage);

    // Update to sent status after delay
    await Future.delayed(const Duration(milliseconds: 300));
    final sentUserMessage = ChatMessage(
      id: userMessageId,
      isUser: true,
      content: content,
      timestamp: userMessage.timestamp,
      status: MessageStatus.sent,
    );
    final userIndex = _messages.indexWhere((m) => m.id == userMessageId);
    if (userIndex != -1) {
      _messages[userIndex] = sentUserMessage;
    }
    _messageStreamController.add(sentUserMessage);

    // Generate AI response after additional delay
    await Future.delayed(const Duration(milliseconds: 800));

    final aiResponse = _generateAIResponse(content);
    final aiMessageId = 'msg-${DateTime.now().millisecondsSinceEpoch}';
    final aiMessage = ChatMessage(
      id: aiMessageId,
      isUser: false,
      content: aiResponse,
      timestamp: DateTime.now(),
      status: MessageStatus.sent,
    );

    _messages.add(aiMessage);
    _messageStreamController.add(aiMessage);

    return aiMessage;
  }

  @override
  Future<List<ChatMessage>> getHistory({
    int limit = 50,
    String? before,
  }) async {
    await Future.delayed(const Duration(milliseconds: 250));

    var filtered = _messages.toList();

    if (before != null) {
      final beforeIndex = _messages.indexWhere((m) => m.id == before);
      if (beforeIndex != -1) {
        filtered = _messages.sublist(0, beforeIndex);
      }
    }

    final result = filtered.toList();
    result.sort((a, b) => a.timestamp.compareTo(b.timestamp));

    if (result.length > limit) {
      return result.sublist(result.length - limit);
    }

    return result;
  }

  @override
  Stream<ChatMessage> get messageStream => _messageStreamController.stream;

  @override
  Future<List<Recommendation>> getRecommendations() async {
    return [];
  }

  @override
  Future<Recommendation> updateRecommendationStatus(
      String recommendationId, RecommendationStatus status) async {
    return Recommendation(
      id: recommendationId,
      type: RecommendationType.workout,
      title: 'Mock',
      description: '',
      status: status,
      createdAt: DateTime.now(),
    );
  }

  @override
  Future<void> saveRecommendationToPlan(String recommendationId) async {}

  @override
  Future<AIContextSummary> getMessageExplanation(String messageId) async {
    return const AIContextSummary();
  }

  void dispose() {
    _messageStreamController.close();
  }
}
