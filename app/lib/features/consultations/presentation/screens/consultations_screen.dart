import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:http/http.dart' as http;
import 'package:intl/intl.dart';

import '../../../../core/config/app_env.dart';
import '../../../../core/constants/app_constants.dart';
import '../../../../core/widgets/async_state_views.dart';
import '../../../../shared/di/providers.dart';

class ConsultationsScreen extends ConsumerStatefulWidget {
  const ConsultationsScreen({super.key});

  @override
  ConsumerState<ConsultationsScreen> createState() =>
      _ConsultationsScreenState();
}

class _ConsultationsScreenState extends ConsumerState<ConsultationsScreen> {
  bool _isLoading = true;
  String? _error;
  List<Map<String, dynamic>> _consultations = const [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Consultorias Online')),
      floatingActionButton: FloatingActionButton.extended(
        tooltip: 'Criar nova consultoria',
        onPressed: _openCreateDialog,
        icon: const Icon(Icons.add_comment_outlined),
        label: const Text('Nova consultoria'),
      ),
      body: RefreshIndicator(
        onRefresh: _load,
        child: ListView(
          padding: const EdgeInsets.all(IronSpacing.md),
          children: [
            if (_isLoading)
              const AsyncLoadingView(
                topSpacing: 160,
                message: 'Carregando consultorias...',
              )
            else if (_error != null)
              AsyncErrorView(
                message: _error!,
                onRetry: _load,
              )
            else if (_consultations.isEmpty)
              const AsyncEmptyView(
                icon: Icons.support_agent_outlined,
                title: 'Você ainda não tem consultorias.',
                subtitle:
                    'Toque em "Nova consultoria" para iniciar com um profissional.',
              )
            else
              ..._consultations.map(_buildConsultationCard),
          ],
        ),
      ),
    );
  }

  Widget _buildConsultationCard(Map<String, dynamic> item) {
    final status = (item['status'] ?? 'active').toString();
    final topic = (item['topic'] ?? 'Consultoria').toString();
    final plan = (item['plan'] ?? '').toString();
    final profile =
        (item['professional_profile'] as Map?)?.cast<String, dynamic>();
    final professionalName =
        (profile?['display_name'] ?? 'Profissional').toString();
    final createdAt = _formatDateTime((item['created_at'] ?? '').toString());
    final consultationId = item['id']?.toString() ?? '';
    final statusLabel = _statusLabel(status);
    final planLabel = _planLabel(plan);
    final ctaLabel = _statusCtaLabel(status);

    Color statusColor = IronColors.info;
    if (status == 'active') statusColor = IronColors.success;
    if (status == 'cancelled') statusColor = IronColors.error;
    if (status == 'completed') statusColor = IronColors.textSecondary;

    return Card(
      margin: const EdgeInsets.only(bottom: IronSpacing.sm),
      child: Semantics(
        button: consultationId.isNotEmpty,
        label: 'Abrir consultoria $topic com $professionalName',
        child: ListTile(
          onTap: consultationId.isEmpty
              ? null
              : () => context.push('/consultations/$consultationId'),
          leading: CircleAvatar(
            backgroundColor: IronColors.orange.withValues(alpha: 0.18),
            child: const Icon(Icons.support_agent_outlined,
                color: IronColors.orange),
          ),
          title: Text(topic),
          subtitle: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: [
              Text('$professionalName • $planLabel'),
              Text(createdAt),
              const SizedBox(height: 6),
              Wrap(
                spacing: 8,
                runSpacing: 4,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  Container(
                    padding:
                        const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                    decoration: BoxDecoration(
                      color: statusColor.withValues(alpha: 0.15),
                      borderRadius: BorderRadius.circular(999),
                    ),
                    child: Text(
                      statusLabel,
                      style: TextStyle(
                        color: statusColor,
                        fontWeight: FontWeight.w600,
                        fontSize: 12,
                      ),
                    ),
                  ),
                  if (consultationId.isNotEmpty)
                    TextButton(
                      onPressed: () =>
                          context.push('/consultations/$consultationId'),
                      style: TextButton.styleFrom(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 8,
                          vertical: 2,
                        ),
                        minimumSize: const Size(0, 28),
                        tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                        visualDensity: VisualDensity.compact,
                      ),
                      child: Text(
                        ctaLabel,
                        style: const TextStyle(fontSize: 12),
                      ),
                    ),
                ],
              ),
            ],
          ),
          isThreeLine: true,
          trailing: consultationId.isNotEmpty
              ? const Icon(Icons.chevron_right)
              : null,
        ),
      ),
    );
  }

  Future<void> _openCreateDialog() async {
    final professionals = await _fetchProfessionals();
    if (!mounted) return;

    if (professionals.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Nenhum profissional ativo encontrado.')),
      );
      return;
    }

    String selectedProfessionalId = professionals.first['id'].toString();
    final topicController = TextEditingController();
    final initialMessageController = TextEditingController();

    await showDialog<void>(
      context: context,
      builder: (context) {
        return AlertDialog(
          title: const Text('Nova consultoria'),
          content: StatefulBuilder(
            builder: (context, setDialogState) {
              return SingleChildScrollView(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    DropdownButtonFormField<String>(
                      initialValue: selectedProfessionalId,
                      decoration:
                          const InputDecoration(labelText: 'Profissional'),
                      items: professionals
                          .map(
                            (p) => DropdownMenuItem<String>(
                              value: p['id'].toString(),
                              child: Text((p['display_name'] ?? 'Profissional')
                                  .toString()),
                            ),
                          )
                          .toList(),
                      onChanged: (value) {
                        if (value != null) {
                          setDialogState(() => selectedProfessionalId = value);
                        }
                      },
                    ),
                    const SizedBox(height: 12),
                    TextField(
                      controller: topicController,
                      decoration: const InputDecoration(
                        labelText: 'Objetivo',
                        hintText: 'Ex.: Melhorar cardio e HIIT',
                      ),
                    ),
                    const SizedBox(height: 12),
                    TextField(
                      controller: initialMessageController,
                      maxLines: 3,
                      decoration: const InputDecoration(
                        labelText: 'Mensagem inicial',
                      ),
                    ),
                  ],
                ),
              );
            },
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(context).pop(),
              child: const Text('Cancelar'),
            ),
            ElevatedButton(
              onPressed: () async {
                final ok = await _createConsultation(
                  professionalId: selectedProfessionalId,
                  topic: topicController.text.trim(),
                  initialMessage: initialMessageController.text.trim(),
                );
                if (!context.mounted) return;
                Navigator.of(context).pop();
                if (ok) {
                  _load();
                }
              },
              child: const Text('Criar'),
            ),
          ],
        );
      },
    );

    topicController.dispose();
    initialMessageController.dispose();
  }

  Future<List<Map<String, dynamic>>> _fetchProfessionals() async {
    final token =
        ref.read(authSessionProvider)?.tokens.accessToken.trim() ?? '';
    final baseUrl = AppEnv.apiBaseUrl.trim();
    if (token.isEmpty || baseUrl.isEmpty) {
      return const [];
    }
    try {
      final uri = _buildUri(baseUrl, '/marketplace/professionals', {
        'limit': '50',
      });
      final response = await http.get(
        uri,
        headers: {
          'Authorization': 'Bearer $token',
          'Content-Type': 'application/json',
        },
      );
      if (response.statusCode != 200) return const [];
      final decoded = jsonDecode(response.body);
      return _extractList(decoded);
    } catch (_) {
      return const [];
    }
  }

  Future<bool> _createConsultation({
    required String professionalId,
    required String topic,
    required String initialMessage,
  }) async {
    final token =
        ref.read(authSessionProvider)?.tokens.accessToken.trim() ?? '';
    final baseUrl = AppEnv.apiBaseUrl.trim();
    if (token.isEmpty || baseUrl.isEmpty) {
      return false;
    }
    try {
      final uri = _buildUri(baseUrl, '/consultations');
      final response = await http.post(
        uri,
        headers: {
          'Authorization': 'Bearer $token',
          'Content-Type': 'application/json',
        },
        body: jsonEncode({
          'professional_id': professionalId,
          'plan': 'monthly_consultation',
          if (topic.isNotEmpty) 'topic': topic,
          if (initialMessage.isNotEmpty) 'initial_message': initialMessage,
        }),
      );

      if (!mounted) return false;
      if (response.statusCode == 200) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Consultoria criada com sucesso.')),
        );
        return true;
      }
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
            content: Text(
                'Falha ao criar consultoria (HTTP ${response.statusCode}).')),
      );
      return false;
    } catch (e) {
      if (!mounted) return false;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Erro de conexão: $e')),
      );
      return false;
    }
  }

  Future<void> _load() async {
    setState(() {
      _isLoading = true;
      _error = null;
    });

    final token =
        ref.read(authSessionProvider)?.tokens.accessToken.trim() ?? '';
    final baseUrl = AppEnv.apiBaseUrl.trim();
    if (token.isEmpty || baseUrl.isEmpty) {
      setState(() {
        _isLoading = false;
        _error = 'Faça login para acessar consultorias.';
      });
      return;
    }

    try {
      final uri = _buildUri(baseUrl, '/consultations');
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
              'Falha ao carregar consultorias (HTTP ${response.statusCode}).';
        });
        return;
      }
      final decoded = jsonDecode(response.body);
      final data = _extractList(decoded);
      if (!mounted) return;
      setState(() {
        _consultations = data;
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

  Uri _buildUri(String baseUrl, String path, [Map<String, String>? query]) {
    var normalized = baseUrl;
    if (normalized.endsWith('/')) {
      normalized = normalized.substring(0, normalized.length - 1);
    }
    final fullPath = normalized.endsWith('/api/v1')
        ? '$normalized$path'
        : '$normalized/api/v1$path';
    return Uri.parse(fullPath).replace(queryParameters: query);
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

  String _statusLabel(String status) {
    switch (status) {
      case 'active':
        return 'Ativa';
      case 'completed':
        return 'Concluída';
      case 'cancelled':
        return 'Cancelada';
      default:
        return status;
    }
  }

  String _planLabel(String plan) {
    if (plan.isEmpty) return 'Plano padrão';
    if (plan == 'monthly_consultation') return 'Consultoria mensal';
    return plan.replaceAll('_', ' ');
  }

  String _statusCtaLabel(String status) {
    switch (status) {
      case 'active':
        return 'Abrir chat';
      case 'completed':
        return 'Ver histórico';
      case 'cancelled':
        return 'Detalhes';
      default:
        return 'Abrir';
    }
  }

  String _formatDateTime(String rawValue) {
    if (rawValue.trim().isEmpty) return 'Data não informada';
    final parsed = DateTime.tryParse(rawValue);
    if (parsed == null) return rawValue;
    final locale = Localizations.localeOf(context).toLanguageTag();
    return DateFormat('dd/MM/yyyy HH:mm', locale).format(parsed.toLocal());
  }
}
