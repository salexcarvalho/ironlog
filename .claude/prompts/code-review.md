# Prompt: Code Review

Use este prompt para solicitar revisão de código no IronLog.

---

Faça uma revisão de código do seguinte arquivo/PR do projeto IronLog:

**Arquivo(s):** `[CAMINHO DO ARQUIVO]`
**Contexto:** `[DESCRIÇÃO DA MUDANÇA]`
**Sub-projeto:** `[api | dashboard | app]`

Aplique o skill `.claude/skills/code-review/SKILL.md` e verifique:

1. Qualidade: legibilidade, padrões do projeto (`.claude/context/conventions.md`)
2. Segurança: auth, tenant isolation (`gym_id`), secrets, CSRF
3. Testes: cobertura dos cenários críticos
4. Arquitetura: separação de responsabilidades, modularidade
5. API: contrato, status codes, envelope de resposta
6. Database: N+1, índices, migrations corretas

Formato de output:
- BLOCKER: [item que impede merge]
- WARNING: [problema não bloqueante]
- SUGGESTION: [melhoria opcional]
- Status final: APPROVED / NEEDS CHANGES
