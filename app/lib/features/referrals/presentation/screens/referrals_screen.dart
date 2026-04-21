import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:http/http.dart' as http;

import '../../../../core/config/app_env.dart';
import '../../../../core/constants/app_constants.dart';
import '../../../../core/i18n/app_i18n.dart';
import '../../../../core/widgets/async_state_views.dart';
import '../../../../shared/di/providers.dart';

class ReferralsScreen extends ConsumerStatefulWidget {
  const ReferralsScreen({super.key});

  @override
  ConsumerState<ReferralsScreen> createState() => _ReferralsScreenState();
}

class _ReferralsScreenState extends ConsumerState<ReferralsScreen> {
  final TextEditingController _codeController = TextEditingController();

  bool _isLoading = true;
  bool _isRedeeming = false;
  String? _error;
  String _referralCode = '';
  int _completedReferrals = 0;
  int _totalRewardDays = 0;
  int _rewardDaysPerReferral = 7;

  @override
  void initState() {
    super.initState();
    _loadDashboard();
  }

  @override
  void dispose() {
    _codeController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final i18n = AppI18n.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(i18n.t('referrals_title'))),
      body: RefreshIndicator(
        onRefresh: _loadDashboard,
        child: _buildBody(),
      ),
    );
  }

  Widget _buildBody() {
    if (_isLoading) {
      return ListView(
        children: const [
          AsyncLoadingView(
            topSpacing: 180,
            message: 'Carregando programa de indicações...',
          ),
        ],
      );
    }

    return ListView(
      padding: const EdgeInsets.all(IronSpacing.md),
      children: [
        if (_error != null) ...[
          AsyncErrorView(
            message: _error!,
            compact: true,
            onRetry: _loadDashboard,
          ),
          const SizedBox(height: IronSpacing.md),
        ],
        _buildMyCodeCard(context),
        const SizedBox(height: IronSpacing.md),
        _buildStatsCard(context),
        const SizedBox(height: IronSpacing.md),
        _buildRedeemCard(context),
      ],
    );
  }

  Widget _buildMyCodeCard(BuildContext context) {
    final i18n = AppI18n.of(context);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(IronSpacing.md),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(i18n.t('referrals_my_code'),
                style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 8),
            SelectableText(
              _referralCode.isEmpty ? '-' : _referralCode,
              style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                    color: IronColors.orange,
                    fontWeight: FontWeight.bold,
                  ),
            ),
            const SizedBox(height: 8),
            Text(
              'Cada amigo que usar seu código rende +$_rewardDaysPerReferral dias de Premium para vocês dois.',
              style: Theme.of(context).textTheme.bodySmall?.copyWith(
                    color: IronColors.textSecondary,
                  ),
            ),
            const SizedBox(height: IronSpacing.md),
            OutlinedButton.icon(
              onPressed: _referralCode.isEmpty ? null : _copyCode,
              icon: const Icon(Icons.copy_outlined),
              label: Text(i18n.t('referrals_copy_code')),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildStatsCard(BuildContext context) {
    final i18n = AppI18n.of(context);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(IronSpacing.md),
        child: Row(
          children: [
            Expanded(
              child: _StatItem(
                label: i18n.t('referrals_stats_referrals'),
                value: '$_completedReferrals',
              ),
            ),
            Expanded(
              child: _StatItem(
                label: i18n.t('referrals_stats_days'),
                value: '$_totalRewardDays',
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildRedeemCard(BuildContext context) {
    final i18n = AppI18n.of(context);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(IronSpacing.md),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(i18n.t('referrals_redeem_title'),
                style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 8),
            TextField(
              controller: _codeController,
              textCapitalization: TextCapitalization.characters,
              decoration: InputDecoration(
                labelText: i18n.t('referrals_redeem_label'),
                hintText: i18n.t('referrals_redeem_hint'),
              ),
            ),
            const SizedBox(height: IronSpacing.md),
            ElevatedButton.icon(
              onPressed: _isRedeeming ? null : _redeemCode,
              icon: _isRedeeming
                  ? const SizedBox(
                      width: 16,
                      height: 16,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.redeem_outlined),
              label: Text(
                _isRedeeming
                    ? i18n.t('referrals_redeeming_button')
                    : i18n.t('referrals_redeem_button'),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Future<void> _loadDashboard() async {
    setState(() {
      _isLoading = true;
      _error = null;
    });

    final uri = _buildApiUri('/referrals/me');
    final headers = _authHeaders();
    if (headers == null || uri == null) {
      final i18n = AppI18n.of(context);
      setState(() {
        _isLoading = false;
        _error = i18n.t('referrals_login_required');
      });
      return;
    }

    try {
      final response = await http.get(uri, headers: headers);
      if (response.statusCode != 200) {
        final i18n = AppI18n.of(context);
        if (!mounted) return;
        setState(() {
          _isLoading = false;
          _error = i18n.t('referrals_load_failed');
        });
        return;
      }

      final body = jsonDecode(response.body);
      final data = _extractMap(body);

      if (!mounted) return;
      setState(() {
        _referralCode = (data['referral_code'] ?? '').toString();
        _completedReferrals = _toInt(data['completed_referrals']);
        _totalRewardDays = _toInt(data['total_reward_days']);
        _rewardDaysPerReferral = _toInt(
          data['reward_days_per_referral'],
          fallback: 7,
        );
        _isLoading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isLoading = false;
        _error = 'Erro de conexão: $e';
      });
    }
  }

  Future<void> _redeemCode() async {
    final code = _codeController.text.trim().toUpperCase();
    if (code.isEmpty) return;

    final uri = _buildApiUri('/referrals/redeem');
    final headers = _authHeaders();
    if (headers == null || uri == null) {
      final i18n = AppI18n.of(context);
      _showSnack(i18n.t('referrals_login_to_redeem'));
      return;
    }

    setState(() => _isRedeeming = true);
    try {
      final response = await http.post(
        uri,
        headers: headers,
        body: jsonEncode({'code': code}),
      );

      if (!mounted) return;
      setState(() => _isRedeeming = false);

      if (response.statusCode == 200) {
        final i18n = AppI18n.of(context);
        _codeController.clear();
        _showSnack(i18n.t('referrals_redeem_success'));
        await _loadDashboard();
        return;
      }

      final body = jsonDecode(response.body);
      final message = _extractError(body);
      _showSnack(message);
    } catch (e) {
      if (!mounted) return;
      setState(() => _isRedeeming = false);
      _showSnack('Erro ao resgatar: $e');
    }
  }

  void _copyCode() async {
    if (_referralCode.isEmpty) return;
    await Clipboard.setData(ClipboardData(text: _referralCode));
    if (!mounted) return;
    final i18n = AppI18n.of(context);
    _showSnack(i18n.t('referrals_copy_success'));
  }

  void _showSnack(String message) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(message)),
    );
  }

  Uri? _buildApiUri(String path) {
    final baseUrl = AppEnv.apiBaseUrl.trim();
    if (baseUrl.isEmpty) return null;

    var normalized = baseUrl;
    if (normalized.endsWith('/')) {
      normalized = normalized.substring(0, normalized.length - 1);
    }
    if (normalized.endsWith('/api/v1')) {
      return Uri.parse('$normalized$path');
    }
    return Uri.parse('$normalized/api/v1$path');
  }

  Map<String, String>? _authHeaders() {
    final session = ref.read(authSessionProvider);
    final token = session?.tokens.accessToken.trim() ?? '';
    if (token.isEmpty) return null;
    return {
      'Authorization': 'Bearer $token',
      'Content-Type': 'application/json',
    };
  }

  Map<String, dynamic> _extractMap(dynamic body) {
    if (body is Map<String, dynamic>) {
      final wrapped = body['data'];
      if (wrapped is Map<String, dynamic>) return wrapped;
      return body;
    }
    return {};
  }

  String _extractError(dynamic body) {
    if (body is Map<String, dynamic>) {
      final detail = body['detail'];
      if (detail is String && detail.isNotEmpty) return detail;
      final message = body['message'];
      if (message is String && message.isNotEmpty) return message;
    }
    return 'Não foi possível concluir o resgate.';
  }

  int _toInt(dynamic value, {int fallback = 0}) {
    if (value is int) return value;
    if (value is num) return value.toInt();
    if (value is String) return int.tryParse(value) ?? fallback;
    return fallback;
  }
}

class _StatItem extends StatelessWidget {
  final String label;
  final String value;

  const _StatItem({
    required this.label,
    required this.value,
  });

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Text(
          value,
          style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                color: IronColors.orange,
                fontWeight: FontWeight.bold,
              ),
        ),
        const SizedBox(height: 4),
        Text(
          label,
          style: Theme.of(context).textTheme.bodySmall,
        ),
      ],
    );
  }
}
