import { defineConfig, devices } from '@playwright/test'

// A porta era fixa no comando do servidor e configurável só na URL, então
// apontar `PLAYWRIGHT_BASE_URL` para outra porta subia o Vite em 3000 e testava
// em outro lugar. Pior: com `reuseExistingServer`, qualquer coisa já escutando
// em 3000 era adotada como se fosse o dashboard — numa máquina de
// desenvolvimento com outro projeto no ar, o E2E rodava contra ele.
const PORTA = Number(process.env.PLAYWRIGHT_PORT ?? 3000)
const BASE_URL = process.env.PLAYWRIGHT_BASE_URL ?? `http://127.0.0.1:${PORTA}`

export default defineConfig({
  testDir: './tests/e2e',
  timeout: 30_000,
  retries: 0,
  use: {
    baseURL: BASE_URL,
    trace: 'on-first-retry',
  },
  webServer: {
    command: `npm run dev -- --host 127.0.0.1 --port ${PORTA}`,
    url: BASE_URL,
    reuseExistingServer: !process.env.CI,
    timeout: 120_000,
  },
  projects: [
    // Loga uma vez e grava o estado; sem isso cada teste bate em
    // `/auth/login` e esbarra no rate limit da API.
    {
      name: 'setup',
      testMatch: /auth\.setup\.ts/,
      use: {
        ...devices['Desktop Chrome'],
        ...(process.env.PLAYWRIGHT_CHROME_PATH
          ? { launchOptions: { executablePath: process.env.PLAYWRIGHT_CHROME_PATH } }
          : {}),
      },
    },
    {
      name: 'chromium',
      dependencies: ['setup'],
      use: {
        ...devices['Desktop Chrome'],
        // O Chromium empacotado do Playwright não tem build para toda
        // distribuição (Ubuntu 26.04, por exemplo). Usar o Chrome do sistema
        // quando ele existe evita que o E2E dependa de qual distro roda o CI.
        ...(process.env.PLAYWRIGHT_CHROME_PATH
          ? { launchOptions: { executablePath: process.env.PLAYWRIGHT_CHROME_PATH } }
          : {}),
        storageState: 'tests/e2e/.auth/owner.json',
      },
      testIgnore: /auth\.setup\.ts/,
    },
  ],
})
