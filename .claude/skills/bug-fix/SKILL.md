# Skill: Bug Fix

## Purpose
Investigar e corrigir bugs no IronLog com menor impacto possível e prevenção de regressão.

## When to Use
- Comportamento inesperado reportado
- Teste falhando sem mudança intencional
- Erro em produção ou staging

## Required Context
- Descrição do comportamento esperado vs. atual
- Steps para reproduzir
- Sub-projeto afetado (api/dashboard/app)
- Logs de erro se disponíveis

## Inputs
- Descrição do bug
- Stack trace ou logs de erro
- Passos para reproduzir
- Ambiente onde ocorre (dev/staging/prod)

## Steps

1. **Reproduzir** — Confirmar que o bug acontece antes de qualquer mudança
2. **Isolar** — Menor caso que demonstra o problema
3. **Identificar causa raiz** — Não resolver o sintoma, resolver a causa
4. **Verificar impacto** — O bug afeta outros fluxos?
5. **Planejar correção** — Menor mudança possível que resolve a causa raiz
6. **Implementar** — Correção cirúrgica
7. **Criar teste de regressão** — Garantir que o bug não volta
8. **Validar** — Testes passam, bug não reproduz mais
9. **Documentar** — Se causa raiz foi arquitetural, registrar em `.claude/context/risks.md`

## Validation
```bash
# Confirmar que bug não reproduz e testes passam
make test          # API
npm run test:e2e   # Dashboard
flutter test       # App
```

## Output Format
- Causa raiz identificada
- Arquivos modificados
- Teste de regressão criado
- Confirmação de que testes passam
- Se risco arquitetural: entrada em `.claude/context/risks.md`

## Safety Rules
- Não corrigir um sintoma sem entender a causa raiz
- Não fazer mudanças amplas para corrigir bug pequeno
- Criar teste de regressão SEMPRE
- Se a correção tem efeitos colaterais amplos, pausar e revisar
- Em produção: preferir hotfix mínimo a refatoração completa
