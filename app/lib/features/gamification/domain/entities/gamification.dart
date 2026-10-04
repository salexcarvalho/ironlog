/// Gamification entities — streaks, levels, achievements.
library;

// ── Streak ──

class Streak {

  const Streak({
    required this.id,
    required this.userId,
    this.currentStreak = 0,
    this.longestStreak = 0,
    this.lastWorkoutDate,
    required this.updatedAt,
  });
  final String id;
  final String userId;
  final int currentStreak;
  final int longestStreak;
  final DateTime? lastWorkoutDate;
  final DateTime updatedAt;

  Streak copyWith({
    String? id,
    String? userId,
    int? currentStreak,
    int? longestStreak,
    DateTime? lastWorkoutDate,
    DateTime? updatedAt,
  }) {
    return Streak(
      id: id ?? this.id,
      userId: userId ?? this.userId,
      currentStreak: currentStreak ?? this.currentStreak,
      longestStreak: longestStreak ?? this.longestStreak,
      lastWorkoutDate: lastWorkoutDate ?? this.lastWorkoutDate,
      updatedAt: updatedAt ?? this.updatedAt,
    );
  }
}

// ── User Level ──

class UserLevel {

  const UserLevel({
    required this.id,
    required this.userId,
    this.level = 1,
    this.xp = 0,
    this.title,
    required this.updatedAt,
  });
  final String id;
  final String userId;
  final int level;
  final int xp;
  final String? title;
  final DateTime updatedAt;

  /// Get XP needed to reach next level.
  int get xpToNextLevel {
    if (level <= 5) return 100;
    if (level <= 10) return 200;
    if (level <= 20) return 350;
    if (level <= 30) return 500;
    return 750;
  }

  UserLevel copyWith({
    String? id,
    String? userId,
    int? level,
    int? xp,
    String? title,
    DateTime? updatedAt,
  }) {
    return UserLevel(
      id: id ?? this.id,
      userId: userId ?? this.userId,
      level: level ?? this.level,
      xp: xp ?? this.xp,
      title: title ?? this.title,
      updatedAt: updatedAt ?? this.updatedAt,
    );
  }
}

// ── Achievement ─

class Achievement {

  const Achievement({
    required this.id,
    required this.code,
    required this.name,
    required this.description,
    required this.iconCode,
    this.unlockedAt,
  });
  final String id;
  final String code;
  final String name;
  final String description;
  final String iconCode;
  final DateTime? unlockedAt;

  bool get isUnlocked => unlockedAt != null;
}

// ── All 30 Achievements (Phase 2 Expanded) ──

class AchievementCodes {
  AchievementCodes._();

  // ── STREAKS (5) ──
  static const firstStep = 'first_step';           // Complete 1st workout
  static const perfectWeek = 'perfect_week';       // 7-day streak
  static const marathonStreak = 'marathon_streak'; // 30-day streak
  static const unstoppable = 'unstoppable';        // 90-day streak
  static const legend = 'legend';                  // 365-day streak

  // ── VOLUME (5) ──
  static const oneTon = 'one_ton';                 // 1000kg in one session
  static const twoTons = 'two_tons';               // 2000kg in one session
  static const halfTon = 'half_ton';               // 500kg in one session
  static const truck = 'truck';                    // 5000kg in one session
  static const mountain = 'mountain';              // 10000kg total volume

  // ── PERSONAL RECORDS (5) ──
  static const ironSupina = 'iron_supina';         // Bench 100kg
  static const titanSquat = 'titan_squat';         // Squat 120kg
  static const diamondDeadlift = 'diamond_deadlift'; // Deadlift 150kg
  static const prHunter = 'pr_hunter';             // 10 personal records
  static const prMaster = 'pr_master';             // 50 personal records

  // ── FREQUENCY (5) ──
  static const century = 'century';                // 100 workouts
  static const warrior = 'warrior';                // 500 workouts
  static const immortal = 'immortal';              // 1000 workouts
  static const consistent = 'consistent';          // 4x/week for 1 month
  static const machine = 'machine';                // 30 workouts in a month

  // ── TIMING (5) ──
  static const earlyBird = 'early_bird';           // Workout before 7am
  static const nightOwl = 'night_owl';             // Workout after 9pm
  static const weekendWarrior = 'weekend_warrior'; // Workout Sat + Sun
  static const holidayHero = 'holiday_hero';       // Workout on a holiday
  static const newYearNewMe = 'new_year_new_me';   // First workout of the year

  // ── SPECIAL (5) ──
  static const marathon = 'marathon';              // 90+ min session
  static const quickie = 'quickie';                // < 15 min session
  static const varietySeeker = 'variety_seeker';   // Try 20 different exercises
  static const loyalist = 'loyalist';              // Use app for 6 months
  static const ambassador = 'ambassador';          // Share 10 workouts
}
