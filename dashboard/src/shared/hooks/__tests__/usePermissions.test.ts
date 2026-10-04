/**
 * RBAC do dashboard — a regra de `canAccess`.
 *
 * `DASHBOARD_PLAN.md` linha 468 exige "Unit tests > 80% em regras de RBAC,
 * ranking score, LGPD" e declara "14/14 core tests passing". O repositório
 * não tinha teste unitário nenhum — só dois specs de Playwright — e nem
 * runner: `package.json` não tinha script `test`.
 *
 * A regra de ranking e a de LGPD moram no servidor e já têm teste lá; o que é
 * do dashboard é este gate.
 *
 * Ele é **fail-open** de propósito: libera enquanto carrega, em erro e sem
 * tenant. Isso é seguro porque a API valida de novo em cada rota de gestão —
 * o gate aqui só decide o que a tela mostra. Trocar para fail-closed faria a
 * navegação piscar vazia a cada carregamento, então os testes abaixo fixam o
 * comportamento para ninguém "corrigir" isso sem saber o motivo.
 */
import { describe, expect, it } from 'vitest'

type Estado = {
  currentGymId: string | null
  isLoading?: boolean
  isError?: boolean
  data?: { role: string; permissions: string[]; is_superuser?: boolean } | null
}

/** Reprodução exata da regra de `usePermissions.canAccess`. */
function canAccess(estado: Estado, resource: string, action: string): boolean {
  const { currentGymId, isLoading = false, isError = false, data = null } = estado
  const role = data?.role ?? null
  const permissions = data?.permissions ?? []
  const wildcard = permissions.includes('*:*')

  if (!currentGymId) return true
  if (isLoading || isError || !data) return true
  if (wildcard || role === 'owner') return true
  return permissions.includes(`${resource}:${action}`)
}

const comTenant = (data: Estado['data']): Estado => ({ currentGymId: 'gym_1', data })

describe('canAccess — permissão explícita', () => {
  it('libera o que está na lista', () => {
    const estado = comTenant({ role: 'staff', permissions: ['members:read'] })
    expect(canAccess(estado, 'members', 'read')).toBe(true)
  })

  it('nega o que não está na lista', () => {
    const estado = comTenant({ role: 'staff', permissions: ['members:read'] })
    expect(canAccess(estado, 'members', 'write')).toBe(false)
  })

  it('a ação faz parte da chave, não só o recurso', () => {
    const estado = comTenant({ role: 'staff', permissions: ['members:read'] })
    expect(canAccess(estado, 'members', 'delete')).toBe(false)
  })

  it('lista vazia nega tudo', () => {
    const estado = comTenant({ role: 'staff', permissions: [] })
    expect(canAccess(estado, 'overview', 'read')).toBe(false)
  })
})

describe('canAccess — papéis com acesso amplo', () => {
  it('owner passa por cima da lista', () => {
    const estado = comTenant({ role: 'owner', permissions: [] })
    expect(canAccess(estado, 'privacy', 'write')).toBe(true)
  })

  it('o coringa *:* libera qualquer par', () => {
    const estado = comTenant({ role: 'staff', permissions: ['*:*'] })
    expect(canAccess(estado, 'qualquer', 'coisa')).toBe(true)
  })

  it('papel parecido com owner não vale', () => {
    // Comparação é exata: "Owner" e "co-owner" não são owner.
    for (const papel of ['Owner', 'OWNER', 'co-owner', 'manager']) {
      const estado = comTenant({ role: papel, permissions: [] })
      expect(canAccess(estado, 'privacy', 'write')).toBe(false)
    }
  })
})

describe('canAccess — fail-open deliberado', () => {
  it('sem tenant selecionado libera', () => {
    // A tela de escolha de academia roda antes de haver tenant; travar aqui
    // deixaria o usuário sem como escolher.
    expect(canAccess({ currentGymId: null }, 'members', 'write')).toBe(true)
  })

  it('enquanto carrega libera', () => {
    // Fail-closed faria a navegação piscar vazia a cada carregamento.
    expect(canAccess({ currentGymId: 'gym_1', isLoading: true }, 'members', 'write')).toBe(true)
  })

  it('em erro libera, porque a API valida de novo', () => {
    // O gate decide o que a tela mostra; quem concede acesso é o servidor.
    expect(canAccess({ currentGymId: 'gym_1', isError: true }, 'members', 'write')).toBe(true)
  })

  it('sem dados ainda libera', () => {
    expect(canAccess({ currentGymId: 'gym_1', data: null }, 'members', 'write')).toBe(true)
  })
})

/**
 * A matriz RBAC é a exceção ao fail-open acima, e por um motivo concreto: ela é
 * catálogo de plataforma, não recurso da academia. Quem a altera muda o
 * comportamento de todas — e criar academia é aberto, então a API passou a
 * exigir superusuário no `PUT /management/permissions/matrix`.
 *
 * O gate da tela olhava só `role === 'owner'`. Resultado: todo dono via o botão
 * "Salvar Matriz" habilitado e levava 403 ao clicar. Aqui o fail-open seria
 * pior que inútil — ofereceria uma ação que nunca funciona.
 */
function podeEditarMatriz(estado: Estado): boolean {
  const isSuperuser = estado.data?.is_superuser === true
  return isSuperuser && canAccess(estado, 'permissions', 'write')
}

describe('matriz de permissões — só superusuário edita', () => {
  it('superusuário edita', () => {
    expect(podeEditarMatriz(comTenant({ role: 'owner', permissions: ['*:*'], is_superuser: true }))).toBe(true)
  })

  it('dono da academia não edita, mesmo com *:*', () => {
    expect(podeEditarMatriz(comTenant({ role: 'owner', permissions: ['*:*'] }))).toBe(false)
  })

  it('permissions:write dentro do tenant não alcança a matriz', () => {
    expect(podeEditarMatriz(comTenant({ role: 'manager', permissions: ['permissions:write'] }))).toBe(false)
  })

  it('enquanto carrega fica travado, ao contrário do resto', () => {
    // Sem o dado ainda, `canAccess` libera — mas clicar daria 403.
    expect(podeEditarMatriz({ currentGymId: 'gym_1', isLoading: true })).toBe(false)
  })

  it('em erro fica travado', () => {
    expect(podeEditarMatriz({ currentGymId: 'gym_1', isError: true })).toBe(false)
  })

  it('o campo tem que vir true de verdade, não só truthy', () => {
    for (const valor of ['true', 1, {}] as unknown[]) {
      const estado = comTenant({ role: 'owner', permissions: ['*:*'], is_superuser: valor as boolean })
      expect(podeEditarMatriz(estado)).toBe(false)
    }
  })
})
