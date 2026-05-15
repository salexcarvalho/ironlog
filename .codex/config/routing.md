# IronLog — Codex Task Routing

## Task → Agent Mapping

When a task is submitted, route to the appropriate agent context:

| Task Description | Agent Context | Key File |
|-----------------|---------------|----------|
| New API endpoint, router, model, schema | Backend Agent | `agents/backend-agent.md` |
| New dashboard component, hook, page | Frontend Agent | `agents/frontend-agent.md` |
| Flutter screen, widget, provider | Frontend Agent | `agents/frontend-agent.md` |
| Alembic migration, schema change | Database Agent | `agents/database-agent.md` |
| Docker, Nginx, CI/CD, infrastructure | DevOps Agent | `agents/devops-agent.md` |
| Security audit, auth, permissions | Security Agent | `agents/security-agent.md` |
| Writing or updating tests | QA Agent | `agents/qa-agent.md` |
| User story, spec, product decision | Product Agent | `agents/product-agent.md` |
| README, docs/, .ai/, ADR | Documentation Agent | `agents/documentation-agent.md` |
| Architecture decision, ADR, coupling | Architecture Agent | `agents/architecture-agent.md` |
| TailwindCSS, UI components, UX copy | UX/UI Agent | `agents/ux-ui-agent.md` |
| REST contract, Swagger, API versioning | API Agent | `agents/api-agent.md` |
| Pre-deploy checklist, rollback plan | Release Agent | `agents/release-agent.md` |

## Multi-Agent Tasks

Some tasks require multiple agents in sequence:

### New Feature Flow
1. Product Agent → spec review
2. Architecture Agent → impact assessment
3. Database Agent → migration (if schema changes)
4. Backend Agent → API endpoint
5. Frontend Agent → UI
6. QA Agent → tests
7. Security Agent → security review
8. Release Agent → deploy readiness

### Bug Fix Flow
1. Backend/Frontend Agent → investigation
2. QA Agent → regression test
3. Security Agent → if security-related

## Context Files to Load per Task

Always load:
- `.ai/context.md` — project context
- `.ai/commands.md` — verified commands

Load when relevant:
- `.ai/architecture.md` — structural changes
- `.ai/decisions.md` — architectural decisions
- `.ai/conventions.md` — code standards
- `specs/features/[name].spec.md` — feature implementation
