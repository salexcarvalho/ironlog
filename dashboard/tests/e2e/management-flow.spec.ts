import { readFileSync } from 'node:fs'

import { expect, test } from '@playwright/test'

/**
 * Toda rota autenticada declarada em `App.tsx`, lida do código em vez de
 * repetida à mão — lista escrita à mão envelhece calada, e envelheceu: cobria
 * 13 das 27 rotas.
 */
function rotasDoDashboard(): string[] {
  const fonte = readFileSync('src/app/App.tsx', 'utf-8')
  const caminhos = [...fonte.matchAll(/path="([^"]+)"/g)].map((m) => m[1])
  return [...new Set(caminhos)]
    .filter((p) => p !== '/' && p !== '/login' && p !== '*')
    .map((p) => (p.startsWith('/') ? p : `/${p}`))
    .sort()
}

/**
 * Fluxo completo exigido por SPECS.md §4.7:
 * login -> troca de tenant -> operação de gestão -> auditoria -> fluxo LGPD.
 *
 * Até aqui o equivalente existia só no nível de API (markers `rbac`, `lgpd` e
 * `tenant` na suíte Python). Este arquivo percorre o mesmo caminho pelo
 * navegador, que é onde a operação da academia realmente acontece — e é a
 * única forma de pegar quebra de integração entre dashboard e API.
 *
 * A autenticação vem do projeto `setup` (ver `auth.setup.ts`), e o cenário —
 * um owner com duas academias — precisa estar semeado na API. Ver
 * `tests/e2e/README.md`.
 */

test.describe('Fluxo de gestão (SPECS §4.7)', () => {
  test('login leva ao overview com a academia resolvida', async ({ page }) => {
    await page.goto('/overview')

    // O seletor de academia só aparece depois que `/management/gyms` responde;
    // esperá-lo confirma que o dashboard falou com a API, não só que a rota
    // renderizou.
    const seletor = page.getByLabel('Academia')
    await expect(seletor).toBeVisible({ timeout: 15_000 })
  })

  test('troca de tenant altera o contexto das requisições', async ({ page }) => {
    await page.goto('/overview')

    const seletor = page.getByLabel('Academia')
    await expect(seletor).toBeVisible({ timeout: 15_000 })

    const opcoes = await seletor.locator('option').all()
    expect(opcoes.length, 'o cenário precisa de duas academias').toBeGreaterThan(1)

    const primeiro = await seletor.inputValue()
    const segundo = await opcoes[1].getAttribute('value')
    expect(segundo).toBeTruthy()

    // A troca vale se o header X-Gym-Id da próxima chamada mudar — é ele que
    // isola o tenant na API.
    const requisicao = page.waitForRequest(
      (req) => req.url().includes('/api/v1/management/') && req.headers()['x-gym-id'] === segundo,
      { timeout: 15_000 },
    )
    await seletor.selectOption(segundo!)
    await requisicao

    expect(await seletor.inputValue()).not.toBe(primeiro)
  })

  test('operação de gestão persiste e reaparece após recarregar', async ({ page }) => {
    await page.goto('/muscle-groups')

    const nome = `Grupo E2E ${Date.now()}`
    const resposta = page.waitForResponse(
      (res) =>
        res.url().includes('/api/v1/management/muscle-groups') &&
        res.request().method() === 'POST',
      { timeout: 15_000 },
    )

    await page.getByRole('button', { name: 'Novo Grupo' }).click()
    // `exact` porque cada linha da lista tem um campo "Nome do grupo X".
    await page.getByLabel('Nome', { exact: true }).fill(nome)
    await page.getByRole('button', { name: 'Criar' }).click()

    const criada = await resposta
    expect(criada.status(), await criada.text()).toBeLessThan(400)

    // Recarregar prova que foi ao banco, e não só ao estado local. O nome vive
    // no valor de um campo de edição inline, não em texto solto.
    await page.reload()
    await expect(page.getByLabel(`Nome do grupo ${nome}`)).toHaveValue(nome, {
      timeout: 15_000,
    })
  })

  test('academia matricula alguem que se cadastrou no app', async ({ page, request }) => {
    // A API ganhou `POST .../members` e nenhuma tela chamava: dava para trocar o
    // papel de quem já era membro e não para trazer alguém. Quem baixa o app da
    // academia e se cadastra fica sem vínculo, e sem vínculo a API responde 403
    // em tudo que é da academia.
    const email = `e2e-aluno-${Date.now()}@example.com`
    const cadastro = await request.post('/api/v1/auth/register', {
      data: { name: 'Aluno E2E', email, password: 'securePassword123!' },
      failOnStatusCode: false,
    })
    expect(cadastro.ok(), 'o aluno precisa existir antes de ser matriculado').toBeTruthy()

    await page.goto('/members')
    const campo = page.getByLabel('E-mail do novo membro')
    await expect(campo).toBeVisible({ timeout: 15_000 })

    await campo.fill(email)
    await page.getByLabel('Papel do novo membro').selectOption('professional')
    await page.getByRole('button', { name: 'Matricular' }).click()

    await expect(page.getByText(email)).toBeVisible({ timeout: 15_000 })

    // Matricular de novo é o erro previsível de quem opera; a tela tem de dizer
    // o que aconteceu em vez de falhar em silêncio.
    await campo.fill(email)
    await page.getByRole('button', { name: 'Matricular' }).click()
    await expect(page.getByText('Essa pessoa já é membro desta academia.')).toBeVisible({
      timeout: 15_000,
    })
  })

  test('auditoria carrega a trilha', async ({ page }) => {
    // O waiter precisa existir antes do `goto`: a chamada sai durante o
    // carregamento da página e seria perdida se registrada depois.
    const resposta = page.waitForResponse(
      (res) => res.url().includes('/api/v1/privacy/audit-logs'),
      { timeout: 20_000 },
    )
    await page.goto('/audit')

    await expect(page.getByRole('heading', { name: 'Auditoria' })).toBeVisible({
      timeout: 15_000,
    })
    // A trilha pode estar vazia numa base nova; o que não pode é a tela
    // quebrar ou a chamada falhar.
    expect((await resposta).status()).toBeLessThan(400)
  })

  test('central LGPD abre e lista requisições', async ({ page }) => {
    const resposta = page.waitForResponse(
      (res) => res.url().includes('/api/v1/privacy/requests'),
      { timeout: 20_000 },
    )
    await page.goto('/privacy')

    await expect(page.getByRole('heading', { name: 'Central LGPD' })).toBeVisible({
      timeout: 15_000,
    })
    expect((await resposta).status()).toBeLessThan(400)
  })

  test('nenhuma tela de gestão responde 5xx', async ({ page }) => {
    // A lista era escrita à mão e cobria 13 das 27 rotas — `muscle-groups`,
    // `premium`, `referrals`, `noshow` e as telas `*-ops` nunca eram visitadas,
    // e rota nova entrava sem varredura nenhuma. Ler do próprio `App.tsx`
    // garante que criar rota já a coloca aqui dentro.
    const rotas = rotasDoDashboard()
    expect(rotas.length, 'nenhuma rota extraída de App.tsx').toBeGreaterThan(13)

    const falhas: string[] = []
    page.on('response', (res) => {
      if (res.url().includes('/api/v1/') && res.status() >= 500) {
        falhas.push(`${res.status()} ${res.url()}`)
      }
    })

    for (const rota of rotas) {
      await page.goto(rota)
      await page.waitForLoadState('networkidle')
    }

    expect(falhas, `respostas 5xx durante a navegação:\n${falhas.join('\n')}`).toEqual([])
  })

  test('nenhuma tela quebra no cliente', async ({ page }) => {
    // 5xx só pega falha do servidor. Uma tela que estoura no render — campo que
    // a API deixou de mandar, `undefined.map` — devolve 200 em tudo e mostra
    // tela branca. `pageerror` é exceção não tratada, não warning do React:
    // aqui não há ruído a filtrar.
    const quebras: string[] = []
    const naoAbriram: string[] = []
    let rotaAtual = ''
    page.on('pageerror', (erro) => quebras.push(`${rotaAtual}: ${erro.message}`))

    for (const rota of rotasDoDashboard()) {
      rotaAtual = rota
      await page.goto(rota)
      await page.waitForLoadState('networkidle')
      // Sem isto o teste ficaria verde justamente quando não testa nada: uma
      // rota que devolve o usuário ao login não executa render nenhum.
      if (new URL(page.url()).pathname !== rota) {
        naoAbriram.push(`${rota} -> ${new URL(page.url()).pathname}`)
      }
    }

    expect(naoAbriram, `rotas que não abriram:\n${naoAbriram.join('\n')}`).toEqual([])
    expect(quebras, `exceções não tratadas:\n${quebras.join('\n')}`).toEqual([])
  })
})
