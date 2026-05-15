# Results

Resultados de auditorias, reviews e operações de agentes AI no IronLog.

## Propósito

Manter histórico dos resultados de:
- Code reviews
- Security audits
- Quality gates
- Architecture reviews
- Performance reviews

## Estrutura

```
results/
  README.md                          # Este arquivo
  result-template.md                 # Template base
  YYYY-MM-DD-tipo-escopo.md          # Resultado registrado
```

## Convenção de Nomes

```
YYYY-MM-DD-tipo-escopo.md
# Exemplos:
2025-05-15-security-audit-auth-module.md
2025-05-16-code-review-workout-router.md
2025-05-17-quality-gate-v1.2.0.md
2025-05-18-architecture-review-marketplace.md
```

## Como Usar

1. Após execução de um review/audit, criar arquivo usando `result-template.md`
2. Preencher resultados e status
3. Items BLOCKER devem gerar issues ou impedir merge
4. Resultados são preservados como histórico (não deletar)
