# IronLog — Codex Task Routing

## Task → Agent Mapping

When a task is submitted, route to the appropriate agent context:

| Task Description | Agent Context | Key File |
|-----------------|---------------|----------|
| New API endpoint, router, model, schema | Backend Agent | `.claude/agents/backend-agent.md` |
| New dashboard component, hook, page | Frontend Agent | `.claude/agents/frontend-agent.md` |
| Flutter screen, widget, provider | Frontend Agent | `.claude/agents/frontend-agent.md` |
| Alembic migration, schema change | Database Agent | `.claude/agents/database-agent.md` |
| Docker, Nginx, CI/CD, infrastructure | DevOps Agent | `.claude/agents/devops-agent.md` |
| Security audit, auth, permissions | Security Agent | `.claude/agents/security-agent.md` |
| Writing or updating tests | QA Agent | `.claude/agents/qa-agent.md` |
| User story, spec, product decision | Product Agent | `.claude/agents/product-agent.md` |
| README, docs/, .claude/context/, ADR | Documentation Agent | `.claude/agents/documentation-agent.md` |
| Architecture decision, ADR, coupling | Architecture Agent | `.claude/agents/architecture-agent.md` |
| TailwindCSS, UI components, UX copy | UX/UI Agent | `.claude/agents/ux-ui-agent.md` |
| REST contract, Swagger, API versioning | API Agent | `.claude/agents/api-agent.md` |
| Pre-deploy checklist, rollback plan | Release Agent | `.claude/agents/release-agent.md` |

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
- `.claude/context/context.md` — project context
- `.claude/context/commands.md` — verified commands

Load when relevant:
- `.claude/context/architecture.md` — structural changes
- `.claude/context/decisions.md` — architectural decisions
- `.claude/context/conventions.md` — code standards
- `specs/features/[name].spec.md` — feature implementation
