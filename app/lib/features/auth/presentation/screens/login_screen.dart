import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:google_sign_in/google_sign_in.dart';

import '../../../../core/branding/branding_view.dart';
import '../../../../core/config/app_env.dart';
import '../../../../core/constants/app_constants.dart';
import '../../../../core/services/cloud_sync_service.dart';
import '../../../../shared/di/providers.dart';
import '../../data/session_storage.dart';
import '../../domain/entities/auth_session.dart';

class LoginScreen extends ConsumerStatefulWidget {
  const LoginScreen({
    this.isRegisterMode = false,
    super.key,
  });

  final bool isRegisterMode;

  @override
  ConsumerState<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends ConsumerState<LoginScreen> {
  final _formKey = GlobalKey<FormState>();
  final _nameController = TextEditingController();
  final _emailController = TextEditingController();
  final _passwordController = TextEditingController();
  final GoogleSignIn _googleSignIn = GoogleSignIn(scopes: ['email', 'profile']);

  late bool _isRegisterMode;
  bool _isLoading = false;
  bool _obscurePassword = true;

  @override
  void initState() {
    super.initState();
    _isRegisterMode = widget.isRegisterMode;
  }

  @override
  void dispose() {
    _nameController.dispose();
    _emailController.dispose();
    _passwordController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final branding = ref.watch(runtimeBrandingProvider);
    final appName = BrandingView.resolveAppName(branding);
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(IronSpacing.lg),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 460),
              child: Column(
                children: [
                  // ── Branding header ──
                  Padding(
                    padding: const EdgeInsets.only(bottom: IronSpacing.xl),
                    child: Column(
                      children: [
                        SizedBox(
                          width: 200,
                          child: AspectRatio(
                            aspectRatio: 1200 / 320,
                            child: BrandingView.logo(
                              branding: branding,
                              width: 200,
                              height: 54,
                            ),
                          ),
                        ),
                        const SizedBox(height: 10),
                        Text(
                          'Seu diário de treino inteligente no $appName',
                          style:
                              Theme.of(context).textTheme.bodyMedium?.copyWith(
                                    color: IronColors.textSecondary,
                                  ),
                          textAlign: TextAlign.center,
                        ),
                      ],
                    ),
                  ),

                  // ── Auth Card ──
                  Card(
                    child: Padding(
                      padding: const EdgeInsets.all(IronSpacing.lg),
                      child: Form(
                        key: _formKey,
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            Text(
                              _isRegisterMode
                                  ? 'Criar conta'
                                  : 'Entrar na conta',
                              style: Theme.of(context).textTheme.headlineSmall,
                              textAlign: TextAlign.center,
                            ),
                            const SizedBox(height: IronSpacing.xs),
                            Text(
                              'Use sua conta para restaurar seus dados em outros dispositivos.',
                              style: Theme.of(context)
                                  .textTheme
                                  .bodyMedium
                                  ?.copyWith(
                                    color: IronColors.textSecondary,
                                  ),
                              textAlign: TextAlign.center,
                            ),
                            const SizedBox(height: IronSpacing.lg),
                            if (_isRegisterMode) ...[
                              TextFormField(
                                controller: _nameController,
                                textInputAction: TextInputAction.next,
                                decoration: const InputDecoration(
                                  labelText: 'Nome',
                                  hintText: 'Seu nome',
                                ),
                                validator: (value) {
                                  if (!_isRegisterMode) {
                                    return null;
                                  }
                                  final text = value?.trim() ?? '';
                                  if (text.length < 2) {
                                    return 'Nome deve ter ao menos 2 caracteres';
                                  }
                                  return null;
                                },
                              ),
                              const SizedBox(height: IronSpacing.md),
                            ],
                            TextFormField(
                              controller: _emailController,
                              keyboardType: TextInputType.emailAddress,
                              textInputAction: TextInputAction.next,
                              decoration: const InputDecoration(
                                labelText: 'Email',
                                hintText: 'voce@email.com',
                              ),
                              validator: (value) {
                                final text = value?.trim() ?? '';
                                if (text.isEmpty || !text.contains('@')) {
                                  return 'Informe um email válido';
                                }
                                return null;
                              },
                            ),
                            const SizedBox(height: IronSpacing.md),
                            TextFormField(
                              controller: _passwordController,
                              obscureText: _obscurePassword,
                              textInputAction: TextInputAction.done,
                              onFieldSubmitted: (_) => _submitEmailPassword(),
                              decoration: InputDecoration(
                                labelText: 'Senha',
                                hintText: '********',
                                suffixIcon: IconButton(
                                  onPressed: () => setState(
                                    () => _obscurePassword = !_obscurePassword,
                                  ),
                                  icon: Icon(
                                    _obscurePassword
                                        ? Icons.visibility_outlined
                                        : Icons.visibility_off_outlined,
                                  ),
                                ),
                              ),
                              validator: (value) {
                                final text = value ?? '';
                                if (text.length < 8) {
                                  return 'Senha deve ter ao menos 8 caracteres';
                                }
                                return null;
                              },
                            ),
                            const SizedBox(height: IronSpacing.lg),
                            ElevatedButton(
                              onPressed:
                                  _isLoading ? null : _submitEmailPassword,
                              child: _isLoading
                                  ? const SizedBox(
                                      width: 18,
                                      height: 18,
                                      child: CircularProgressIndicator(
                                          strokeWidth: 2),
                                    )
                                  : Text(_isRegisterMode
                                      ? 'Criar conta'
                                      : 'Entrar'),
                            ),
                            const SizedBox(height: IronSpacing.md),
                            Row(
                              children: [
                                const Expanded(child: Divider()),
                                Padding(
                                  padding: const EdgeInsets.symmetric(
                                      horizontal: 12),
                                  child: Text(
                                    'ou',
                                    style:
                                        Theme.of(context).textTheme.bodySmall,
                                  ),
                                ),
                                const Expanded(child: Divider()),
                              ],
                            ),
                            const SizedBox(height: IronSpacing.md),
                            _buildSocialButton(
                              label: 'Continuar com Google',
                              onPressed: _isLoading ? null : _signInWithGoogle,
                              textColor: const Color(0xFF1F1F1F),
                              borderColor: const Color(0xFFE0E0E0),
                              backgroundColor: Colors.white,
                              leading: Container(
                                width: 20,
                                height: 20,
                                decoration: const BoxDecoration(
                                  color: Colors.white,
                                  shape: BoxShape.circle,
                                ),
                                alignment: Alignment.center,
                                child: const Text(
                                  'G',
                                  style: TextStyle(
                                    color: Color(0xFFDB4437),
                                    fontWeight: FontWeight.w700,
                                    fontSize: 13,
                                  ),
                                ),
                              ),
                            ),
                            const SizedBox(height: IronSpacing.sm),
                            Row(
                              children: [
                                Expanded(
                                  child: _buildSocialButton(
                                    label: 'Facebook',
                                    onPressed: _isLoading
                                        ? null
                                        : () =>
                                            _showSocialUnavailable('Facebook'),
                                    textColor: Colors.white,
                                    borderColor: const Color(0xFF1877F2),
                                    backgroundColor: const Color(0xFF1877F2),
                                    leading: const Icon(
                                      Icons.facebook,
                                      color: Colors.white,
                                      size: 18,
                                    ),
                                  ),
                                ),
                                const SizedBox(width: IronSpacing.sm),
                                Expanded(
                                  child: _buildSocialButton(
                                    label: 'Apple',
                                    onPressed: _isLoading
                                        ? null
                                        : () => _showSocialUnavailable('Apple'),
                                    textColor: Colors.white,
                                    borderColor: Colors.black,
                                    backgroundColor: Colors.black,
                                    leading: const Icon(
                                      Icons.apple,
                                      color: Colors.white,
                                      size: 18,
                                    ),
                                  ),
                                ),
                              ],
                            ),
                            const SizedBox(height: IronSpacing.md),
                            TextButton(
                              onPressed: _isLoading
                                  ? null
                                  : () {
                                      setState(() =>
                                          _isRegisterMode = !_isRegisterMode);
                                      context.go(_isRegisterMode
                                          ? '/register'
                                          : '/login');
                                    },
                              child: Text(
                                _isRegisterMode
                                    ? 'Já tem conta? Entrar'
                                    : 'Ainda não tem conta? Criar conta',
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  Future<void> _submitEmailPassword() async {
    if (!_formKey.currentState!.validate()) return;

    setState(() => _isLoading = true);

    final authRepository = ref.read(authRepositoryProvider);
    final email = _emailController.text.trim();
    final password = _passwordController.text;

    final result = _isRegisterMode
        ? await authRepository.registerWithEmail(
            name: _nameController.text.trim(),
            email: email,
            password: password,
          )
        : await authRepository.loginWithEmail(
            email: email,
            password: password,
          );

    if (!mounted) return;
    setState(() => _isLoading = false);

    result.fold(
      (failure) => _showError(failure.message),
      _handleAuthenticatedSession,
    );
  }

  Future<void> _signInWithGoogle() async {
    setState(() => _isLoading = true);

    try {
      final account = await _googleSignIn.signIn();
      if (account == null) {
        setState(() => _isLoading = false);
        return;
      }

      final authentication = await account.authentication;
      final authRepository = ref.read(authRepositoryProvider);

      final result = await authRepository.loginWithSocial(
        provider: AuthProvider.google,
        providerUserId: account.id,
        email: account.email,
        name: account.displayName,
        avatarUrl: account.photoUrl,
        idToken: authentication.idToken,
      );

      if (!mounted) return;
      setState(() => _isLoading = false);

      result.fold(
        (failure) => _showError(failure.message),
        _handleAuthenticatedSession,
      );
    } catch (e) {
      if (!mounted) return;
      setState(() => _isLoading = false);
      _showError('Falha no login com Google: $e');
    }
  }

  Future<void> _handleAuthenticatedSession(AuthSession session) async {
    await AuthSessionStorage.persist(session);
    ref.read(authSessionProvider.notifier).state = session;

    final profileRepo = ref.read(userProfileRepositoryProvider);
    final existingProfile = await profileRepo.getProfile();
    if (existingProfile == null) {
      await profileRepo.createProfile(
        name: session.user.name.isNotEmpty ? session.user.name : 'Usuário',
        weeklyGoal: session.user.weeklyGoal,
        unitSystem: session.user.unitSystem,
      );
    }

    await profileRepo.updateProfile(
      name: session.user.name,
      email: session.user.email,
      avatarUrl: session.user.avatarUrl,
      isPremium: session.user.isPremium,
    );

    // Antes de qualquer coisa vinda da nuvem: se quem entrou não é o dono do
    // que está gravado no aparelho, o que está gravado sai. Depois do `push`
    // ligado, deixar isso para trás faria os treinos da conta anterior subirem
    // para esta.
    await ref.read(trocaDeContaServiceProvider).aoEntrar(session.user.id);

    if (AppEnv.enableCloudSync && AppEnv.apiBaseUrl.trim().isNotEmpty) {
      await CloudSyncService().initialize(
        baseUrl: AppEnv.apiBaseUrl.trim(),
        authToken: session.tokens.accessToken,
        isPremium: session.user.isPremium,
      );

      final restoreResult = await ref
          .read(cloudRestoreServiceProvider)
          .restoreFromCloud(userId: session.user.id);
      restoreResult.fold(
        (_) {},
        (result) {
          if (result.restoredSessions > 0 || result.restoredTemplates > 0) {
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(
                content: Text(
                  'Restauração concluída: '
                  '${result.restoredSessions} treinos e '
                  '${result.restoredTemplates} templates.',
                ),
              ),
            );
          }
        },
      );

      // Depois do restore, nunca antes: o aparelho pode ter treino gravado
      // offline, e enviar antes de restaurar mandaria uma sequência zerada
      // sobre a que já estava na nuvem. Aqui o estado local já é o mais
      // completo dos dois.
      await ref.read(cloudBackupServiceProvider).enviarPendentes();
    }

    if (!mounted) return;
    context.go('/home');
  }

  void _showSocialUnavailable(String providerName) {
    final message = providerName == 'Facebook'
        ? 'Login com Facebook ainda não está disponível. Use Google ou email/senha.'
        : 'Login com Apple ainda não está disponível. Use Google ou email/senha.';
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(message),
        action: SnackBarAction(
          label: 'Usar Google',
          onPressed: () {
            if (!_isLoading) {
              _signInWithGoogle();
            }
          },
        ),
      ),
    );
  }

  Widget _buildSocialButton({
    required String label,
    required VoidCallback? onPressed,
    required Color textColor,
    required Color borderColor,
    required Color backgroundColor,
    required Widget leading,
  }) {
    return OutlinedButton(
      onPressed: onPressed,
      style: OutlinedButton.styleFrom(
        backgroundColor: backgroundColor,
        side: BorderSide(color: borderColor),
        foregroundColor: textColor,
        padding: const EdgeInsets.symmetric(vertical: 12, horizontal: 14),
      ),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          leading,
          const SizedBox(width: 8),
          Flexible(
            child: Text(
              label,
              overflow: TextOverflow.ellipsis,
            ),
          ),
        ],
      ),
    );
  }

  void _showError(String message) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(message)),
    );
  }
}
