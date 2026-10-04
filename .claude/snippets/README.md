# Snippets

Trechos de código reutilizáveis curtos (não arquivos completos — para isso ver [`../examples/`](../examples/)). Todos extraídos do código real do projeto, citando a origem.

## Query com `gym_id` scope (API)

Fonte: [`api/app/routers/management.py:600-605`](../../api/app/routers/management.py)

```python
result = await session.execute(
    select(SocialPreferenceModel).where(
        SocialPreferenceModel.user_id == user.id,
        SocialPreferenceModel.gym_id == tenant_ctx.gym_id,
    )
)
```

Padrão canônico de isolamento multi-tenant — toda query de dado de usuário filtra por `gym_id` vindo do `tenant_ctx`. Ver [`../rules.md`](../rules.md).

## Custom hook TanStack Query (Dashboard)

Fonte: [`dashboard/src/shared/hooks/useBrandingTheme.ts:31-42`](../../dashboard/src/shared/hooks/useBrandingTheme.ts)

```typescript
export function useBrandingTheme() {
  const cached = useMemo(() => readCachedBranding(), [])

  const query = useQuery({
    queryKey: ['branding-v2'],
    queryFn: async () => {
      const res = await api.get('/management/branding')
      return (res.data ?? null) as BrandingPayload | null
    },
    retry: 0,
    staleTime: 1000 * 60 * 2,
  })
```

Hook customizado com `useQuery`, cache local de fallback e `staleTime` — nunca fetch direto no componente.

## Use Case + `Either<Failure, T>` (Flutter, domain layer)

Fonte: [`app/lib/features/auth/domain/repositories/auth_repository.dart:1-12`](../../app/lib/features/auth/domain/repositories/auth_repository.dart)

```dart
import 'package:dartz/dartz.dart';
import '../../../../core/errors/failures.dart';
import '../entities/auth_session.dart';

abstract class AuthRepository {
  Future<Either<Failure, AuthSession>> registerWithEmail({
    required String name,
    required String email,
    required String password,
    String? deviceId,
  });
```

Padrão railway-oriented (`Either<Failure, T>`) usado em toda a camada de domínio do app — repositório abstrato, sem dependência de implementação.

## Schema Pydantic `{Entity}Create/Update/Response` (API)

Fonte: [`api/app/routers/overview_v2.py:50-66`](../../api/app/routers/overview_v2.py)

```python
class SavedFilterRead(BaseModel):
    id: str
    name: str
    payload: FilterPayload
    is_default: bool


class SavedFilterCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    payload: FilterPayload
    is_default: bool = False


class SavedFilterUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    payload: FilterPayload | None = None
    is_default: bool | None = None
```

`Create` exige campos obrigatórios; `Update` torna tudo opcional para semântica de PATCH; `Read` é o schema de resposta.
