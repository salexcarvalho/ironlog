import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';

import '../../../../core/constants/app_constants.dart';

/// Glass badge that renders ranking + stats on top of a workout photo.
/// Can be exported as an image for sharing via [RepaintBoundary].
class WorkoutGlassCard extends StatelessWidget {
  /// The user's photo selected from camera/gallery.
  final File? photo;

  /// Rank position at the gym (e.g. 1 = "Top 1").  Null hides the badge.
  final int? gymRank;

  /// Total volume lifted in this session (kg).
  final double totalVolumeKg;

  /// Duration in minutes.
  final int durationMinutes;

  /// Name of the workout session.
  final String workoutName;

  /// Gym / academy name for branding.
  final String gymName;

  final GlobalKey repaintKey;

  const WorkoutGlassCard({
    super.key,
    required this.repaintKey,
    this.photo,
    this.gymRank,
    required this.totalVolumeKg,
    required this.durationMinutes,
    required this.workoutName,
    this.gymName = 'IronLog',
  });

  @override
  Widget build(BuildContext context) {
    return RepaintBoundary(
      key: repaintKey,
      child: ClipRRect(
        borderRadius: BorderRadius.circular(20),
        child: AspectRatio(
          aspectRatio: 4 / 5, // Instagram-friendly portrait
          child: Stack(
            fit: StackFit.expand,
            children: [
              // ── Background ──
              _buildBackground(),

              // ── Dark gradient overlay for readability ──
              const DecoratedBox(
                decoration: BoxDecoration(
                  gradient: LinearGradient(
                    begin: Alignment.topCenter,
                    end: Alignment.bottomCenter,
                    colors: [
                      Colors.transparent,
                      Color(0xCC000000),
                    ],
                    stops: [0.4, 1.0],
                  ),
                ),
              ),

              // ── Rank Badge (top-right) ──
              if (gymRank != null)
                Positioned(
                  top: 16,
                  right: 16,
                  child: _RankBadge(rank: gymRank!),
                ),

              // ── Stats bar (bottom) ──
              Positioned(
                left: 0,
                right: 0,
                bottom: 0,
                child: _GlassStatsBar(
                  workoutName: workoutName,
                  totalVolumeKg: totalVolumeKg,
                  durationMinutes: durationMinutes,
                  gymName: gymName,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildBackground() {
    if (photo != null) {
      return Image.file(
        photo!,
        fit: BoxFit.cover,
        errorBuilder: (_, __, ___) => _defaultBackground(),
      );
    }
    return _defaultBackground();
  }

  Widget _defaultBackground() {
    return Container(
      decoration: const BoxDecoration(
        gradient: LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [Color(0xFF1A1A2E), Color(0xFF16213E), Color(0xFF0F3460)],
        ),
      ),
      child: const Center(
        child: Icon(
          Icons.fitness_center,
          size: 80,
          color: Color(0x33FF6B35),
        ),
      ),
    );
  }
}

// ── Rank Badge ────────────────────────────────────────────────────────────────

class _RankBadge extends StatelessWidget {
  final int rank;

  const _RankBadge({required this.rank});

  @override
  Widget build(BuildContext context) {
    final label = rank == 1
        ? '🥇 Top 1'
        : rank == 2
            ? '🥈 Top 2'
            : rank == 3
                ? '🥉 Top 3'
                : '🏅 Top $rank';

    return ClipRRect(
      borderRadius: BorderRadius.circular(12),
      child: BackdropFilter(
        filter: ui.ImageFilter.blur(sigmaX: 12, sigmaY: 12),
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
          decoration: BoxDecoration(
            color: Colors.white.withOpacity(0.15),
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: Colors.white.withOpacity(0.25)),
          ),
          child: Text(
            label,
            style: const TextStyle(
              color: Colors.white,
              fontWeight: FontWeight.bold,
              fontSize: 14,
              letterSpacing: 0.5,
            ),
          ),
        ),
      ),
    );
  }
}

// ── Glass Stats Bar ───────────────────────────────────────────────────────────

class _GlassStatsBar extends StatelessWidget {
  final String workoutName;
  final double totalVolumeKg;
  final int durationMinutes;
  final String gymName;

  const _GlassStatsBar({
    required this.workoutName,
    required this.totalVolumeKg,
    required this.durationMinutes,
    required this.gymName,
  });

  @override
  Widget build(BuildContext context) {
    return ClipRect(
      child: BackdropFilter(
        filter: ui.ImageFilter.blur(sigmaX: 16, sigmaY: 16),
        child: Container(
          padding: const EdgeInsets.fromLTRB(20, 16, 20, 20),
          decoration: BoxDecoration(
            color: Colors.black.withOpacity(0.35),
            border: Border(
              top: BorderSide(color: Colors.white.withOpacity(0.15)),
            ),
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // Gym watermark
              Row(
                children: [
                  const Icon(Icons.fitness_center,
                      size: 12, color: IronColors.orange),
                  const SizedBox(width: 4),
                  Text(
                    gymName,
                    style: const TextStyle(
                      color: IronColors.orange,
                      fontSize: 11,
                      fontWeight: FontWeight.w600,
                      letterSpacing: 1.2,
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 6),
              // Workout name
              Text(
                workoutName,
                style: const TextStyle(
                  color: Colors.white,
                  fontSize: 18,
                  fontWeight: FontWeight.bold,
                  height: 1.1,
                ),
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
              ),
              const SizedBox(height: 10),
              // Stats row
              Row(
                children: [
                  _StatChip(
                    icon: Icons.timer_outlined,
                    value: '${durationMinutes}min',
                  ),
                  const SizedBox(width: 10),
                  _StatChip(
                    icon: Icons.bar_chart_rounded,
                    value: '${(totalVolumeKg).toStringAsFixed(0)}kg vol.',
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _StatChip extends StatelessWidget {
  final IconData icon;
  final String value;

  const _StatChip({required this.icon, required this.value});

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, size: 14, color: Colors.white70),
        const SizedBox(width: 4),
        Text(
          value,
          style: const TextStyle(
            color: Colors.white70,
            fontSize: 13,
            fontWeight: FontWeight.w500,
          ),
        ),
      ],
    );
  }
}
