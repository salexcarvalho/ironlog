/// Unit tests for gamification domain layer.

import 'package:flutter_test/flutter_test.dart';
import 'package:dartz/dartz.dart';

import '../../lib/features/gamification/domain/entities/gamification.dart';
import '../../lib/core/errors/failures.dart';

void main() {
  group('UserLevel', () {
    test('xpToNextLevel returns correct values for each tier', () {
      expect(UserLevel(id: '', userId: '', level: 1, updatedAt: DateTime(2000)).xpToNextLevel, 100);
      expect(UserLevel(id: '', userId: '', level: 5, updatedAt: DateTime(2000)).xpToNextLevel, 100);
      expect(UserLevel(id: '', userId: '', level: 6, updatedAt: DateTime(2000)).xpToNextLevel, 200);
      expect(UserLevel(id: '', userId: '', level: 10, updatedAt: DateTime(2000)).xpToNextLevel, 200);
      expect(UserLevel(id: '', userId: '', level: 11, updatedAt: DateTime(2000)).xpToNextLevel, 350);
      expect(UserLevel(id: '', userId: '', level: 20, updatedAt: DateTime(2000)).xpToNextLevel, 350);
      expect(UserLevel(id: '', userId: '', level: 21, updatedAt: DateTime(2000)).xpToNextLevel, 500);
      expect(UserLevel(id: '', userId: '', level: 30, updatedAt: DateTime(2000)).xpToNextLevel, 500);
      expect(UserLevel(id: '', userId: '', level: 31, updatedAt: DateTime(2000)).xpToNextLevel, 750);
    });

    test('copyWith preserves unchanged values', () {
      final level = UserLevel(
        id: '1',
        userId: 'user1',
        level: 5,
        xp: 100,
        updatedAt: DateTime(2000),
      );

      final updated = level.copyWith(xp: 200);

      expect(updated.id, '1');
      expect(updated.userId, 'user1');
      expect(updated.level, 5);
      expect(updated.xp, 200);
    });
  });

  group('Achievement', () {
    test('isUnlocked returns true when unlockedAt is set', () {
      final achievement = Achievement(
        id: '1',
        code: 'first_step',
        name: 'Primeiro Passo',
        description: 'Complete 1st workout',
        iconCode: 'trophy',
        unlockedAt: DateTime(2026),
      );

      expect(achievement.isUnlocked, isTrue);
    });

    test('isUnlocked returns false when unlockedAt is null', () {
      const achievement = Achievement(
        id: '2',
        code: 'century',
        name: 'Centenário',
        description: 'Complete 100 workouts',
        iconCode: 'trophy',
      );

      expect(achievement.isUnlocked, isFalse);
    });
  });

  group('Streak', () {
    test('copyWith preserves unchanged values', () {
      final streak = Streak(
        id: '1',
        userId: 'user1',
        currentStreak: 5,
        longestStreak: 10,
        updatedAt: DateTime(2000),
      );

      final updated = streak.copyWith(currentStreak: 6);

      expect(updated.id, '1');
      expect(updated.userId, 'user1');
      expect(updated.currentStreak, 6);
      expect(updated.longestStreak, 10);
    });
  });

  group('Failure hierarchy', () {
    test('DatabaseFailure has correct message', () {
      const failure = DatabaseFailure('DB error');
      expect(failure.message, 'DB error');
      expect(failure.toString(), contains('DatabaseFailure'));
    });

    test('ValidationFailure has correct message', () {
      const failure = ValidationFailure('Invalid input');
      expect(failure.message, 'Invalid input');
    });

    test('NotFoundFailure has correct message', () {
      const failure = NotFoundFailure('Not found');
      expect(failure.message, 'Not found');
    });

    test('PremiumRequiredFailure has default message', () {
      const failure = PremiumRequiredFailure();
      expect(failure.message, contains('Premium'));
    });
  });
}
