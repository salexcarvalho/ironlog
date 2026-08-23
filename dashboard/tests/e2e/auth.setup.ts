import { expect, test as setup } from '@playwright/test'

/**
 * Autentica uma vez e salva o estado para os demais testes reusarem.
 *
 * Logar a cada teste esbarra no rate limit de `/auth/login` da API — o que é o
 * comportamento correto do servidor, não um defeito. Reusar a sessão também é
 * o que um operador de academia faz: entra uma vez e trabalha.
 */

// Relativo à raiz do dashboard, que é o cwd do Playwright — `__dirname`
// não existe em módulo ES.
export const STORAGE_STATE = 'tests/e2e/.auth/owner.json'

const EMAIL = process.env.E2E_EMAIL ?? 'e2e-owner@example.com'
const PASSWORD = process.env.E2E_PASSWORD ?? 'securePassword123!'

setup('autentica o owner', async ({ page }) => {
  await page.goto('/login')
  await page.getByLabel('Email').fill(EMAIL)
  await page.getByLabel('Password').fill(PASSWORD)
  await page.getByRole('button', { name: 'Entrar' }).click()

  await expect(page).toHaveURL(/\/overview$/, { timeout: 20_000 })
  // A sessão só está utilizável depois que o seletor de academia carrega —
  // salvar antes disso gravaria um estado sem tenant resolvido.
  await expect(page.getByLabel('Academia')).toBeVisible({ timeout: 20_000 })

  await page.context().storageState({ path: STORAGE_STATE })
})
