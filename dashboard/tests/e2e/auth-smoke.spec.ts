import { expect, test } from '@playwright/test'

// Estes dois testes verificam o comportamento de quem NÃO está logado; o
// projeto principal injeta a sessão do `auth.setup.ts`, então precisam
// descartá-la explicitamente.
test.use({ storageState: { cookies: [], origins: [] } })

test('redirects unauthenticated user to login', async ({ page }) => {
  await page.goto('/overview')
  await expect(page).toHaveURL(/\/login$/)
})

test('renders login form', async ({ page }) => {
  await page.goto('/login')
  await expect(page.getByRole('button', { name: 'Entrar' })).toBeVisible()
  await expect(page.getByLabel('Email')).toBeVisible()
  await expect(page.getByLabel('Password')).toBeVisible()
})
