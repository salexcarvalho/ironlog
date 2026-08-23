import { expect, test } from '@playwright/test'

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
    const falhas: string[] = []
    page.on('response', (res) => {
      if (res.url().includes('/api/v1/') && res.status() >= 500) {
        falhas.push(`${res.status()} ${res.url()}`)
      }
    })

    for (const rota of [
      '/overview',
      '/members',
      '/exercises',
      '/templates',
      '/gamification',
      '/ranking',
      '/moderation',
      '/privacy',
      '/audit',
      '/branding',
      '/metrics',
      '/permissions',
      '/settings',
    ]) {
      await page.goto(rota)
      await page.waitForLoadState('networkidle')
    }

    expect(falhas, `respostas 5xx durante a navegação:\n${falhas.join('\n')}`).toEqual([])
  })
})
