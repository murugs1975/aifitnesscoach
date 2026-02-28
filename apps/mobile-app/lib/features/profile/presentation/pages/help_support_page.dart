import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

class HelpSupportPage extends StatefulWidget {
  const HelpSupportPage({super.key});

  @override
  State<HelpSupportPage> createState() => _HelpSupportPageState();
}

class _HelpSupportPageState extends State<HelpSupportPage> {
  final TextEditingController _searchController = TextEditingController();
  String _searchQuery = '';

  final List<_FaqItem> _faqItems = const [
    _FaqItem(
      question: 'How do I connect my device?',
      answer:
          'Go to Profile > Connected Devices and tap "Add Device". Make sure your '
          'device is nearby and Bluetooth is enabled. Select your device from the '
          'list of available devices and follow the on-screen pairing instructions.',
    ),
    _FaqItem(
      question: 'How does the AI coach work?',
      answer:
          'Our AI coach analyzes your workout history, health metrics, and goals to '
          'provide personalized workout recommendations. It adapts over time as it '
          'learns your preferences and tracks your progress. You can chat with the '
          'coach anytime for advice and motivation.',
    ),
    _FaqItem(
      question: 'Can I change my goals?',
      answer:
          'Yes! Go to Profile > Goals & Preferences to update your target weight, '
          'weekly workout frequency, daily calorie target, and daily step target. '
          'Your AI coach will automatically adjust recommendations based on your '
          'updated goals.',
    ),
    _FaqItem(
      question: 'How is my data used?',
      answer:
          'Your data is used solely to provide personalized fitness recommendations '
          'and track your progress. We never sell your data to third parties. All '
          'health data is encrypted and stored securely. You can delete your account '
          'and all associated data at any time from Settings.',
    ),
    _FaqItem(
      question: 'How do I delete my account?',
      answer:
          'Go to Profile > Settings > Danger Zone and tap "Delete Account". You '
          'will be asked to confirm twice before your account is permanently deleted. '
          'This action cannot be undone and all your data will be permanently removed.',
    ),
  ];

  final List<_TutorialItem> _tutorials = const [
    _TutorialItem(
      title: 'Getting Started with AI Coach',
      duration: '5 min',
      icon: Icons.play_circle_outline,
    ),
    _TutorialItem(
      title: 'Setting Up Your First Workout',
      duration: '3 min',
      icon: Icons.play_circle_outline,
    ),
    _TutorialItem(
      title: 'Tracking Your Progress',
      duration: '4 min',
      icon: Icons.play_circle_outline,
    ),
  ];

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  List<_FaqItem> get _filteredFaqItems {
    if (_searchQuery.isEmpty) return _faqItems;
    return _faqItems
        .where((item) =>
            item.question.toLowerCase().contains(_searchQuery.toLowerCase()) ||
            item.answer.toLowerCase().contains(_searchQuery.toLowerCase()))
        .toList();
  }

  @override
  Widget build(BuildContext context) {
    final colorScheme = Theme.of(context).colorScheme;
    final textTheme = Theme.of(context).textTheme;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Help & Support'),
      ),
      body: ListView(
        children: [
          // Search Bar
          Padding(
            padding: const EdgeInsets.all(16),
            child: TextField(
              controller: _searchController,
              decoration: InputDecoration(
                hintText: 'Search for help...',
                prefixIcon: const Icon(Icons.search),
                border: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(12),
                ),
                filled: true,
                fillColor: colorScheme.surfaceContainerLow,
                suffixIcon: _searchQuery.isNotEmpty
                    ? IconButton(
                        icon: const Icon(Icons.clear),
                        onPressed: () {
                          _searchController.clear();
                          setState(() => _searchQuery = '');
                        },
                      )
                    : null,
              ),
              onChanged: (value) {
                setState(() => _searchQuery = value);
              },
            ),
          ),

          // FAQ Section
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: Text(
              'Frequently Asked Questions',
              style: textTheme.titleMedium?.copyWith(
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
          const SizedBox(height: 8),

          if (_filteredFaqItems.isEmpty)
            Padding(
              padding: const EdgeInsets.all(32),
              child: Center(
                child: Column(
                  children: [
                    Icon(
                      Icons.search_off,
                      size: 48,
                      color: colorScheme.onSurfaceVariant,
                    ),
                    const SizedBox(height: 8),
                    Text(
                      'No results found',
                      style: textTheme.bodyLarge?.copyWith(
                        color: colorScheme.onSurfaceVariant,
                      ),
                    ),
                  ],
                ),
              ),
            )
          else
            ...(_filteredFaqItems.map((item) => Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 16),
                  child: Card(
                    clipBehavior: Clip.antiAlias,
                    child: ExpansionTile(
                      title: Text(
                        item.question,
                        style: textTheme.bodyLarge?.copyWith(
                          fontWeight: FontWeight.w500,
                        ),
                      ),
                      leading: Icon(
                        Icons.help_outline,
                        color: colorScheme.primary,
                      ),
                      childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
                      children: [
                        Text(
                          item.answer,
                          style: textTheme.bodyMedium?.copyWith(
                            color: colorScheme.onSurfaceVariant,
                          ),
                        ),
                      ],
                    ),
                  ),
                ))),

          const SizedBox(height: 24),

          // Contact Section
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: Text(
              'Contact Us',
              style: textTheme.titleMedium?.copyWith(
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
          const SizedBox(height: 8),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: Card(
              child: Column(
                children: [
                  ListTile(
                    leading: Icon(Icons.email_outlined,
                        color: colorScheme.primary),
                    title: const Text('Email Support'),
                    subtitle: const Text('support@aifitnesscoach.com'),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () {
                      ScaffoldMessenger.of(context).showSnackBar(
                        const SnackBar(
                            content: Text('Opening email client...')),
                      );
                    },
                  ),
                  const Divider(height: 1),
                  ListTile(
                    leading: Icon(Icons.chat_outlined,
                        color: colorScheme.primary),
                    title: const Text('Live Chat'),
                    subtitle: const Text('Chat with our support team'),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () {
                      context.pushNamed('chat');
                    },
                  ),
                ],
              ),
            ),
          ),

          const SizedBox(height: 24),

          // Tutorials Section
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: Text(
              'Tutorials',
              style: textTheme.titleMedium?.copyWith(
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
          const SizedBox(height: 8),
          ...(_tutorials.map((tutorial) => Padding(
                padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
                child: Card(
                  child: ListTile(
                    leading: Icon(
                      tutorial.icon,
                      color: colorScheme.primary,
                      size: 32,
                    ),
                    title: Text(tutorial.title),
                    subtitle: Text(tutorial.duration),
                    trailing: FilledButton.tonal(
                      onPressed: () {
                        ScaffoldMessenger.of(context).showSnackBar(
                          const SnackBar(content: Text('Coming soon')),
                        );
                      },
                      child: const Text('Watch'),
                    ),
                  ),
                ),
              ))),

          const SizedBox(height: 32),
        ],
      ),
    );
  }
}

class _FaqItem {
  final String question;
  final String answer;

  const _FaqItem({required this.question, required this.answer});
}

class _TutorialItem {
  final String title;
  final String duration;
  final IconData icon;

  const _TutorialItem({
    required this.title,
    required this.duration,
    required this.icon,
  });
}
