# Hook: Architecture Check

## Objective
Verificar impacto arquitetural de mudanças estruturais antes de aprovar.

## Checklist

### Separação de Responsabilidades
- [ ] Lógica de negócio não está no router diretamente (para lógica complexa)
- [ ] Infraestrutura não vazou para domínio
- [ ] Componentes React não fazem chamadas diretas à API
- [ ] Flutter widgets não acessam banco diretamente

### Multi-tenant
- [ ] Mudança preserva isolamento por `gym_id`
- [ ] Nenhuma query "global" sem necessidade arquitetural justificada

### Modularidade
- [ ] Nova funcionalidade está no módulo correto
- [ ] Não há acoplamento circular entre módulos
- [ ] Código compartilhado vai para `shared/` ou `core/`

### API Contract
- [ ] Breaking changes identificados e documentados
- [ ] Versão de API considerada se mudança é breaking
- [ ] Frontend e app impactados foram notificados

### Database
- [ ] Nenhuma migration existente editada
- [ ] Nova migration segue convenções de nomenclatura
- [ ] FKs têm índices correspondentes

### Consistência
- [ ] Padrão consistente com código existente no mesmo módulo
- [ ] Não introduz novo padrão sem justificativa

## Blocking Conditions

- Mudança em `core/tenant.py` sem revisão explícita
- Edição de migration existente
- Breaking change de API sem documentação
- Acoplamento circular entre módulos principais

## Required Output

- Impacto arquitetural avaliado
- Decisão documentada em `.claude/context/decisions.md` se relevante
- Riscos novos adicionados em `.claude/context/risks.md` se identificados
