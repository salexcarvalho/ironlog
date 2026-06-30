# Prompt: Refactor

Use este prompt para solicitar refatoração no IronLog.

---

Refatore o seguinte código do IronLog sem alterar comportamento externo:

**Arquivo:** `[CAMINHO DO ARQUIVO]`
**Problema:** `[DESCRIÇÃO: duplicação | complexidade | inconsistência de padrão]`
**Padrão alvo:** `[VER .claude/context/conventions.md — qual padrão deve ser seguido]`

Siga o skill `.claude/skills/refactor/SKILL.md`:

1. Confirmar que testes existem (se não, criar antes)
2. Refatorar com mudanças pequenas e atômicas
3. Verificar que testes ainda passam (`make test` / `npm run test:e2e` / `flutter test`)
4. Não alterar contratos públicos (API response, public methods)
5. Não misturar com features novas

Entregar:
- Diff das mudanças
- Justificativa para cada mudança estrutural
- Confirmação de testes passando
