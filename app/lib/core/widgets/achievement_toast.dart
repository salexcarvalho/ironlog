import 'package:flutter/material.dart';
import 'package:flutter_animate/flutter_animate.dart';

import '../constants/app_constants.dart';

/// Toast notification shown when an achievement is unlocked.
class AchievementToast extends StatefulWidget {

  const AchievementToast({
    required this.achievementName,
    required this.achievementDescription,
    this.iconCode = 'emoji_events',
    super.key,
  });
  final String achievementName;
  final String achievementDescription;
  final String iconCode;

  /// Show the toast overlay.
  static void show(
    BuildContext context, {
    required String name,
    required String description,
    String icon = 'emoji_events',
  }) {
    final overlay = Overlay.of(context);
    final entry = OverlayEntry(
      builder: (context) => AchievementToast(
        achievementName: name,
        achievementDescription: description,
        iconCode: icon,
      ),
    );

    overlay.insert(entry);

    // Auto dismiss after 3 seconds
    Future.delayed(const Duration(seconds: 3), () {
      entry.remove();
    });
  }

  @override
  State<AchievementToast> createState() => _AchievementToastState();
}

class _AchievementToastState extends State<AchievementToast> {
  @override
  Widget build(BuildContext context) {
    return Positioned(
      top: MediaQuery.of(context).padding.top + 16,
      left: 16,
      right: 16,
      child: Material(
        color: Colors.transparent,
        child: Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: IronColors.surfaceElevated,
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: IronColors.warning.withValues(alpha: 0.5)),
            boxShadow: [
              BoxShadow(
                color: Colors.black.withValues(alpha: 0.3),
                blurRadius: 12,
                offset: const Offset(0, 4),
              ),
            ],
          ),
          child: Row(
            children: [
              Container(
                padding: const EdgeInsets.all(8),
                decoration: BoxDecoration(
                  color: IronColors.warning.withValues(alpha: 0.2),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: const Icon(
                  Icons.emoji_events,
                  color: IronColors.warning,
                  size: 24,
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      '🏆 Conquista Desbloqueada!',
                      style: Theme.of(context).textTheme.bodySmall?.copyWith(
                            color: IronColors.warning,
                            fontWeight: FontWeight.bold,
                          ),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      widget.achievementName,
                      style: Theme.of(context).textTheme.titleSmall?.copyWith(
                            color: IronColors.textPrimary,
                            fontWeight: FontWeight.w600,
                          ),
                    ),
                    Text(
                      widget.achievementDescription,
                      style: Theme.of(context).textTheme.bodySmall?.copyWith(
                            color: IronColors.textSecondary,
                          ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    ).animate().slideY(
          begin: -1,
          end: 0,
          duration: const Duration(milliseconds: 400),
          curve: Curves.easeOutBack,
        );
  }
}
