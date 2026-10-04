import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/branding/branding_view.dart';
import '../../../../core/constants/app_constants.dart';
import '../../../../shared/di/providers.dart';

/// Onboarding tutorial overlay with coach marks.
/// Shows key features to new users step by step.
class OnboardingTutorial extends ConsumerStatefulWidget {

  const OnboardingTutorial({required this.onComplete, super.key});
  final VoidCallback onComplete;

  @override
  ConsumerState<OnboardingTutorial> createState() =>
      _OnboardingTutorialState();
}

class _OnboardingTutorialState extends ConsumerState<OnboardingTutorial> {
  int _currentStep = 0;

  @override
  Widget build(BuildContext context) {
    final branding = ref.watch(runtimeBrandingProvider);
    final appName = BrandingView.resolveAppName(branding);
    final steps = [
      _TutorialStep(
        title: 'Bem-vindo ao $appName!',
        description: 'O app mais simples para registrar seus treinos.',
        icon: Icons.fitness_center,
        target: _TutorialTarget.center,
      ),
      const _TutorialStep(
        title: 'Dashboard',
        description: 'Veja seu streak, nível, XP e meta semanal.',
        icon: Icons.home,
        target: _TutorialTarget.top,
      ),
      const _TutorialStep(
        title: 'Seus Treinos',
        description: 'Crie e gerencie seus templates de treino.',
        icon: Icons.list_alt,
        target: _TutorialTarget.tab1,
      ),
      const _TutorialStep(
        title: 'Histórico',
        description: 'Acompanhe todos os seus treinos passados.',
        icon: Icons.history,
        target: _TutorialTarget.tab2,
      ),
      const _TutorialStep(
        title: 'Evolução',
        description: 'Veja gráficos de progressão de carga.',
        icon: Icons.trending_up,
        target: _TutorialTarget.tab3,
      ),
      const _TutorialStep(
        title: 'Perfil',
        description: 'Configure suas preferências e veja conquistas.',
        icon: Icons.person,
        target: _TutorialTarget.tab4,
      ),
      const _TutorialStep(
        title: 'Pronto para começar!',
        description: 'Registre seu primeiro treino agora.',
        icon: Icons.celebration,
        target: _TutorialTarget.center,
      ),
    ];
    final step = steps[_currentStep];
    final isLast = _currentStep == steps.length - 1;

    return Scaffold(
      backgroundColor: Colors.black.withValues(alpha: 0.7),
      body: SafeArea(
        child: Center(
          child: Padding(
            padding: const EdgeInsets.all(IronSpacing.xl),
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                // Step counter
                Text(
                  '${_currentStep + 1} / ${steps.length}',
                  style: Theme.of(context).textTheme.bodySmall?.copyWith(
                        color: IronColors.textTertiary,
                      ),
                ),
                const SizedBox(height: IronSpacing.lg),

                // Icon
                Container(
                  padding: const EdgeInsets.all(IronSpacing.lg),
                  decoration: BoxDecoration(
                    color: IronColors.orange.withValues(alpha: 0.2),
                    shape: BoxShape.circle,
                  ),
                  child: Icon(
                    step.icon,
                    size: 64,
                    color: IronColors.orange,
                  ),
                ),
                const SizedBox(height: IronSpacing.lg),

                // Title
                Text(
                  step.title,
                  style: Theme.of(context).textTheme.titleLarge,
                  textAlign: TextAlign.center,
                ),
                const SizedBox(height: IronSpacing.md),

                // Description
                Text(
                  step.description,
                  style: Theme.of(context).textTheme.bodyLarge?.copyWith(
                        color: IronColors.textSecondary,
                      ),
                  textAlign: TextAlign.center,
                ),
                const SizedBox(height: IronSpacing.xxl),

                // Progress dots
                Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: List.generate(
                    steps.length,
                    (i) => Container(
                      margin: const EdgeInsets.symmetric(horizontal: 4),
                      width: i == _currentStep ? 24 : 8,
                      height: 8,
                      decoration: BoxDecoration(
                        color: i == _currentStep
                            ? IronColors.orange
                            : IronColors.border,
                        borderRadius: BorderRadius.circular(4),
                      ),
                    ),
                  ),
                ),
                const SizedBox(height: IronSpacing.xxl),

                // Buttons
                Row(
                  children: [
                    if (_currentStep > 0)
                      Expanded(
                        child: OutlinedButton(
                          onPressed: () => setState(() => _currentStep--),
                          child: const Text('Voltar'),
                        ),
                      ),
                    if (_currentStep > 0) const SizedBox(width: IronSpacing.md),
                    Expanded(
                      flex: _currentStep > 0 ? 1 : 2,
                      child: ElevatedButton(
                        onPressed: () {
                          if (isLast) {
                            widget.onComplete();
                          } else {
                            setState(() => _currentStep++);
                          }
                        },
                        child: Text(isLast ? 'Começar!' : 'Próximo'),
                      ),
                    ),
                  ],
                ),
                if (!isLast)
                  TextButton(
                    onPressed: () => widget.onComplete(),
                    child: const Text('Pular tutorial'),
                  ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _TutorialStep {

  const _TutorialStep({
    required this.title,
    required this.description,
    required this.icon,
    required this.target,
  });
  final String title;
  final String description;
  final IconData icon;
  final _TutorialTarget target;
}

enum _TutorialTarget { center, top, tab1, tab2, tab3, tab4 }
