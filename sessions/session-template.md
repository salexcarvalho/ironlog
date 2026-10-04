# Session: [DESCRIÇÃO]

**Data:** YYYY-MM-DD
**Agente:** Claude | Codex | Cursor | Grok | Windsurf
**Operador:** [nome]
**Tipo:** feature | bugfix | refactor | security | review | release | infra
**Duração estimada:** [X horas]

---

## Objetivo

[O que esta sessão deve alcançar?]

## Contexto Inicial

**Branch:** `[BRANCH]`
**Estado do projeto:** `[Descrição breve do estado antes da sessão]`
**Referências:**
- Spec: `specs/features/[nome].spec.md` (se aplicável)
- Issue: `#[número]` (se aplicável)
- Prompt usado: `prompts/[tipo].md`

---

## Log de Mudanças

### [HH:MM] [Ação realizada]
- Arquivo: `[caminho]`
- Mudança: `[O que foi feito]`
- Motivo: `[Por que]`

### [HH:MM] [Próxima ação]
...

---

## Arquivos Criados

| Arquivo | Tipo | Motivo |
|---------|------|--------|
| `path/file.py` | novo | [motivo] |

## Arquivos Modificados

| Arquivo | Mudança |
|---------|---------|
| `path/file.py` | [descrição da mudança] |

## Comandos Executados

```bash
[comando 1]
[comando 2]
```

---

## Resultado

**Status:** ✅ Concluído | 🔄 Em Progresso | ❌ Bloqueado
**Testes:** ✅ Passando | ❌ Falhando | ⚠️ Não executados

### Resumo do que foi feito

[Parágrafo descrevendo o resultado]

### Pendências para próxima sessão

- [ ] [Item pendente 1]
- [ ] [Item pendente 2]

### Riscos identificados

- [Risco]: [Recomendação]

---

## Quality Gate

- [ ] Lint: `make lint` / `npm run lint` / `flutter analyze`
- [ ] Testes: `make test` / `npm run test:e2e` / `flutter test`
- [ ] Build: `docker build` / `npm run build`
- [ ] Sem secrets expostos
- [ ] Tenant scope verificado
