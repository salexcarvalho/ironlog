/**
 * Navegação do dashboard — o mapa de rota para permissão.
 *
 * `NAV_SECTIONS` é a única declaração de rota do dashboard: a barra lateral e
 * a paleta de comandos leem daqui, e cada item carrega o par `resource`/`action`
 * que o `canAccess` consulta. Um item com recurso errado abre a rota para quem
 * não devia — ou esconde de quem devia — sem erro nenhum.
 */
import { describe, expect, it } from 'vitest'
import { NAV_SECTIONS } from '../navigation'

const itens = NAV_SECTIONS.flatMap((secao) => secao.items)

describe('NAV_SECTIONS', () => {
  it('tem seções e itens', () => {
    expect(NAV_SECTIONS.length).toBeGreaterThan(0)
    expect(itens.length).toBeGreaterThan(0)
  })

  it('nenhum caminho se repete', () => {
    // Caminho duplicado deixa dois itens de menu apontando para a mesma tela,
    // e o segundo herda a permissão do primeiro na paleta de comandos.
    const caminhos = itens.map((i) => i.path)
    expect(new Set(caminhos).size).toBe(caminhos.length)
  })

  it('todo caminho começa com barra', () => {
    for (const item of itens) {
      expect(item.path.startsWith('/'), `${item.label}: ${item.path}`).toBe(true)
    }
  })

  it('todo item declara recurso e ação', () => {
    // Sem o par, `canAccess` receberia `undefined:undefined` e a permissão
    // nunca casaria — o item sumiria do menu de todo mundo que não é owner.
    for (const item of itens) {
      expect(item.resource, item.label).toBeTruthy()
      expect(item.action, item.label).toBeTruthy()
    }
  })

  it('todo item tem rótulo visível', () => {
    for (const item of itens) {
      expect(item.label.trim().length, item.path).toBeGreaterThan(0)
    }
  })

  it('as seções têm rótulo e não repetem', () => {
    const rotulos = NAV_SECTIONS.map((s) => s.label)
    expect(new Set(rotulos).size).toBe(rotulos.length)
    for (const rotulo of rotulos) expect(rotulo.trim().length).toBeGreaterThan(0)
  })

  it('as ações usadas são as do vocabulário do RBAC', () => {
    // O backend monta a permissão como "<resource>:<action>"; uma ação fora
    // desse conjunto nunca casaria com nada concedido.
    const acoes = new Set(itens.map((i) => i.action))
    for (const acao of acoes) {
      expect(['read', 'write', 'delete'], `ação inesperada: ${acao}`).toContain(acao)
    }
  })

  it('as palavras-chave, quando existem, não são vazias', () => {
    // A paleta de comandos casa por elas; uma string vazia casaria com
    // qualquer busca.
    for (const item of itens) {
      for (const palavra of item.keywords ?? []) {
        expect(palavra.trim().length, `${item.label}`).toBeGreaterThan(0)
      }
    }
  })

  it('rotas de compliance exigem recurso próprio, não o genérico', () => {
    // LGPD e auditoria não podem cair sob o mesmo recurso da visão geral,
    // senão quem enxerga o painel enxerga o inbox de titulares.
    const compliance = itens.filter((i) => ['/privacy', '/audit', '/compliance-ops'].includes(i.path))
    expect(compliance.length).toBe(3)
    for (const item of compliance) {
      expect(item.resource).not.toBe('overview')
    }
  })
})
