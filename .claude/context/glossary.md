# Glossary

## IronLog
Nome do produto. App de registro de treinos de musculação.

## Tenant
Uma academia cadastrada na plataforma. Unidade de isolamento de dados. Identificada por `gym_id`.

## Gym / Academia
Sinônimos. Entidade principal do modelo multi-tenant.

## Member / Aluno
Usuário final da academia. Registra treinos e acessa funcionalidades sociais.

## Trainer / Personal
Personal trainer vinculado a uma academia. Cria e gerencia templates de treino para alunos.

## Gym Admin
Administrador de uma academia específica. Gerencia membros, treinadores e configurações da academia.

## Super Admin
Administrador da plataforma IronLog. Acesso a todos os tenants.

## White-label
Funcionalidade que permite academias customizarem a identidade visual do app (logo, cores, nome). Gerenciado pelo módulo `whitelabel/`.

## RBAC
Role-Based Access Control. Sistema de permissões baseado em papéis (roles).

## JWT
JSON Web Token. Padrão de autenticação stateless. Usado para access token (60min) e refresh token (30 dias).

## CSRF
Cross-Site Request Forgery. Proteção implementada via token no header `X-CSRF-Token`.

## Alembic
Ferramenta de migration de banco de dados para SQLAlchemy/SQLModel. Migrations em `api/alembic/versions/`.

## Migration
Arquivo de alteração de schema do banco de dados. Nunca editar migrations existentes em produção.

## Workout / Treino
Sessão de treinamento registrada pelo usuário. Entidade central do produto.

## Workout Set / Série
Uma série de um exercício em um treino. Contém repetições, carga, tempo.

## Exercise / Exercício
Exercício base (ex: agachamento, supino). Tabela de referência compartilhada.

## Template / Template de Treino
Plano de treino criado por trainer ou admin. Pode ser atribuído a membros.

## Evolution / Evolução
Módulo que acompanha progresso do usuário ao longo do tempo (peso, medidas, força).

## Ranking Social / Social Ranking
Sistema de pontuação e competição entre membros de uma academia. Módulo `social/`.

## Gamification
Badges, conquistas e pontos para engajamento do usuário. Módulo `gamification/`.

## Consultation / Consultoria
Consulta entre trainer e aluno. Módulo `consultations/`.

## Marketplace
Loja dentro do app para consultorias, planos e serviços. Módulo `marketplace/`.

## Premium
Funcionalidades exclusivas para assinantes pagantes. Módulo `premium/`.

## Referral / Indicação
Sistema de indicação de novos usuários. Módulo `referrals/`.

## Sync
Sincronização de dados entre dispositivo local (Drift) e servidor (API). Módulo `sync/`.

## Drift
ORM para SQLite no Flutter. Usado para persistência local (offline-first).

## Riverpod
Biblioteca de gerenciamento de estado para Flutter. Substitui Provider.

## TanStack Query
Biblioteca React para gerenciamento de estado servidor (fetching, caching, sync).

## Zustand
Biblioteca minimalista de estado global para React. Usado para UI state no dashboard.

## Slowapi
Biblioteca de rate limiting para FastAPI.

## ResponseEnvelopeMiddleware
Middleware FastAPI que envelopa todas as respostas no formato `{ data, meta, status }`.

## Venv
Virtual environment Python. Necessário ativo para executar comandos do Makefile da API.

## PDR
Product Design Requirements. Documento de requisitos de produto. Ver `PDR.md`.

## ADR
Architecture Decision Record. Registro de decisão arquitetural. Ver `.claude/context/decisions.md`.
