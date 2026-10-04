# Gotchas — IronLog

> Armadilhas conhecidas. Fonte primária: [`context/risks.md`](context/risks.md) (lista completa de riscos com severidade) — este arquivo é o resumo prático "cuidado antes de mexer aqui".

## Coisas que quebram fácil

- **Query sem `gym_id`** — qualquer query de dado de usuário sem escopo de tenant vaza dados entre academias. É o risco crítico nº 1 do projeto (RISK-001). Revisar toda query nova nesse critério.
- **Editar migration existente** — Alembic não tolera isso bem em produção. Sempre criar nova migration, nunca editar uma já aplicada.
- **`.env.example` com `SECRET_KEY=change-me-...`** — se esse placeholder for copiado para produção sem alteração, tokens JWT ficam forjáveis (RISK-002).

## Bugs/débitos conhecidos

- Dashboard não tem testes unitários, só E2E via Playwright (RISK-004).
- Cobertura de testes do app Flutter não verificada/auditada (RISK-007).
- Rate limiting configurado via slowapi mas thresholds nunca auditados sob carga real (RISK-006).
- CORS em desenvolvimento pode estar permissivo — checar antes de qualquer deploy (RISK-005).
- Endpoint `POST /users/me/avatar` é stub, não implementado de fato (ver README.md).
- `Sync Resolve` (`POST /sync/resolve`) está parcial.

## Arquivos/áreas sensíveis

Ver lista completa em [permissions.md](permissions.md). Resumo: `api/app/core/tenant.py`, `api/app/core/config.py`, `api/app/routers/auth.py`, `dashboard/src/infra/`, `app/lib/core/`, qualquer `.env`.

## Dependências problemáticas

- `bcrypt<4.2` — restrição de versão fixada propositalmente em `pyproject.toml`. Não atualizar sem checar se a trava ainda é necessária.
- Storage de imagens de exercícios em `api/assets/exercises/` é local — sem CDN/object storage definido para produção em escala (RISK-008).
- Gateway de pagamento para `premium/` não selecionado/implementado — módulo existe mas é placeholder de integração (RISK-009).

## Cuidados antes de refatorar

- Qualquer refactor em `api/app/core/tenant.py` exige revisão arquitetural explícita — é o middleware que garante isolamento multi-tenant em todo o sistema.
- Mudança de contrato de API (`api/app/routers/`) sem spec documentada quebra o contrato com dashboard e app simultaneamente — coordenar antes.
- Acoplamento entre `api/`, `dashboard/` e `app/` deve ser evitado — são sub-projetos independentes por design (ver [context/decisions.md](context/decisions.md)).

## Estrutural

- RISK-003 (`context/risks.md`) menciona conflito entre um arquivo vazio `.codex` e o diretório `.codex/` — **já resolvido**, `.codex/` existe como diretório normalmente. `context/risks.md` está desatualizado nesse ponto (ver nota em [changelog.md](changelog.md)).
