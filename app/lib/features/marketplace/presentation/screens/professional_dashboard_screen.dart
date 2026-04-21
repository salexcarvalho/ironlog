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

class ProfessionalDashboardScreen extends ConsumerStatefulWidget {
  const ProfessionalDashboardScreen({
    this.skipInitialLoad = false,
    this.loadProfileOverride,
    this.saveProfileOverride,
    super.key,
  });

  final bool skipInitialLoad;
  final Future<Map<String, dynamic>?> Function()? loadProfileOverride;
  final Future<int> Function(Map<String, dynamic> payload)? saveProfileOverride;

  @override
  ConsumerState<ProfessionalDashboardScreen> createState() =>
      _ProfessionalDashboardScreenState();
}

class _ProfessionalDashboardScreenState
    extends ConsumerState<ProfessionalDashboardScreen> {
  final _displayNameController = TextEditingController();
  final _headlineController = TextEditingController();
  final _bioController = TextEditingController();
  final _specialtiesController = TextEditingController();
  final _cityController = TextEditingController();
  final _stateController = TextEditingController();
  final _yearsController = TextEditingController();
  final _priceController = TextEditingController();
  final _contactController = TextEditingController();

  bool _isLoading = true;
  bool _isSaving = false;
  bool _isActive = true;
  bool _online = true;
  bool _inPerson = false;
  int _currentStep = 0;
  String? _error;

  @override
  void initState() {
    super.initState();
    if (widget.skipInitialLoad) {
      _isLoading = false;
      return;
    }
    _loadMyProfile();
  }

  @override
  void dispose() {
    _displayNameController.dispose();
    _headlineController.dispose();
    _bioController.dispose();
    _specialtiesController.dispose();
    _cityController.dispose();
    _stateController.dispose();
    _yearsController.dispose();
    _priceController.dispose();
    _contactController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Dashboard Profissional')),
      body: _isLoading
          ? const AsyncLoadingView(
              topSpacing: 120,
              message: 'Carregando perfil profissional...',
            )
          : _error != null && !_hasLoadedProfile
              ? Padding(
                  padding: const EdgeInsets.all(IronSpacing.md),
                  child: AsyncErrorView(
                    message: _error!,
                    onRetry: _loadMyProfile,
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
                          onRetry: _loadMyProfile,
                          compact: true,
                        ),
                        const SizedBox(height: IronSpacing.md),
                      ],
                      _buildStepHeader(context),
                      const SizedBox(height: IronSpacing.md),
                      _buildCurrentStepContent(context),
                      const SizedBox(height: IronSpacing.md),
                      _buildStepActions(),
                    ],
                  ),
                ),
    );
  }

  Widget _buildStepHeader(BuildContext context) {
    const stepTitles = [
      'Perfil profissional',
      'Atendimento',
      'Publicação',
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

  Widget _buildCurrentStepContent(BuildContext context) {
    switch (_currentStep) {
      case 0:
        return Column(
          children: [
            TextField(
              controller: _displayNameController,
              decoration: const InputDecoration(
                labelText: 'Nome de exibição',
                hintText: 'Ex.: Ana Souza',
              ),
            ),
            const SizedBox(height: IronSpacing.sm),
            TextField(
              controller: _headlineController,
              decoration: const InputDecoration(
                labelText: 'Headline',
                hintText: 'Treinador(a) de força e condicionamento',
              ),
            ),
            const SizedBox(height: IronSpacing.sm),
            TextField(
              controller: _bioController,
              maxLines: 4,
              decoration: const InputDecoration(
                labelText: 'Bio',
                hintText: 'Fale sobre sua abordagem e experiência.',
              ),
            ),
            const SizedBox(height: IronSpacing.sm),
            TextField(
              controller: _specialtiesController,
              decoration: const InputDecoration(
                labelText: 'Especialidades',
                hintText: 'força, cardio, hiit, mobilidade',
              ),
            ),
          ],
        );
      case 1:
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Modos de atendimento',
              style: Theme.of(context).textTheme.titleSmall,
            ),
            CheckboxListTile(
              value: _online,
              onChanged: (value) => setState(() => _online = value ?? false),
              title: const Text('Online'),
              contentPadding: EdgeInsets.zero,
            ),
            CheckboxListTile(
              value: _inPerson,
              onChanged: (value) => setState(() => _inPerson = value ?? false),
              title: const Text('Presencial'),
              contentPadding: EdgeInsets.zero,
            ),
            const SizedBox(height: IronSpacing.sm),
            Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _cityController,
                    decoration: const InputDecoration(labelText: 'Cidade'),
                  ),
                ),
                const SizedBox(width: IronSpacing.sm),
                Expanded(
                  child: TextField(
                    controller: _stateController,
                    textCapitalization: TextCapitalization.characters,
                    inputFormatters: [
                      FilteringTextInputFormatter.allow(RegExp(r'[A-Za-z]')),
                      LengthLimitingTextInputFormatter(2),
                      UpperCaseTextFormatter(),
                    ],
                    decoration: const InputDecoration(labelText: 'Estado'),
                  ),
                ),
              ],
            ),
            const SizedBox(height: IronSpacing.sm),
            Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _yearsController,
                    keyboardType: TextInputType.number,
                    inputFormatters: [
                      FilteringTextInputFormatter.digitsOnly,
                      LengthLimitingTextInputFormatter(2),
                    ],
                    decoration: const InputDecoration(
                      labelText: 'Anos de experiência',
                    ),
                  ),
                ),
                const SizedBox(width: IronSpacing.sm),
                Expanded(
                  child: TextField(
                    controller: _priceController,
                    keyboardType:
                        const TextInputType.numberWithOptions(decimal: true),
                    inputFormatters: [
                      FilteringTextInputFormatter.allow(RegExp(r'[0-9.,]')),
                      LengthLimitingTextInputFormatter(10),
                    ],
                    decoration: const InputDecoration(
                      labelText: 'Preço por sessão (R\$)',
                    ),
                  ),
                ),
              ],
            ),
          ],
        );
      default:
        return Column(
          children: [
            TextField(
              controller: _contactController,
              decoration: const InputDecoration(
                labelText: 'Contato (URL)',
                hintText: 'https://wa.me/5511...',
              ),
            ),
            const SizedBox(height: IronSpacing.sm),
            SwitchListTile(
              value: _isActive,
              onChanged: (value) => setState(() => _isActive = value),
              title: const Text('Perfil ativo no marketplace'),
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
                      ? 'Salvar perfil'
                      : 'Próximo',
            ),
          ),
        ),
      ],
    );
  }

  void _goToNextStep() {
    if (!_validateStep(_currentStep)) return;
    setState(() => _currentStep = _currentStep + 1);
  }

  bool _validateStep(int step) {
    if (step == 0) {
      if (_displayNameController.text.trim().length < 2) {
        _showValidationError(
            'Informe pelo menos 2 caracteres no nome de exibição.');
        return false;
      }
    }

    if (step == 1) {
      if (!_online && !_inPerson) {
        _showValidationError('Selecione ao menos um modo de atendimento.');
        return false;
      }
      final state = _stateController.text.trim();
      if (state.isNotEmpty && !RegExp(r'^[A-Za-z]{2}$').hasMatch(state)) {
        _showValidationError(
            'Estado deve conter exatamente 2 letras (ex.: SP).');
        return false;
      }
      if (_yearsController.text.trim().isNotEmpty &&
          int.tryParse(_yearsController.text.trim()) == null) {
        _showValidationError('Informe anos de experiência com número inteiro.');
        return false;
      }
      if (_priceController.text.trim().isNotEmpty &&
          double.tryParse(_priceController.text.trim().replaceAll(',', '.')) ==
              null) {
        _showValidationError('Informe um preço válido.');
        return false;
      }
    }

    if (step == 2) {
      final contact = _contactController.text.trim();
      if (contact.isNotEmpty &&
          !contact.startsWith('http://') &&
          !contact.startsWith('https://')) {
        _showValidationError('O contato deve começar com http:// ou https://.');
        return false;
      }
    }
    return true;
  }

  void _showValidationError(String message) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(message)),
    );
  }

  Future<void> _loadMyProfile() async {
    if (widget.loadProfileOverride != null) {
      setState(() {
        _isLoading = true;
        _error = null;
      });
      try {
        final data = await widget.loadProfileOverride!.call();
        if (data != null) {
          _applyProfileData(data);
        }
        if (!mounted) return;
        setState(() => _isLoading = false);
      } catch (e) {
        if (!mounted) return;
        setState(() {
          _isLoading = false;
          _error = 'Erro de conexao: $e';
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
        _error = 'Sessao invalida. Faca login novamente.';
      });
      return;
    }

    final uri = _buildUri(baseUrl, '/marketplace/professionals/me');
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
          _error = 'Falha ao carregar perfil (HTTP ${response.statusCode}).';
        });
        return;
      }

      final decoded = jsonDecode(response.body);
      final data = _extractData(decoded);
      if (data != null) _applyProfileData(data);

      if (!mounted) return;
      setState(() => _isLoading = false);
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isLoading = false;
        _error = 'Erro de conexao: $e';
      });
    }
  }

  Future<void> _save() async {
    if (!_validateStep(0) || !_validateStep(1) || !_validateStep(2)) return;

    final specialties = _specialtiesController.text
        .split(',')
        .map((s) => s.trim())
        .where((s) => s.isNotEmpty)
        .toList();
    final serviceModes = <String>[
      if (_online) 'online',
      if (_inPerson) 'in_person',
    ];

    final body = <String, dynamic>{
      'display_name': _displayNameController.text.trim(),
      'headline': _headlineController.text.trim().isEmpty
          ? null
          : _headlineController.text.trim(),
      'bio': _bioController.text.trim().isEmpty
          ? null
          : _bioController.text.trim(),
      'specialties': specialties,
      'service_modes': serviceModes,
      'city': _cityController.text.trim().isEmpty
          ? null
          : _cityController.text.trim(),
      'state': _stateController.text.trim().isEmpty
          ? null
          : _stateController.text.trim().toUpperCase(),
      'years_experience': int.tryParse(_yearsController.text.trim()),
      'session_price_brl': double.tryParse(
        _priceController.text.trim().replaceAll(',', '.'),
      ),
      'contact_url': _contactController.text.trim().isEmpty
          ? null
          : _contactController.text.trim(),
      'is_active': _isActive,
    };

    if (widget.saveProfileOverride != null) {
      setState(() {
        _isSaving = true;
        _error = null;
      });
      try {
        final statusCode = await widget.saveProfileOverride!.call(body);
        if (!mounted) return;
        setState(() => _isSaving = false);
        if (statusCode == 200) {
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(
              content: Text('Perfil profissional salvo com sucesso.'),
            ),
          );
        } else {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
                content: Text('Falha ao salvar perfil (HTTP $statusCode).')),
          );
        }
      } catch (e) {
        if (!mounted) return;
        setState(() {
          _isSaving = false;
          _error = 'Erro de conexao: $e';
        });
      }
      return;
    }

    setState(() {
      _isSaving = true;
      _error = null;
    });

    final session = ref.read(authSessionProvider);
    final token = session?.tokens.accessToken.trim() ?? '';
    final baseUrl = AppEnv.apiBaseUrl.trim();
    if (token.isEmpty || baseUrl.isEmpty) {
      setState(() {
        _isSaving = false;
        _error = 'Sessao invalida. Faca login novamente.';
      });
      return;
    }

    final uri = _buildUri(baseUrl, '/marketplace/professionals/me');
    try {
      final response = await http.post(
        uri,
        headers: {
          'Authorization': 'Bearer $token',
          'Content-Type': 'application/json',
        },
        body: jsonEncode(body),
      );

      if (response.statusCode != 200) {
        if (!mounted) return;
        setState(() {
          _isSaving = false;
          _error = 'Falha ao salvar perfil (HTTP ${response.statusCode}).';
        });
        return;
      }

      if (!mounted) return;
      setState(() => _isSaving = false);
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Perfil profissional salvo com sucesso.')),
      );
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isSaving = false;
        _error = 'Erro de conexao: $e';
      });
    }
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
    if (decoded is Map<String, dynamic>) {
      final wrapped = decoded['data'];
      if (wrapped is Map) {
        return wrapped.cast<String, dynamic>();
      }
    }
    return null;
  }

  void _applyProfileData(Map<String, dynamic> data) {
    _displayNameController.text = (data['display_name'] ?? '').toString();
    _headlineController.text = (data['headline'] ?? '').toString();
    _bioController.text = (data['bio'] ?? '').toString();
    _specialtiesController.text =
        (data['specialties'] as List<dynamic>? ?? const []).join(', ');
    _cityController.text = (data['city'] ?? '').toString();
    _stateController.text = (data['state'] ?? '').toString().toUpperCase();
    _yearsController.text = (data['years_experience'] ?? '').toString();
    _priceController.text = (data['session_price_brl'] ?? '').toString();
    _contactController.text = (data['contact_url'] ?? '').toString();
    _isActive = data['is_active'] == true;
    final modes = (data['service_modes'] as List<dynamic>? ?? const [])
        .map((m) => m.toString())
        .toSet();
    _online = modes.contains('online');
    _inPerson = modes.contains('in_person');
  }

  bool get _hasLoadedProfile {
    return _displayNameController.text.trim().isNotEmpty ||
        _headlineController.text.trim().isNotEmpty ||
        _bioController.text.trim().isNotEmpty;
  }
}
