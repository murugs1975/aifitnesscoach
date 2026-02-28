import 'package:flutter/material.dart';

class QuickSuggestionChip extends StatelessWidget {
  final String text;
  final VoidCallback onTap;

  const QuickSuggestionChip({
    super.key,
    required this.text,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return ActionChip(
      label: Text(text),
      onPressed: onTap,
      side: BorderSide(
        color: Theme.of(context).colorScheme.outline,
      ),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(20),
      ),
      backgroundColor: Theme.of(context).colorScheme.surface,
    );
  }
}
