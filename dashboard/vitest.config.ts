import { defineConfig } from 'vitest/config'

export default defineConfig({
  test: {
    // jsdom por causa de `localStorage`: os stores de auth e tenant leem e
    // escrevem nele, e é onde mora a decisão de qual academia está ativa.
    environment: 'jsdom',
    globals: true,
    include: ['src/**/*.test.ts', 'src/**/*.test.tsx'],
    coverage: {
      include: ['src/shared/**', 'src/infra/**'],
      exclude: ['src/**/*.d.ts'],
    },
  },
})
