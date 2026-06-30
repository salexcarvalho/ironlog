# Lint & Format

> Fonte completa: [`../context/commands.md`](../context/commands.md#lint)

```bash
# API (de api/, venv ativo)
make lint            # ruff check app/
make format          # ruff format app/

# Dashboard (de dashboard/)
npm run lint          # eslint . --ext ts,tsx
# Sem script de format configurado — usar editor com prettier plugin

# Mobile (de app/)
flutter analyze
```
