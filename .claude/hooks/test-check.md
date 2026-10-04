# Hook: Test Check

## Objective
Verificar cobertura e qualidade dos testes antes de aprovar mudanças.

## Checklist

### API (pytest)
- [ ] `make test` executa sem erros
- [ ] Novos testes para nova lógica
- [ ] Caminho feliz testado
- [ ] Erros esperados testados (400, 401, 403, 404, 422)
- [ ] Tenant isolation testada (dado de tenant A não visível para tenant B)
- [ ] CSRF testado (POST sem token deve retornar erro)
- [ ] Rate limit testado se endpoint sensível

### Dashboard (Playwright)
- [ ] `npm run test:e2e` executa sem erros
- [ ] Fluxo crítico coberto se feature modificada

### Mobile (Flutter)
- [ ] `flutter test` executa sem erros
- [ ] Widgets principais testados se modificados

### Qualidade dos Testes
- [ ] Testes são isolados (sem dependência de outros testes)
- [ ] Sem `sleep()` ou waits hardcoded desnecessários
- [ ] Mocks usados para serviços externos
- [ ] Testes não desabilitados com `skip` sem justificativa
- [ ] Nomes de testes descrevem claramente o comportamento esperado

## Commands
```bash
# API
make test
make test-cov

# Dashboard
npm run test:e2e

# Mobile
flutter test
```

## Blocking Conditions

**Não aprovar se:**
- Testes existentes falhando sem justificativa
- Testes desabilitados para fazer build passar
- Nova lógica sem nenhum teste
- Tenant isolation não testada em endpoints de dados

## Required Output

- Resultado dos testes executados (passou / falhou)
- Cobertura atual (se `make test-cov` foi executado)
- Gaps de cobertura identificados
