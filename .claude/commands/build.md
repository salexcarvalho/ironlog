# Build

> Fonte completa: [`../context/commands.md`](../context/commands.md#build)

```bash
# API — sem build explícito, roda via uvicorn
docker compose -f docker-compose.production.yml build

# Dashboard (de dashboard/)
npm run build       # tsc + vite build → dist/
npm run preview

# Mobile (de app/)
flutter build apk
flutter build appbundle
flutter build ios    # requer macOS
```
