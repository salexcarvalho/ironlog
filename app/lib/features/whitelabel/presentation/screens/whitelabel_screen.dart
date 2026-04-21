import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:http/http.dart' as http;

import '../../../../core/config/app_env.dart';
import '../../../../core/constants/app_constants.dart';
import '../../../../core/utils/input_formatters.dart';
import '../../../../core/widgets/async_state_views.dart';
import '../../../../shared/di/providers.dart';

class WhiteLabelScreen extends ConsumerStatefulWidget {
  const WhiteLabelScreen({
    this.skipInitialLoad = false,
    this.loadConfigOverride,
    this.saveConfigOverride,
    super.key,
  });

  final bool skipInitialLoad;
  final Future<Map<String, dynamic>?> Function()? loadConfigOverride;
  final Future<int> Function(Map<String, dynamic> payload)? saveConfigOverride;

  @override
  ConsumerState<WhiteLabelScreen> createState() => _WhiteLabelScreenState();
}

class _WhiteLabelScreenState extends ConsumerState<WhiteLabelScreen> {
  final _gymNameController = TextEditingController();
  final _gymSlugController = TextEditingController();
  final _appNameController = TextEditingController();
  final _primaryColorController = TextEditingController(text: '#FF6B35');
  final _secondaryColorController = TextEditingController(text: '#0B1220');
  final _logoUrlController = TextEditingController();
  final _supportUrlController = TextEditingController();
  final _onboardingMessageController = TextEditingController();

  bool _isLoading = true;
  bool _isSaving = false;
  bool _isActive = true;
  int _currentStep = 0;
  String? _error;

  @override
  void initState() {
    super.initState();
    if (widget.skipInitialLoad) {
      _isLoading = false;
      return;
    }
    _load();
  }

  @override
  void dispose() {
    _gymNameController.dispose();
    _gymSlugController.dispose();
    _appNameController.dispose();
    _primaryColorController.dispose();
    _secondaryColorController.dispose();
    _logoUrlController.dispose();
    _supportUrlController.dispose();
    _onboardingMessageController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('White-label Studio')),
      body: _isLoading
          ? const AsyncLoadingView(
              topSpacing: 120,
              message: 'Carregando configuração de marca...',
            )
          : _error != null && !_hasLoadedConfiguration
              ? Padding(
                  padding: const EdgeInsets.all(IronSpacing.md),
                  child: AsyncErrorView(
                    message: _error!,
                    onRetry: _load,
                  ),
                )
              : SingleChildScrollView(
                  padding: const EdgeInsets.all(IronSpacing.md),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      if (_error != null) ...[
                        AsyncErrorView(
                          message: _error!,
                          onRetry: _load,
                          compact: true,
                        ),
                        const SizedBox(height: IronSpacing.sm),
                      ],
                      _buildStepHeader(context),
                      const SizedBox(height: IronSpacing.md),
                      _buildPreviewCard(),
                      const SizedBox(height: IronSpacing.md),
                      _buildCurrentStepContent(),
                      const SizedBox(height: IronSpacing.md),
                      _buildStepActions(),
                    ],
                  ),
                ),
    );
  }

  Widget _buildStepHeader(BuildContext context) {
    const stepTitles = [
      'Identidade',
      'Visual e Links',
      'Onboarding e Publicação',
    ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Etapa ${_currentStep + 1} de ${stepTitles.length}',
          style: Theme.of(context).textTheme.bodySmall?.copyWith(
                color: IronColors.textSecondary,
              ),
        ),
        const SizedBox(height: IronSpacing.xs),
        Text(
          stepTitles[_currentStep],
          style: Theme.of(context).textTheme.titleMedium?.copyWith(
                fontWeight: FontWeight.w700,
              ),
        ),
        const SizedBox(height: IronSpacing.sm),
        Row(
          children: List.generate(stepTitles.length, (index) {
            final active = index == _currentStep;
            final done = index < _currentStep;
            return Expanded(
              child: Container(
                margin: EdgeInsets.only(
                  right: index == stepTitles.length - 1 ? 0 : 6,
                ),
                height: 6,
                decoration: BoxDecoration(
                  color: done || active
                      ? IronColors.orange
                      : IronColors.border.withValues(alpha: 0.7),
                  borderRadius: BorderRadius.circular(999),
                ),
              ),
            );
          }),
        ),
      ],
    );
  }

  Widget _buildCurrentStepContent() {
    switch (_currentStep) {
      case 0:
        return Column(
          children: [
            TextField(
              controller: _gymNameController,
              onChanged: (_) => setState(() {}),
              decoration: const InputDecoration(labelText: 'Nome da academia'),
            ),
            const SizedBox(height: 10),
            TextField(
              controller: _gymSlugController,
              onChanged: (_) => setState(() {}),
              inputFormatters: [
                LengthLimitingTextInputFormatter(40),
                FilteringTextInputFormatter.allow(RegExp(r'[a-z0-9-]')),
                LowerCaseTextFormatter(),
              ],
              decoration: const InputDecoration(
                labelText: 'Slug',
                hintText: 'ex.: academia-titan',
              ),
            ),
            const SizedBox(height: 10),
            TextField(
              controller: _appNameController,
              onChanged: (_) => setState(() {}),
              decoration:
                  const InputDecoration(labelText: 'Nome do app (marca)'),
            ),
          ],
        );
      case 1:
        return Column(
          children: [
            Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _primaryColorController,
                    onChanged: (_) => setState(() {}),
                    inputFormatters: [
                      LengthLimitingTextInputFormatter(7),
                      FilteringTextInputFormatter.allow(
                        RegExp(r'[0-9A-Fa-f#]'),
                      ),
                    ],
                    decoration:
                        const InputDecoration(labelText: 'Cor primária'),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: TextField(
                    controller: _secondaryColorController,
                    onChanged: (_) => setState(() {}),
                    inputFormatters: [
                      LengthLimitingTextInputFormatter(7),
                      FilteringTextInputFormatter.allow(
                        RegExp(r'[0-9A-Fa-f#]'),
                      ),
                    ],
                    decoration:
                        const InputDecoration(labelText: 'Cor secundária'),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
            TextField(
              controller: _logoUrlController,
              decoration: const InputDecoration(
                labelText: 'URL do logo',
                hintText: 'https://cdn.exemplo.com/logo.png',
              ),
            ),
            const SizedBox(height: 10),
            TextField(
              controller: _supportUrlController,
              decoration: const InputDecoration(
                labelText: 'URL de suporte',
                hintText: 'https://wa.me/...',
              ),
            ),
          ],
        );
      default:
        return Column(
          children: [
            TextField(
              controller: _onboardingMessageController,
              maxLines: 3,
              decoration:
                  const InputDecoration(labelText: 'Mensagem de onboarding'),
            ),
            const SizedBox(height: 8),
            SwitchListTile(
              value: _isActive,
              onChanged: (value) => setState(() => _isActive = value),
              title: const Text('Configuração ativa'),
              contentPadding: EdgeInsets.zero,
            ),
          ],
        );
    }
  }

  Widget _buildStepActions() {
    final isLastStep = _currentStep == 2;
    return Row(
      children: [
        if (_currentStep > 0)
          Expanded(
            child: OutlinedButton(
              onPressed: _isSaving
                  ? null
                  : () => setState(() => _currentStep = _currentStep - 1),
              child: const Text('Voltar'),
            ),
          ),
        if (_currentStep > 0) const SizedBox(width: IronSpacing.sm),
        Expanded(
          child: ElevatedButton.icon(
            onPressed: _isSaving
                ? null
                : isLastStep
                    ? _save
                    : _goToNextStep,
            icon: _isSaving
                ? const SizedBox(
                    width: 16,
                    height: 16,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : Icon(isLastStep ? Icons.save_outlined : Icons.arrow_forward),
            label: Text(
              _isSaving
                  ? 'Salvando...'
                  : isLastStep
                      ? 'Salvar branding'
                      : 'Próximo',
            ),
          ),
        ),
      ],
    );
  }

  void _goToNextStep() {
    if (!_validateCurrentStep()) return;
    setState(() => _currentStep = _currentStep + 1);
  }

  bool _validateCurrentStep() {
    return _validateStep(_currentStep);
  }

  bool _validateStep(int step) {
    if (step == 0) {
      if (_gymNameController.text.trim().length < 2) {
        _showValidationError(
            'Informe um nome de academia com ao menos 2 caracteres.');
        return false;
      }
      if (_gymSlugController.text.trim().length < 2) {
        _showValidationError('Informe um slug válido.');
        return false;
      }
      if (!_isValidSlug(_gymSlugController.text.trim())) {
        _showValidationError(
          'Slug inválido. Use apenas letras minúsculas, números e hífen.',
        );
        return false;
      }
      if (_appNameController.text.trim().length < 2) {
        _showValidationError('Informe o nome da marca do app.');
        return false;
      }
    }

    if (step == 1) {
      if (!_isValidHex(_primaryColorController.text.trim())) {
        _showValidationError('A cor primária deve estar no formato #RRGGBB.');
        return false;
      }
      if (!_isValidHex(_secondaryColorController.text.trim())) {
        _showValidationError('A cor secundária deve estar no formato #RRGGBB.');
        return false;
      }
    }

    if (step == 2) {
      final supportUrl = _supportUrlController.text.trim();
      if (supportUrl.isNotEmpty &&
          !supportUrl.startsWith('http://') &&
          !supportUrl.startsWith('https://')) {
        _showValidationError(
          'URL de suporte deve começar com http:// ou https://.',
        );
        return false;
      }
    }
    return true;
  }

  bool _isValidHex(String value) {
    return RegExp(r'^#[0-9A-Fa-f]{6}$').hasMatch(value);
  }

  bool _isValidSlug(String value) {
    return RegExp(r'^[a-z0-9]+(?:-[a-z0-9]+)*$').hasMatch(value);
  }

  void _showValidationError(String message) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(message)),
    );
  }

  bool get _hasLoadedConfiguration {
    return _gymNameController.text.trim().isNotEmpty ||
        _gymSlugController.text.trim().isNotEmpty ||
        _appNameController.text.trim().isNotEmpty;
  }

  Widget _buildPreviewCard() {
    final primary =
        _parseHexColor(_primaryColorController.text.trim(), IronColors.orange);
    final secondary = _parseHexColor(
        _secondaryColorController.text.trim(), IronColors.surface);
    final appName = _appNameController.text.trim().isEmpty
        ? 'Sua Marca'
        : _appNameController.text.trim();
    final gymName = _gymNameController.text.trim().isEmpty
        ? 'Nome da Academia'
        : _gymNameController.text.trim();

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(IronSpacing.md),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          colors: [secondary, primary.withValues(alpha: 0.8)],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            appName,
            style: const TextStyle(
              color: Colors.white,
              fontSize: 20,
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 4),
          Text(
            gymName,
            style: const TextStyle(color: Colors.white70),
          ),
        ],
      ),
    );
  }

  Future<void> _load() async {
    if (widget.loadConfigOverride != null) {
      setState(() {
        _isLoading = true;
        _error = null;
      });
      try {
        final data = await widget.loadConfigOverride!.call();
        if (data != null) {
          _applyConfigData(data);
        }
        if (!mounted) return;
        setState(() => _isLoading = false);
      } catch (e) {
        if (!mounted) return;
        setState(() {
          _isLoading = false;
          _error = 'Erro de conexão: $e';
        });
      }
      return;
    }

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
      final uri = _buildUri(baseUrl, '/whitelabel/config/me');
      final response = await http.get(uri, headers: _headers(token));
      if (response.statusCode != 200) {
        if (!mounted) return;
        setState(() {
          _isLoading = false;
          _error =
              'Falha ao carregar configuração (HTTP ${response.statusCode}).';
        });
        return;
      }
      final data = _extractData(jsonDecode(response.body));
      if (data != null) _applyConfigData(data);
      if (!mounted) return;
      setState(() => _isLoading = false);
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isLoading = false;
        _error = 'Erro de conexão: $e';
      });
    }
  }

  Future<void> _save() async {
    if (!_validateStep(0) || !_validateStep(1) || !_validateStep(2)) return;

    final payload = {
      'gym_name': _gymNameController.text.trim(),
      'gym_slug': _gymSlugController.text.trim(),
      'app_name': _appNameController.text.trim(),
      'primary_color_hex': _primaryColorController.text.trim().toUpperCase(),
      'secondary_color_hex':
          _secondaryColorController.text.trim().toUpperCase(),
      'logo_url': _logoUrlController.text.trim().isEmpty
          ? null
          : _logoUrlController.text.trim(),
      'support_url': _supportUrlController.text.trim().isEmpty
          ? null
          : _supportUrlController.text.trim(),
      'onboarding_message': _onboardingMessageController.text.trim().isEmpty
          ? null
          : _onboardingMessageController.text.trim(),
      'is_active': _isActive,
    };

    if (widget.saveConfigOverride != null) {
      setState(() {
        _isSaving = true;
        _error = null;
      });
      try {
        final statusCode = await widget.saveConfigOverride!.call(payload);
        if (!mounted) return;
        setState(() => _isSaving = false);
        if (statusCode == 200) {
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(content: Text('Branding salvo com sucesso.')),
          );
        } else {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(content: Text('Erro ao salvar (HTTP $statusCode).')),
          );
        }
      } catch (e) {
        if (!mounted) return;
        setState(() => _isSaving = false);
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Erro de conexão: $e')),
        );
      }
      return;
    }

    setState(() {
      _isSaving = true;
      _error = null;
    });
    final token =
        ref.read(authSessionProvider)?.tokens.accessToken.trim() ?? '';
    final baseUrl = AppEnv.apiBaseUrl.trim();
    if (token.isEmpty || baseUrl.isEmpty) {
      setState(() {
        _isSaving = false;
        _error = 'Sessão inválida.';
      });
      return;
    }
    try {
      final uri = _buildUri(baseUrl, '/whitelabel/config/me');
      final response = await http.post(
        uri,
        headers: _headers(token),
        body: jsonEncode(payload),
      );
      if (!mounted) return;
      setState(() => _isSaving = false);
      if (response.statusCode == 200) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Branding salvo com sucesso.')),
        );
      } else {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
              content: Text('Erro ao salvar (HTTP ${response.statusCode}).')),
        );
      }
    } catch (e) {
      if (!mounted) return;
      setState(() => _isSaving = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Erro de conexão: $e')),
      );
    }
  }

  void _applyConfigData(Map<String, dynamic> data) {
    _gymNameController.text = (data['gym_name'] ?? '').toString();
    _gymSlugController.text = (data['gym_slug'] ?? '').toString();
    _appNameController.text = (data['app_name'] ?? '').toString();
    _primaryColorController.text =
        (data['primary_color_hex'] ?? '#FF6B35').toString().toUpperCase();
    _secondaryColorController.text =
        (data['secondary_color_hex'] ?? '#0B1220').toString().toUpperCase();
    _logoUrlController.text = (data['logo_url'] ?? '').toString();
    _supportUrlController.text = (data['support_url'] ?? '').toString();
    _onboardingMessageController.text =
        (data['onboarding_message'] ?? '').toString();
    _isActive = data['is_active'] == true;
  }

  Color _parseHexColor(String raw, Color fallback) {
    final value = raw.trim();
    if (!RegExp(r'^#[0-9A-Fa-f]{6}$').hasMatch(value)) {
      return fallback;
    }
    final hex = value.substring(1);
    return Color(int.parse('FF$hex', radix: 16));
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
}
