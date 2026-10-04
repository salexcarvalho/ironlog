import js from '@eslint/js'
import globals from 'globals'
import reactHooks from 'eslint-plugin-react-hooks'
import reactRefresh from 'eslint-plugin-react-refresh'
import tseslint from 'typescript-eslint'

export default tseslint.config(
  { ignores: ['dist', 'node_modules', 'src/infra/api-schema.d.ts', 'playwright-report'] },
  {
    extends: [js.configs.recommended, ...tseslint.configs.recommended],
    files: ['**/*.{ts,tsx}'],
    languageOptions: {
      ecmaVersion: 2022,
      globals: globals.browser,
    },
    plugins: {
      'react-hooks': reactHooks,
      'react-refresh': reactRefresh,
    },
    rules: {
      ...reactHooks.configs.recommended.rules,
      // Regra de ergonomia do HMR, nao de correcao. O projeto co-localiza os
      // hooks de contexto com seus providers (ThemeProvider, toast) de proposito;
      // separa-los so para agradar o Fast Refresh piora a leitura.
      'react-refresh/only-export-components': 'off',
      // Vite/HMR boundaries and generated API types make these noisy without
      // catching real defects; `tsc --noEmit` already gates type correctness.
      '@typescript-eslint/no-explicit-any': 'off',
      '@typescript-eslint/no-unused-vars': [
        'error',
        { argsIgnorePattern: '^_', varsIgnorePattern: '^_' },
      ],
    },
  },
)
