# Troubleshooting — IronLog

## API

### Erro: "Connection refused" ao iniciar

**Causa:** PostgreSQL ou Redis não estão rodando.

```bash
# Verificar containers
docker-compose ps

# Subir serviços de infraestrutura
docker-compose up -d postgres redis
```

### Erro: "alembic.util.exc.CommandError: Can't locate revision"

**Causa:** Migration desincronizada.

```bash
cd api
make db-migrate  # Aplicar migrations pendentes
```

### Erro 401 em todos os endpoints

**Causa:** Cookie JWT não está sendo enviado ou expirou.

- Verificar se o cliente está enviando cookies (`withCredentials: true`)
- Verificar se `CORS_ORIGINS` inclui a origem do frontend
- Verificar se `SECRET_KEY` e `JWT_SECRET_KEY` estão configurados

### Erro 403 "CSRF token mismatch"

**Causa:** Header `X-CSRF-Token` ausente ou incorreto.

- Frontend deve ler o valor do cookie `ironlog_csrf_token`
- Enviar como header `X-CSRF-Token` em requests POST/PUT/DELETE/PATCH

### API lenta para responder

```bash
# Ver logs de queries lentas
docker-compose logs api | grep "slow"

# Verificar uso de índices (conectar ao banco)
make db-shell
EXPLAIN ANALYZE SELECT ...;
```

## Dashboard

### Erro: "Network Error" ao chamar API

- Verificar se `VITE_API_URL` está configurado em `.env.local`
- Verificar se a API está rodando: `curl http://localhost:9500/api/v1/health`
- Verificar CORS: a URL do dashboard está em `CORS_ORIGINS` da API

### Build falha com erros de TypeScript

```bash
cd dashboard
npm run lint   # Ver erros de lint
npx tsc        # Verificar erros de tipo
```

### Testes Playwright falhando

```bash
cd dashboard
npx playwright install  # Instalar browsers se necessário
npm run test:e2e -- --debug  # Modo debug com UI
```

## App Mobile

### Flutter não encontra packages

```bash
cd app
flutter clean
flutter pub get
```

### Erro de certificado SSL no emulador

- Verificar `app/env/dev.json` para configuração de URL da API
- Emuladores Android podem precisar de configuração especial para HTTPS local

## Docker

### Erro: "port is already in use"

```bash
# Verificar o que está usando a porta
sudo lsof -i :9500   # API
sudo lsof -i :5432   # PostgreSQL

# Parar processo ou mudar porta no docker-compose.yml
```

### Container reiniciando em loop

```bash
# Ver logs do container
docker-compose logs --tail=50 api

# Verificar se variáveis de ambiente estão corretas
docker-compose exec api env
```

## Problemas não listados

1. Verificar `.ai/risks.md` para riscos conhecidos
2. Verificar logs detalhados: `docker-compose logs --tail=100 [serviço]`
3. Criar issue documentando o problema e a solução encontrada
