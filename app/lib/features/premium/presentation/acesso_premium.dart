import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../shared/di/providers.dart';
import '../domain/repositories/premium_repository.dart';
import 'screens/premium_screen.dart';

/// Os números do plano gratuito, como o `PDR.md` §4 os define.
///
/// Estavam só no documento: os códigos `templates_unlimited`,
/// `history_unlimited` e `evolution_unlimited` existiam na lista de recursos do
/// repositório premium e **nenhuma tela os consultava**. Na prática o plano
/// gratuito tinha tudo o que o pago tem, menos as três telas de IA — e a
/// assinatura ficava sem o que vender.
class LimitesDoPlanoGratuito {
  LimitesDoPlanoGratuito._();

  /// `FR-024` — até 4 modelos de treino.
  static const modelosDeTreino = 4;

  /// `FR-044` — histórico dos últimos 30 dias.
  static const diasDeHistorico = 30;

  /// `FR-054` — evolução de 1 exercício.
  static const exerciciosNaEvolucao = 1;
}

/// Se a pessoa tem acesso ao recurso, por assinatura ou por liberação local.
///
/// As duas fontes existiam soltas e repetidas em cada tela: `isPremium` vem da
/// sessão da conta, e `isFeatureAvailable` do repositório de assinatura, que
/// também vale para quem comprou fora do login atual. Concentrar aqui evita que
/// uma tela nova cheque só metade.
bool temAcessoPremium(WidgetRef ref, String codigo) => decidirAcesso(
      premiumNaSessao: ref.read(authSessionProvider)?.user.isPremium ?? false,
      liberadoNoRepositorio:
          ref.read(premiumRepositoryProvider).isFeatureAvailable(codigo),
    );

/// A decisão em si, sem `ref`, para poder ser exercitada sem montar tela.
bool decidirAcesso({
  required bool premiumNaSessao,
  required bool liberadoNoRepositorio,
}) =>
    premiumNaSessao || liberadoNoRepositorio;

/// Avisa o que é do plano pago e leva à tela de assinatura.
///
/// Sempre com o motivo concreto — "você chegou ao limite de N" diz mais do que
/// "recurso premium", e é o que faz a pessoa entender o que ganha assinando.
void ofertarPremium(BuildContext context, String motivo) {
  ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(motivo)));
  Navigator.of(context).push(
    MaterialPageRoute<void>(builder: (context) => const PremiumScreen()),
  );
}
