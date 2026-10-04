# Decision Log

Use este arquivo para registrar decisões técnicas relevantes.

Formato padrão:

```
## YYYY-MM-DD — Decision Title

### Context
Why this decision was needed.

### Decision
What was decided.

### Consequences
What changes as a result.

### Status
Accepted | Rejected | Deprecated | Superseded
```

---

## 2024-XX-XX — FastAPI + SQLModel como stack de API

### Context
Necessidade de API REST de alta performance com suporte a async, tipagem forte e esquemas de validação integrados ao ORM.

### Decision
Adotar FastAPI (framework) + SQLModel (ORM que combina SQLAlchemy + Pydantic), com asyncpg para conexão assíncrona com PostgreSQL.

### Consequences
- Toda a lógica de banco deve usar `async/await`
- Schemas Pydantic v2 para validação de entrada e saída
- Alembic para gerenciamento de migrations (SQLModel não gera automaticamente)

### Status
Accepted

---

## 2024-XX-XX — Multi-tenant via gym_id em todas as queries

### Context
O sistema precisa suportar múltiplas academias (tenants) com isolamento de dados.

### Decision
Implementar multi-tenancy via coluna `gym_id` em todas as tabelas de dados de usuário. O middleware `core/tenant.py` injeta o tenant context em cada request.

### Consequences
- Qualquer query que não inclua `gym_id` no escopo é um bug crítico de vazamento de dados
- Novo código deve sempre incluir `.where(Model.gym_id == tenant_id)` ou equivalente
- Testes devem verificar isolamento entre tenants

### Status
Accepted

---

## 2024-XX-XX — JWT em HTTP-only cookies com CSRF

### Context
Necessidade de autenticação segura para web (dashboard) e mobile (app).

### Decision
Usar JWT tokens armazenados em HTTP-only cookies (previne XSS) com CSRF tokens para requests state-changing (previne CSRF). Mobile usa Authorization header.

### Consequences
- Dashboard deve enviar `X-CSRF-Token` header em POST/PUT/PATCH/DELETE
- Cookies configurados como `SameSite=Strict` + `Secure` em produção
- Refresh token em cookie separado com TTL de 30 dias

### Status
Accepted

---

## 2024-XX-XX — React + Vite + TanStack Query para Dashboard

### Context
Dashboard administrativo precisa de UI responsiva e performática com gerenciamento de estado servidor eficiente.

### Decision
Adotar React 18 + Vite + TanStack Query (server state) + Zustand (client state) + TailwindCSS (styling) + Zod (validation).

### Consequences
- Sem Redux ou Context para estado servidor
- TanStack Query gerencia cache, loading e refetch automático
- Zustand apenas para estado UI (modais, preferências)

### Status
Accepted

---

## 2024-XX-XX — Flutter para Mobile App

### Context
App mobile cross-platform para iOS e Android com performance nativa.

### Decision
Adotar Flutter (Dart) com Riverpod (state), go_router (navigation), Drift (local SQLite), Freezed (data classes).

### Consequences
- Single codebase para iOS e Android
- Local-first architecture com Drift para funcionalidade offline
- Code generation obrigatório: `flutter pub run build_runner build`

### Status
Accepted

---

## 2025-05-15 — Universal AgentOps Structure

### Context
Necessidade de padronizar contexto persistente, agentes, skills, hooks e specs para uso seguro com múltiplos agentes de IA (Claude, Codex, Cursor, etc.).

### Decision
Criar estrutura `.ai/`, `.claude/`, `agents/`, `specs/`, `prompts/`, `sessions/`, `results/` seguindo o padrão Universal AgentOps.

### Consequences
- AGENTS.md como entrada universal para todos os agentes
- .ai/context.md como contexto neutro compartilhado
- CLAUDE.md preservado com adições mínimas
- .codex arquivo vazio existente é conflito — não deletado, documentado como risco

### Status
Accepted

---

## 2026-06-30 — Consolidação de `.ai/`, `agents/`, `prompts/` dentro de `.claude/`

### Context
A estrutura Universal AgentOps (ADR acima) já estava madura, mas espalhada por vários diretórios paralelos na raiz, sem um índice único para o Claude Code. Reorganização solicitada para criar uma camada de contexto `.claude/` completa e navegável.

### Decision
Mover `.ai/*.md` → `.claude/context/`, `agents/*.md` → `.claude/agents/`, `prompts/*.md` → `.claude/prompts/`. `specs/`, `sessions/`, `results/`, `docs/`, `scripts/` permanecem na raiz (cross-tool, não duplicados). `AGENTS.md` continua na raiz como entrada universal.

### Consequences
- Referências internas a `.ai/` em arquivos movidos foram atualizadas para `.claude/context/`.
- `agents/`, `prompts/`, `.ai/` na raiz viram diretórios com apenas um `README.md` de redirecionamento.
- `AGENTS.md` e `.claude/settings.json` precisam ser atualizados para refletir os novos caminhos (ver `.claude/changelog.md`).

### Status
Accepted
