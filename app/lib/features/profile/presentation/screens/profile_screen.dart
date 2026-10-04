import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../core/branding/branding_view.dart';
import '../../../../core/branding/iron_branding.dart';
import '../../../../core/constants/app_constants.dart';
import '../../../../core/i18n/app_i18n.dart';
import '../../../../core/utils/local_storage.dart';
import '../../../../core/widgets/async_state_views.dart';
import '../../../../shared/di/providers.dart';
import '../../../auth/data/session_storage.dart';
import '../../../auth/domain/entities/auth_session.dart';
import '../../../gamification/domain/entities/gamification.dart';
import '../../../gamification/presentation/screens/achievements_screen.dart';
import '../../../onboarding/presentation/screens/onboarding_tutorial.dart';
import '../../../premium/domain/repositories/premium_repository.dart';
import '../../../premium/presentation/screens/premium_screen.dart';
import '../../domain/entities/user_profile.dart';
import 'advanced_stats_screen.dart';
import 'notification_settings_screen.dart';

/// Profile screen — user info, stats, settings, achievements.
class ProfileScreen extends ConsumerStatefulWidget {
  const ProfileScreen({super.key});

  @override
  ConsumerState<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends ConsumerState<ProfileScreen> {
  UserProfile? _profile;
  List<Achievement> _achievements = [];
  Streak _streak = Streak(
    id: '',
    userId: '',
    updatedAt: DateTime(2000),
  );
  UserLevel _level = UserLevel(
    id: '',
    userId: '',
    updatedAt: DateTime(2000),
  );
  int _totalWorkouts = 0;
  PremiumStatus _premiumStatus = const PremiumStatus();
  bool _isLoading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _loadData();
  }

  Future<void> _loadData() async {
    setState(() {
      _isLoading = true;
      _error = null;
    });

    try {
      final profileRepo = ref.read(userProfileRepositoryProvider);
      final gamificationRepo = ref.read(gamificationRepositoryProvider);
      final premiumRepo = ref.read(premiumRepositoryProvider);

      final profile = await profileRepo.getProfile();
      final streak = await gamificationRepo.getStreak();
      final level = await gamificationRepo.getUserLevel();
      final achievements = await gamificationRepo.getAllAchievements();
      final stats = await gamificationRepo.getUserStats();
      final premiumStatus = await premiumRepo.getStatus();

      setState(() {
        _profile = profile;
        _achievements = achievements;
        _streak = streak;
        _level = level;
        _totalWorkouts = stats.totalWorkouts;
        _premiumStatus = premiumStatus;
        _isLoading = false;
      });
    } catch (e) {
      setState(() {
        _isLoading = false;
        _error = 'Não foi possível carregar o perfil.';
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final branding = ref.watch(runtimeBrandingProvider);
    final appName = BrandingView.resolveAppName(branding);
    if (_isLoading) {
      return const Scaffold(
        body: AsyncLoadingView(
          topSpacing: 160,
          message: 'Carregando perfil...',
        ),
      );
    }

    if (_error != null) {
      return Scaffold(
        appBar: AppBar(title: const Text('Perfil')),
        body: Padding(
          padding: const EdgeInsets.all(IronSpacing.md),
          child: AsyncErrorView(
            message: _error!,
            onRetry: _loadData,
          ),
        ),
      );
    }

    final name = _profile?.name ?? 'Usuário';
    final authSession = ref.watch(authSessionProvider);
    final accountEmail = authSession?.user.email ?? _profile?.email;
    final weeklyGoal = _profile?.weeklyGoal ?? 4;
    final unitSystem = _profile?.unitSystem ?? 'kg';
    final appLocale = ref.watch(appLocaleProvider);
    final i18n = AppI18n.of(context);

    return Scaffold(
      body: CustomScrollView(
        slivers: [
          // ── Header ──
          SliverToBoxAdapter(
            child: Container(
              padding: const EdgeInsets.all(IronSpacing.lg),
              decoration: BoxDecoration(
                gradient: LinearGradient(
                  begin: Alignment.topLeft,
                  end: Alignment.bottomRight,
                  colors: [
                    IronColors.orange.withValues(alpha: 0.3),
                    IronColors.surface,
                  ],
                ),
              ),
              child: Row(
                children: [
                  CircleAvatar(
                    radius: 36,
                    backgroundColor: IronColors.orange,
                    child: Text(
                      name.isNotEmpty ? name[0].toUpperCase() : '?',
                      style: const TextStyle(
                        fontSize: 28,
                        fontWeight: FontWeight.bold,
                        color: Colors.white,
                      ),
                    ),
                  ),
                  const SizedBox(width: IronSpacing.md),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          name,
                          style: Theme.of(context).textTheme.titleLarge,
                        ),
                        Text(
                          'Nível ${_level.level} — ${_getTitle(_level.level)}',
                          style:
                              Theme.of(context).textTheme.bodyMedium?.copyWith(
                                    color: IronColors.orange,
                                  ),
                        ),
                        Text(
                          '${_level.xp} XP',
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                      ],
                    ),
                  ),
                  IconButton(
                    tooltip: 'Editar perfil',
                    icon: const Icon(Icons.edit_outlined),
                    onPressed: _editProfile,
                  ),
                ],
              ),
            ),
          ),

          // ── Stats Grid ──
          SliverPadding(
            padding: const EdgeInsets.all(IronSpacing.md),
            sliver: SliverGrid(
              gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                crossAxisCount: 2,
                crossAxisSpacing: IronSpacing.md,
                mainAxisSpacing: IronSpacing.md,
                childAspectRatio: 1.5,
              ),
              delegate: SliverChildListDelegate([
                _buildStatCard(context, '🔥', 'Streak Atual',
                    '${_streak.currentStreak} dias'),
                _buildStatCard(
                    context, '🏆', 'Recorde', '${_streak.longestStreak} dias'),
                _buildStatCard(
                    context, '💪', 'Total Treinos', '$_totalWorkouts'),
                _buildStatCard(
                    context, '🎯', 'Meta Semanal', '$weeklyGoal treinos'),
              ]),
            ),
          ),

          SliverToBoxAdapter(
            child: _buildSettingsSection(
              context,
              'Conta e Perfil',
              [
                _buildSettingTile(
                  context,
                  Icons.account_circle_outlined,
                  'Conta',
                  accountEmail ?? 'Não conectada',
                  () => _openAccountActions(authSession),
                ),
                _buildSettingTile(
                  context,
                  Icons.workspace_premium_outlined,
                  'Premium',
                  _premiumStatus.isActive ? 'Ativo' : 'Free',
                  () {
                    Navigator.of(context).push(
                      MaterialPageRoute(
                        builder: (context) => const PremiumScreen(),
                      ),
                    );
                  },
                ),
                _buildSettingTile(
                  context,
                  Icons.language_outlined,
                  i18n.t('profile_language_title'),
                  _localeLabel(i18n, appLocale),
                  _openLanguageSelector,
                ),
                _buildSettingTile(
                  context,
                  Icons.sports_martial_arts,
                  'Unidade',
                  unitSystem.toUpperCase(),
                  () {},
                ),
              ],
            ),
          ),
          SliverToBoxAdapter(
            child: _buildSettingsSection(
              context,
              'Treino e Saúde',
              [
                _buildSettingTile(
                  context,
                  Icons.notifications_outlined,
                  'Notificações',
                  '',
                  () {
                    Navigator.of(context).push(
                      MaterialPageRoute(
                        builder: (context) =>
                            const NotificationSettingsScreen(),
                      ),
                    );
                  },
                ),
                _buildSettingTile(
                  context,
                  Icons.favorite_outline,
                  i18n.t('health_title'),
                  i18n.t('health_profile_subtitle'),
                  () => this.context.push('/health-sync'),
                ),
                _buildSettingTile(
                  context,
                  Icons.emoji_events_outlined,
                  'Conquistas',
                  '${_achievements.where((a) => a.isUnlocked).length}/${_achievements.length}',
                  () {
                    Navigator.of(context).push(
                      MaterialPageRoute(
                        builder: (context) => const AchievementsScreen(),
                      ),
                    );
                  },
                ),
                _buildSettingTile(
                  context,
                  Icons.insights_outlined,
                  'Estatísticas Avançadas',
                  '',
                  _openAdvancedStats,
                ),
                _buildSettingTile(
                  context,
                  Icons.auto_awesome_outlined,
                  'AI Coach',
                  _premiumStatus.isActive
                      ? 'Sugestões de progressão com base nos seus dados'
                      : 'Sugestões de progressão com base nos seus dados • Recurso Premium',
                  _openAiCoach,
                ),
                _buildSettingTile(
                  context,
                  Icons.flag_outlined,
                  'Meta anual de treinos',
                  _profile?.yearlyGoal != null && _profile!.yearlyGoal > 0
                      ? '${_profile!.yearlyGoal} treinos em ${DateTime.now().year}'
                      : 'Não definida',
                  _showYearlyGoalDialog,
                ),
              ],
            ),
          ),
          SliverToBoxAdapter(
            child: _buildSettingsSection(
              context,
              'Ecossistema',
              [
                _buildSettingTile(
                  context,
                  Icons.groups_outlined,
                  'Comunidade',
                  'Feed e templates populares',
                  () => this.context.push('/community'),
                ),
                _buildSettingTile(
                  context,
                  Icons.storefront_outlined,
                  'Marketplace',
                  'Encontre profissionais e consultorias',
                  () => this.context.push('/marketplace'),
                ),
                _buildSettingTile(
                  context,
                  Icons.space_dashboard_outlined,
                  'Dashboard Profissional',
                  'Crie e gerencie seu perfil no marketplace',
                  () => this.context.push('/marketplace/dashboard'),
                ),
                _buildSettingTile(
                  context,
                  Icons.support_agent_outlined,
                  'Consultorias Online',
                  'Chat e acompanhamento com profissionais',
                  () => this.context.push('/consultations'),
                ),
                if (ref.watch(canAccessWhitelabelProvider))
                  _buildSettingTile(
                    context,
                    Icons.storefront_outlined,
                    'White-label Studio',
                    'Personalize o app para sua academia',
                    () => this.context.push('/whitelabel'),
                  ),
                _buildSettingTile(
                  context,
                  Icons.card_giftcard_outlined,
                  'Indique e Ganhe',
                  'Convide amigos e ganhe Premium',
                  () => this.context.push('/referrals'),
                ),
              ],
            ),
          ),
          SliverToBoxAdapter(
            child: _buildSettingsSection(
              context,
              'Suporte e Legal',
              [
                _buildSettingTile(context, Icons.info_outline, 'Disclaimer', '',
                    () {
                  _showDisclaimer(context);
                }),
                _buildSettingTile(
                    context, Icons.help_outline, 'Ajuda', '', () {}),
                _buildSettingTile(
                  context,
                  Icons.play_lesson_outlined,
                  'Ver Tutorial',
                  'Rever o tour guiado do app',
                  () => _showTutorial(),
                ),
                _buildSettingTile(
                  context,
                  Icons.bug_report_outlined,
                  'Reportar Bug',
                  '',
                  () {},
                ),
              ],
            ),
          ),

          // ── Disclaimer ──
          SliverToBoxAdapter(
            child: Container(
              margin: const EdgeInsets.all(IronSpacing.md),
              padding: const EdgeInsets.all(IronSpacing.md),
              decoration: BoxDecoration(
                color: IronColors.warning.withValues(alpha: 0.1),
                borderRadius: BorderRadius.circular(12),
                border: Border.all(
                  color: IronColors.warning.withValues(alpha: 0.3),
                ),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      const Icon(Icons.warning_amber,
                          color: IronColors.warning, size: 20),
                      const SizedBox(width: 8),
                      Text(
                        'Aviso',
                        style: Theme.of(context).textTheme.titleSmall?.copyWith(
                              color: IronColors.warning,
                            ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 8),
                  Text(
                    IronBranding.disclaimerShortFor(appName),
                    style: Theme.of(context).textTheme.bodySmall?.copyWith(
                          color: IronColors.textSecondary,
                        ),
                  ),
                ],
              ),
            ),
          ),

          // ── Version ──
          SliverToBoxAdapter(
            child: Padding(
              padding: const EdgeInsets.all(IronSpacing.lg),
              child: Center(
                child: Text(
                  IronBranding.appVersionLabelFor(appName),
                  style: Theme.of(context).textTheme.bodySmall?.copyWith(
                        color: IronColors.textTertiary,
                      ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildStatCard(
      BuildContext context, String emoji, String label, String value) {
    return Container(
      padding: const EdgeInsets.all(IronSpacing.md),
      decoration: BoxDecoration(
        color: IronColors.surfaceCard,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: IronColors.border),
      ),
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Text(emoji, style: const TextStyle(fontSize: 24)),
          const SizedBox(height: 4),
          Text(value, style: Theme.of(context).textTheme.titleMedium),
          Text(label, style: Theme.of(context).textTheme.bodySmall),
        ],
      ),
    );
  }

  Widget _buildSettingTile(
    BuildContext context,
    IconData icon,
    String title,
    String subtitle,
    VoidCallback onTap,
  ) {
    return Semantics(
      button: true,
      label: subtitle.isEmpty ? title : '$title, $subtitle',
      child: ListTile(
        leading: Icon(icon),
        title: Text(title),
        subtitle: subtitle.isNotEmpty ? Text(subtitle) : null,
        trailing:
            const Icon(Icons.chevron_right, color: IronColors.textTertiary),
        onTap: onTap,
      ),
    );
  }

  Widget _buildSettingsSection(
    BuildContext context,
    String title,
    List<Widget> tiles,
  ) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(
        IronSpacing.md,
        0,
        IronSpacing.md,
        IronSpacing.md,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Padding(
            padding: const EdgeInsets.only(
              left: 4,
              bottom: IronSpacing.sm,
            ),
            child: Text(
              title,
              style: Theme.of(context).textTheme.titleSmall?.copyWith(
                    color: IronColors.textSecondary,
                    fontWeight: FontWeight.w700,
                  ),
            ),
          ),
          Card(
            child: Column(
              children: _withDividers(tiles),
            ),
          ),
        ],
      ),
    );
  }

  List<Widget> _withDividers(List<Widget> tiles) {
    final children = <Widget>[];
    for (var i = 0; i < tiles.length; i++) {
      children.add(tiles[i]);
      if (i != tiles.length - 1) {
        children.add(
          const Divider(
            height: 1,
            indent: 16,
            endIndent: 16,
            color: IronColors.border,
          ),
        );
      }
    }
    return children;
  }

  String _getTitle(int level) {
    if (level <= 5) return 'Iniciante';
    if (level <= 10) return 'Soldado de Ferro';
    if (level <= 20) return 'Guerreiro de Ferro';
    if (level <= 30) return 'Cavaleiro de Ferro';
    return 'Lenda de Ferro';
  }

  void _showYearlyGoalDialog() {
    final weeklyGoal = _profile?.weeklyGoal ?? 4;
    final suggested = weeklyGoal * 52;
    final controller = TextEditingController(
      text: (_profile?.yearlyGoal != null && _profile!.yearlyGoal > 0)
          ? _profile!.yearlyGoal.toString()
          : suggested.toString(),
    );

    showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Meta anual de treinos'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Quantos treinos você quer concluir em ${DateTime.now().year}?',
              style: Theme.of(context).textTheme.bodyMedium,
            ),
            const SizedBox(height: 16),
            TextField(
              controller: controller,
              keyboardType: TextInputType.number,
              decoration: InputDecoration(
                labelText: 'Meta (treinos)',
                hintText: 'Ex: $suggested',
                suffixText: 'treinos',
              ),
              autofocus: true,
            ),
            const SizedBox(height: 8),
            Text(
              'Sugestão baseada na sua meta semanal: $suggested treinos/ano',
              style: Theme.of(context).textTheme.bodySmall?.copyWith(
                    color: IronColors.textSecondary,
                  ),
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(),
            child: const Text('Cancelar'),
          ),
          ElevatedButton(
            onPressed: () async {
              final value = int.tryParse(controller.text.trim()) ?? 0;
              Navigator.of(ctx).pop();
              final repo = ref.read(userProfileRepositoryProvider);
              await repo.updateProfile(yearlyGoal: value);
              await _loadData();
            },
            child: const Text('Salvar'),
          ),
        ],
      ),
    );
  }

  void _showTutorial() {
    Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => OnboardingTutorial(
          onComplete: () async {
            await LocalStorage.setBool(StorageKeys.hasSeenTutorial, true);
            if (!mounted) return;
            if (context.mounted) Navigator.of(context).pop();
          },
        ),
      ),
    );
  }

  void _showDisclaimer(BuildContext context) {
    final branding = ref.read(runtimeBrandingProvider);
    final appName = BrandingView.resolveAppName(branding);
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Row(
          children: [
            Icon(Icons.warning_amber, color: IronColors.warning),
            SizedBox(width: 8),
            Text('Aviso Importante'),
          ],
        ),
        content: Text(
          IronBranding.disclaimerLongFor(appName),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: const Text('Entendi'),
          ),
        ],
      ),
    );
  }

  void _editProfile() {
    final nameController = TextEditingController(text: _profile?.name);
    int weeklyGoal = _profile?.weeklyGoal ?? 4;
    String unitSystem = _profile?.unitSystem ?? 'kg';

    showDialog(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (ctx, setDialogState) => AlertDialog(
          title: const Text('Editar Perfil'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextField(
                controller: nameController,
                decoration: const InputDecoration(labelText: 'Nome'),
              ),
              const SizedBox(height: 16),
              Text('Meta semanal: $weeklyGoal treinos'),
              Slider(
                value: weeklyGoal.toDouble(),
                min: 3,
                max: 7,
                divisions: 4,
                onChanged: (v) => setDialogState(() => weeklyGoal = v.round()),
              ),
              SegmentedButton<String>(
                segments: const [
                  ButtonSegment(value: 'kg', label: Text('kg')),
                  ButtonSegment(value: 'lbs', label: Text('lbs')),
                ],
                selected: {unitSystem},
                onSelectionChanged: (s) =>
                    setDialogState(() => unitSystem = s.first),
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(dialogContext).pop(),
              child: const Text('Cancelar'),
            ),
            ElevatedButton(
              onPressed: () async {
                final repository = ref.read(userProfileRepositoryProvider);
                final result = await repository.updateProfile(
                  name: nameController.text.trim(),
                  weeklyGoal: weeklyGoal,
                  unitSystem: unitSystem,
                );
                result.fold(
                  (failure) => ScaffoldMessenger.of(context).showSnackBar(
                    SnackBar(content: Text('Erro: ${failure.message}')),
                  ),
                  (_) async {
                    // Auto-calculate yearly goal when not yet set
                    final currentYearly = _profile?.yearlyGoal ?? 0;
                    if (currentYearly == 0) {
                      final weeksLeft = 52 -
                          DateTime.now()
                                  .difference(DateTime(DateTime.now().year))
                                  .inDays ~/
                              7;
                      final autoGoal = weeklyGoal * weeksLeft.clamp(1, 52);
                      await repository.updateProfile(yearlyGoal: autoGoal);
                    }
                    if (!context.mounted) return;
                    Navigator.of(dialogContext).pop();
                    _loadData();
                  },
                );
              },
              child: const Text('Salvar'),
            ),
          ],
        ),
      ),
    );
  }

  void _openAdvancedStats() {
    final premiumRepo = ref.read(premiumRepositoryProvider);
    if (!premiumRepo.isFeatureAvailable(PremiumFeatureCodes.advancedStats)) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Estatísticas avançadas são exclusivas do Premium'),
        ),
      );
      Navigator.of(context).push(
        MaterialPageRoute(
          builder: (context) => const PremiumScreen(),
        ),
      );
      return;
    }

    Navigator.of(context).push(
      MaterialPageRoute(
        builder: (context) => const AdvancedStatsScreen(),
      ),
    );
  }

  void _openAiCoach() {
    final premiumRepo = ref.read(premiumRepositoryProvider);
    final sessionIsPremium =
        ref.read(authSessionProvider)?.user.isPremium ?? false;
    final hasAccess = sessionIsPremium ||
        premiumRepo.isFeatureAvailable(PremiumFeatureCodes.aiCoach);

    if (!hasAccess) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('AI Coach é um recurso Premium'),
        ),
      );
      Navigator.of(context).push(
        MaterialPageRoute(
          builder: (context) => const PremiumScreen(),
        ),
      );
      return;
    }

    context.push('/ai-coach');
  }

  void _openAccountActions(AuthSession? session) {
    showModalBottomSheet<void>(
      context: context,
      builder: (context) => SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            ListTile(
              leading: const Icon(Icons.mail_outline),
              title: const Text('Email da conta'),
              subtitle: Text(session?.user.email ?? 'Não conectado'),
            ),
            if (session == null)
              ListTile(
                leading: const Icon(Icons.login),
                title: const Text('Entrar'),
                onTap: () {
                  Navigator.of(context).pop();
                  this.context.go('/login');
                },
              ),
            if (session != null)
              ListTile(
                leading: const Icon(Icons.logout),
                title: const Text('Sair da conta'),
                onTap: () async {
                  Navigator.of(context).pop();
                  await _logout();
                },
              ),
          ],
        ),
      ),
    );
  }

  Future<void> _logout() async {
    await AuthSessionStorage.clear();
    ref.read(authSessionProvider.notifier).state = null;
    if (!mounted) return;
    context.go('/login');
  }

  void _openLanguageSelector() {
    final current = ref.read(appLocaleProvider);
    final i18n = AppI18n.of(context);

    showModalBottomSheet<void>(
      context: context,
      builder: (context) => SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            ListTile(
              title: Text(i18n.t('language_pt')),
              trailing: current.languageCode == 'pt'
                  ? const Icon(Icons.check, color: IronColors.orange)
                  : null,
              onTap: () => _setLocale(const Locale('pt')),
            ),
            ListTile(
              title: Text(i18n.t('language_en')),
              trailing: current.languageCode == 'en'
                  ? const Icon(Icons.check, color: IronColors.orange)
                  : null,
              onTap: () => _setLocale(const Locale('en')),
            ),
            ListTile(
              title: Text(i18n.t('language_es')),
              trailing: current.languageCode == 'es'
                  ? const Icon(Icons.check, color: IronColors.orange)
                  : null,
              onTap: () => _setLocale(const Locale('es')),
            ),
          ],
        ),
      ),
    );
  }

  void _setLocale(Locale locale) {
    ref.read(appLocaleProvider.notifier).state = locale;
    LocalStorage.setString(StorageKeys.appLocale, locale.languageCode);
    Navigator.of(context).pop();
  }

  String _localeLabel(AppI18n i18n, Locale locale) {
    switch (locale.languageCode) {
      case 'en':
        return i18n.t('language_en');
      case 'es':
        return i18n.t('language_es');
      default:
        return i18n.t('language_pt');
    }
  }
}
