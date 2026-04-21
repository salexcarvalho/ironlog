import 'package:flutter_test/flutter_test.dart';

import '../../lib/features/premium/data/repositories/premium_repository_impl.dart';
import '../../lib/core/services/csv_export_service.dart';
import '../../lib/core/services/sync_conflict_resolver.dart';
import '../../lib/features/workouts/domain/entities/workout_session.dart';

void main() {
  group('PremiumRepositoryStub', () {
    test('getStatus returns debug premium in debug mode', () async {
      final repo = PremiumRepositoryStub();
      final status = await repo.getStatus();
      // In debug mode, should be premium
      expect(status.isPremium, isTrue);
    });

    test('getProducts returns monthly and annual plans', () async {
      final repo = PremiumRepositoryStub();
      final products = await repo.getProducts();
      expect(products.length, 2);
      expect(products[0].id, 'ironlog_premium_monthly');
      expect(products[1].id, 'ironlog_premium_annual');
    });

    test('purchase returns error in development mode', () async {
      final repo = PremiumRepositoryStub();
      final result = await repo.purchase('test_product');
      expect(result.isLeft(), isTrue);
    });

    test('restore returns error in development mode', () async {
      final repo = PremiumRepositoryStub();
      final result = await repo.restore();
      expect(result.isLeft(), isTrue);
    });

    test('isFeatureAvailable returns true for premium features in debug mode', () {
      final repo = PremiumRepositoryStub();
      expect(repo.isFeatureAvailable('templates_unlimited'), isTrue);
      expect(repo.isFeatureAvailable('history_unlimited'), isTrue);
      expect(repo.isFeatureAvailable('ads_free'), isTrue);
    });

    test('isFeatureAvailable returns true for free features', () {
      final repo = PremiumRepositoryStub();
      expect(repo.isFeatureAvailable('basic_logging'), isTrue);
      expect(repo.isFeatureAvailable('exercise_library'), isTrue);
    });
  });

  group('CsvExportService', () {
    test('sessionsToCsv generates valid CSV header', () {
      final csv = CsvExportService.sessionsToCsv([]);
      expect(csv, contains('Data,Treino,Duração (min),Exercícios,Volume (kg),Notas'));
    });

    test('sessionsToCsv exports session data', () {
      final sessions = [
        WorkoutSession(
          id: '1',
          userId: 'user1',
          name: 'Peito & Tríceps',
          startedAt: DateTime(2026, 4, 6, 10, 0),
          finishedAt: DateTime(2026, 4, 6, 10, 45),
          durationMinutes: 45,
          totalVolumeKg: 2840,
          exercises: const [],
        ),
      ];

      final csv = CsvExportService.sessionsToCsv(sessions);
      expect(csv, contains('06/04/2026'));
      expect(csv, contains('Peito & Tríceps'));
      expect(csv, contains('45'));
      expect(csv, contains('2840'));
    });

    test('detailedSessionsToCsv generates valid CSV header', () {
      final csv = CsvExportService.detailedSessionsToCsv([]);
      expect(csv, contains('Data,Treino,Exercício,Peso (kg),Reps,Sets,Volume (kg),Notas'));
    });

    test('checkExportLimit allows free users to export once', () async {
      final result = await CsvExportService.checkExportLimit(
        isPremium: false,
        exportsThisMonth: 0,
      );
      expect(result.isRight(), isTrue);
    });

    test('checkExportLimit blocks free users after limit', () async {
      final result = await CsvExportService.checkExportLimit(
        isPremium: false,
        exportsThisMonth: 1,
      );
      expect(result.isLeft(), isTrue);
    });

    test('checkExportLimit allows premium users unlimited exports', () async {
      final result = await CsvExportService.checkExportLimit(
        isPremium: true,
        exportsThisMonth: 100,
      );
      expect(result.isRight(), isTrue);
    });
  });

  group('SyncConflictResolver', () {
    final resolver = SyncConflictResolver();

    test('useLocal strategy returns local data', () {
      final conflict = SyncConflict(
        entityId: '1',
        entityType: 'workout_session',
        localData: {'name': 'Local Session'},
        serverData: {'name': 'Server Session'},
        localTimestamp: DateTime(2026, 4, 6, 10, 0),
        serverTimestamp: DateTime(2026, 4, 6, 9, 0),
      );

      final result = resolver.resolve(conflict, ConflictResolution.useLocal);
      expect(result.isRight(), isTrue);
      result.fold(
        (l) => fail('Expected right'),
        (r) => expect(r['name'], 'Local Session'),
      );
    });

    test('useServer strategy returns server data', () {
      final conflict = SyncConflict(
        entityId: '1',
        entityType: 'workout_session',
        localData: {'name': 'Local Session'},
        serverData: {'name': 'Server Session'},
        localTimestamp: DateTime(2026, 4, 6, 10, 0),
        serverTimestamp: DateTime(2026, 4, 6, 9, 0),
      );

      final result = resolver.resolve(conflict, ConflictResolution.useServer);
      expect(result.isRight(), isTrue);
      result.fold(
        (l) => fail('Expected right'),
        (r) => expect(r['name'], 'Server Session'),
      );
    });

    test('merge strategy keeps higher streak values', () {
      final conflict = SyncConflict(
        entityId: '1',
        entityType: 'streak',
        localData: {'current_streak': 10, 'longest_streak': 15},
        serverData: {'current_streak': 5, 'longest_streak': 20},
        localTimestamp: DateTime(2026, 4, 6, 10, 0),
        serverTimestamp: DateTime(2026, 4, 6, 9, 0),
      );

      final result = resolver.resolve(conflict, ConflictResolution.merge);
      expect(result.isRight(), isTrue);
      result.fold(
        (l) => fail('Expected right'),
        (r) {
          expect(r['current_streak'], 10); // Local is higher
          expect(r['longest_streak'], 20); // Server is higher
        },
      );
    });

    test('isLocalNewer returns true when local is newer', () {
      final conflict = SyncConflict(
        entityId: '1',
        entityType: 'workout_session',
        localData: {},
        serverData: {},
        localTimestamp: DateTime(2026, 4, 6, 10, 0),
        serverTimestamp: DateTime(2026, 4, 6, 9, 0),
      );

      expect(conflict.isLocalNewer, isTrue);
      expect(conflict.isServerNewer, isFalse);
    });

    test('isServerNewer returns true when server is newer', () {
      final conflict = SyncConflict(
        entityId: '1',
        entityType: 'workout_session',
        localData: {},
        serverData: {},
        localTimestamp: DateTime(2026, 4, 6, 9, 0),
        serverTimestamp: DateTime(2026, 4, 6, 10, 0),
      );

      expect(conflict.isLocalNewer, isFalse);
      expect(conflict.isServerNewer, isTrue);
    });
  });
}
