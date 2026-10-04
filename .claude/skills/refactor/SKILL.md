# Skill: Refactor

## Purpose
Refatorar código do IronLog sem alterar comportamento externo, melhorando legibilidade, manutenibilidade e aderência aos padrões.

## When to Use
- Código complexo demais para uma função
- Duplicação identificada entre módulos
- Padrão inconsistente com o restante do projeto
- Preparação para adicionar nova feature

## Required Context
- Entender o comportamento atual antes de refatorar
- Ter testes cobrindo o código a ser refatorado
- Saber o padrão alvo (ver `.claude/context/conventions.md`)

## Inputs
- Arquivo(s) a refatorar
- Descrição do problema (duplicação, complexidade, inconsistência)
- Padrão alvo

## Steps

1. **Entender** — Ler o código completamente. Entender o que ele faz.
2. **Verificar testes** — Existe cobertura? Se não, criar testes antes de refatorar.
3. **Planejar** — Definir o estado alvo. Pequenas mudanças incrementais.
4. **Refatorar** — Alterar estrutura sem alterar comportamento.
5. **Verificar** — Testes ainda passam? Comportamento preservado?
6. **Documentar** — Atualizar comentários se necessário.

## Validation
```bash
# Garantir que testes passam antes e depois
make test          # API
npm run test:e2e   # Dashboard
flutter test       # App

# Lint
make lint          # API
npm run lint       # Dashboard
```

## Output Format
- Diff das mudanças realizadas
- Justificativa para cada mudança estrutural
- Confirmação de que testes passam

## Safety Rules
- Não misturar refactor com feature nova no mesmo commit
- Não alterar contratos públicos (API response schema, public methods)
- Não refatorar sem testes (cria risco de regressão)
- Mudanças pequenas e atômicas — fáceis de reverter
- Se em dúvida sobre o comportamento, perguntar antes de alterar
