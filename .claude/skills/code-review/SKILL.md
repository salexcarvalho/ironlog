# Skill: Code Review

## Purpose
Revisar código gerado ou alterado no IronLog, identificando bugs, inconsistências, problemas de segurança e violações de padrão.

## When to Use
- Após qualquer geração de código
- Antes de mergear um PR
- Ao revisar código legado antes de modificar

## Required Context
- Leu `AGENTS.md` e `.claude/context/context.md`
- Identificou linguagem e sub-projeto (api/dashboard/app)
- Tem o diff completo ou arquivo completo para revisão

## Inputs
- Arquivo(s) de código para revisão
- Diff do PR (se disponível)
- Contexto da tarefa que gerou o código

## Steps

1. **Verificar padrões** — O código segue `.claude/context/conventions.md`?
2. **Verificar lógica** — Existe bug, case não tratado, lógica incorreta?
3. **Verificar segurança** — Há secret exposto, query sem tenant scope, input não validado?
4. **Verificar testes** — Existem testes? Cobrem casos de erro?
5. **Verificar qualidade** — Há duplicação, code smell, complexidade desnecessária?
6. **Verificar impacto** — Quebra API contract? Tem breaking change?
7. **Verificar documentação** — Código autoexplicativo? Precisa de comentário?

## Validation
Executar antes de finalizar:
```bash
# API
make lint
make test

# Dashboard
npm run lint
npm run build

# Mobile
flutter analyze
flutter test
```

## Output Format

```
## Code Review — [Arquivo/PR]

### 🔴 BLOCKERS
- [linha/trecho]: [problema]: [correção sugerida]

### 🟡 WARNINGS
- [linha/trecho]: [problema]: [melhoria sugerida]

### 🔵 SUGGESTIONS
- [linha/trecho]: [observação opcional]

### ✅ APPROVED / ❌ BLOCKED
[Resultado com justificativa]
```

## Safety Rules
- Não expor secrets no output
- Não reescrever lógica sem entender o contexto completo
- Não aprovar código com BLOCKER pendente
