# Prompt: Debug

Use este prompt para investigar e corrigir bugs no IronLog.

---

Investigue e corrija o seguinte bug no IronLog:

**Comportamento esperado:** `[O QUE DEVERIA ACONTECER]`
**Comportamento atual:** `[O QUE ESTÁ ACONTECENDO]`
**Steps para reproduzir:**
1. [Passo 1]
2. [Passo 2]
3. [Resultado errado]

**Ambiente:** `[dev | staging | produção]`
**Sub-projeto:** `[api | dashboard | app]`
**Logs/Erro:**
```
[COLAR STACK TRACE OU LOG DE ERRO]
```

Siga o skill `.claude/skills/bug-fix/SKILL.md`:
1. Reproduzir o bug antes de qualquer mudança
2. Identificar causa raiz (não apenas sintoma)
3. Implementar correção mínima
4. Criar teste de regressão
5. Verificar que testes passam e bug não reproduz

Entregar:
- Causa raiz identificada
- Arquivos modificados (diff)
- Teste de regressão criado
- Se risco arquitetural: entrada em `.claude/context/risks.md`
