# Prompt: Geração de Testes

Use este prompt para gerar testes no IronLog.

---

Gere testes para o seguinte código do IronLog:

**Arquivo:** `[CAMINHO DO ARQUIVO]`
**Framework:** `[pytest | playwright | flutter test]`
**Cenários obrigatórios:** `[DESCREVER comportamentos a testar]`

Siga o skill `.claude/skills/test-generation/SKILL.md`.

Para API (pytest), cobrir obrigatoriamente:
- Caminho feliz com dados válidos
- 401 para request sem auth
- 403 para permissão insuficiente
- 422 para input inválido
- Tenant isolation: dado de gym_id A não visível para gym_id B

Para Dashboard (Playwright), cobrir:
- Fluxo completo do usuário
- Estados de loading e erro
- Mensagens de validação

Para App (flutter test), cobrir:
- Unit tests da lógica de negócio
- Widget tests dos componentes principais

Entregar:
- Arquivo de teste completo
- Confirmação de que todos os testes passam
