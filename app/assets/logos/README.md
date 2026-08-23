# Logos por academia (white-label)

Um arquivo por tenant, nomeado pelo slug da academia (`sonderclub.png`).
Declarado em `pubspec.yaml`; o Flutter falha ao carregar assets se o diretório
não existir, e o git não versiona pasta vazia — por isso este README.

Resolução em runtime: `lib/core/branding/runtime_branding.dart`.
Especificação de tamanhos: `docs/ASSETS.md`.
