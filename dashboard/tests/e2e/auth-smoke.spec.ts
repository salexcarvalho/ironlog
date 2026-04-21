import { expect, test } from '@playwright/test'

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
