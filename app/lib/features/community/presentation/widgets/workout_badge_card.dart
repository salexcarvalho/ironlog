import 'dart:math' as math;

import 'package:flutter/material.dart';
import '../../../../core/branding/branding_view.dart';
import '../../../../core/branding/runtime_branding.dart';

/// Pre-designed share badge for a completed workout.
/// Wrap with [RepaintBoundary] and use the [repaintKey] to capture as image.
class WorkoutBadgeCard extends StatelessWidget {
  final GlobalKey repaintKey;
  final String workoutName;
  final int durationMinutes;
  final double totalVolumeKg;
  final int xpGained;
  final int currentStreak;
  final String unitSystem;
  final RuntimeBranding branding;

  const WorkoutBadgeCard({
    super.key,
    required this.repaintKey,
    required this.workoutName,
    required this.durationMinutes,
    required this.totalVolumeKg,
    required this.xpGained,
    required this.currentStreak,
    required this.branding,
    this.unitSystem = 'kg',
  });

  static const List<String> _phrases = [
    'Mais um treino conquistado! 💪',
    'Não parei. Nunca vou parar. 🔥',
    'Cada rep conta. Cada dia importa. ⚡',
    'Resultado não mente. O esforço mostra. 🏆',
    'Corpo forjado, mente afiada. 💎',
    'Um dia de cada vez. Um treino de cada vez. 🎯',
    'A consistência vence o talento. 🥇',
  ];

  String get _randomPhrase {
    final idx = math.Random(workoutName.length + durationMinutes).nextInt(
      _phrases.length,
    );
    return _phrases[idx];
  }

  String _formatVolume() {
    final v = unitSystem == 'lbs' ? totalVolumeKg * 2.20462 : totalVolumeKg;
    return '${v.toStringAsFixed(0)} $unitSystem';
  }

  @override
  Widget build(BuildContext context) {
    return RepaintBoundary(
      key: repaintKey,
      child: Container(
        width: double.infinity,
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(16),
          gradient: const LinearGradient(
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
            colors: [
              Color(0xFFE66A00),
              Color(0xFF1A1A2E),
              Color(0xFF0D0D18),
            ],
            stops: [0.0, 0.45, 1.0],
          ),
        ),
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // ── Header: logo + date ──
              Row(
                children: [
                  SizedBox(
                    width: 110,
                    child: AspectRatio(
                      aspectRatio: 1200 / 320,
                      child: BrandingView.logo(
                        branding: branding,
                        width: 110,
                        height: 32,
                        fit: BoxFit.contain,
                      ),
                    ),
                  ),
                  const Spacer(),
                  Text(
                    _formatDate(DateTime.now()),
                    style: const TextStyle(
                      color: Colors.white70,
                      fontSize: 12,
                      fontWeight: FontWeight.w500,
                    ),
                  ),
                ],
              ),

              const SizedBox(height: 24),

              // ── Motivational phrase ──
              Text(
                _randomPhrase,
                style: const TextStyle(
                  color: Colors.white,
                  fontSize: 20,
                  fontWeight: FontWeight.w700,
                  height: 1.3,
                ),
              ),

              const SizedBox(height: 8),

              // ── Workout name ──
              Text(
                workoutName,
                style: const TextStyle(
                  color: Colors.white70,
                  fontSize: 14,
                  fontWeight: FontWeight.w500,
                ),
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
              ),

              const SizedBox(height: 24),

              // ── Stats row ──
              Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 16,
                  vertical: 12,
                ),
                decoration: BoxDecoration(
                  color: Colors.white.withValues(alpha: 0.1),
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(
                    color: Colors.white.withValues(alpha: 0.15),
                  ),
                ),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.spaceAround,
                  children: [
                    _buildStat('⏱', '$durationMinutes', 'min'),
                    _buildDivider(),
                    _buildStat('🏋️', _formatVolume(), 'volume'),
                    _buildDivider(),
                    _buildStat('⚡', '+$xpGained', 'XP'),
                    _buildDivider(),
                    _buildStat('🔥', '$currentStreak', 'dias'),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildStat(String emoji, String value, String label) {
    return Column(
      children: [
        Text(emoji, style: const TextStyle(fontSize: 18)),
        const SizedBox(height: 2),
        Text(
          value,
          style: const TextStyle(
            color: Colors.white,
            fontSize: 16,
            fontWeight: FontWeight.bold,
          ),
        ),
        Text(
          label,
          style: const TextStyle(
            color: Colors.white60,
            fontSize: 11,
          ),
        ),
      ],
    );
  }

  Widget _buildDivider() {
    return Container(
      width: 1,
      height: 40,
      color: Colors.white.withValues(alpha: 0.2),
    );
  }

  String _formatDate(DateTime date) {
    const months = [
      'jan',
      'fev',
      'mar',
      'abr',
      'mai',
      'jun',
      'jul',
      'ago',
      'set',
      'out',
      'nov',
      'dez',
    ];
    return '${date.day} ${months[date.month - 1]}. ${date.year}';
  }
}
