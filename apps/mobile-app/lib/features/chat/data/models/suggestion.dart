class Suggestion {
  final String text;
  final String category;

  const Suggestion({
    required this.text,
    required this.category,
  });

  static List<Suggestion> defaults() {
    return [
      const Suggestion(
        text: "What workout should I do today?",
        category: "workout",
      ),
      const Suggestion(
        text: "Suggest a healthy meal",
        category: "nutrition",
      ),
      const Suggestion(
        text: "How's my progress this week?",
        category: "general",
      ),
      const Suggestion(
        text: "I'm feeling tired today",
        category: "general",
      ),
      const Suggestion(
        text: "Give me a quick exercise",
        category: "workout",
      ),
      const Suggestion(
        text: "How can I improve my sleep?",
        category: "general",
      ),
    ];
  }
}
