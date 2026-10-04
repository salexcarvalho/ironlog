# Sessions

Registro de sessões de trabalho com agentes AI no IronLog.

## Propósito

Rastrear o que foi feito em cada sessão para:
- Continuidade entre sessões
- Auditoria do que foi alterado por agentes
- Diagnóstico de problemas introduzidos por AI
- Métricas de produtividade

## Estrutura

```
sessions/
  README.md                    # Este arquivo
  session-template.md          # Template para novas sessões
  YYYY-MM-DD-descricao.md      # Sessão registrada
```

## Como Usar

1. No início de cada sessão com agente AI, criar arquivo usando `session-template.md`
2. Preencher contexto inicial e objetivo
3. Durante a sessão, registrar mudanças significativas
4. No final, preencher o resumo e resultado

## Convenção de Nomes

```
YYYY-MM-DD-tipo-descricao.md
# Exemplos:
2025-05-15-feature-workout-progress.md
2025-05-16-bugfix-tenant-isolation.md
2025-05-17-refactor-auth-service.md
```
