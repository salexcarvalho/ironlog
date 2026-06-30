# 📊 IRONLOG — GAP ANALYSIS

> Comparação atualizada entre plano e implementação real.
> **Status:** Phase 1–5 Complete | Hardening API P0–P2 Complete | Dashboard S1-S11 Implemented (go-live pending) | Monorepo Migration Complete (branch `develop` pushada; `main` e branch protection pendentes)
> **Data:** 2026-04-29 (seção 3.1 revisada em 2026-06-30 via auditoria real de `git log`/`git branch -a`)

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
| **Migration `010_add_branding_assets`** | Aplicar via `alembic upgrade head` | **Bloqueado**: cadeia de migrations falha em banco vazio (RISK-011, dependência de bootstrap quebrado em `api/app/core/database.py`) | 🔴 Bloqueado |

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

### 3.4 Bootstrap de schema quebrado em banco vazio (NOVO — descoberto 2026-06-30)

Ao tentar aplicar a migration `010_add_branding_assets.py` pendente desde abril, descobriu-se que **a cadeia de migrations Alembic não roda do zero**:

- A migration `001_sprint1_multi_tenant.py` cria `gym_memberships` com FK para `users.id`, mas nenhuma migration cria a tabela `users`.
- `users` só existe via `SQLModel.metadata.create_all()`, chamado em `ensure_runtime_schema()`/`init_db()` (`api/app/core/database.py:40-60`) — um caminho de bootstrap paralelo ao Alembic.
- Testado contra um PostgreSQL de dev genuinamente vazio: tanto `alembic upgrade head` quanto `ensure_runtime_schema()` falham (a segunda função quebra em `_ensure_exercise_columns`, que assume que `exercises` já foi criada por `create_all()` — mas `create_all()` não criou nenhuma tabela, rollback silencioso).

Ver detalhes e mitigação proposta em **RISK-011** ([`.claude/context/risks.md`](.claude/context/risks.md)). Isso bloqueia: aplicar a migration de branding, provisionar qualquer ambiente novo (staging, CI, onboarding de dev) do zero.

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

## 4. Conclusão

- O roadmap funcional (Phase 1–5) está concluído.
- A trilha de hardening técnico P0–P2 foi concluída no backend, incluindo duas migrations adicionais (`description` em exercises e `is_superuser` em users) com scripts de suporte associados.
- **Novo gap crítico (2026-06-30):** o bootstrap de schema (Alembic vs. `create_all()`) está quebrado para provisionamento do zero — ver seção 3.4 e RISK-011. Isso é mais urgente que os outros gaps "go-live", pois bloqueia qualquer ambiente novo, incluindo o próprio staging que os outros gaps dependem.
- A migração para monorepo foi concluída em código; branches e CI/CD ainda precisam de configuração operacional.
- Os gaps remanescentes concentram-se em validação operacional de ambiente (Flutter local), go-live controlado do dashboard e setup final do monorepo (branches, protection rules).
