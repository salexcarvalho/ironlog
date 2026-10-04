# Result: [TIPO] — [ESCOPO]

**Data:** YYYY-MM-DD
**Tipo:** code-review | security-audit | quality-gate | architecture-review | performance-review
**Escopo:** [arquivo(s) ou módulo auditado]
**Agente:** Claude | Codex | Cursor | Grok | Windsurf
**Operador:** [nome]
**Skill usado:** `.claude/skills/[skill]/SKILL.md`

---

## Resumo

[1-3 frases descrevendo o resultado geral]

**Status Final:** ✅ APPROVED | ❌ BLOCKED | ⚠️ APPROVED WITH WARNINGS

---

## Itens por Severidade

### 🔴 BLOCKER (impede merge/release)

- [ ] `[arquivo:linha]` — [problema] — **Ação:** [o que fazer]

### 🟡 WARNING (não bloqueia, mas deve ser tratado)

- [ ] `[arquivo:linha]` — [problema] — **Recomendação:** [o que fazer]

### 🔵 SUGGESTION (melhoria opcional)

- [descrição da sugestão]

---

## Itens Verificados e Aprovados

- [item verificado sem problema]
- [outro item aprovado]

---

## Ações Necessárias

| Prioridade | Item | Responsável | Prazo |
|------------|------|-------------|-------|
| Alta | [ação] | [nome] | [data] |
| Média | [ação] | [nome] | [data] |

---

## Referências

- Session: `sessions/YYYY-MM-DD-[tipo].md`
- Spec: `specs/features/[nome].spec.md` (se aplicável)
