import { expect, test as setup, type APIRequestContext } from '@playwright/test'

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

/**
 * O cenário precisa de um dono com duas academias — a troca de tenant é o que
 * `SPECS.md` §4.7 chama de bloqueador. Isso era pré-condição não escrita: contra
 * uma API limpa, o setup falhava no login e o teste de troca de tenant falhava
 * com "o cenário precisa de duas academias". Semear aqui deixa o E2E rodar em
 * qualquer API vazia, e é barato: as duas chamadas são idempotentes na prática,
 * porque e-mail e slug repetidos são recusados e o erro é ignorado de propósito.
 */
async function semearDono(request: APIRequestContext) {
  await request.post('/api/v1/auth/register', {
    data: { name: 'E2E Owner', email: EMAIL, password: PASSWORD },
    failOnStatusCode: false,
  })

  const login = await request.post('/api/v1/auth/login', {
    data: { email: EMAIL, password: PASSWORD },
    failOnStatusCode: false,
  })
  if (!login.ok()) return

  const corpo = await login.json()
  const token = corpo?.data?.tokens?.access_token
  if (!token) return
  const headers = { Authorization: `Bearer ${token}` }

  const academias = await request.get('/api/v1/management/gyms', { headers, failOnStatusCode: false })
  const existentes = academias.ok() ? ((await academias.json())?.data?.gyms ?? []) : []

  for (let i = existentes.length; i < 2; i += 1) {
    const sufixo = `${Date.now()}-${i}`
    await request.post(`/api/v1/management/gyms?name=Academia E2E ${i + 1}&slug=academia-e2e-${sufixo}`, {
      headers,
      failOnStatusCode: false,
    })
  }
}

setup('autentica o owner', async ({ page, request }) => {
  await semearDono(request)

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
