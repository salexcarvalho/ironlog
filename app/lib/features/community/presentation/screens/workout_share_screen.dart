import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:image_picker/image_picker.dart';
import 'package:path_provider/path_provider.dart';
import 'package:share_plus/share_plus.dart';

import '../../../../core/config/app_env.dart';
import '../../../../core/constants/app_constants.dart';
import '../../../../core/services/social_share_api_service.dart';
import '../../../../shared/di/providers.dart';
import '../widgets/workout_badge_card.dart';
import '../widgets/workout_glass_card.dart';

/// Full-screen bottom sheet shown after finishing a workout.
/// Lets the user pick/take a photo, add a caption, optionally show rank,
/// and share the workout to the academy community feed.
class WorkoutShareScreen extends ConsumerStatefulWidget {

  const WorkoutShareScreen({
    super.key,
    required this.workoutSessionId,
    required this.workoutName,
    required this.totalVolumeKg,
    required this.durationMinutes,
    this.xpGained = 50,
    this.currentStreak = 0,
    this.gymRank,
    this.gymName = 'IronLog',
    this.unitSystem = 'kg',
  });
  /// The completed workout session ID returned from the API.
  final String workoutSessionId;

  /// Name of the session (displayed in the card).
  final String workoutName;

  /// Total volume in KG.
  final double totalVolumeKg;

  /// Duration in minutes.
  final int durationMinutes;

  /// XP gained in this session (shown in badge).
  final int xpGained;

  /// Current streak after this session (shown in badge).
  final int currentStreak;

  /// Optional gym rank to render on the badge (nullable = no badge shown).
  final int? gymRank;

  /// Academy/gym name for the watermark.
  final String gymName;

  /// Unit system for volume display.
  final String unitSystem;

  @override
  ConsumerState<WorkoutShareScreen> createState() => _WorkoutShareScreenState();
}

class _WorkoutShareScreenState extends ConsumerState<WorkoutShareScreen> {
  final GlobalKey _cardKey = GlobalKey();
  final GlobalKey _badgeKey = GlobalKey();
  final _captionController = TextEditingController();
  final _imagePicker = ImagePicker();

  File? _selectedPhoto;
  bool _showRankBadge = true;
  bool _isSharing = false;
  bool _useBadgeMode = false; // false = Foto, true = Badge

  @override
  void dispose() {
    _captionController.dispose();
    super.dispose();
  }

  // ── Photo picking ──────────────────────────────────────────────────────────

  Future<void> _pickImage(ImageSource source) async {
    try {
      final picked = await _imagePicker.pickImage(
        source: source,
        imageQuality: 85,
        maxWidth: 1080,
      );
      if (picked == null) return;
      setState(() => _selectedPhoto = File(picked.path));
    } catch (e) {
      _showSnack('Não foi possível acessar a câmera/galeria: $e');
    }
  }

  void _showPhotoSourceSheet() {
    showModalBottomSheet<void>(
      context: context,
      builder: (_) => SafeArea(
        child: Wrap(
          children: [
            ListTile(
              leading: const Icon(Icons.camera_alt_outlined),
              title: const Text('Tirar foto'),
              onTap: () {
                Navigator.pop(context);
                _pickImage(ImageSource.camera);
              },
            ),
            ListTile(
              leading: const Icon(Icons.photo_library_outlined),
              title: const Text('Escolher da galeria'),
              onTap: () {
                Navigator.pop(context);
                _pickImage(ImageSource.gallery);
              },
            ),
            if (_selectedPhoto != null)
              ListTile(
                leading:
                    const Icon(Icons.delete_outline, color: IronColors.error),
                title: const Text('Remover foto',
                    style: TextStyle(color: IronColors.error)),
                onTap: () {
                  Navigator.pop(context);
                  setState(() => _selectedPhoto = null);
                },
              ),
          ],
        ),
      ),
    );
  }

  // ── Share ──────────────────────────────────────────────────────────────────

  Future<void> _share() async {
    if (_useBadgeMode) {
      await _shareBadge();
      return;
    }
    await _shareToFeed();
  }

  Future<void> _shareBadge() async {
    setState(() => _isSharing = true);
    try {
      final boundary = _badgeKey.currentContext?.findRenderObject()
          as RenderRepaintBoundary?;
      if (boundary == null) {
        _showSnack('Não foi possível capturar o badge.');
        setState(() => _isSharing = false);
        return;
      }
      final image = await boundary.toImage(pixelRatio: 3.0);
      final byteData = await image.toByteData(format: ui.ImageByteFormat.png);
      if (byteData == null) {
        _showSnack('Erro ao gerar imagem.');
        setState(() => _isSharing = false);
        return;
      }

      final tmpDir = await getTemporaryDirectory();
      final file = File(
          '${tmpDir.path}/ironlog_treino_${DateTime.now().millisecondsSinceEpoch}.png');
      await file.writeAsBytes(byteData.buffer.asUint8List());

      if (!mounted) return;
      await Share.shareXFiles(
        [XFile(file.path)],
        text: _captionController.text.trim().isEmpty
            ? 'Mais um treino concluído no IronLog! 💪'
            : _captionController.text.trim(),
      );
    } catch (e) {
      _showSnack('Erro ao compartilhar: $e');
    } finally {
      if (mounted) setState(() => _isSharing = false);
    }
  }

  Future<void> _shareToFeed() async {
    final session = ref.read(authSessionProvider);
    final token = session?.tokens.accessToken.trim() ?? '';

    if (token.isEmpty) {
      _showSnack('Faça login para compartilhar.');
      return;
    }

    setState(() => _isSharing = true);

    final service = SocialShareApiService(
      baseUrl: AppEnv.apiBaseUrl,
      token: token,
    );

    final result = await service.shareWorkout(
      workoutSessionId: widget.workoutSessionId,
      caption: _captionController.text.trim().isEmpty
          ? null
          : _captionController.text.trim(),
      imageFile: _selectedPhoto,
    );

    if (!mounted) return;
    setState(() => _isSharing = false);

    if (result.isSuccess) {
      Navigator.of(context).pop(true); // signal success to caller
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('🔥 Treino publicado na comunidade!'),
          backgroundColor: IronColors.success,
        ),
      );
    } else {
      _showSnack(result.errorMessage ?? 'Erro ao publicar.');
    }
  }

  void _showSnack(String msg) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(msg)));
  }

  // ── Build ──────────────────────────────────────────────────────────────────

  @override
  Widget build(BuildContext context) {
    final tenant = ref.watch(tenantConfigProvider);
    final showGlobalRanking = tenant.features.showGlobalRanking;
    final branding = ref.watch(runtimeBrandingProvider);
    return Scaffold(
      backgroundColor: IronColors.background,
      appBar: AppBar(
        backgroundColor: IronColors.background,
        title: const Text('Compartilhar Treino'),
        actions: [
          TextButton.icon(
            onPressed: _isSharing ? null : _share,
            icon: _isSharing
                ? const SizedBox(
                    width: 16,
                    height: 16,
                    child: CircularProgressIndicator(
                        strokeWidth: 2, color: IronColors.orange),
                  )
                : const Icon(Icons.send_rounded, color: IronColors.orange),
            label: Text(
              _isSharing ? 'Publicando...' : 'Publicar',
              style: const TextStyle(
                color: IronColors.orange,
                fontWeight: FontWeight.bold,
              ),
            ),
          ),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(IronSpacing.md),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // ── Mode toggle: Foto | Badge ──
            SegmentedButton<bool>(
              segments: const [
                ButtonSegment(
                  value: false,
                  label: Text('Foto'),
                  icon: Icon(Icons.photo_outlined),
                ),
                ButtonSegment(
                  value: true,
                  label: Text('Badge'),
                  icon: Icon(Icons.workspace_premium_outlined),
                ),
              ],
              selected: {_useBadgeMode},
              onSelectionChanged: (s) =>
                  setState(() => _useBadgeMode = s.first),
            ),

            const SizedBox(height: IronSpacing.md),

            // ── Card preview ──
            if (_useBadgeMode)
              WorkoutBadgeCard(
                repaintKey: _badgeKey,
                workoutName: widget.workoutName,
                durationMinutes: widget.durationMinutes,
                totalVolumeKg: widget.totalVolumeKg,
                xpGained: widget.xpGained,
                currentStreak: widget.currentStreak,
                unitSystem: widget.unitSystem,
                branding: branding,
              )
            else
              WorkoutGlassCard(
                repaintKey: _cardKey,
                photo: _selectedPhoto,
                gymRank: _showRankBadge ? widget.gymRank : null,
                totalVolumeKg: widget.totalVolumeKg,
                durationMinutes: widget.durationMinutes,
                workoutName: widget.workoutName,
                gymName: widget.gymName,
              ),

            const SizedBox(height: IronSpacing.md),

            // ── Photo picker (only in Foto mode) ──
            if (!_useBadgeMode)
              OutlinedButton.icon(
                onPressed: _showPhotoSourceSheet,
                icon: Icon(
                  _selectedPhoto != null
                      ? Icons.edit_outlined
                      : Icons.add_a_photo_outlined,
                ),
                label: Text(
                    _selectedPhoto != null ? 'Trocar foto' : 'Adicionar foto'),
              ),

            if (!_useBadgeMode) const SizedBox(height: IronSpacing.md),

            // ── Rank badge toggle (only in Foto mode) ──
            if (!_useBadgeMode && widget.gymRank != null)
              SwitchListTile.adaptive(
                value: _showRankBadge,
                onChanged: (v) => setState(() => _showRankBadge = v),
                title: Text(showGlobalRanking
                    ? 'Mostrar ranking da academia (Top ${widget.gymRank})'
                    : 'Mostrar ranking da academia (Top ${widget.gymRank})'),
                subtitle: Text(showGlobalRanking
                    ? 'Ranking global e da academia disponíveis no modo central'
                    : 'Exibe seu badge de posição na academia sobre a foto'),
                activeThumbColor: IronColors.orange,
                contentPadding: EdgeInsets.zero,
              ),

            if (!_useBadgeMode && widget.gymRank != null)
              const SizedBox(height: IronSpacing.sm),

            // ── Caption field ──
            TextField(
              controller: _captionController,
              maxLength: 280,
              maxLines: 3,
              decoration: InputDecoration(
                hintText: _useBadgeMode
                    ? 'Adicione uma mensagem para o compartilhamento (opcional)...'
                    : 'Adicione uma legenda (opcional)...',
                border: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(12),
                ),
                counterText: '',
              ),
            ),

            const SizedBox(height: IronSpacing.lg),

            // ── Skip ──
            TextButton(
              onPressed: () => Navigator.of(context).pop(false),
              child: const Text(
                'Pular por agora',
                style: TextStyle(color: IronColors.textSecondary),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
