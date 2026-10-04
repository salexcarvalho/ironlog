# Setup do Ambiente de Desenvolvimento — IronLog

## Pré-requisitos

- Docker e Docker Compose
- Python 3.12+ (para desenvolvimento local da API)
- Node.js 20+ e npm (para o dashboard)
- Flutter 3.x e Dart (para o app mobile)
- Git

## Configuração Rápida (Docker)

```bash
# Clonar repositório
git clone [repositório]
cd ironlog

# Subir todos os serviços
docker-compose up -d

# Verificar status
docker-compose ps
```

## API (FastAPI)

### Configuração local

```bash
cd api

# Criar ambiente virtual
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# ou .venv\Scripts\activate  # Windows

# Instalar dependências
pip install -e ".[dev]"

# Copiar variáveis de ambiente
cp .env.example .env
# Editar .env com suas configurações locais
```

### Variáveis de ambiente obrigatórias

```env
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/ironlog
REDIS_URL=redis://localhost:6379
SECRET_KEY=gerar-chave-segura-aqui
JWT_SECRET_KEY=gerar-chave-segura-aqui
CORS_ORIGINS=["http://localhost:5173"]
DEBUG=true
```

**Atenção:** Nunca commitar `.env` com valores reais.

### Executar API

```bash
cd api
make dev  # uvicorn com hot-reload na porta 9500
```

Swagger disponível em: `http://localhost:9500/api/v1/docs`

### Banco de dados

```bash
make db-migrate    # Aplicar migrations pendentes
make db-seed-permissions  # Seed de permissões RBAC
```

## Dashboard (React + Vite)

```bash
cd dashboard

# Instalar dependências
npm install

# Configurar ambiente
cp .env.example .env.local
# Ajustar VITE_API_URL=http://localhost:9500

# Executar em desenvolvimento
npm run dev  # Porta 5173
```

## App Mobile (Flutter)

```bash
cd app

# Verificar setup do Flutter
flutter doctor

# Instalar dependências
flutter pub get

# Executar no emulador
flutter run
```

## Estrutura de Portas (desenvolvimento local)

| Serviço | Porta |
|---------|-------|
| API | 9500 |
| Dashboard | 5173 |
| PostgreSQL | 5432 |
| Redis | 6379 |

## Verificação

```bash
# API health check
curl http://localhost:9500/api/v1/health

# Dashboard
# Acessar http://localhost:5173
```

## Problemas Comuns

Ver `docs/troubleshooting.md` para problemas frequentes.
