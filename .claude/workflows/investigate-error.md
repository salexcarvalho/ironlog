# Workflow: Investigar Erro

Prompt pronto: [`../prompts/debug.md`](../prompts/debug.md).

1. Reproduzir o erro com o comando real (`make dev`, `npm run dev`, `flutter run`) — não assumir a causa antes de ver o erro acontecer.
2. Identificar a camada: API (`api/app/`), Dashboard (`dashboard/src/`) ou App (`app/lib/`).
3. Checar [`../context/risks.md`](../context/risks.md) — o erro está ligado a um risco já catalogado?
4. Ler logs relevantes: `make infra-logs` (API), console do navegador (dashboard), `flutter logs` (app).
5. Isolar a causa raiz antes de propor fix — não aplicar fix especulativo.
6. Depois de corrigir, seguir [`fix-bug.md`](fix-bug.md) a partir do passo 5 (teste de regressão).
