import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:http/http.dart' as http;
import 'package:intl/intl.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../../../core/config/app_env.dart';
import '../../../../core/constants/app_constants.dart';
import '../../../../core/widgets/async_state_views.dart';
import '../../../../shared/di/providers.dart';

typedef MarketplaceLoadOverride = Future<List<Map<String, dynamic>>> Function();

class MarketplaceScreen extends ConsumerStatefulWidget {
  const MarketplaceScreen({
    super.key,
    this.skipInitialLoad = false,
    this.initialProfessionals = const [],
    this.loadOverride,
  });

  final bool skipInitialLoad;
  final List<Map<String, dynamic>> initialProfessionals;
  final MarketplaceLoadOverride? loadOverride;

  @override
  ConsumerState<MarketplaceScreen> createState() => _MarketplaceScreenState();
}

class _MarketplaceScreenState extends ConsumerState<MarketplaceScreen> {
  final TextEditingController _searchController = TextEditingController();
  bool _isLoading = true;
  String? _error;
  String _selectedSpecialty = 'all';
  String _selectedSort = 'relevance';
  List<Map<String, dynamic>> _professionals = const [];

  @override
  void initState() {
    super.initState();
    if (widget.initialProfessionals.isNotEmpty) {
      _professionals =
          List<Map<String, dynamic>>.from(widget.initialProfessionals);
      _isLoading = false;
    }
    if (!widget.skipInitialLoad) {
      _load();
    }
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Marketplace'),
        actions: [
          IconButton(
            tooltip: 'Dashboard profissional',
            icon: const Icon(Icons.space_dashboard_outlined),
            onPressed: () async {
              await context.push('/marketplace/dashboard');
              if (mounted) {
                _load();
              }
            },
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: _load,
        child: CustomScrollView(
          physics: const AlwaysScrollableScrollPhysics(),
          slivers: [
            SliverToBoxAdapter(
              child: Padding(
                padding: const EdgeInsets.fromLTRB(
                  IronSpacing.md,
                  IronSpacing.md,
                  IronSpacing.md,
                  IronSpacing.sm,
                ),
                child: _buildSearch(),
              ),
            ),
            SliverPersistentHeader(
              pinned: true,
              delegate: _MarketplaceFilterHeaderDelegate(
                height: 116,
                child: Container(
                  color: IronColors.background,
                  padding: const EdgeInsets.fromLTRB(
                    IronSpacing.md,
                    IronSpacing.xs,
                    IronSpacing.md,
                    IronSpacing.sm,
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      _buildSpecialtyFilter(),
                      const SizedBox(height: IronSpacing.xs),
                      _buildSortFilter(),
                    ],
                  ),
                ),
              ),
            ),
            if (_isLoading)
              const SliverToBoxAdapter(
                child: AsyncLoadingView(
                  topSpacing: 120,
                  message: 'Carregando profissionais...',
                ),
              )
            else if (_error != null)
              SliverToBoxAdapter(
                child: Padding(
                  padding: const EdgeInsets.all(IronSpacing.md),
                  child: AsyncErrorView(
                    message: _error!,
                    onRetry: _load,
                  ),
                ),
              )
            else if (_professionals.isEmpty)
              const SliverToBoxAdapter(
                child: Padding(
                  padding: EdgeInsets.all(IronSpacing.md),
                  child: AsyncEmptyView(
                    icon: Icons.search_off_outlined,
                    title: 'Nenhum profissional encontrado.',
                    subtitle: 'Ajuste os filtros ou tente outra busca.',
                  ),
                ),
              )
            else
              SliverPadding(
                padding: const EdgeInsets.all(IronSpacing.md),
                sliver: SliverList(
                  delegate: SliverChildBuilderDelegate(
                    (context, index) =>
                        _buildProfessionalCard(_sortedProfessionals[index]),
                    childCount: _sortedProfessionals.length,
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }

  Widget _buildSearch() {
    return Row(
      children: [
        Expanded(
          child: TextField(
            controller: _searchController,
            textInputAction: TextInputAction.search,
            decoration: const InputDecoration(
              hintText: 'Buscar profissional, cidade ou foco',
              prefixIcon: Icon(Icons.search),
            ),
            onSubmitted: (_) => _load(),
          ),
        ),
        const SizedBox(width: IronSpacing.sm),
        IconButton.filled(
          tooltip: 'Buscar profissionais',
          onPressed: _load,
          icon: const Icon(Icons.search),
        ),
      ],
    );
  }

  Widget _buildSpecialtyFilter() {
    const options = <String, String>{
      'all': 'Todos',
      'forca': 'Força',
      'cardio': 'Cardio',
      'hiit': 'HIIT',
      'mobilidade': 'Mobilidade',
    };
    return SingleChildScrollView(
      scrollDirection: Axis.horizontal,
      child: Row(
        children: options.entries.map((entry) {
          final selected = _selectedSpecialty == entry.key;
          return Padding(
            padding: const EdgeInsets.only(right: 8),
            child: ChoiceChip(
              label: Text(entry.value),
              selected: selected,
              showCheckmark: false,
              labelStyle: TextStyle(
                color: selected ? IronColors.orange : IronColors.textSecondary,
                fontWeight: selected ? FontWeight.w700 : FontWeight.w500,
              ),
              onSelected: (_) {
                setState(() => _selectedSpecialty = entry.key);
                _load();
              },
            ),
          );
        }).toList(),
      ),
    );
  }

  Widget _buildSortFilter() {
    const options = <String, String>{
      'relevance': 'Relevância',
      'rating': 'Melhor avaliados',
      'price_low': 'Menor preço',
      'price_high': 'Maior preço',
    };

    return SingleChildScrollView(
      scrollDirection: Axis.horizontal,
      child: Row(
        children: options.entries.map((entry) {
          final selected = _selectedSort == entry.key;
          return Padding(
            padding: const EdgeInsets.only(right: 8),
            child: ChoiceChip(
              label: Text(entry.value),
              selected: selected,
              showCheckmark: false,
              labelStyle: TextStyle(
                color: selected ? IronColors.info : IronColors.textSecondary,
                fontWeight: selected ? FontWeight.w700 : FontWeight.w500,
              ),
              onSelected: (_) {
                setState(() => _selectedSort = entry.key);
              },
            ),
          );
        }).toList(),
      ),
    );
  }

  Widget _buildProfessionalCard(Map<String, dynamic> item) {
    final name = (item['display_name'] ?? 'Profissional').toString();
    final headline = (item['headline'] ?? '').toString();
    final city = (item['city'] ?? '').toString();
    final state = (item['state'] ?? '').toString();
    final price = item['session_price_brl'];
    final rating = item['rating_avg'];
    final specialties = (item['specialties'] as List<dynamic>? ?? const [])
        .map((s) => s.toString())
        .toList();
    final serviceModes = (item['service_modes'] as List<dynamic>? ?? const [])
        .map((s) => s.toString())
        .toList();
    final serviceModeLabel = _serviceModeLabel(serviceModes);
    final primarySpecialty =
        specialties.isNotEmpty ? specialties.first : 'Treino geral';

    return Card(
      margin: const EdgeInsets.only(bottom: IronSpacing.sm),
      child: Semantics(
        button: true,
        label: 'Abrir perfil de $name no marketplace',
        child: InkWell(
          borderRadius: BorderRadius.circular(12),
          onTap: () => _openDetails(item),
          child: Padding(
            padding: const EdgeInsets.all(IronSpacing.md),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    CircleAvatar(
                      backgroundColor: IronColors.orange.withValues(alpha: 0.2),
                      child: Text(
                        name.isNotEmpty ? name[0].toUpperCase() : '?',
                        style: const TextStyle(
                          color: IronColors.orange,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            name,
                            style: const TextStyle(fontWeight: FontWeight.w700),
                          ),
                          if (headline.isNotEmpty)
                            Text(
                              headline,
                              style: const TextStyle(
                                  color: IronColors.textSecondary),
                            ),
                        ],
                      ),
                    ),
                    const Icon(Icons.chevron_right),
                  ],
                ),
                const SizedBox(height: IronSpacing.sm),
                Wrap(
                  spacing: 6,
                  runSpacing: 6,
                  children: [
                    _buildBadge(
                      icon: Icons.auto_awesome_outlined,
                      label: primarySpecialty,
                      color: IronColors.orange,
                    ),
                    if (serviceModeLabel != null)
                      _buildBadge(
                        icon: Icons.podcasts_outlined,
                        label: serviceModeLabel,
                        color: IronColors.info,
                      ),
                  ],
                ),
                const SizedBox(height: IronSpacing.sm),
                Wrap(
                  spacing: 6,
                  runSpacing: 6,
                  children: specialties
                      .skip(1)
                      .take(3)
                      .map((s) => Chip(
                            label: Text(s),
                            visualDensity: VisualDensity.compact,
                          ))
                      .toList(),
                ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    const Icon(Icons.location_on_outlined, size: 16),
                    const SizedBox(width: 4),
                    Text(
                      city.isEmpty && state.isEmpty
                          ? 'Local nao informado'
                          : city.isNotEmpty && state.isNotEmpty
                              ? '$city, $state'
                              : '$city$state',
                      style: const TextStyle(color: IronColors.textSecondary),
                    ),
                    const Spacer(),
                    if (rating is num) ...[
                      const Icon(Icons.star, size: 16, color: Colors.amber),
                      const SizedBox(width: 4),
                      Text(rating.toStringAsFixed(1)),
                    ],
                  ],
                ),
                if (price != null) ...[
                  const SizedBox(height: 4),
                  Text(
                    'A partir de ${_formatPrice(price)} / sessao',
                    style: const TextStyle(
                      color: IronColors.orange,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }

  void _openDetails(Map<String, dynamic> item) {
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      builder: (context) {
        final name = (item['display_name'] ?? 'Profissional').toString();
        final headline = (item['headline'] ?? '').toString();
        final bio = (item['bio'] ?? '').toString();
        final contact = (item['contact_url'] ?? '').toString();
        final modes = (item['service_modes'] as List<dynamic>? ?? const [])
            .map((m) => m.toString())
            .join(', ');

        return SafeArea(
          child: Padding(
            padding: const EdgeInsets.all(IronSpacing.lg),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(name, style: Theme.of(context).textTheme.titleLarge),
                if (headline.isNotEmpty) ...[
                  const SizedBox(height: 6),
                  Text(headline),
                ],
                if (bio.isNotEmpty) ...[
                  const SizedBox(height: 12),
                  Text(bio),
                ],
                if (modes.isNotEmpty) ...[
                  const SizedBox(height: 12),
                  Text('Modalidades: $modes'),
                ],
                if (contact.isNotEmpty) ...[
                  const SizedBox(height: 12),
                  SelectableText('Contato: $contact'),
                  const SizedBox(height: 8),
                  ElevatedButton.icon(
                    onPressed: () => _openContactUrl(contact),
                    icon: Icon(
                      _isWhatsAppUrl(contact)
                          ? Icons.chat_bubble_outline
                          : Icons.open_in_new,
                    ),
                    label: Text(
                      _isWhatsAppUrl(contact) ? 'Abrir WhatsApp' : 'Abrir site',
                    ),
                  ),
                ],
              ],
            ),
          ),
        );
      },
    );
  }

  Future<void> _load() async {
    if (widget.loadOverride != null) {
      setState(() {
        _isLoading = true;
        _error = null;
      });
      try {
        final data = await widget.loadOverride!.call();
        if (!mounted) return;
        setState(() {
          _professionals = data;
          _isLoading = false;
        });
      } catch (e) {
        if (!mounted) return;
        setState(() {
          _isLoading = false;
          _error = 'Falha de conexão: $e';
        });
      }
      return;
    }

    setState(() {
      _isLoading = true;
      _error = null;
    });

    final session = ref.read(authSessionProvider);
    final token = session?.tokens.accessToken.trim() ?? '';
    final baseUrl = AppEnv.apiBaseUrl.trim();

    if (token.isEmpty || baseUrl.isEmpty) {
      setState(() {
        _isLoading = false;
        _error = 'Faça login para acessar o marketplace.';
      });
      return;
    }

    final params = <String, String>{'limit': '50'};
    final query = _searchController.text.trim();
    if (query.isNotEmpty) {
      params['q'] = query;
    }
    if (_selectedSpecialty != 'all') {
      params['specialty'] = _selectedSpecialty;
    }

    final uri = _buildUri(baseUrl, '/marketplace/professionals', params);
    try {
      final response = await http.get(
        uri,
        headers: {
          'Authorization': 'Bearer $token',
          'Content-Type': 'application/json',
        },
      );

      if (response.statusCode != 200) {
        if (!mounted) return;
        setState(() {
          _isLoading = false;
          _error =
              'Erro ao carregar profissionais (HTTP ${response.statusCode}).';
        });
        return;
      }

      final decoded = jsonDecode(response.body);
      final data = _extractList(decoded);
      if (!mounted) return;
      setState(() {
        _professionals = data;
        _isLoading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isLoading = false;
        _error = 'Falha de conexão: $e';
      });
    }
  }

  Uri _buildUri(String baseUrl, String path, [Map<String, String>? params]) {
    var normalized = baseUrl;
    if (normalized.endsWith('/')) {
      normalized = normalized.substring(0, normalized.length - 1);
    }
    final fullPath = normalized.endsWith('/api/v1')
        ? '$normalized$path'
        : '$normalized/api/v1$path';
    return Uri.parse(fullPath).replace(queryParameters: params);
  }

  List<Map<String, dynamic>> _extractList(dynamic decoded) {
    if (decoded is Map<String, dynamic>) {
      final wrapped = decoded['data'];
      if (wrapped is List) {
        return wrapped
            .whereType<Map>()
            .map((e) => e.cast<String, dynamic>())
            .toList();
      }
    }
    if (decoded is List) {
      return decoded
          .whereType<Map>()
          .map((e) => e.cast<String, dynamic>())
          .toList();
    }
    return const [];
  }

  String _formatPrice(dynamic rawPrice) {
    if (rawPrice == null) return 'R\$ 0,00';
    final asNum = rawPrice is num
        ? rawPrice.toDouble()
        : double.tryParse(rawPrice.toString());
    final amount = asNum ?? 0;
    final formatter = NumberFormat.currency(
      locale: 'pt_BR',
      symbol: 'R\$',
      decimalDigits: 2,
    );
    return formatter.format(amount);
  }

  List<Map<String, dynamic>> get _sortedProfessionals {
    final list = List<Map<String, dynamic>>.from(_professionals);

    switch (_selectedSort) {
      case 'rating':
        list.sort((a, b) =>
            _toNum(b['rating_avg']).compareTo(_toNum(a['rating_avg'])));
        break;
      case 'price_low':
        list.sort((a, b) => _toNum(a['session_price_brl'])
            .compareTo(_toNum(b['session_price_brl'])));
        break;
      case 'price_high':
        list.sort((a, b) => _toNum(b['session_price_brl'])
            .compareTo(_toNum(a['session_price_brl'])));
        break;
      default:
        break;
    }

    return list;
  }

  double _toNum(dynamic value) {
    if (value is num) return value.toDouble();
    return double.tryParse(value?.toString() ?? '') ?? 0.0;
  }

  String? _serviceModeLabel(List<String> modes) {
    final set = modes.map((m) => m.toLowerCase()).toSet();
    if (set.contains('online') && set.contains('in_person')) {
      return 'Online e presencial';
    }
    if (set.contains('online')) return 'Atendimento online';
    if (set.contains('in_person')) return 'Atendimento presencial';
    return null;
  }

  bool _isWhatsAppUrl(String url) {
    final parsed = Uri.tryParse(url);
    if (parsed == null) return false;
    final host = parsed.host.toLowerCase();
    return host.contains('wa.me') || host.contains('whatsapp');
  }

  Future<void> _openContactUrl(String rawUrl) async {
    Uri? uri = Uri.tryParse(rawUrl.trim());
    if (uri == null) {
      _showLaunchError();
      return;
    }
    if (uri.scheme.isEmpty) {
      uri = Uri.tryParse('https://${rawUrl.trim()}');
      if (uri == null) {
        _showLaunchError();
        return;
      }
    }

    final opened = await launchUrl(uri, mode: LaunchMode.externalApplication);
    if (!opened && mounted) {
      _showLaunchError();
    }
  }

  void _showLaunchError() {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(
        content: Text('Não foi possível abrir o contato. Verifique a URL.'),
      ),
    );
  }

  Widget _buildBadge({
    required IconData icon,
    required String label,
    required Color color,
  }) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(999),
        border: Border.all(color: color.withValues(alpha: 0.35)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 14, color: color),
          const SizedBox(width: 4),
          Text(
            label,
            style: TextStyle(
              color: color,
              fontSize: 12,
              fontWeight: FontWeight.w600,
            ),
          ),
        ],
      ),
    );
  }
}

class _MarketplaceFilterHeaderDelegate extends SliverPersistentHeaderDelegate {
  _MarketplaceFilterHeaderDelegate({
    required this.child,
    required this.height,
  });

  final Widget child;
  final double height;

  @override
  double get minExtent => height;

  @override
  double get maxExtent => height;

  @override
  Widget build(
    BuildContext context,
    double shrinkOffset,
    bool overlapsContent,
  ) {
    return DecoratedBox(
      decoration: const BoxDecoration(
        border: Border(
          bottom: BorderSide(color: IronColors.border),
        ),
      ),
      child: child,
    );
  }

  @override
  bool shouldRebuild(covariant _MarketplaceFilterHeaderDelegate oldDelegate) {
    return oldDelegate.height != height || oldDelegate.child != child;
  }
}
