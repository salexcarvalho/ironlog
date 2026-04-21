import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:http/http.dart' as http;

import '../../../../core/config/app_env.dart';
import '../../../../core/constants/app_constants.dart';
import '../../../../shared/di/providers.dart';

class ConsultationChatScreen extends ConsumerStatefulWidget {
  const ConsultationChatScreen({
    required this.consultationId,
    super.key,
  });

  final String consultationId;

  @override
  ConsumerState<ConsultationChatScreen> createState() =>
      _ConsultationChatScreenState();
}

class _ConsultationChatScreenState
    extends ConsumerState<ConsultationChatScreen> {
  final TextEditingController _messageController = TextEditingController();
  bool _isLoading = true;
  bool _isSending = false;
  String? _error;
  Map<String, dynamic>? _consultation;
  List<Map<String, dynamic>> _messages = const [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _messageController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final topic = (_consultation?['topic'] ?? 'Consultoria').toString();
    final professionalName =
        ((_consultation?['professional_profile'] as Map?)?['display_name'] ??
                'Profissional')
            .toString();

    return Scaffold(
      appBar: AppBar(
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(topic),
            Text(
              professionalName,
              style: Theme.of(context).textTheme.bodySmall?.copyWith(
                    color: IronColors.textSecondary,
                  ),
            ),
          ],
        ),
        actions: [
          IconButton(
            tooltip: 'Criar chamada',
            icon: const Icon(Icons.video_call_outlined),
            onPressed: _createVideoCall,
          ),
        ],
      ),
      body: Column(
        children: [
          Expanded(child: _buildBody()),
          _buildComposer(),
        ],
      ),
    );
  }

  Widget _buildBody() {
    if (_isLoading) {
      return const Center(child: CircularProgressIndicator());
    }
    if (_error != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(IronSpacing.md),
          child: Text(_error!, style: const TextStyle(color: IronColors.error)),
        ),
      );
    }
    if (_messages.isEmpty) {
      return const Center(
        child: Text('Nenhuma mensagem ainda. Envie a primeira.'),
      );
    }
    final myUserId = ref.read(authSessionProvider)?.user.id;

    return ListView.builder(
      padding: const EdgeInsets.all(IronSpacing.md),
      itemCount: _messages.length,
      itemBuilder: (context, index) {
        final item = _messages[index];
        final sender = (item['sender'] as Map?)?.cast<String, dynamic>();
        final senderName = (sender?['name'] ?? 'Usuário').toString();
        final content = (item['content'] ?? '').toString();
        final createdAt = (item['created_at'] ?? '').toString();
        final isMine = myUserId != null && item['sender_user_id'] == myUserId;

        return Align(
          alignment: isMine ? Alignment.centerRight : Alignment.centerLeft,
          child: Container(
            margin: const EdgeInsets.only(bottom: 8),
            constraints: const BoxConstraints(maxWidth: 320),
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(
              color: isMine
                  ? IronColors.orange.withValues(alpha: 0.15)
                  : IronColors.surfaceCard,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: IronColors.border),
            ),
            child: Column(
              crossAxisAlignment:
                  isMine ? CrossAxisAlignment.end : CrossAxisAlignment.start,
              children: [
                Text(
                  senderName,
                  style: const TextStyle(
                    fontSize: 11,
                    color: IronColors.textSecondary,
                  ),
                ),
                const SizedBox(height: 4),
                Text(content),
                const SizedBox(height: 4),
                Text(
                  createdAt,
                  style: const TextStyle(
                    fontSize: 10,
                    color: IronColors.textSecondary,
                  ),
                ),
              ],
            ),
          ),
        );
      },
    );
  }

  Widget _buildComposer() {
    return Container(
      padding: const EdgeInsets.all(IronSpacing.sm),
      decoration: const BoxDecoration(
        border: Border(top: BorderSide(color: IronColors.border)),
      ),
      child: Row(
        children: [
          Expanded(
            child: TextField(
              controller: _messageController,
              maxLines: null,
              decoration: const InputDecoration(
                hintText: 'Digite sua mensagem...',
              ),
              onSubmitted: (_) => _sendMessage(),
            ),
          ),
          const SizedBox(width: 8),
          IconButton.filled(
            onPressed: _isSending ? null : _sendMessage,
            icon: _isSending
                ? const SizedBox(
                    width: 16,
                    height: 16,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : const Icon(Icons.send),
          ),
        ],
      ),
    );
  }

  Future<void> _createVideoCall() async {
    final token =
        ref.read(authSessionProvider)?.tokens.accessToken.trim() ?? '';
    final baseUrl = AppEnv.apiBaseUrl.trim();
    if (token.isEmpty || baseUrl.isEmpty) return;

    try {
      final uri = _buildUri(
          baseUrl, '/consultations/${widget.consultationId}/video-call');
      final response = await http.post(
        uri,
        headers: {
          'Authorization': 'Bearer $token',
          'Content-Type': 'application/json',
        },
      );
      if (!mounted) return;
      if (response.statusCode != 200) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
              content: Text(
                  'Falha ao gerar chamada (HTTP ${response.statusCode}).')),
        );
        return;
      }
      final data = _extractData(jsonDecode(response.body)) ?? {};
      final joinUrl = (data['join_url'] ?? '').toString();
      await showDialog<void>(
        context: context,
        builder: (context) => AlertDialog(
          title: const Text('Chamada criada'),
          content: SelectableText(joinUrl),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(context).pop(),
              child: const Text('Fechar'),
            ),
          ],
        ),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Erro ao criar chamada: $e')),
      );
    }
  }

  Future<void> _sendMessage() async {
    final message = _messageController.text.trim();
    if (message.isEmpty) return;
    setState(() => _isSending = true);

    final token =
        ref.read(authSessionProvider)?.tokens.accessToken.trim() ?? '';
    final baseUrl = AppEnv.apiBaseUrl.trim();
    if (token.isEmpty || baseUrl.isEmpty) {
      setState(() => _isSending = false);
      return;
    }

    try {
      final uri = _buildUri(
          baseUrl, '/consultations/${widget.consultationId}/messages');
      final response = await http.post(
        uri,
        headers: {
          'Authorization': 'Bearer $token',
          'Content-Type': 'application/json',
        },
        body: jsonEncode({'content': message}),
      );
      if (!mounted) return;
      setState(() => _isSending = false);
      if (response.statusCode != 200) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
              content: Text('Falha ao enviar (HTTP ${response.statusCode}).')),
        );
        return;
      }
      _messageController.clear();
      await _loadMessagesOnly();
    } catch (e) {
      if (!mounted) return;
      setState(() => _isSending = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Erro ao enviar mensagem: $e')),
      );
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
        _error = 'Sessão inválida.';
      });
      return;
    }

    try {
      final detailUri =
          _buildUri(baseUrl, '/consultations/${widget.consultationId}');
      final messagesUri = _buildUri(
          baseUrl, '/consultations/${widget.consultationId}/messages');
      final responses = await Future.wait([
        http.get(detailUri, headers: _headers(token)),
        http.get(messagesUri, headers: _headers(token)),
      ]);

      if (!mounted) return;
      if (responses[0].statusCode != 200 || responses[1].statusCode != 200) {
        setState(() {
          _isLoading = false;
          _error = 'Não foi possível carregar a consultoria.';
        });
        return;
      }

      final consultation = _extractData(jsonDecode(responses[0].body));
      final messages = _extractList(jsonDecode(responses[1].body));
      setState(() {
        _consultation = consultation;
        _messages = messages;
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

  Future<void> _loadMessagesOnly() async {
    final token =
        ref.read(authSessionProvider)?.tokens.accessToken.trim() ?? '';
    final baseUrl = AppEnv.apiBaseUrl.trim();
    if (token.isEmpty || baseUrl.isEmpty) {
      return;
    }
    try {
      final uri = _buildUri(
          baseUrl, '/consultations/${widget.consultationId}/messages');
      final response = await http.get(uri, headers: _headers(token));
      if (response.statusCode != 200 || !mounted) return;
      setState(() => _messages = _extractList(jsonDecode(response.body)));
    } catch (_) {}
  }

  Map<String, String> _headers(String token) {
    return {
      'Authorization': 'Bearer $token',
      'Content-Type': 'application/json',
    };
  }

  Uri _buildUri(String baseUrl, String path) {
    var normalized = baseUrl;
    if (normalized.endsWith('/')) {
      normalized = normalized.substring(0, normalized.length - 1);
    }
    final fullPath = normalized.endsWith('/api/v1')
        ? '$normalized$path'
        : '$normalized/api/v1$path';
    return Uri.parse(fullPath);
  }

  Map<String, dynamic>? _extractData(dynamic decoded) {
    if (decoded is Map<String, dynamic> && decoded['data'] is Map) {
      return (decoded['data'] as Map).cast<String, dynamic>();
    }
    return null;
  }

  List<Map<String, dynamic>> _extractList(dynamic decoded) {
    if (decoded is Map<String, dynamic> && decoded['data'] is List) {
      return (decoded['data'] as List)
          .whereType<Map>()
          .map((e) => e.cast<String, dynamic>())
          .toList();
    }
    return const [];
  }
}
