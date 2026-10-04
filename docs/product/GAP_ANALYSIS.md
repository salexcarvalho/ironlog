# 📊 IRONLOG — GAP ANALYSIS

> Comparação atualizada entre plano e implementação real.
> **Status:** Phase 1–5 Complete | Hardening API P0–P2 Complete | Dashboard S1-S11 Implemented (go-live pending)
> **Data:** 2026-04-10

[📊 Ver STATUS.md para progresso detalhado](STATUS.md)

---

## 1. Executive Summary

| Área | Planejado | Implementado | Status |
|------|-----------|--------------|--------|
| **Phase 1 (MVP)** | App + API + Infra base | Entregue | ✅ Completa |
| **Phase 2 (Retention)** | Push, tutorial, share, PDF, filtros, conquistas expandidas | Entregue | ✅ Completa |
| **Phase 3 (Premium + Cloud)** | IAP + backup + analytics premium | Entregue | ✅ Completa |
| **Phase 4 (Growth)** | Health/Fit, i18n, social/referral | Entregue | ✅ Completa |
| **Phase 5 (MicroSaaS)** | Marketplace, consultorias, IA, white-label | Entregue | ✅ Completa |
| **Hardening API (P0–P2)** | Segurança/estabilidade pós-fases | Entregue | ✅ Completo |
| **Dashboard & Compliance (nova trilha)** | Portal web gestão + RBAC + ranking opt-in + LGPD | Implementação funcional concluída (`dashboard/` + API management/social/privacy) | 🟡 Go-live pendente |
| **Validação local de toolchain Flutter** | `pub get` + build_runner + analyze + tests | Dependente do ambiente local | 🟡 Pendente ambiente |

---

## 2. Hardening API (P0–P2)

### 2.1 Itens fechados

| Bloco | Entregas principais | Status |
|------|----------------------|--------|
| **P0** | Login social server-side restrito a Google; patch de perfil corrigido; admin auth via `ADMIN_SECRET` | ✅ |
| **P1** | Response envelope e rate limit global reativados; `RUNTIME_SCHEMA_SYNC`; remoção de DDL por request | ✅ |
| **P2** | Rate limit por domínio (`AUTH/SYNC/ADMIN`); chave por token/IP; normalização de email; refresh validando usuário; rotação de reset tokens | ✅ |

### 2.2 Evidências técnicas

- Variáveis novas de limite por domínio no backend (`AUTH_RATE_LIMIT`, `SYNC_RATE_LIMIT`, `ADMIN_RATE_LIMIT`).
- Atualização da documentação de segurança e ambiente no `api/README.md` e `api/.env.example`.
- Testes de suporte adicionados para parsing/config de rate-limit e geração de chave do limitador.

---

## 3. Gaps ainda abertos

### 3.1 Validação Flutter local (ambiente)

Comandos que podem falhar neste ambiente quando o SDK Flutter/WSL não está alinhado:

- `flutter pub get`
- `dart run build_runner build --delete-conflicting-outputs`
- `flutter analyze`
- `flutter test`

Observação:
- O gap é operacional do ambiente local e não de cobertura funcional das fases entregues.

### 3.2 Cobertura de testes API end-to-end no ambiente atual

- `tests/test_core.py` está executando normalmente.
- `tests/test_api.py` depende de stack local completa de dependências e pode ser pulado em ambientes sem `sqlmodel`/setup equivalente.

### 3.3 Dashboard & Compliance — pendências de go-live

- Implementação base já existe em código:
  - frontend `dashboard/` com módulos de gestão/social/compliance;
  - backend `/management/*`, `/social/*`, `/privacy/*`;
  - migrations multi-tenant/social/privacy.
- Pendências principais:
  - validar em staging o fluxo auth cookie/Bearer + CSRF já implementado;
  - executar E2E em staging (workflow CI Playwright já configurado);
  - finalizar deploy (Docker/compose) e piloto com 3-5 academias.

---

## 4. Conclusão

- O roadmap funcional (Phase 1–5) está concluído.
- A trilha de hardening técnico P0–P2 foi concluída no backend.
- Os gaps remanescentes concentram-se em validação operacional de ambiente (Flutter local) e go-live controlado do dashboard.
