import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../core/branding/branding_view.dart';
import '../../../../core/branding/iron_branding.dart';
import '../../../../core/branding/runtime_branding.dart';
import '../../../../core/utils/local_storage.dart';
import '../../../../shared/di/providers.dart';

class IntroScreen extends ConsumerStatefulWidget {
  const IntroScreen({super.key});

  @override
  ConsumerState<IntroScreen> createState() => _IntroScreenState();
}

class _IntroScreenState extends ConsumerState<IntroScreen> {
  final PageController _pageController = PageController();
  int _currentPage = 0;

  static const _totalPages = 6;

  static const _slides = [
    _IntroSlideData(
      title: 'IronLog',
      description: 'Organize seus treinos e acompanhe sua evolução de forma simples.',
      secondaryDescription:
          'Registre sessões, acompanhe cargas, cumpra metas semanais e mantenha constância com dados claros em um só lugar.',
      iconData: null,
      isSvgLogo: true,
      isHero: true,
    ),
    _IntroSlideData(
      title: 'Registre cada treino',
      description: 'Crie treinos, salve modelos e registre cargas rapidamente.',
      iconData: Icons.fitness_center_rounded,
      isSvgLogo: false,
      isHero: false,
    ),
    _IntroSlideData(
      title: 'Veja sua evolução',
      description: 'Acompanhe seu progresso com histórico e gráficos claros.',
      iconData: Icons.trending_up_rounded,
      isSvgLogo: false,
      isHero: false,
    ),
    _IntroSlideData(
      title: 'Mantenha o ritmo',
      description: 'Meta semanal, streak e conquistas para manter constância.',
      iconData: Icons.local_fire_department_rounded,
      isSvgLogo: false,
      isHero: false,
    ),
    _IntroSlideData(
      title: 'Treinamento com IA',
      description: 'Planos e sugestões personalizadas. Recurso Premium.',
      iconData: Icons.auto_awesome_rounded,
      isSvgLogo: false,
      isHero: false,
    ),
    _IntroSlideData(
      title: 'Pronto para\ncomeçar?',
      description: '',
      iconData: null,
      isSvgLogo: false,
      isHero: false,
      isCta: true,
    ),
  ];

  Future<void> _markSeenAndGo(String route) async {
    await LocalStorage.setBool(StorageKeys.hasSeenIntro, true);
    ref.read(hasSeenIntroProvider.notifier).state = true;
    if (mounted) context.go(route);
  }

  void _nextPage() {
    if (_currentPage < _totalPages - 1) {
      _pageController.nextPage(
        duration: const Duration(milliseconds: 350),
        curve: Curves.easeInOut,
      );
    }
  }

  void _skipToLast() {
    _pageController.animateToPage(
      _totalPages - 1,
      duration: const Duration(milliseconds: 400),
      curve: Curves.easeInOut,
    );
  }

  @override
  void dispose() {
    _pageController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final branding = ref.watch(runtimeBrandingProvider);
    final isLastSlide = _currentPage == _totalPages - 1;

    return Scaffold(
      backgroundColor: IronBrandColors.background,
      body: SafeArea(
        child: Column(
          children: [
            Expanded(
              child: PageView.builder(
                controller: _pageController,
                itemCount: _totalPages,
                onPageChanged: (i) => setState(() => _currentPage = i),
                itemBuilder: (context, index) {
                  final slide = _slides[index];
                  if (slide.isHero) {
                    return _HeroSlide(slide: slide, branding: branding);
                  }
                  if (slide.isCta) {
                    return _CtaSlide(
                        onRegister: () => _markSeenAndGo('/register'),
                        onLogin: () => _markSeenAndGo('/login'));
                  }
                  return _FeatureSlide(slide: slide);
                },
              ),
            ),
            _BottomBar(
              currentPage: _currentPage,
              totalPages: _totalPages,
              isLastSlide: isLastSlide,
              onSkip: _skipToLast,
              onNext: _nextPage,
            ),
          ],
        ),
      ),
    );
  }
}

// ── Data class ────────────────────────────────────────────────────────────────

class _IntroSlideData {
  const _IntroSlideData({
    required this.title,
    required this.description,
    this.secondaryDescription,
    required this.iconData,
    required this.isSvgLogo,
    required this.isHero,
    this.isCta = false,
  });

  final String title;
  final String description;
  final String? secondaryDescription;
  final IconData? iconData;
  final bool isSvgLogo;
  final bool isHero;
  final bool isCta;
}

// ── Slide widgets ─────────────────────────────────────────────────────────────

class _HeroSlide extends StatelessWidget {
  const _HeroSlide({required this.slide, required this.branding});

  final _IntroSlideData slide;
  final RuntimeBranding branding;

  @override
  Widget build(BuildContext context) {
    final logoWidth =
        (MediaQuery.sizeOf(context).width - 48).clamp(300.0, 440.0).toDouble();

    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 24),
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Center(
            child: Transform.translate(
              // Compensates inner empty area in the SVG so the logo appears
              // visually centered on screen.
              offset: Offset(logoWidth * 0.12, 0),
              child: SizedBox(
                width: logoWidth,
                child: AspectRatio(
                  aspectRatio: 1200 / 320,
                  child: BrandingView.logo(
                    branding: branding,
                    width: logoWidth,
                    height: logoWidth * 0.26,
                    fit: BoxFit.contain,
                  ),
                ),
              ),
            ),
          ),
          const SizedBox(height: 30),
          Text(
            slide.description.replaceAll('IronLog', BrandingView.resolveAppName(branding)),
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.titleMedium?.copyWith(
                  color: IronBrandColors.textPrimary,
                  fontWeight: FontWeight.w700,
                ),
          ),
          if (slide.secondaryDescription != null) ...[
            const SizedBox(height: 14),
            Text(
              slide.secondaryDescription!,
              textAlign: TextAlign.center,
              style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                    color: IronBrandColors.textSecondary,
                    height: 1.5,
                  ),
            ),
          ],
        ],
      ),
    );
  }
}

class _FeatureSlide extends StatelessWidget {
  const _FeatureSlide({required this.slide});

  final _IntroSlideData slide;

  // Icon accent colors per slide index (slides 1–4)
  static const _iconColors = [
    IronBrandColors.primary,
    Color(0xFF2196F3),
    Color(0xFFFF9800),
    Color(0xFF9C27B0),
  ];

  Color _iconColor(BuildContext context) {
    // Determine index by mapping icon
    const icons = [
      Icons.fitness_center_rounded,
      Icons.trending_up_rounded,
      Icons.local_fire_department_rounded,
      Icons.auto_awesome_rounded,
    ];
    final idx = icons.indexOf(slide.iconData!);
    if (idx >= 0 && idx < _iconColors.length) return _iconColors[idx];
    return IronBrandColors.primary;
  }

  @override
  Widget build(BuildContext context) {
    final color = _iconColor(context);
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 32),
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Container(
            width: 100,
            height: 100,
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              color: color.withValues(alpha: 0.15),
            ),
            child: Icon(
              slide.iconData,
              size: 48,
              color: color,
            ),
          ),
          const SizedBox(height: 36),
          Text(
            slide.title,
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                  color: IronBrandColors.textPrimary,
                  fontWeight: FontWeight.w700,
                ),
          ),
          const SizedBox(height: 16),
          Text(
            slide.description,
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.bodyLarge?.copyWith(
                  color: IronBrandColors.textSecondary,
                  height: 1.6,
                ),
          ),
        ],
      ),
    );
  }
}

class _CtaSlide extends StatelessWidget {
  const _CtaSlide({
    required this.onRegister,
    required this.onLogin,
  });

  final VoidCallback onRegister;
  final VoidCallback onLogin;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 32),
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Container(
            width: 80,
            height: 80,
            decoration: const BoxDecoration(
              shape: BoxShape.circle,
              color: IronBrandColors.primary,
            ),
            child: const Icon(
              Icons.fitness_center_rounded,
              size: 40,
              color: Colors.white,
            ),
          ),
          const SizedBox(height: 32),
          Text(
            'Pronto para\ncomeçar?',
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.displaySmall?.copyWith(
                  color: IronBrandColors.textPrimary,
                  fontWeight: FontWeight.w800,
                  height: 1.2,
                ),
          ),
          const SizedBox(height: 12),
          Text(
            'Junte-se a quem leva o treino a sério.',
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.bodyLarge?.copyWith(
                  color: IronBrandColors.textSecondary,
                ),
          ),
          const SizedBox(height: 48),
          SizedBox(
            width: double.infinity,
            child: ElevatedButton(
              onPressed: onRegister,
              style: ElevatedButton.styleFrom(
                backgroundColor: IronBrandColors.primary,
                foregroundColor: Colors.white,
                padding: const EdgeInsets.symmetric(vertical: 16),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(12),
                ),
                textStyle: const TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.w600,
                ),
              ),
              child: const Text('Criar conta'),
            ),
          ),
          const SizedBox(height: 12),
          SizedBox(
            width: double.infinity,
            child: TextButton(
              onPressed: onLogin,
              style: TextButton.styleFrom(
                foregroundColor: IronBrandColors.textSecondary,
                padding: const EdgeInsets.symmetric(vertical: 14),
              ),
              child: const Text(
                'Já tenho conta — Entrar',
                style: TextStyle(fontSize: 15),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

// ── Bottom bar ────────────────────────────────────────────────────────────────

class _BottomBar extends StatelessWidget {
  const _BottomBar({
    required this.currentPage,
    required this.totalPages,
    required this.isLastSlide,
    required this.onSkip,
    required this.onNext,
  });

  final int currentPage;
  final int totalPages;
  final bool isLastSlide;
  final VoidCallback onSkip;
  final VoidCallback onNext;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(24, 8, 24, 24),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          // Skip button — hidden on last slide
          if (!isLastSlide)
            TextButton(
              onPressed: onSkip,
              child: const Text(
                'Pular',
                style: TextStyle(
                  color: IronBrandColors.textTertiary,
                  fontSize: 14,
                ),
              ),
            )
          else
            const SizedBox(width: 60),

          // Progress dots
          Row(
            children: List.generate(
              totalPages,
              (index) => AnimatedContainer(
                duration: const Duration(milliseconds: 300),
                margin: const EdgeInsets.symmetric(horizontal: 3),
                width: index == currentPage ? 20 : 6,
                height: 6,
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(3),
                  color: index == currentPage
                      ? IronBrandColors.primary
                      : IronBrandColors.border,
                ),
              ),
            ),
          ),

          // Next arrow button — hidden on last slide
          if (!isLastSlide)
            GestureDetector(
              onTap: onNext,
              child: Container(
                width: 44,
                height: 44,
                decoration: const BoxDecoration(
                  shape: BoxShape.circle,
                  color: IronBrandColors.primary,
                ),
                child: const Icon(
                  Icons.arrow_forward_rounded,
                  color: Colors.white,
                  size: 20,
                ),
              ),
            )
          else
            const SizedBox(width: 44),
        ],
      ),
    );
  }
}
