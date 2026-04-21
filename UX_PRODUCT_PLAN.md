# IronLog — Plano de UX, Produto e Arquitetura

> Data da análise: 13 de abril de 2026  
> Base: análise completa do código Flutter (app/), API (api/) e Dashboard (dashboard/)

---

## Diagnóstico geral

| Área | Problema principal |
|---|---|
| Criação de treino | Zero diferenciação entre "do zero" e "da comunidade" |
| Comunidade (Groove) | ~6 de 20 templates visíveis — bug em `_resolveTemplateExercises` |
| Imagens de exercícios | são assets locais; MinIO não é usado aqui — mal diagnosticado anteriormente |
| Biblioteca de exercícios | layout funcional mas sem busca incremental, preview ou categorias visuais |
| Cadastro | apenas nome/email/senha — sem dado fitness algum |
| Onboarding | 3 camadas (intro + perfil/disclaimer + tutorial) com conteúdo redundante |
| IA em treinos | visível só por ícone na AppBar, sem contextualização ou sugestão ativa |
| Agente de IA | backend recebe campos mas sem memória, histórico ou persona fitness |
| Roles no app | app só conhece `isPremium`; roles reais vivem no backend sem reflexo na UI |
| Meta anual | `yearlyProgressProvider` existe e calcula tudo, mas não é consumido em nenhuma tela |
| Comunidade | Feed e Templates misturados numa lista vertical sem tabs ou filtros |
| White-Label | acessível por qualquer usuário logado — sem gate de role no app |
| Auth social | Google funciona; Facebook e Apple são placeholders sem SDK |
| Compartilhamento | infraestrutura existe mas templates visuais são limitados |

---

## Priorização consolidada

### Agora — alto impacto, baixo esforço

| # | O que | Arquivo principal |
|---|---|---|
| 1 | Corrigir `_resolveTemplateExercises` — exibir todos os templates | `community_screen.dart` |
| 2 | Bottom sheet de criação (do zero / comunidade / IA) | `workout_templates_screen.dart` |
| 3 | Expor `role` no `AuthUser` + esconder White-Label por role | `auth_session.dart`, `profile_screen.dart` |
| 4 | Meta anual automática: recalcular ao salvar `weeklyGoal` + mostrar progresso na home | `home_viewmodel.dart`, `profile_screen.dart` |
| 5 | Cartão sugestão IA na tela de treinos (usa `AiProgressionService` local já existente) | `workout_templates_screen.dart` |
| 6 | Remover tutorial automático pós-login → mover para Perfil → Ajuda | `home_screen.dart` |

### Depois — médio esforço

| # | O que |
|---|---|
| 7 | `TabBar` na comunidade (Feed / Templates / Ranking) |
| 8 | Filtros de template por objetivo e nível |
| 9 | Preview de template antes de usar (modal) |
| 10 | Templates de compartilhamento visual (achievement, PR) |
| 11 | Campos complementares no perfil (idade, sexo, equipamentos, limitações) |
| 12 | Objetivo + frequência no cadastro inicial |
| 13 | Apple Sign-In (obrigatório para iOS com login social) |

### Futuro — maior esforço

| # | O que |
|---|---|
| 14 | Agente IronCoach com memória no backend |
| 15 | Facebook Sign-In |
| 16 | Deep link para templates da comunidade |
| 17 | Paginação (infinite scroll) na comunidade |
| 18 | "Adaptar com IA" contextual dentro de cada treino |

---

## 1. Fluxo de criação de treino

### Problema
`Icons.add` abre direto um dialog mínimo. Importar da comunidade requer descobrir o ícone `public_outlined` na `AppBar`.

### Proposta — Bottom sheet de início

Substituir o botão `+` por `showModalBottomSheet` com 3 `ListTile`:

```
┌────────────────────────────────┐
│  Como quer começar?            │
│                                │
│  🏋️  Do zero                   │  → _showCreateTemplateDialog()
│  🌐  Importar da comunidade    │  → context.push('/community')
│  ✨  Gerar com IA              │  → /ai-workout-plan (premium gate)
└────────────────────────────────┘
```

- Manter os 3 ícones da `AppBar` como atalhos para usuários experientes
- FAB grande com `+` vira o ponto de entrada principal

---

## 2. Comunidade (Groove) — Bug + Melhorias

### Causa do bug "6 de 20 templates"

O método `_resolveTemplateExercises()` tenta mapear exercícios da API para exercícios locais do SQLite por ID ou nome normalizado. Quando falha, o template fica com 0 exercícios e é possivelmente filtrado.

**Verificar:** existência de `.where((t) => t.exercises.isNotEmpty)` na listagem.

**Correção:** exibir o template mesmo sem exercícios resolvidos localmente (usar nome plain text da API). Só resolver localmente na hora de **Usar** (clonar).

### Proposta de organização — TabBar com 3 abas

```
┌─────────────────────────────────────┐
│  Comunidade                         │
├──────────┬──────────────┬───────────┤
│  Feed    │  Templates   │  Ranking  │
└──────────┴──────────────┴───────────┘
```

**Tab Feed:** posts de treinos compartilhados, imagens, conquistas. Filtro: Todos / Seguindo / Academia.

**Tab Templates:** biblioteca de templates com:
- Filtro por objetivo: Força / Cardio / HIIT / Mobilidade — chips horizontais
- Filtro por nível: Iniciante / Intermediário / Avançado
- Preview antes de usar: modal com lista de sessões e exercícios
- Ordenação: Popular / Recente / Mais usado
- Badge de categoria por cor

**Tab Ranking:** backend `/social/leaderboard?gym_id=&period=weekly|monthly` já existe.

**Implementação mínima:** adicionar `DefaultTabController(length: 3)` no `CommunityScreen` e reorganizar os dois `List` existentes para as abas. Custo baixo, impacto visual alto.

---

## 3. Imagens — MinIO (esclarecimento técnico)

Os exercícios do app **não usam MinIO** — são assets locais (`assets/exercises/*.svg`) ou Material Symbols icons. MinIO é usado para avatares, logos e imagens do feed da comunidade via `CachedNetworkImage`.

**Se PNG não carrega e SVG carrega:**

| Cenário | Causa | Correção |
|---|---|---|
| Imagem de exercício customizado do dashboard | URL MinIO com CORS bloqueado | Configurar CORS no bucket MinIO |
| `CachedNetworkImage` com URL MinIO não renderiza | MinIO retorna `Content-Type` errado para PNG | Verificar bucket policy e meta no upload |
| SSL/TLS self-signed em dev | `Image.network` rejeita certificado | Permitir cert não verificado no client HTTP apenas em dev |
| Timeout | MinIO local lento | Adicionar `placeholder` e `errorWidget` amigáveis |

**Ação imediata:** acessar URL do MinIO direto no browser dentro do emulador e confirmar se retorna `200`.

---

## 4. Biblioteca de exercícios — Melhorias

### Layout
- Card "tile compacto" com ícone 44×44 + nome + tags pill (grupo muscular + modalidade)
- Modo alternativo: **grid 2 colunas** com ícone maior — toggle no header
- Cor de fundo do ícone vinculada à modalidade (força = laranja, cardio = azul, mobilidade = verde)

### Busca e filtros
- Busca incremental já funciona — manter
- Colapsar filtros em botão "Filtrar" → bottom sheet com seleção múltipla (Peito + Força + Halteres)
- Sugestões automáticas ao digitar (3–5 nomes que mais batem)

### Preview de exercício
- Tap no exercício abre **modal de preview** (não navega para nova tela) com:
  - Ícone grande centralizado
  - Nome, grupo muscular, modalidade, equipamento
  - Descrição (se houver)
  - Botão "Adicionar ao treino" dentro do modal

### Exercícios custom
- Seção `Meus exercícios` separada no topo da lista
- Botão `+` para criar exercício custom diretamente da biblioteca

---

## 5. Cadastro de usuário — campos ideais

### Cadastro inicial (obrigatório — tela de registro)

| Campo | Motivo |
|---|---|
| Nome | Personalização |
| Email | Identificação |
| Senha | Acesso |
| **Objetivo principal** | 1 escolha: Perder gordura / Ganhar massa / Melhorar condicionamento / Saúde geral / Força |
| **Frequência pretendida** | 2× / 3× / 4×+ por semana — define meta semanal automática |

**Remover do cadastro inicial:** peso corporal (vai pro perfil) e academia (pós-login).

### Perfil complementar (opcional — pós-onboarding ou tela de perfil)

| Campo | Uso |
|---|---|
| Data de nascimento | Personalização por faixa etária nas sugestões de IA |
| Sexo biológico | Cálculos de 1RM, progressão |
| Peso corporal | Volume/kg de peso corporal |
| Altura | IMC, sugestão de exercícios |
| Nível de experiência | Iniciante / Intermediário / Avançado |
| Equipamentos disponíveis | Home gym / Academia completa / Sem equipamento |
| Limitações físicas | Campo texto livre para o agente de IA |
| Academia vinculada | Somente modo central |

---

## 6. Onboarding — proposta sem redundância

### Fluxo atual — 3 camadas com sobreposição

```
IntroScreen (slides explicativos)
  → LoginScreen (cadastro)
    → OnboardingScreen (nome + academia + meta + disclaimer)
      → HomeScreen
        → Tutorial (coach marks na interface) ← redundante
```

### Proposta — 2 camadas claras

```
IntroScreen (3 slides de valor, não de funcionalidade)
  → LoginScreen (nome + email + senha + objetivo + frequência)
    → OnboardingScreen (apenas disclaimer legal)
      → HomeScreen
        (tutorial disponível em Perfil → Ajuda → Ver tutorial)
```

**Regras:**
- `IntroScreen`: foco em benefícios/valor — não explica como usar
- `OnboardingScreen`: apenas disclaimer obrigatório + confirmação de meta
- Tutorial automático removido — disponível sob demanda no perfil
- Depois do primeiro treino: um único tooltip contextual ("Toque aqui para iniciar")

---

## 7. IA na área de treinos

### Estado atual

Ícone `auto_awesome` na `AppBar` de `WorkoutTemplatesScreen` — difícil de descobrir, sem contexto.

Dois serviços já existem:
- `AiProgressionService` — local, sem custo de API, analisa 45 dias de histórico
- `ai/workout-plan/generate` — remoto, gate premium

### Posicionamentos recomendados

**A) Cartão de sugestão no topo de Meus Treinos**

```
┌──────────────────────────────────────────┐
│  ✨ Sugestão para hoje                    │
│  "Há 3 dias sem treino de peito —        │
│   que tal treinar Peito & Tríceps hoje?" │
│                      [Montar treino]     │
└──────────────────────────────────────────┘
```

- Alimentado por `AiProgressionService` local (sem custo de API)
- Aparece apenas quando relevante (gatilhos: dias sem treino, platô, meta não cumprida)

**B) "Adaptar com IA" dentro do treino existente**

No `PopupMenuButton` do card de cada template:
- Opção "Adaptar com IA" → modal com sugestão: adicionar exercício, ajustar volume, progressão de carga

**C) Pós-treino: resumo com sugestão**

Na tela de resumo já existente, adicionar seção "IA sugere para próximo treino" usando `AiProgressionService`.

**D) Geração de treino (já existe)**

Melhorar posicionamento via bottom sheet de criação (item 1 deste plano).

---

## 8. Agente IronCoach — arquitetura

### Arquitetura proposta

```
App Flutter
  UserContext {objetivo, nível, histórico, limitações}
  ↓ POST /api/v1/ai/agent/chat

API Python (FastAPI)
  FitnessAgentService
  ├── SystemPrompt (persona + regras fitness)
  ├── ContextBuilder → resume histórico dos últimos N treinos
  ├── ConversationMemory → últimas K mensagens
  └── LLM (OpenAI / Anthropic / local Ollama)
```

### System prompt base

```
Você é o IronCoach, personal trainer digital especializado
em musculação e condicionamento físico.

Contexto do usuário:
- Objetivo: {objective}
- Nível: {level}
- Frequência atual: {workouts_per_week} treinos/semana
- Últimos treinos: {recent_workouts_summary}
- Limitações: {limitations}

Regras:
- Respostas objetivas, em português
- Justifique recomendações com princípios de treino
- Nunca substitua avaliação médica
- Se perguntado sobre nutrição, oriente a buscar nutricionista
- Adapte o nível de detalhe ao nível do usuário
```

### Memória

- **Curto prazo:** últimas 10 mensagens na requisição
- **Longo prazo:** resumo dos últimos 30 dias de treino injetado no system prompt (gerado pelo backend)
- **Stateless:** nenhum estado no servidor — tudo via context window

### Capacidades

| Capacidade | Implementação |
|---|---|
| Montar treino | Retorna JSON estruturado + texto explicativo |
| Adaptar treino existente | Recebe template JSON, retorna sugestões de modificação |
| Sugerir progressão | Analisa histórico de séries/cargas passado no contexto |
| Recomendar exercícios | Por grupo muscular, equipamento disponível, limitações |
| Personalizar por objetivo | Diferencia protocolos no system prompt |

---

## 9. Meta anual automática

### Estado atual no código

`yearlyGoal` existe em `AuthUser`, SQLite e API. O `yearlyProgressProvider` calcula progresso mas **não é consumido em nenhuma tela**.

### Lógica de cálculo

```
semanasRestantes = semanasTotaisDoAno - semanaAtualDoAno
metaAnual = (weeklyGoal × semanasRestantes) + treinosJáRealizadosEsteAno
```

Isso gera uma meta realista para quem define o objetivo no meio do ano.

**Quando recalcular:**
- `completeOnboarding()` — ao salvar `weeklyGoal` pela primeira vez
- `updateProfile()` — sempre que `weeklyGoal` for alterado (se não foi customizado manualmente)

### Apresentação no app

**ProfileScreen — substituir TextField avulso:**

```
Meta Anual
──────────────────────────────────────────
Meta: 156 treinos em 2026
Realizados: 43
Restam: 113 treinos · 38 semanas
[████████░░░░░░░░░░░░] 27%
Calculado com base em 4 treinos/semana
                        [Ajustar manualmente]
```

**HomeScreen — ativar `yearlyProgressProvider`:**

Card compacto de progresso anual abaixo do card semanal — exibir apenas se `yearlyGoal > 0`.

---

## 10. Tipos de usuário — modelagem

### Estado atual

Backend: `GymMembership.role` tem `owner / manager / professional / staff`.  
App: só conhece `isPremium`. Roles não têm reflexo na UI.

### Proposta de roles unificados

| Role | Acesso no App | Acesso no Dashboard |
|---|---|---|
| `member` | Treinos, histórico, comunidade, perfil | Nenhum |
| `professional` | + Planos para alunos, análise de evolução | Clientes e agenda |
| `manager` | + White-Label Studio, membros da academia | Tudo menos faturamento |
| `owner` | Tudo + billing | Tudo |
| `superuser` | Cross-tenant, admin total | Painel superadmin |

### Mudanças no `AuthUser`

```dart
class AuthUser {
  final String role;         // 'member' | 'professional' | 'manager' | 'owner' | 'superuser'
  final bool isPremium;      // gate para features pagas (IA, histórico ilimitado etc.)
}
```

`isPremium` continua como gate para features pagas. `role` controla acesso operacional.

### Flags de acesso no app

```dart
bool get canAccessWhitelabel  => role == 'owner' || role == 'manager';
bool get canManageMembers     => role == 'owner' || role == 'manager';
bool get isProfessional       => role == 'professional' || canManageMembers;
bool get isAdmin              => role == 'owner' || role == 'superuser';
```

---

## 11. White-Label — controle de acesso

### Problema

Qualquer usuário logado pode acessar `/whitelabel`. O backend rejeita a gravação, mas o app não esconde a opção — gera confusão.

### Solução em 3 passos

**Passo 1 — Expor `role` no `AuthUser`:**

O backend já retorna `roles` e `gym_ids` no JWT. Basta o `AuthRepositoryImpl` ler esse campo.

**Passo 2 — Providers no app (`providers.dart`):**

```dart
final userRoleProvider = Provider<String>((ref) {
  return ref.watch(authSessionProvider)?.user.role ?? 'member';
});

final canAccessWhitelabelProvider = Provider<bool>((ref) {
  final role = ref.watch(userRoleProvider);
  return role == 'owner' || role == 'manager' || role == 'superuser';
});
```

**Passo 3 — Guard no `profile_screen.dart`:**

```dart
if (ref.watch(canAccessWhitelabelProvider))
  _buildMenuTile('White-Label Studio', Icons.palette_outlined, '/whitelabel'),
```

**Guard no router (`app_router.dart`):**

```dart
if (path == '/whitelabel' && !canAccess) return '/profile';
```

---

## 12. Compartilhamento de treino com overlay

### Estado atual

`WorkoutShareScreen` já captura `WorkoutBadgeCard` com `RepaintBoundary` → PNG → `Share.shareXFiles`. Infraestrutura existe.

### 3 templates para redes sociais

**Template 1 — Badge de Treino** (existente, melhorar)
- Nome do treino em destaque
- Exercícios principais (até 4, com ícones)
- Duração, volume total e calorias
- Streak atual como destaque secundário
- Logo do app ou academia (branding white-label via `runtimeBrandingProvider`)
- Fundo gradiente com cor primária do branding

**Template 2 — Conquista desbloqueada**
- Ícone da conquista centralizado e grande
- Nome e descrição da conquista
- Data de desbloqueio
- Branding do app

**Template 3 — Personal Record**
- Nome do exercício + carga (ex: "Supino Reto: 100kg × 5")
- Percentual de aumento em relação ao anterior
- Branding do app

### Implementação técnica

Criar `WorkoutShareTemplateWidget` em `community/presentation/widgets/`:

```dart
enum ShareTemplate { workout, achievement, personalRecord }
```

Na `WorkoutShareScreen` existente, adicionar seletor de 3 templates antes de capturar. Branding injetado via `ref.watch(runtimeBrandingProvider)`.

---

## 13. Autenticação social — configuração

### Estado atual

| Provider | Status |
|---|---|
| Google | ✅ Funcional end-to-end |
| Facebook | ⬜ Botão de UI, `_showSocialUnavailable()`, backend retorna 501 |
| Apple | ⬜ Botão de UI, `_showSocialUnavailable()`, backend retorna 501 |

### Configuração centralizada no app

Adicionar em `app/lib/core/config/app_env.dart`:

```dart
static const googleWebClientId = String.fromEnvironment('GOOGLE_WEB_CLIENT_ID', defaultValue: '');
static const facebookAppId = String.fromEnvironment('FACEBOOK_APP_ID', defaultValue: '');
static const enableAppleLogin = bool.fromEnvironment('ENABLE_APPLE_LOGIN', defaultValue: false);
```

Passar via `env/dev.json`:

```json
{
  "GOOGLE_WEB_CLIENT_ID": "xxxx.apps.googleusercontent.com",
  "FACEBOOK_APP_ID": "",
  "ENABLE_APPLE_LOGIN": "false"
}
```

Criar `app/lib/core/config/social_auth_config.dart`:

```dart
class SocialAuthConfig {
  static bool get googleEnabled   => AppEnv.googleWebClientId.isNotEmpty;
  static bool get facebookEnabled => AppEnv.facebookAppId.isNotEmpty;
  static bool get appleEnabled    => AppEnv.enableAppleLogin && Platform.isIOS;
}
```

Configuração do backend `api/.env`:

```env
GOOGLE_OAUTH_CLIENT_IDS=web_id,android_id,ios_id   # já existe
FACEBOOK_APP_ID=your_app_id
FACEBOOK_APP_SECRET=your_app_secret
APPLE_TEAM_ID=your_team_id
APPLE_KEY_ID=your_key_id
APPLE_PRIVATE_KEY_PATH=/path/to/AuthKey.p8
```

### Roadmap de implementação

| Provider | SDK Flutter | Backend | Observação |
|---|---|---|---|
| Google | `google_sign_in` (instalado) | Funciona | — |
| Apple | `sign_in_with_apple` | `python-jose` | Obrigatório para iOS com login social |
| Facebook | `flutter_facebook_auth` | `facebook-sdk` Python | Menor prioridade |

---

## 14. Sugestões extras

**A — Progressive disclosure no perfil:**

Card "Complete seu perfil" com barra de progresso 0–100% mostrando campos faltantes (peso, altura, limitações). Cada campo preenchido melhora a personalização da IA.

**B — Notificação pós-treino para compartilhar:**

Após finalizar treino, disparar notificação local após 5 minutos: "Seu treino foi incrível — compartilhe com a comunidade?" com ação direta ao share screen.

**C — Deep link para template da comunidade:**

`ironlog://community/template/{id}` — templates podem ser compartilhados como link. Receptor abre direto o preview. Amplifica crescimento orgânico.

**D — Seção "Faz X dias" no Home:**

Card contextual que aparece quando o usuário não treina há 2+ dias: "Você não treina há 3 dias — seu streakestá em risco." com CTA para iniciar treino rápido.
