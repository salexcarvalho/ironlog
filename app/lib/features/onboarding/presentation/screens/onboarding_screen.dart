import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../core/branding/branding_view.dart';
import '../../../../core/branding/iron_branding.dart';
import '../../../../core/config/tenant_config.dart';
import '../../../../shared/di/providers.dart';
import '../../../../core/utils/local_storage.dart';

/// Onboarding screen — profile setup + disclaimer.
/// Shown after first login/register: step 0 = profile, step 1 = disclaimer.
/// In central mode, shows academy selector. In white-label mode, hides it.
class OnboardingScreen extends ConsumerStatefulWidget {
  const OnboardingScreen({super.key});

  @override
  ConsumerState<OnboardingScreen> createState() => _OnboardingScreenState();
}

class _OnboardingScreenState extends ConsumerState<OnboardingScreen> {
  final _formKey = GlobalKey<FormState>();
  final _nameController = TextEditingController();
  final _weightController = TextEditingController();
  int _weeklyGoal = 4;
  String _unitSystem = 'kg';
  bool _acceptedDisclaimer = false;
  int _step = 0; // 0: profile, 1: disclaimer
  bool _isLoading = false;

  // Academy selector (central mode only)
  String? _selectedAcademyId;
  final List<_AcademyOption> _academies = [
    _AcademyOption(id: null, name: 'Sem vínculo — Treino livre', slug: null),
    _AcademyOption(
        id: 'gym_ironlog_hq', name: 'IronLog HQ', slug: 'ironlog-hq'),
    // Add more academies here or fetch from API
  ];

  @override
  void dispose() {
    _nameController.dispose();
    _weightController.dispose();
    super.dispose();
  }

  bool get _showAcademySelector {
    try {
      final tenant = TenantConfig.instance;
      return tenant.isCentral();
    } catch (_) {
      return true; // Default to central if not initialized
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            children: [
              const SizedBox(height: 48),
              if (_step == 0) _buildProfileStep(),
              if (_step == 1) _buildDisclaimerStep(),
              if (_isLoading) const Center(child: CircularProgressIndicator()),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildProfileStep() {
    final unitLabel = _unitSystem == 'kg' ? 'kg' : 'lbs';
    return Expanded(
      child: Form(
        key: _formKey,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              'Seu Perfil',
              style: Theme.of(context).textTheme.titleLarge,
            ),
            const SizedBox(height: 24),
            TextFormField(
              controller: _nameController,
              decoration: const InputDecoration(
                labelText: 'Nome',
                hintText: 'Seu nome',
              ),
              validator: (v) =>
                  (v == null || v.isEmpty) ? 'Nome é obrigatório' : null,
            ),
            const SizedBox(height: 24),
            if (_showAcademySelector) ...[
              Text(
                'Sua academia',
                style: Theme.of(context).textTheme.bodyMedium,
              ),
              const SizedBox(height: 8),
              DropdownButtonFormField<String?>(
                value: _selectedAcademyId,
                items: _academies
                    .map((a) => DropdownMenuItem(
                          value: a.id,
                          child: Text(a.name),
                        ))
                    .toList(),
                onChanged: (v) => setState(() => _selectedAcademyId = v),
                decoration: const InputDecoration(
                  hintText: 'Selecione ou treine sem vínculo',
                ),
              ),
              const SizedBox(height: 24),
            ],
            Text(
              'Meta semanal: $_weeklyGoal treinos',
              style: Theme.of(context).textTheme.bodyMedium,
            ),
            Slider(
              value: _weeklyGoal.toDouble(),
              min: 3,
              max: 7,
              divisions: 4,
              onChanged: (v) => setState(() => _weeklyGoal = v.round()),
            ),
            const SizedBox(height: 16),
            SegmentedButton<String>(
              segments: const [
                ButtonSegment(value: 'kg', label: Text('kg')),
                ButtonSegment(value: 'lbs', label: Text('lbs')),
              ],
              selected: {_unitSystem},
              onSelectionChanged: (s) => setState(() {
                _unitSystem = s.first;
                _weightController.clear();
              }),
            ),
            const SizedBox(height: 24),
            TextFormField(
              controller: _weightController,
              keyboardType:
                  const TextInputType.numberWithOptions(decimal: true),
              inputFormatters: [
                FilteringTextInputFormatter.allow(RegExp(r'^\d+\.?\d{0,1}')),
              ],
              decoration: InputDecoration(
                labelText: 'Peso corporal (opcional)',
                hintText: 'Ex: 80',
                suffixText: unitLabel,
              ),
            ),
            const Spacer(),
            ElevatedButton(
              onPressed: () {
                if (_formKey.currentState!.validate()) {
                  setState(() => _step = 1);
                }
              },
              child: const Text('Continuar'),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildDisclaimerStep() {
    final branding = ref.watch(runtimeBrandingProvider);
    final appName = BrandingView.resolveAppName(branding);
    return Expanded(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            'Aviso Importante',
            style: Theme.of(context).textTheme.titleLarge,
          ),
          const SizedBox(height: 16),
          Expanded(
            child: SingleChildScrollView(
              child: Text(
                IronBranding.disclaimerLongFor(appName),
                style: Theme.of(context).textTheme.bodyMedium,
              ),
            ),
          ),
          const SizedBox(height: 16),
          Row(
            children: [
              Checkbox(
                value: _acceptedDisclaimer,
                onChanged: (v) =>
                    setState(() => _acceptedDisclaimer = v ?? false),
              ),
              const Text('Li e aceito o aviso'),
            ],
          ),
          const SizedBox(height: 16),
          ElevatedButton(
            onPressed:
                _acceptedDisclaimer && !_isLoading ? _completeOnboarding : null,
            child: const Text('Finalizar'),
          ),
        ],
      ),
    );
  }

  Future<void> _completeOnboarding() async {
    setState(() => _isLoading = true);

    final repository = ref.read(userProfileRepositoryProvider);

    final weightText = _weightController.text.trim();
    final double? bodyWeightKg =
        weightText.isNotEmpty ? double.tryParse(weightText) : null;

    // Create profile
    final result = await repository.createProfile(
      name: _nameController.text.trim(),
      weeklyGoal: _weeklyGoal,
      unitSystem: _unitSystem,
      bodyWeightKg: bodyWeightKg,
    );

    result.fold(
      (failure) {
        setState(() => _isLoading = false);
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Erro: ${failure.message}')),
        );
      },
      (profile) async {
        // Accept disclaimer
        await repository.acceptDisclaimer();
        await repository.completeOnboarding();

        // Persist onboarding state
        await LocalStorage.setBool(StorageKeys.hasSeenOnboarding, true);
        await LocalStorage.setString(StorageKeys.userId, profile.id);

        // Update provider state
        ref.read(hasSeenOnboardingProvider.notifier).state = true;

        if (mounted) {
          context.go('/home');
        }
      },
    );
  }
}

class _AcademyOption {
  final String? id;
  final String name;
  final String? slug;

  const _AcademyOption({this.id, required this.name, this.slug});
}
