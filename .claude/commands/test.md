# Testes

> Fonte completa: [`../context/commands.md`](../context/commands.md#test) e [`../context/validation.md`](../context/validation.md)

```bash
# API (de api/, venv ativo)
make test           # pytest -v tests/
make test-cov       # pytest --cov=app --cov-report=term-missing tests/

# Dashboard (de dashboard/)
npm run test:e2e          # Playwright headless
npm run test:e2e:headed   # Playwright com browser visível

# Mobile (de app/)
flutter test
```

Coverage targets: Domain layer > 90%, Data layer > 80%, Overall > 70%.
