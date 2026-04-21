import 'package:flutter/material.dart';

import '../constants/app_constants.dart';

/// Standard loading state for async screens.
class AsyncLoadingView extends StatelessWidget {
  const AsyncLoadingView({
    this.message,
    this.topSpacing = 0,
    this.padding = const EdgeInsets.all(IronSpacing.md),
    super.key,
  });

  final String? message;
  final double topSpacing;
  final EdgeInsetsGeometry padding;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: padding,
      child: Column(
        children: [
          if (topSpacing > 0) SizedBox(height: topSpacing),
          const Center(child: CircularProgressIndicator()),
          if (message != null && message!.trim().isNotEmpty) ...[
            const SizedBox(height: IronSpacing.sm),
            Text(
              message!,
              style: Theme.of(context).textTheme.bodyMedium,
              textAlign: TextAlign.center,
            ),
          ],
        ],
      ),
    );
  }
}

/// Standard error state with optional retry.
class AsyncErrorView extends StatelessWidget {
  const AsyncErrorView({
    required this.message,
    this.onRetry,
    this.retryLabel = 'Tentar novamente',
    this.icon = Icons.error_outline,
    this.compact = false,
    super.key,
  });

  final String message;
  final VoidCallback? onRetry;
  final String retryLabel;
  final IconData icon;
  final bool compact;

  @override
  Widget build(BuildContext context) {
    final content = compact
        ? _ErrorContent(
            message: message,
            onRetry: onRetry,
            retryLabel: retryLabel,
            icon: icon,
            compact: true,
          )
        : Padding(
            padding: const EdgeInsets.all(IronSpacing.md),
            child: _ErrorContent(
              message: message,
              onRetry: onRetry,
              retryLabel: retryLabel,
              icon: icon,
              compact: false,
            ),
          );

    if (compact) {
      return Card(child: content);
    }

    return Card(
      child: content,
    );
  }
}

class _ErrorContent extends StatelessWidget {
  const _ErrorContent({
    required this.message,
    required this.onRetry,
    required this.retryLabel,
    required this.icon,
    required this.compact,
  });

  final String message;
  final VoidCallback? onRetry;
  final String retryLabel;
  final IconData icon;
  final bool compact;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment:
          compact ? CrossAxisAlignment.start : CrossAxisAlignment.center,
      children: [
        if (!compact) ...[
          Icon(icon, color: IronColors.error, size: 28),
          const SizedBox(height: IronSpacing.sm),
        ],
        Text(
          message,
          style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                color: IronColors.error,
              ),
          textAlign: compact ? TextAlign.start : TextAlign.center,
        ),
        if (onRetry != null) ...[
          const SizedBox(height: IronSpacing.sm),
          ElevatedButton(
            onPressed: onRetry,
            child: Text(retryLabel),
          ),
        ],
      ],
    );
  }
}

/// Standard empty state with optional action.
class AsyncEmptyView extends StatelessWidget {
  const AsyncEmptyView({
    required this.title,
    required this.subtitle,
    this.icon = Icons.inbox_outlined,
    this.actionLabel,
    this.onAction,
    super.key,
  });

  final String title;
  final String subtitle;
  final IconData icon;
  final String? actionLabel;
  final VoidCallback? onAction;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(IronSpacing.md),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(icon, color: IronColors.textTertiary),
            const SizedBox(height: IronSpacing.sm),
            Text(
              title,
              style: Theme.of(context).textTheme.titleSmall?.copyWith(
                    fontWeight: FontWeight.w700,
                  ),
            ),
            const SizedBox(height: 4),
            Text(
              subtitle,
              style: Theme.of(context).textTheme.bodyMedium,
            ),
            if (onAction != null && actionLabel != null) ...[
              const SizedBox(height: IronSpacing.sm),
              ElevatedButton(
                onPressed: onAction,
                child: Text(actionLabel!),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
