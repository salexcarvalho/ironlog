/// IronLog app — entidades de domínio.
///
/// SPECS §12.3 exige 90% na camada Domain e ela media 73%. O que faltava eram
/// os `copyWith` das entidades e os getters de decisão — código sem
/// dependência nenhuma, que ninguém testa justamente por parecer trivial.
///
/// `copyWith` é sítio clássico de erro de copiar-colar (`name: id ?? this.name`)
/// e o defeito é mudo: o campo errado muda, nada estoura, e o sintoma aparece
/// muito depois como "o treino trocou de nome sozinho". Por isso cada teste
/// aqui altera **um** campo e confere que os demais ficaram parados.
library;

import 'package:flutter_test/flutter_test.dart';
import 'package:ironlog/features/auth/domain/entities/auth_session.dart';
import 'package:ironlog/features/profile/domain/entities/user_profile.dart';
import 'package:ironlog/features/workouts/domain/entities/workout_session.dart';
import 'package:ironlog/features/workouts/domain/entities/workout_template.dart';

void main() {
  final t0 = DateTime.utc(2026, 8, 1, 10);
  final t1 = DateTime.utc(2026, 8, 20, 18);

  // ── UserProfile ──

  group('UserProfile.copyWith', () {
    final base = UserProfile(
      id: 'usr_1',
      name: 'Sérgio',
      email: 'sergio@example.com',
      avatarUrl: 'https://cdn/a.png',
      weeklyGoal: 5,
      yearlyGoal: 200,
      bodyWeightKg: 82.5,
      unitSystem: 'lb',
      isPremium: true,
      hasAcceptedDisclaimer: true,
      hasSeenOnboarding: true,
      createdAt: t0,
      updatedAt: t0,
    );

    test('sem argumento devolve os mesmos valores', () {
      final copia = base.copyWith();

      expect(copia.id, base.id);
      expect(copia.name, base.name);
      expect(copia.email, base.email);
      expect(copia.weeklyGoal, base.weeklyGoal);
      expect(copia.isPremium, base.isPremium);
      expect(copia.updatedAt, base.updatedAt);
    });

    test('trocar o nome não mexe no id nem no e-mail', () {
      final copia = base.copyWith(name: 'Outro');

      expect(copia.name, 'Outro');
      expect(copia.id, 'usr_1');
      expect(copia.email, 'sergio@example.com');
    });

    test('trocar a meta semanal não mexe na anual', () {
      final copia = base.copyWith(weeklyGoal: 6);

      expect(copia.weeklyGoal, 6);
      expect(copia.yearlyGoal, 200);
    });

    test('trocar a meta anual não mexe na semanal', () {
      final copia = base.copyWith(yearlyGoal: 300);

      expect(copia.yearlyGoal, 300);
      expect(copia.weeklyGoal, 5);
    });

    test('cada flag booleana anda sozinha', () {
      expect(base.copyWith(isPremium: false).hasAcceptedDisclaimer, isTrue);
      expect(base.copyWith(hasAcceptedDisclaimer: false).isPremium, isTrue);
      expect(base.copyWith(hasSeenOnboarding: false).hasAcceptedDisclaimer, isTrue);
    });

    test('as duas datas não se confundem', () {
      final copia = base.copyWith(updatedAt: t1);

      expect(copia.updatedAt, t1);
      expect(copia.createdAt, t0, reason: 'a data de criação não muda ao salvar o perfil');
    });

    test('peso e sistema de unidade andam separados', () {
      final copia = base.copyWith(bodyWeightKg: 90.0);

      expect(copia.bodyWeightKg, 90.0);
      expect(copia.unitSystem, 'lb');
    });

    test('padrões do construtor', () {
      final novo = UserProfile(id: 'u', name: 'N', createdAt: t0, updatedAt: t0);

      expect(novo.weeklyGoal, 4);
      expect(novo.yearlyGoal, 0);
      expect(novo.unitSystem, 'kg');
      expect(novo.isPremium, isFalse);
      expect(novo.hasAcceptedDisclaimer, isFalse);
      expect(novo.hasSeenOnboarding, isFalse);
    });
  });

  // ── WorkoutSession ──

  group('WorkoutSession.copyWith', () {
    final base = WorkoutSession(
      id: 'ws_1',
      userId: 'usr_1',
      templateId: 'wt_1',
      name: 'Peito e tríceps',
      startedAt: t0,
      finishedAt: t1,
      durationMinutes: 50,
      totalVolumeKg: 2400,
      notes: 'pesado',
    );

    test('sem argumento devolve os mesmos valores', () {
      final copia = base.copyWith();

      expect(copia.id, base.id);
      expect(copia.userId, base.userId);
      expect(copia.templateId, base.templateId);
      expect(copia.name, base.name);
      expect(copia.totalVolumeKg, base.totalVolumeKg);
      expect(copia.notes, base.notes);
    });

    test('id, userId e templateId não se cruzam', () {
      expect(base.copyWith(id: 'X').userId, 'usr_1');
      expect(base.copyWith(userId: 'X').id, 'ws_1');
      expect(base.copyWith(templateId: 'X').id, 'ws_1');
      expect(base.copyWith(id: 'X').templateId, 'wt_1');
    });

    test('nome e notas não se cruzam', () {
      expect(base.copyWith(name: 'Novo').notes, 'pesado');
      expect(base.copyWith(notes: 'leve').name, 'Peito e tríceps');
    });

    test('as duas datas não se confundem', () {
      final copia = base.copyWith(finishedAt: t1.add(const Duration(hours: 1)));

      expect(copia.startedAt, t0, reason: 'encerrar o treino não pode mudar quando ele começou');
      expect(copia.finishedAt, t1.add(const Duration(hours: 1)));
    });

    test('duração e volume não se cruzam', () {
      expect(base.copyWith(durationMinutes: 60).totalVolumeKg, 2400);
      expect(base.copyWith(totalVolumeKg: 3000).durationMinutes, 50);
    });

    test('marcar como sincronizado não altera mais nada', () {
      final copia = base.copyWith(isSynced: true);

      expect(copia.isSynced, isTrue);
      expect(copia.id, base.id);
      expect(copia.totalVolumeKg, base.totalVolumeKg);
      expect(copia.finishedAt, base.finishedAt);
    });

    test('padrões do construtor', () {
      final novo = WorkoutSession(id: 'w', userId: 'u', name: 'N', startedAt: t0);

      expect(novo.totalVolumeKg, 0);
      expect(novo.exercises, isEmpty);
      expect(novo.isSynced, isFalse, reason: 'treino recém-criado ainda não subiu');
      expect(novo.finishedAt, isNull);
    });
  });

  // ── WorkoutTemplate ──

  group('WorkoutTemplate.copyWith', () {
    final base = WorkoutTemplate(
      id: 'wt_1',
      userId: 'usr_1',
      name: 'Pernas',
      description: 'Quadríceps e posterior',
      createdAt: t0,
      updatedAt: t0,
    );

    test('sem argumento devolve os mesmos valores', () {
      final copia = base.copyWith();

      expect(copia.id, base.id);
      expect(copia.name, base.name);
      expect(copia.description, base.description);
      expect(copia.createdAt, base.createdAt);
    });

    test('nome e descrição não se cruzam', () {
      expect(base.copyWith(name: 'Novo').description, 'Quadríceps e posterior');
      expect(base.copyWith(description: 'Outra').name, 'Pernas');
    });

    test('editar o modelo não muda a data de criação', () {
      final copia = base.copyWith(updatedAt: t1);

      expect(copia.updatedAt, t1);
      expect(copia.createdAt, t0);
    });

    test('trocar os exercícios não mexe no resto', () {
      final copia = base.copyWith(exercises: const []);

      expect(copia.exercises, isEmpty);
      expect(copia.name, 'Pernas');
      expect(copia.userId, 'usr_1');
    });

    test('padrão do construtor', () {
      final novo = WorkoutTemplate(id: 't', userId: 'u', name: 'N', createdAt: t0, updatedAt: t0);

      expect(novo.exercises, isEmpty);
      expect(novo.description, isNull);
    });
  });

  // ── AuthSession ──

  group('AuthProvider', () {
    test('chave conhecida vira o provedor certo', () {
      expect(authProviderFromKey('google'), AuthProvider.google);
      expect(authProviderFromKey('apple'), AuthProvider.apple);
      expect(authProviderFromKey('facebook'), AuthProvider.facebook);
      expect(authProviderFromKey('password'), AuthProvider.password);
    });

    test('chave desconhecida cai em senha', () {
      // O padrão precisa ser o mais restrito: cair num provedor social faria
      // o app pular a tela de senha para uma sessão que não veio de social.
      expect(authProviderFromKey('microsoft'), AuthProvider.password);
      expect(authProviderFromKey(''), AuthProvider.password);
    });

    test('a ida e a volta batem para todos os provedores', () {
      for (final provider in AuthProvider.values) {
        expect(authProviderFromKey(authProviderKey(provider)), provider, reason: '$provider');
      }
    });
  });

  group('AuthUser.canAccessWhitelabel', () {
    AuthUser comPapel(String role) => AuthUser(id: 'u', name: 'N', email: 'e@x', role: role);

    test('dono, gerente e superusuário entram', () {
      for (final papel in ['owner', 'manager', 'superuser']) {
        expect(comPapel(papel).canAccessWhitelabel, isTrue, reason: papel);
      }
    });

    test('os demais papéis não entram', () {
      // É gate de acesso: um papel novo tem de começar negado, não permitido.
      for (final papel in ['staff', 'professional', 'member', '', 'Owner', 'OWNER']) {
        expect(comPapel(papel).canAccessWhitelabel, isFalse, reason: 'papel "$papel" passou');
      }
    });
  });

  group('AuthTokens.expiresAt', () {
    test('soma expiresIn ao instante de emissão', () {
      final tokens = AuthTokens(accessToken: 'a', refreshToken: 'r', expiresIn: 3600, issuedAt: t0);

      expect(tokens.expiresAt, t0.add(const Duration(hours: 1)));
    });

    test('expiresIn zero expira no próprio instante de emissão', () {
      final tokens = AuthTokens(accessToken: 'a', refreshToken: 'r', expiresIn: 0, issuedAt: t0);

      expect(tokens.expiresAt, t0);
    });
  });

  test('AuthSession carrega usuário, tokens e provedor sem se misturar', () {
    final sessao = AuthSession(
      user: const AuthUser(id: 'u', name: 'N', email: 'e@x'),
      tokens: AuthTokens(accessToken: 'a', refreshToken: 'r', expiresIn: 60, issuedAt: t0),
      provider: AuthProvider.google,
    );

    expect(sessao.user.id, 'u');
    expect(sessao.tokens.accessToken, 'a');
    expect(sessao.provider, AuthProvider.google);
  });

  // ── Entidades aninhadas de exercício ──

  group('SessionExercise', () {
    const base = SessionExercise(
      id: 'se_1',
      sessionId: 'ws_1',
      exerciseId: 'ex_bench_barbell',
      weightKg: 80,
      reps: 10,
      sets: 4,
      orderIndex: 0,
      notes: 'última série falhou',
    );

    test('copyWith sem argumento devolve os mesmos valores', () {
      final copia = base.copyWith();

      expect(copia.id, base.id);
      expect(copia.exerciseId, base.exerciseId);
      expect(copia.weightKg, base.weightKg);
      expect(copia.notes, base.notes);
    });

    test('os três ids não se cruzam', () {
      expect(base.copyWith(id: 'X').sessionId, 'ws_1');
      expect(base.copyWith(sessionId: 'X').exerciseId, 'ex_bench_barbell');
      expect(base.copyWith(exerciseId: 'X').id, 'se_1');
    });

    test('carga, repetições e séries não se cruzam', () {
      expect(base.copyWith(weightKg: 90).reps, 10);
      expect(base.copyWith(reps: 12).sets, 4);
      expect(base.copyWith(sets: 5).weightKg, 80);
    });

    test('ordem e conclusão andam sozinhas', () {
      expect(base.copyWith(orderIndex: 3).isCompleted, isTrue);
      expect(base.copyWith(isCompleted: false).orderIndex, 0);
    });

    test('padrões do construtor', () {
      const novo = SessionExercise(id: 'x', sessionId: 's', exerciseId: 'e', orderIndex: 0);

      expect(novo.weightKg, isNull);
      expect(novo.reps, isNull);
      expect(novo.sets, isNull);
      expect(novo.isCompleted, isTrue, reason: 'série registrada nasce concluída');
    });
  });

  group('WorkoutSession.calculatedVolume', () {
    WorkoutSession comExercicios(List<SessionExercise> exercicios) => WorkoutSession(
          id: 'ws_1',
          userId: 'u',
          name: 'T',
          startedAt: t0,
          exercises: exercicios,
        );

    test('soma carga x repetições x séries', () {
      final sessao = comExercicios(const [
        SessionExercise(id: 'a', sessionId: 'ws_1', exerciseId: 'e1', weightKg: 80, reps: 10, sets: 4, orderIndex: 0),
        SessionExercise(id: 'b', sessionId: 'ws_1', exerciseId: 'e2', weightKg: 30, reps: 12, sets: 3, orderIndex: 1),
      ]);

      // 80*10*4 = 3200 ; 30*12*3 = 1080
      expect(sessao.calculatedVolume, 4280);
    });

    test('sem exercício o volume é zero', () {
      expect(comExercicios(const []).calculatedVolume, 0);
    });

    test('campo nulo conta como zero em vez de estourar', () {
      // Série registrada pela metade é comum: o usuário abandonou o treino.
      final sessao = comExercicios(const [
        SessionExercise(id: 'a', sessionId: 'ws_1', exerciseId: 'e1', reps: 10, sets: 4, orderIndex: 0),
        SessionExercise(id: 'b', sessionId: 'ws_1', exerciseId: 'e2', weightKg: 50, orderIndex: 1),
      ]);

      expect(sessao.calculatedVolume, 0);
    });

    test('peso corporal (carga zero) não some do cálculo por erro', () {
      final sessao = comExercicios(const [
        SessionExercise(id: 'a', sessionId: 'ws_1', exerciseId: 'e1', weightKg: 0, reps: 15, sets: 3, orderIndex: 0),
      ]);

      expect(sessao.calculatedVolume, 0, reason: 'carga zero dá volume zero — é a fórmula, não um bug');
    });
  });

  group('TemplateExercise', () {
    const base = TemplateExercise(
      id: 'te_1',
      templateId: 'wt_1',
      exerciseId: 'ex_squat_barbell',
      orderIndex: 0,
      defaultWeightKg: 100,
      defaultReps: 8,
      defaultSets: 5,
    );

    test('copyWith sem argumento devolve os mesmos valores', () {
      final copia = base.copyWith();

      expect(copia.id, base.id);
      expect(copia.templateId, base.templateId);
      expect(copia.defaultSets, base.defaultSets);
    });

    test('os três ids não se cruzam', () {
      expect(base.copyWith(id: 'X').templateId, 'wt_1');
      expect(base.copyWith(templateId: 'X').exerciseId, 'ex_squat_barbell');
      expect(base.copyWith(exerciseId: 'X').id, 'te_1');
    });

    test('os padrões de carga não se cruzam', () {
      expect(base.copyWith(defaultWeightKg: 110).defaultReps, 8);
      expect(base.copyWith(defaultReps: 10).defaultSets, 5);
      expect(base.copyWith(defaultSets: 3).defaultWeightKg, 100);
    });

    test('padrões do construtor', () {
      const novo = TemplateExercise(id: 'x', templateId: 't', exerciseId: 'e', orderIndex: 2);

      expect(novo.defaultWeightKg, isNull);
      expect(novo.defaultReps, isNull);
      expect(novo.defaultSets, isNull);
      expect(novo.orderIndex, 2);
    });
  });

  group('WorkoutTemplate.exerciseCount', () {
    test('conta os exercícios do modelo', () {
      final modelo = WorkoutTemplate(
        id: 'wt_1',
        userId: 'u',
        name: 'N',
        createdAt: t0,
        updatedAt: t0,
        exercises: const [
          TemplateExercise(id: 'a', templateId: 'wt_1', exerciseId: 'e1', orderIndex: 0),
          TemplateExercise(id: 'b', templateId: 'wt_1', exerciseId: 'e2', orderIndex: 1),
        ],
      );

      expect(modelo.exerciseCount, 2);
    });

    test('modelo vazio conta zero', () {
      final modelo = WorkoutTemplate(id: 'wt', userId: 'u', name: 'N', createdAt: t0, updatedAt: t0);

      expect(modelo.exerciseCount, 0);
    });
  });
}
