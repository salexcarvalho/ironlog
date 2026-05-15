# Skill: Test Generation

## Purpose
Gerar testes para código existente ou novo do IronLog, cobrindo caminhos felizes, erros e casos críticos.

## When to Use
- Após implementação de nova lógica
- Quando cobertura de testes está baixa
- Ao criar testes de regressão após bug fix
- Antes de refatorar código sem testes

## Required Context
- Código a ser testado
- Framework de testes do sub-projeto (pytest / Playwright / flutter test)
- Padrões de teste existentes no projeto

## Inputs
- Arquivo(s) de código a testar
- Descrição do comportamento esperado
- Casos de erro conhecidos

## Steps

1. **Identificar cenários** — Caminho feliz, erros esperados, edge cases, permissões
2. **Verificar padrões** — Ver testes existentes para seguir o padrão
3. **Criar estrutura** — Arquivo de teste, fixtures, mocks necessários
4. **Implementar testes** — Um teste por cenário, nomes descritivos
5. **Executar** — Verificar que todos passam
6. **Revisar cobertura** — Identificar gaps restantes

## Critical Scenarios for IronLog
- Auth: login válido, inválido, token expirado
- Permissões: autorizado, não autorizado (401), proibido (403)
- Tenant isolation: dado de tenant A não visível para tenant B
- CSRF: POST sem token deve ser rejeitado
- Rate limit: excesso de requests retorna 429
- Validação: input inválido retorna 422

## Validation
```bash
# API
make test
make test-cov

# Dashboard
npm run test:e2e

# Mobile
flutter test
```

## Output Format
- Arquivo de teste completo e funcional
- Cobertura dos cenários descritos
- Confirmação de que todos os testes passam

## Safety Rules
- Testes devem usar banco de teste separado ou fixtures em memória
- Nunca usar dados reais de produção em testes
- Mocks para Redis, Celery, serviços externos
- Testes devem ser isolados (sem dependência entre si)
