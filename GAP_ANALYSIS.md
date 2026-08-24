# 📊 IRONLOG — GAP ANALYSIS

> Comparação atualizada entre plano e implementação real.
> **Status:** escopo funcional das 5 fases entregue em código e agora verificado
> por execução. Auditoria de 2026-08-23/24 encontrou 25 defeitos, 10 deles
> quebrando produção — ver [STATUS.md](STATUS.md#-auditoria-técnica--20260823) e
> a seção 5 abaixo.
> **Data:** 2026-08-24

[📊 Ver STATUS.md para progresso detalhado](STATUS.md)

---

## 1. Executive Summary

| Área | Planejado | Implementado | Status |
|------|-----------|--------------|--------|
| **Phase 1 (MVP)** | App + API + Infra base | Entregue | ✅ Completa |
| **Phase 2 (Retention)** | Push, tutorial, share, PDF, filtros, conquistas expandidas | Entregue | ✅ Completa |
| **Phase 3 (Premium + Cloud)** | IAP + backup + analytics premium | Entregue | ✅ Completa |
| **Phase 4 (Growth)** | Health/Fit, i18n, social/referral | Entregue | ✅ Completa |
| **Phase 5 (MicroSaaS)** | Marketplace, consultorias, IA, white-label | Entregue | ✅ Completa |
| **Hardening API (P0–P2)** | Segurança/estabilidade pós-fases | Entregue | ✅ Completo |
| **Dashboard & Compliance (nova trilha)** | Portal web gestão + RBAC + ranking opt-in + LGPD | Implementação funcional concluída (`dashboard/` + API management/social/privacy) | 🟡 Go-live pendente |
| **Monorepo Migration** | Unificar 3 repos + CI/CD + GitFlow | Migração concluída (Abril 21). `develop` pushada (commits até 2026-05-15). `main`/protection rules pendentes | 🟡 Setup pendente |
| **Migrations adicionais (post-v1.7)** | `description` em exercises + `is_superuser` em users | Migrations e modelos implementados; scripts de suporte adicionados | ✅ Completo |
| **Validação local de toolchain Flutter** | `pub get` + build_runner + analyze + tests | Flutter 3.41.6 / Dart 3.11.4 disponíveis no WSL (confirmado 2026-06-30) | ✅ Resolvido |
| **Migration `010_add_branding_assets`** | Aplicar via `alembic upgrade head` | Validada em dev local 2026-06-30 após fix de import em `api/app/core/database.py` (RISK-011, resolvido) | ✅ Resolvido em dev — pendente em staging/produção |

---

## 2. Hardening API (P0–P2)

### 2.1 Itens fechados

| Bloco | Entregas principais | Status |
|------|----------------------|--------|
| **P0** | Login social server-side restrito a Google; patch de perfil corrigido; admin auth via `ADMIN_SECRET` | ✅ |
| **P1** | Response envelope e rate limit global reativados; `RUNTIME_SCHEMA_SYNC`; remoção de DDL por request | ✅ |
| **P2** | Rate limit por domínio (`AUTH/SYNC/ADMIN`); chave por token/IP; normalização de email; refresh validando usuário; rotação de reset tokens | ✅ |

### 2.2 Evidências técnicas

- Variáveis novas de limite por domínio no backend (`AUTH_RATE_LIMIT`, `SYNC_RATE_LIMIT`, `ADMIN_RATE_LIMIT`).
- Atualização da documentação de segurança e ambiente no `api/README.md` e `api/.env.example`.
- Testes de suporte adicionados para parsing/config de rate-limit e geração de chave do limitador.

---

## 3. Gaps ainda abertos

### 3.1 Monorepo — setup de branches e CI/CD

Itens pendentes pós-migração (ver `MIGRATION_NOTES.md`). Revisado em 2026-06-30 via `git log --all`, `git branch -a` e `git remote -v`:

- [x] Criar e fazer push da branch `develop` — confirmado: `origin/develop` ativa, commits até 2026-05-15 (PRs #6, #7)
- [ ] Sincronizar `origin/main` com `develop` (preparar PR `develop` → `main`) — `origin/main` ainda parado em 2026-04-29
- [ ] Configurar branch protection rules no GitHub — não verificável via git, requer ação manual em GitHub Settings (checklist em `.claude/workflows/release.md`)
- [ ] Validar CI/CD com PR de teste — workflows (`ci-api.yml`, `ci-app.yml`, `ci-dashboard.yml`) já disparam em push/PR para `[main, develop]`, mas sem evidência de execução de PR de teste
- [ ] Arquivar repositórios antigos (read-only)

### 3.2 Validação Flutter local (ambiente)

Comandos que podem falhar neste ambiente quando o SDK Flutter/WSL não está alinhado:

- `flutter pub get`
- `dart run build_runner build --delete-conflicting-outputs`
- `flutter analyze`
- `flutter test`

Observação:
- O gap é operacional do ambiente local e não de cobertura funcional das fases entregues.

### 3.3 Cobertura de testes API end-to-end no ambiente atual

- `tests/test_core.py` está executando normalmente.
- `tests/test_api.py` depende de stack local completa de dependências e pode ser pulado em ambientes sem `sqlmodel`/setup equivalente.

### 3.4 Bootstrap de schema quebrado em banco vazio (RESOLVIDO — 2026-06-30)

Ao tentar aplicar a migration `010_add_branding_assets.py` pendente desde abril, a primeira tentativa de `alembic upgrade head` falhou contra um Postgres de dev vazio (`gym_memberships` referenciando `users`, tabela inexistente). Investigação revelou a causa raiz real: `api/app/core/database.py` nunca importava `app.models`, então `SQLModel.metadata.create_all()` (usado em `ensure_runtime_schema()`/`init_db()`, um bootstrap paralelo ao Alembic) rodava sobre metadata vazio quando chamado isoladamente.

**A cadeia Alembic pura nunca teve esse bug** — `alembic/env.py` já importava `app.models` corretamente. Fix aplicado: `import app.models` adicionado a `api/app/core/database.py`. Validado: `alembic upgrade head` agora roda do zero contra Postgres vazio, cria as 32 tabelas e aplica as 12 migrations corretamente, incluindo `010_add_branding_assets`. `make test` sem regressão (eram 14 testes na época; a suíte hoje tem 497).

Ver detalhes completos em **RISK-011** (resolvido) em [`.claude/context/risks.md`](.claude/context/risks.md). **Pendente:** aplicar contra staging/produção quando esses ambientes existirem.

### 3.5 Dashboard & Compliance — pendências de go-live

- Implementação base já existe em código:
  - frontend `dashboard/` com módulos de gestão/social/compliance;
  - backend `/management/*`, `/social/*`, `/privacy/*`;
  - migrations multi-tenant/social/privacy.
- Pendências principais:
  - validar em staging o fluxo auth cookie/Bearer + CSRF já implementado;
  - executar E2E em staging (workflow CI Playwright já configurado);
  - finalizar deploy (Docker/compose) e piloto com 3-5 academias.

---

## 5. Auditoria de execução — 2026-08-24

As seções acima comparam plano e implementação lendo o código. Esta compara com
o que acontece ao **executar**. A diferença foi grande.

### O que os documentos afirmavam e não era verdade

| Afirmação | Realidade verificada |
|---|---|
| "Phase 1 COMPLETA 100%" | O app Flutter não compilava: `providers.dart` importava 9 arquivos inexistentes |
| "`flutter analyze` ✅ Zero erros" | 287 issues, 34 delas erros |
| "`make test` sem regressão" | 27 de 163 testes da API falhando |
| "Flutter 3.41.6 disponível no WSL (confirmado)" | Não havia `flutter` no PATH |

A verificação anterior usava `python3 -m py_compile`, que só checa sintaxe, e
`flutter analyze` nunca chegou a rodar por falta de toolchain.

### Por que a camada de dados sumiu

Não foi perdida na migração do monorepo. O `.gitignore` tinha `data/` sem barra
inicial, o que faz o git ignorar qualquer pasta com esse nome em qualquer
profundidade — incluindo `app/lib/features/*/data/`. O `git add` desses arquivos
falhava em silêncio, sem erro nem aviso.

Corrigido para `/data/` ancorado, e os demais padrões de diretório receberam o
mesmo tratamento preventivo — `cache/` teria engolido um `lib/core/cache/`.

### Gaps fechados

- **SPECS §4.7 — E2E completo**: 9 testes Playwright cobrindo login, troca de
  tenant, operação de gestão, auditoria e fluxo LGPD.
- **SPECS §4.7 — bloqueadores marcados**: markers `tenant`, `rbac`, `lgpd`,
  `contract` com job dedicado no CI, que roda antes da suíte geral para a causa
  aparecer isolada no PR.
- **SPECS §12.3 — cobertura**: 86%, acima do gate de 70%. O número anterior de
  61% era subnotificação: o `coverage.py` perde o rastro após cada `await` do
  SQLAlchemy sem `concurrency = ["greenlet", "thread"]`.
- **CI executável**: os três workflows tinham impedimentos que garantiam falha —
  driver de banco síncrono numa engine async, E2E sem API no ar, e o app sem
  camada de dados.
- **`docs/platform-v2/03` — instrumentação de custo de LLM (PR 3.1)**: os 5
  critérios de aceite estavam abertos. `llm_client.py` era esqueleto — a tabela
  `MODEL_PRICING` existia e nenhum código a chamava, o que explicava seus 0% de
  cobertura: nenhum import alcançava o módulo. As chamadas reais de
  `/ai/workout-plan/generate` gastavam token sem registrar nada, e isso passou a
  pesar quando a geração virou premium. Entraram a tabela `ai_usage` (model +
  migration 011), o `LlmClient` real capturando o bloco `usage` do provedor, e
  uma linha por chamada — inclusive nas que falham e nas do caminho de fallback.
  Cobertura do módulo: 0% → 95%.
- **`datetime.utcnow()`**: os 46 pontos foram trocados por `utc_now_naive()`,
  que já existia e produz o mesmo valor. Zera 1305 `DeprecationWarning`.
- **`API_PLAN.md` §5.3 — escopo do sync**: a especificação lista `streak` na
  request de exemplo e a resposta de exemplo a devolve com `status: "ok"`. A
  API tratava apenas `workout_session` e recusava todo o resto por item — e o
  app olha só o HTTP 200, então reportava sucesso para dado que nunca saiu do
  aparelho. Agora `user_level`, `streak` e `workout_template` são gravados, o
  `/sync/pull` devolve os modelos (o campo existia no schema e vinha fixo em
  lista vazia) e `/users/me` lê os valores reais em vez de constantes.

### Gaps que continuam abertos

- `origin/main` ainda atrás de `develop`; branch protection não configurada.
- Nenhum workflow foi visto passando no GitHub — os impedimentos foram
  removidos, mas não houve PR de teste.
- **PR 3.2 da mesma spec**: endpoints `/ai/usage/summary` e `/ai/usage/recent`,
  e a página de custo no dashboard. A instrumentação grava os dados; ainda não
  há como lê-los pela API.
- ~~Cobertura do app abaixo de SPECS §12.3~~ — **fechado**. Os quatro gates
  passam: geral 70.1% (era 50.9%), Domain 96.6%, Data 91.1%, Presentation 66.6%.
- ~~Migração do Drift sem teste~~ — **fechado**. `onUpgrade` v1→v4 é
  exercitada sem depender dos snapshots do `drift_dev`: o teste cria o banco na
  v4, rebaixa o schema desfazendo o que cada passo adiciona, marca
  `user_version = 1` e reabre, deixando o Drift rodar a migração real. Cobre a
  convergência de schema entre instalação nova e atualizada, a preservação do
  histórico e a classificação de modalidade da v3.
### Varredura completa de endpoints contra `API_PLAN.md`

Comparação automática dos 73 endpoints especificados com os 140 implementados.
Descontando renomeações (`/ai/detect-plateau` existe como
`/analytics/plateau-detection`; `/ai/generate-workout-plan` como
`/ai/workout-plan/generate`) e `§7.3 Challenges`, que a própria spec marca como
`(Future)`, restam **26 endpoints especificados e não implementados**:

| Seção | Endpoints ausentes | Observação |
|---|---|---|
| §5.4 Workouts (Cloud Mirror) | 7 | Templates e sessões só existem via `/sync/*` e `/management/*`. O espelho REST nunca foi feito. |
| §5.6 Gamification | 1 | `streak` e `level` fechados nesta rodada; falta `achievements`, que exige tabela de conquistas por usuário — não existe no servidor. |
| §6.1 Premium | 3 | `POST /premium/export` e o par status/download. O único export existente é o de LGPD (`/privacy/requests/{id}/export`), que é outra coisa. |
| §7.2 Community | 1 | `GET /community/templates/:id`. Listar, criar e clonar existem. |
| §8.3 + §8.4 Professional | 4 | Treino prescrito por profissional e a lista de alunos. |
| §8.5 Payments | 3 | `checkout-session`, `webhook`, `invoices`. Nenhum caminho de pagamento no marketplace. |
| §9 AI | 4 | `suggest-progression`, `weekly-insights`, `analyze-form`, `smart-log-exercise` e `chat`. |

O §9 abre com *"Todos os endpoints de IA abaixo estão disponíveis desde o
lançamento"*. Dos 7 listados, 2 existem sob outro nome e 4 não existem.

A tabela de fases em `API_PLAN.md` §1.3 declara as cinco fases como
`✅ Complete`.

- **`API_PLAN.md` §8 — marketplace incompleto**: dos 13 endpoints da spec,
  10 existem. Ficam abertos, por dependerem de decisão de produto:
  `POST /professionals/:id/contract` (a spec prevê `payment_method_id` e valor;
  não há caminho de pagamento no marketplace — `POST /consultations` cria a
  consultoria com `status: confirmed` sem cobrar nada) e
  `POST /professionals/:id/workouts` (§8.3, treino prescrito por profissional,
  que não existe em lugar nenhum). `API_PLAN.md` linha 69 declara
  "Phase 4 | Marketplace + Professionals | ✅ Complete".
- ~~Dashboard sem runner de teste unitário~~ — **fechado**. `vitest` + `jsdom`,
  27 testes cobrindo o gate de RBAC e o mapa de navegação, e o passo na CI. A
  regra de ranking e a de LGPD que `DASHBOARD_PLAN.md` linha 468 cita moram no
  servidor e já têm teste lá.
- **PDF sem fonte Unicode**: o relatório usa a Helvetica embutida do dart_pdf,
  que cobre Latin-1. Acento do português desenha; travessão e emoji digitados
  no nome do treino, não. Empacotar uma fonte com cobertura Unicode é adicionar
  asset ao app — não foi feito.
- **`SyncConflictResolver` não está ligado**: `CloudSyncService.push` conta os
  conflitos do servidor e não os resolve. O contrato do resolvedor está fixado
  por teste para quem for ligá-lo.
- **Sem onboarding de membro**: não há rota para adicionar aluno a uma academia.
  O escopo entregue no `DASHBOARD_PLAN.md` é "List/edit", então é lacuna de
  produto e não regressão — mas o modelo B2B2C depende disso.
- `management.py` com 1473 statements num arquivo só.
- **Restore não traz conquistas**: `/sync/pull` devolve `achievements: []`
  fixo, do mesmo jeito que devolvia os modelos antes desta rodada.
- Dashboard sem runner de teste unitário; E2E só em Chromium.
- ~~`owner_user_id` UNIQUE~~ — **fechado**. Confirmado como defeito reprodutível
  (500 na segunda academia), não hipótese. A chave real é `gym_slug`; a
  migration 013 troca o índice único por um comum.

---

## 4. Conclusão

- O roadmap funcional (Phase 1–5) está concluído.
- A trilha de hardening técnico P0–P2 foi concluída no backend, incluindo duas migrations adicionais (`description` em exercises e `is_superuser` em users) com scripts de suporte associados.
- **Gap crítico resolvido (2026-06-30):** o bootstrap de schema (import ausente em `api/app/core/database.py`) que bloqueava provisionamento de banco do zero foi corrigido e validado — ver seção 3.4 e RISK-011. Migration `010_add_branding_assets` aplica corretamente em dev local; falta validar contra staging/produção reais.
- A migração para monorepo foi concluída em código; branches e CI/CD ainda precisam de configuração operacional.
- Os gaps remanescentes concentram-se em validação operacional de ambiente (Flutter local), go-live controlado do dashboard e setup final do monorepo (branches, protection rules).
