/// Lightweight AI context summary shown inline with chat messages.
class AIContextSummary {
  final double confidenceScore;
  final String? confidenceBreakdown;
  final List<String> rulesApplied;
  final List<String> mlInsightsUsed;
  final List<String> ragSources;
  final int? totalDurationMs;

  const AIContextSummary({
    required this.confidenceScore,
    this.confidenceBreakdown,
    this.rulesApplied = const [],
    this.mlInsightsUsed = const [],
    this.ragSources = const [],
    this.totalDurationMs,
  });

  factory AIContextSummary.fromJson(Map<String, dynamic> json) {
    return AIContextSummary(
      confidenceScore:
          (json['confidence_score'] as num?)?.toDouble() ?? 0.0,
      confidenceBreakdown: json['confidence_breakdown'] as String?,
      rulesApplied: (json['rules_applied'] as List<dynamic>?)
              ?.map((e) => e.toString())
              .toList() ??
          [],
      mlInsightsUsed: (json['ml_insights_used'] as List<dynamic>?)
              ?.map((e) => e.toString())
              .toList() ??
          [],
      ragSources: (json['rag_sources'] as List<dynamic>?)
              ?.map((e) => e.toString())
              .toList() ??
          [],
      totalDurationMs: json['total_duration_ms'] as int?,
    );
  }
}
