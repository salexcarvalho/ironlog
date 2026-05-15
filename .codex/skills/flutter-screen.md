# Skill: Flutter Screen (Codex)

## Purpose
Create a new Flutter screen for the IronLog app following project patterns.

## Stack
- Flutter + Dart
- Riverpod for state management
- go_router for navigation
- Drift for local SQLite

## Screen Pattern

```dart
// features/domain/presentation/screens/resource_screen.dart
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

class ResourceScreen extends ConsumerWidget {
  const ResourceScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final resourceAsync = ref.watch(resourceProvider);

    return Scaffold(
      appBar: AppBar(title: const Text('Recurso')),
      body: resourceAsync.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (error, _) => Center(child: Text('Erro: $error')),
        data: (resource) => ResourceContent(resource: resource),
      ),
    );
  }
}
```

## Provider Pattern

```dart
// features/domain/data/providers/resource_provider.dart
final resourceProvider = AsyncNotifierProvider<ResourceNotifier, Resource>(
  ResourceNotifier.new,
);

class ResourceNotifier extends AsyncNotifier<Resource> {
  @override
  Future<Resource> build() async {
    return ref.read(resourceRepositoryProvider).getResource();
  }
}
```

## Checklist
- [ ] Uses `ConsumerWidget` or `ConsumerStatefulWidget`
- [ ] Loading state: `CircularProgressIndicator`
- [ ] Error state: user-friendly message
- [ ] Empty state: helpful message
- [ ] pt-BR text for all user-facing strings
- [ ] Route registered in go_router config
