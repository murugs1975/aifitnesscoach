import 'package:flutter/material.dart';
import 'package:ai_fitness_coach/shared/models/ai_context.dart';

void showExplanationBottomSheet(BuildContext context, AIContextSummary ctx) {
  showModalBottomSheet(
    context: context,
    isScrollControlled: true,
    shape: const RoundedRectangleBorder(
      borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
    ),
    builder: (_) => _ExplanationSheet(ctx: ctx),
  );
}

class _ExplanationSheet extends StatelessWidget {
  final AIContextSummary ctx;

  const _ExplanationSheet({required this.ctx});

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final confidencePercent = (ctx.confidenceScore * 100).round();

    return DraggableScrollableSheet(
      initialChildSize: 0.5,
      minChildSize: 0.3,
      maxChildSize: 0.8,
      expand: false,
      builder: (_, scrollController) {
        return SingleChildScrollView(
          controller: scrollController,
          padding: const EdgeInsets.all(20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Center(
                child: Container(
                  width: 40,
                  height: 4,
                  decoration: BoxDecoration(
                    color: theme.dividerColor,
                    borderRadius: BorderRadius.circular(2),
                  ),
                ),
              ),
              const SizedBox(height: 16),
              Text(
                'Response Explanation',
                style: theme.textTheme.titleLarge,
              ),
              const SizedBox(height: 16),

              // Confidence bar
              Text(
                'Confidence: $confidencePercent%',
                style: theme.textTheme.titleSmall,
              ),
              const SizedBox(height: 8),
              ClipRRect(
                borderRadius: BorderRadius.circular(4),
                child: LinearProgressIndicator(
                  value: ctx.confidenceScore,
                  minHeight: 8,
                  backgroundColor: theme.colorScheme.surfaceContainerHighest,
                  color: confidencePercent >= 70
                      ? Colors.green
                      : confidencePercent >= 40
                          ? Colors.orange
                          : Colors.red,
                ),
              ),
              if (ctx.confidenceBreakdown != null) ...[
                const SizedBox(height: 4),
                Text(
                  ctx.confidenceBreakdown!,
                  style: theme.textTheme.bodySmall?.copyWith(
                    color: theme.colorScheme.onSurfaceVariant,
                  ),
                ),
              ],
              const SizedBox(height: 20),

              // Pipeline stages
              _StageRow(
                icon: Icons.rule,
                label: 'Rules Applied',
                value: '${ctx.rulesApplied.length}',
                items: ctx.rulesApplied,
              ),
              const SizedBox(height: 12),
              _StageRow(
                icon: Icons.psychology,
                label: 'ML Insights',
                value: '${ctx.mlInsightsUsed.length}',
                items: ctx.mlInsightsUsed,
              ),
              const SizedBox(height: 12),
              _StageRow(
                icon: Icons.library_books,
                label: 'RAG Sources',
                value: '${ctx.ragSources.length}',
                items: ctx.ragSources,
              ),
              if (ctx.totalDurationMs != null) ...[
                const SizedBox(height: 16),
                Text(
                  'Response time: ${ctx.totalDurationMs}ms',
                  style: theme.textTheme.bodySmall?.copyWith(
                    color: theme.colorScheme.onSurfaceVariant,
                  ),
                ),
              ],
            ],
          ),
        );
      },
    );
  }
}

class _StageRow extends StatelessWidget {
  final IconData icon;
  final String label;
  final String value;
  final List<String> items;

  const _StageRow({
    required this.icon,
    required this.label,
    required this.value,
    this.items = const [],
  });

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Icon(icon, size: 20, color: theme.colorScheme.primary),
            const SizedBox(width: 8),
            Text(label, style: theme.textTheme.titleSmall),
            const Spacer(),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
              decoration: BoxDecoration(
                color: theme.colorScheme.primaryContainer,
                borderRadius: BorderRadius.circular(12),
              ),
              child: Text(
                value,
                style: theme.textTheme.labelSmall?.copyWith(
                  color: theme.colorScheme.onPrimaryContainer,
                ),
              ),
            ),
          ],
        ),
        if (items.isNotEmpty) ...[
          const SizedBox(height: 4),
          ...items.take(3).map(
                (item) => Padding(
                  padding: const EdgeInsets.only(left: 28, top: 2),
                  child: Text(
                    item,
                    style: theme.textTheme.bodySmall,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
              ),
          if (items.length > 3)
            Padding(
              padding: const EdgeInsets.only(left: 28, top: 2),
              child: Text(
                '+ ${items.length - 3} more',
                style: theme.textTheme.bodySmall?.copyWith(
                  color: theme.colorScheme.primary,
                ),
              ),
            ),
        ],
      ],
    );
  }
}
