/// IronLog app — Limites do plano gratuito (`PDR.md` §4).
///
/// Os três limites estavam só no documento. Os códigos `templates_unlimited`,
/// `history_unlimited` e `evolution_unlimited` existiam na lista de recursos do
/// repositório premium e **nenhuma tela os consultava**: o plano gratuito tinha
/// tudo o que o pago tem, menos as três telas de IA, e a assinatura ficava sem
/// o que vender.
///
/// O teste dos números lê o `PDR.md` de verdade. Se o produto mudar um limite
/// no documento e esquecer o código — ou o contrário — isto acusa.
library;

import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:ironlog/features/premium/presentation/acesso_premium.dart';

/// O PDR fica na raiz do repositório, e `flutter test` costuma rodar a partir
/// de `app/`. Subir até encontrar evita que o teste dependa de onde foi
/// chamado — um caminho fixo quebraria só no CI, que é onde ele importa.
File _acharPdr() {
  var diretorio = Directory.current;
  for (var i = 0; i < 5; i++) {
    final candidato = File('${diretorio.path}/PDR.md');
    if (candidato.existsSync()) return candidato;
    diretorio = diretorio.parent;
  }
  throw StateError('PDR.md não encontrado a partir de ${Directory.current.path}');
}

int _numeroDoRequisito(String requisito, RegExp padrao) {
  final linha = _acharPdr().readAsLinesSync().firstWhere(
        (l) => l.contains(requisito),
        orElse: () => throw StateError('$requisito não está mais no PDR.md'),
      );
  final achado = padrao.firstMatch(linha);
  if (achado == null) {
    throw StateError('não achei o número de $requisito em: $linha');
  }
  return int.parse(achado.group(1)!);
}

void main() {
  group('os números batem com o PDR', () {
    test('FR-024 — modelos de treino no plano gratuito', () {
      expect(
        LimitesDoPlanoGratuito.modelosDeTreino,
        _numeroDoRequisito('FR-024', RegExp(r'up to (\d+) templates')),
      );
    });

    test('FR-044 — dias de histórico no plano gratuito', () {
      expect(
        LimitesDoPlanoGratuito.diasDeHistorico,
        _numeroDoRequisito('FR-044', RegExp(r'last (\d+) days')),
      );
    });

    test('FR-054 — exercícios acompanhados no plano gratuito', () {
      expect(
        LimitesDoPlanoGratuito.exerciciosNaEvolucao,
        _numeroDoRequisito('FR-054', RegExp(r'track (\d+) exercise')),
      );
    });
  });

  group('quem tem acesso', () {
    test('assinatura na sessão libera', () {
      expect(
        decidirAcesso(premiumNaSessao: true, liberadoNoRepositorio: false),
        isTrue,
      );
    });

    test('liberação no repositório libera, mesmo sem premium na sessão', () {
      // É o caso de quem comprou fora do login atual: checar só a sessão
      // cobraria de novo de quem já pagou.
      expect(
        decidirAcesso(premiumNaSessao: false, liberadoNoRepositorio: true),
        isTrue,
      );
    });

    test('sem nenhuma das duas, não libera', () {
      expect(
        decidirAcesso(premiumNaSessao: false, liberadoNoRepositorio: false),
        isFalse,
      );
    });
  });
}
