import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../../../core/branding/branding_view.dart';
import '../../../../core/branding/iron_branding.dart';
import '../../../../core/config/app_env.dart';
import '../../../../core/constants/app_constants.dart';
import '../../../../core/widgets/async_state_views.dart';
import '../../../../shared/di/providers.dart';
import '../../domain/repositories/premium_repository.dart';

/// Premium subscription screen — upsell and subscription management.
class PremiumScreen extends ConsumerStatefulWidget {
  const PremiumScreen({super.key});

  @override
  ConsumerState<PremiumScreen> createState() => _PremiumScreenState();
}

class _PremiumScreenState extends ConsumerState<PremiumScreen> {
  PremiumStatus? _status;
  List<SubscriptionProduct> _products = [];
  bool _isLoading = true;
  bool _isSubmitting = false;
  String? _selectedProductId;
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
      final premiumRepo = ref.read(premiumRepositoryProvider);
      final status = await premiumRepo.getStatus();
      final products = await premiumRepo.getProducts();

      setState(() {
        _status = status;
        _products = products;
        _selectedProductId = _selectedProductId != null &&
                products.any((p) => p.id == _selectedProductId)
            ? _selectedProductId
            : (products.isNotEmpty ? products.first.id : null);
        _isLoading = false;
      });
    } catch (e) {
      setState(() {
        _isLoading = false;
        _error = 'Não foi possível carregar os planos premium.';
      });
    }
  }

  Future<void> _purchase() async {
    if (_isSubmitting) return;

    final productId = _selectedProductId;
    if (productId == null) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Selecione um plano primeiro')),
      );
      return;
    }

    setState(() => _isSubmitting = true);
    final premiumRepo = ref.read(premiumRepositoryProvider);
    final result = await premiumRepo.purchase(productId);

    if (!mounted) return;

    result.fold(
      (failure) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(failure.message)),
        );
      },
      (status) {
        setState(() => _status = status);
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Assinatura ativada com sucesso')),
        );
      },
    );

    setState(() => _isSubmitting = false);
  }

  Future<void> _restorePurchases() async {
    if (_isSubmitting) return;

    setState(() => _isSubmitting = true);
    final premiumRepo = ref.read(premiumRepositoryProvider);
    final result = await premiumRepo.restore();

    if (!mounted) return;

    result.fold(
      (failure) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(failure.message)),
        );
      },
      (status) {
        setState(() => _status = status);
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              status.isActive
                  ? 'Compras restauradas'
                  : 'Nenhuma assinatura ativa encontrada',
            ),
          ),
        );
      },
    );

    setState(() => _isSubmitting = false);
  }

  /// Um botão por documento configurado, com o separador entre eles.
  List<Widget> get _linksDeDocumento {
    final links = <Widget>[];
    if (AppEnv.termsOfUseUrl.isNotEmpty) {
      links.add(TextButton(
        onPressed: () => _abrirDocumento(AppEnv.termsOfUseUrl),
        child: const Text('Termos de Uso'),
      ));
    }
    if (AppEnv.privacyPolicyUrl.isNotEmpty) {
      if (links.isNotEmpty) links.add(const Text('•'));
      links.add(TextButton(
        onPressed: () => _abrirDocumento(AppEnv.privacyPolicyUrl),
        child: const Text('Privacidade'),
      ));
    }
    return links;
  }

  Future<void> _abrirDocumento(String url) async {
    final uri = Uri.tryParse(url);
    if (uri == null || !uri.hasScheme) {
      _avisarQueNaoAbriu();
      return;
    }
    final abriu = await launchUrl(uri, mode: LaunchMode.externalApplication);
    if (!abriu) _avisarQueNaoAbriu();
  }

  void _avisarQueNaoAbriu() {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(content: Text('Não foi possível abrir o documento.')),
    );
  }

  @override
  Widget build(BuildContext context) {
    final branding = ref.watch(runtimeBrandingProvider);
    final appName = BrandingView.resolveAppName(branding);
    final premiumName = IronBranding.premiumNameFor(appName);
    if (_isLoading) {
      return const Scaffold(
        body: AsyncLoadingView(
          topSpacing: 160,
          message: 'Carregando opções premium...',
        ),
      );
    }

    if (_error != null) {
      return Scaffold(
        appBar: AppBar(title: Text(premiumName)),
        body: Padding(
          padding: const EdgeInsets.all(IronSpacing.md),
          child: AsyncErrorView(
            message: _error!,
            onRetry: _loadData,
          ),
        ),
      );
    }

    final isPremium = _status?.isActive ?? false;

    return Scaffold(
      appBar: AppBar(
        title: Text(premiumName),
        actions: [
          if (isPremium)
            Padding(
              padding: const EdgeInsets.all(16),
              child: Container(
                padding:
                    const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                decoration: BoxDecoration(
                  color: IronColors.warning.withValues(alpha: 0.2),
                  borderRadius: BorderRadius.circular(16),
                ),
                child: const Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(Icons.workspace_premium,
                        color: IronColors.warning, size: 16),
                    SizedBox(width: 4),
                    Text('PREMIUM',
                        style: TextStyle(
                            color: IronColors.warning,
                            fontSize: 12,
                            fontWeight: FontWeight.bold)),
                  ],
                ),
              ),
            ),
        ],
      ),
      body: isPremium
          ? _buildPremiumActive(context, premiumName)
          : _buildUpsell(context, premiumName),
    );
  }

  Widget _buildUpsell(BuildContext context, String premiumName) {
    return SingleChildScrollView(
      child: Column(
        children: [
          // ── Header ──
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(32),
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
            child: Column(
              children: [
                Container(
                  padding: const EdgeInsets.all(16),
                  decoration: BoxDecoration(
                    color: IronColors.orange.withValues(alpha: 0.2),
                    shape: BoxShape.circle,
                  ),
                  child: const Icon(Icons.workspace_premium,
                      size: 64, color: IronColors.orange),
                ),
                const SizedBox(height: 16),
                Text(
                  'Desbloqueie todo o potencial',
                  style: Theme.of(context).textTheme.titleLarge,
                  textAlign: TextAlign.center,
                ),
                const SizedBox(height: 8),
                Text(
                  premiumName,
                  style: Theme.of(context).textTheme.bodyLarge?.copyWith(
                        color: IronColors.textSecondary,
                      ),
                  textAlign: TextAlign.center,
                ),
              ],
            ),
          ),

          // ── Features List ──
          Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('Benefícios Premium',
                    style: Theme.of(context).textTheme.titleMedium),
                const SizedBox(height: 16),
                _buildFeatureItem(context, Icons.block, 'Sem anúncios',
                    'Experiência limpa e sem interrupções'),
                _buildFeatureItem(context, Icons.fitness_center,
                    'Treinos ilimitados', 'Crie quantos templates quiser'),
                _buildFeatureItem(context, Icons.history, 'Histórico ilimitado',
                    'Acesse todos os seus treinos'),
                _buildFeatureItem(context, Icons.insights,
                    'Estatísticas avançadas', 'Volume semanal, 1RM, heatmaps'),
                _buildFeatureItem(context, Icons.auto_awesome,
                    'IA personalizada', 'AI Coach e geração de treino com IA'),
                _buildFeatureItem(context, Icons.cloud_upload,
                    'Backup na nuvem', 'Seus dados seguros e sincronizados'),
                _buildFeatureItem(context, Icons.file_download,
                    'Exportação ilimitada', 'PDF e CSV sem limites'),
                _buildFeatureItem(context, Icons.rocket_launch_outlined,
                    'Acesso antecipado', 'Novas features antes de todos'),
              ],
            ),
          ),

          // ── Plan Selection ──
          Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('Escolha seu plano',
                    style: Theme.of(context).textTheme.titleMedium),
                const SizedBox(height: 16),
                ..._products.map((product) => _buildPlanCard(context, product)),
              ],
            ),
          ),

          // ── Subscribe Button ──
          Padding(
            padding: const EdgeInsets.all(16),
            child: ElevatedButton(
              onPressed: _isSubmitting ? null : _purchase,
              style: ElevatedButton.styleFrom(
                minimumSize: const Size(double.infinity, 56),
              ),
              child: _isSubmitting
                  ? const SizedBox(
                      width: 20,
                      height: 20,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Text('Assinar Agora'),
            ),
          ),

          // ── Footer ─
          Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              children: [
                TextButton(
                  onPressed: _isSubmitting ? null : _restorePurchases,
                  child: const Text('Restaurar compras'),
                ),
                // Os dois botões existiam com `onPressed` vazio e um TODO
                // dentro: apertar não fazia nada. É a tela de assinatura, onde
                // as duas lojas exigem os links, e `PDR.md` NFR-042 pede a
                // política "available in app". Agora abrem de verdade, e somem
                // quando não há URL configurada — em vez de fingir.
                if (_linksDeDocumento.isNotEmpty)
                  Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: _linksDeDocumento,
                  ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildPremiumActive(BuildContext context, String premiumName) {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        children: [
          Container(
            padding: const EdgeInsets.all(24),
            decoration: BoxDecoration(
              color: IronColors.warning.withValues(alpha: 0.1),
              borderRadius: BorderRadius.circular(16),
              border: Border.all(color: IronColors.warning.withValues(alpha: 0.3)),
            ),
            child: Column(
              children: [
                const Icon(Icons.workspace_premium,
                    size: 64, color: IronColors.warning),
                const SizedBox(height: 16),
                Text(
                  'Premium Ativo',
                  style: Theme.of(context).textTheme.titleLarge,
                ),
                const SizedBox(height: 8),
                Text(
                  _status?.expiresAt != null
                      ? 'Expira em ${_status!.expiresAt!.toString().split(' ').first}'
                      : 'Assinatura ativa',
                  style: Theme.of(context).textTheme.bodyMedium,
                ),
              ],
            ),
          ),
          const SizedBox(height: 24),
          Text(
            'Seus benefícios',
            style: Theme.of(context).textTheme.titleMedium,
          ),
          const SizedBox(height: 16),
          _buildFeatureItem(context, Icons.block, 'Sem anúncios', 'Ativo'),
          _buildFeatureItem(
              context, Icons.fitness_center, 'Treinos ilimitados', 'Ativo'),
          _buildFeatureItem(
              context, Icons.history, 'Histórico ilimitado', 'Ativo'),
          _buildFeatureItem(
              context, Icons.insights, 'Estatísticas avançadas', 'Ativo'),
          _buildFeatureItem(
              context, Icons.cloud_upload, 'Backup na nuvem', 'Ativo'),
          _buildFeatureItem(
              context, Icons.file_download, 'Exportação ilimitada', 'Ativo'),
        ],
      ),
    );
  }

  Widget _buildFeatureItem(
      BuildContext context, IconData icon, String title, String subtitle) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Row(
        children: [
          Container(
            padding: const EdgeInsets.all(8),
            decoration: BoxDecoration(
              color: IronColors.orange.withValues(alpha: 0.1),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Icon(icon, color: IronColors.orange, size: 20),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(title,
                    style: Theme.of(context)
                        .textTheme
                        .bodyMedium
                        ?.copyWith(fontWeight: FontWeight.w500)),
                Text(subtitle, style: Theme.of(context).textTheme.bodySmall),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildPlanCard(BuildContext context, SubscriptionProduct product) {
    final isSelected = _selectedProductId == product.id;

    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      decoration: BoxDecoration(
        color: isSelected
            ? IronColors.orange.withValues(alpha: 0.1)
            : IronColors.surfaceCard,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(
          color: isSelected ? IronColors.orange : IronColors.border,
          width: isSelected ? 2 : 1,
        ),
      ),
      child: InkWell(
        onTap: () => setState(() => _selectedProductId = product.id),
        borderRadius: BorderRadius.circular(12),
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Text(
                          product.title,
                          style: Theme.of(context)
                              .textTheme
                              .titleMedium
                              ?.copyWith(
                                fontWeight: FontWeight.bold,
                                color: isSelected ? IronColors.orange : null,
                              ),
                        ),
                        if (product.isPopular)
                          Container(
                            margin: const EdgeInsets.only(left: 8),
                            padding: const EdgeInsets.symmetric(
                                horizontal: 8, vertical: 2),
                            decoration: BoxDecoration(
                              color: IronColors.warning,
                              borderRadius: BorderRadius.circular(4),
                            ),
                            child: const Text('POPULAR',
                                style: TextStyle(
                                    fontSize: 10, fontWeight: FontWeight.bold)),
                          ),
                      ],
                    ),
                    Text(
                      product.description,
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                  ],
                ),
              ),
              Text(
                '${product.price}/${product.period}',
                style: Theme.of(context).textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.bold,
                      color: isSelected ? IronColors.orange : null,
                    ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
