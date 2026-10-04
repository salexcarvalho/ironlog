# Changelog — `.claude/`

Histórico de mudanças estruturais nesta pasta de contexto.

## 2026-06-30 — Consolidação inicial da pasta `.claude/`

### Contexto
O projeto já tinha um sistema "Universal AgentOps" maduro (ver `context/decisions.md`, ADR 2025-05-15) espalhado em `AGENTS.md`, `.ai/`, `agents/`, `prompts/`, `specs/`, `sessions/`, `results/`, e um `.claude/` parcial (`settings.json`, `hooks/`, `skills/`). Não havia um índice único nem estrutura padronizada Claude Code.

### Mudanças
- Movido `agents/*.md` (12 arquivos) → `.claude/agents/`
- Movido `prompts/*.md` (10 arquivos) → `.claude/prompts/`
- Movido `.ai/*.md` (9 arquivos) → `.claude/context/`
- Criados: `CLAUDE.md`, `rules.md`, `persona.md`, `permissions.md`, `gotchas.md`, `env.md`, `ignore.md`, `mcp.json`, `commands/`, `workflows/`, `guides/`, `memory/`, `tasks/`, `scripts/`, `examples/`, `snippets/`, `routines/`, `teams/`
- Mantidos no lugar (cross-tool, não duplicados): `specs/`, `sessions/`, `results/`, `docs/`, `scripts/` (apenas referenciados)
- Adicionado README.md de redirecionamento em `agents/`, `prompts/`, `.ai/` (locais antigos)

### Observação
- `context/risks.md` (RISK-003, `.codex` arquivo vazio) está desatualizado — `.codex/` já existe como diretório normalmente. Não corrigido no arquivo original para não reescrever histórico de risco sem confirmação; anotado em [gotchas.md](gotchas.md).

### Pendências
Ver seção "Informações pendentes" no resumo de reorganização (entregue ao usuário na sessão que criou este changelog).

## 2026-06-30 — Correção de referências em `.codex/`

### Contexto
`.codex/` (config do Codex CLI) ainda referenciava `agents/*.md` e `.ai/*.md`, que após a consolidação acima viraram apenas READMEs de redirecionamento. Isso quebraria o roteamento do Codex.

### Mudanças
Atualizadas 13 referências em `.codex/config/routing.md`, `.codex/config/context.md`, `.codex/config/model.md`, `.codex/hooks/pre-task.md`, `.codex/hooks/post-task.md`, `.codex/hooks/security-check.md`, `.codex/hooks/code-review.md`, `.codex/prompts/bug-fix.md`, `.codex/prompts/security-audit.md`, `.codex/skills/security-check.md` — todas apontando agora para `.claude/agents/` e `.claude/context/`.

### Decisão sobre `agents/`, `prompts/`, `.ai/` (raiz)
Mantidas como diretórios apenas com `README.md` de redirecionamento (decisão explícita do usuário) — não deletadas.
