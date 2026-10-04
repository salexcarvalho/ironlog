# Claude Code — IronLog

> Camada de contexto para o Claude Code neste repositório. Complementa, não substitui, [`AGENTS.md`](../AGENTS.md) (entrada universal para qualquer agente de IA) e a documentação principal em [`docs/`](../docs/).

## O que é este projeto

**IronLog** — SaaS de fitness multi-tenant (B2B2C). Academias (tenants) oferecem a academias clientes um app de registro de treinos com white-label, ranking social, gamificação e marketplace de consultorias.

Três superfícies:
- **App Mobile** (`app/`) — Flutter, offline-first
- **API** (`api/`) — FastAPI, fonte de verdade dos dados
- **Dashboard Web** (`dashboard/`) — React, operação de academia/compliance

Visão completa de produto: [README.md](../README.md), [PDR.md](../PDR.md), [ARCHITECTURE.md](../ARCHITECTURE.md).

## Stack

| Camada | Tecnologia |
|---|---|
| API | Python 3.12, FastAPI, SQLModel, PostgreSQL (asyncpg), Redis, Celery, Alembic |
| Dashboard | React 18, TypeScript, Vite, TailwindCSS, TanStack Query, Zustand |
| Mobile | Flutter (Dart), Riverpod, go_router, Drift (SQLite local) |
| Auth | JWT + cookies HTTP-only + CSRF + RBAC |

Detalhes completos: [context/project.md](context/project.md), [context/architecture.md](context/architecture.md).

## Como rodar localmente

```bash
# API (de api/, com venv ativo)
make infra && make dev      # http://localhost:9500

# Dashboard (de dashboard/)
npm run dev

# Mobile (de app/)
flutter run
```

Comandos completos por workflow (install/build/test/lint/db/deploy): [commands/](commands/) e [context/commands.md](context/commands.md).

## Convenções de código e arquitetura

- Clean Architecture (app), Layered Architecture (API), feature-based modularization no dashboard.
- Multi-tenant via `gym_id` obrigatório em toda query de dado de usuário — ver [rules.md](rules.md).
- Convenções completas de naming, error handling, testes: [context/conventions.md](context/conventions.md).

## Antes de mexer no projeto, o Claude deve sempre:

1. Ler [`AGENTS.md`](../AGENTS.md) (regras universais) e [context/context.md](context/context.md).
2. Checar [permissions.md](permissions.md) — o que pode editar livremente vs. o que exige confirmação.
3. Checar [gotchas.md](gotchas.md) — armadilhas conhecidas do projeto.
4. Se for feature nova, checar spec relacionada em [`specs/features/`](../specs/features/).
5. Identificar o agente especializado adequado em [agents/](agents/), se a tarefa for complexa.
6. Seguir o workflow correspondente em [workflows/](workflows/).
7. Validar com os comandos de [context/validation.md](context/validation.md) antes de concluir.

## Índice da pasta `.claude/`

| Pasta/arquivo | Conteúdo |
|---|---|
| [rules.md](rules.md) | Regras fixas — o que pode/não pode mudar |
| [persona.md](persona.md) | Como o Claude deve atuar neste repo |
| [agents/](agents/) | 12 agentes especializados (backend, frontend, security, etc.) |
| [skills/](skills/) | Habilidades reutilizáveis (code-review, bug-fix, sql-migration, etc.) |
| [hooks/](hooks/) | Checklists automáticos pre/post-task |
| [commands/](commands/) | Comandos do projeto por workflow |
| [workflows/](workflows/) | Passo a passo (feature, bugfix, release, etc.) |
| [prompts/](prompts/) | Prompts reutilizáveis para tarefas recorrentes |
| [context/](context/) | Contexto de produto, arquitetura, convenções, riscos, decisões, glossário |
| [guides/](guides/) | Índice para `docs/` (setup, deployment, security, troubleshooting) |
| [memory/](memory/) | Índice para `sessions/`, `results/`, decision log |
| [tasks/](tasks/) | Templates de tarefas recorrentes (bugfix, feature, refactor, review) |
| [examples/](examples/) | Exemplos reais de código do projeto |
| [scripts/](scripts/) | Índice para `scripts/` |
| [gotchas.md](gotchas.md) | Armadilhas conhecidas do projeto |
| [permissions.md](permissions.md) | O que pode/não pode ser editado sem confirmação |
| [env.md](env.md) | Estrutura de variáveis de ambiente (sem valores) |
| [ignore.md](ignore.md) | O que está fora do contexto do Claude e por quê |
| [changelog.md](changelog.md) | Histórico de mudanças nesta pasta `.claude/` |
| [settings.json](settings.json) | Configuração do Claude Code para este repo |
| [mcp.json](mcp.json) | Configuração de servidores MCP (se houver) |

## Fora do escopo desta pasta

`specs/`, `sessions/`, `results/`, `docs/`, `scripts/` continuam na raiz do repositório — são compartilhados entre diferentes agentes de IA (Claude, Codex, etc.) e não foram duplicados aqui. Esta pasta `.claude/` referencia esses diretórios, não os substitui.
