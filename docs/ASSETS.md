# IronLog — Especificação de Assets Visuais

> Inventário verificado do que existe, do que falta, e como pedir. Levantado em 2026-08-23 lendo `api/assets/`, `app/assets/`, `api/app/core/seed_data.py` e o banco após o seed.

---

## 1. Decisão: usar a biblioteca pública para os exercícios sem arte própria

**Decidido:** manter as 46 ilustrações já produzidas e cobrir os demais com a
[`free-exercise-db`](https://github.com/yuhonas/free-exercise-db). Nada do que já foi gerado é descartado.

### Por que essa biblioteca

Está sob **Unlicense (domínio público)** — sem exigência de atribuição nem share-alike. Isso importa porque o
IronLog é revendido com a marca da academia: licenças CC-BY-SA (caso do
[everkinetic](https://github.com/chaosbastler/opentraining-exercises)) propagam obrigações para derivados, e a
[wger](https://github.com/wger-project/wger) tem código AGPL-3.0. A `free-exercise-db` tem 873 exercícios, todos
com **exatamente 2 frames** e metadados completos (músculos, equipamento, nível, mecânica, instruções).

### O custo assumido

Os dois acervos têm registros visuais diferentes, e isso vai aparecer no app:

| | Ilustração própria (46) | Biblioteca (38) |
|---|---|---|
| Registro | Arte vetorial isométrica | Fotografia de modelo real |
| Fundo | Roxo escuro sólido | Academia real |
| Original | PNG 1024×1024 | JPG 850×567 paisagem |
| Frames | 1 | 2 (início e fim) |

Ambos foram normalizados para **WebP 512×512**, então a grade fica uniforme em dimensão e peso — o que difere é o
estilo da imagem em si. Se um dia as 39 ganharem arte própria, basta apagar `assets/exercises_lib/` e regerar.

### Como as fotos foram encaixadas no quadrado

Recortar o centro parecia o óbvio, mas decepa as extremidades justamente nos exercícios horizontais — na prancha
os pés ficavam fora do quadro, que é o oposto do que a imagem precisa mostrar. A foto inteira entra e as faixas
que sobram acima e abaixo recebem a cor média da borda vizinha, de modo que a emenda não lê como tarja preta.

### Ganho colateral: animação quase de graça

Cada exercício da biblioteca vem com dois frames (`_0` = posição inicial, `_1` = posição final). São exatamente as
duas posições que a animação da seção 5 pede — para esses 38 exercícios a animação já está no disco, faltando só
o campo no banco para o segundo frame.

## 2. Estado atual verificado

| Item | Situação |
|---|---|
| Exercícios no catálogo | **107** (eram 85) |
| Com ilustração própria | **46** |
| Com foto da biblioteca (2 frames) | **60** |
| Sem imagem (ícone de modalidade) | **1** — `ex_thoracic_rotation`, sem equivalente na biblioteca |
| Com descrição em PT-BR | **107** (100%) |
| Ícones de modalidade | 6 SVG |
| Animações de interface | **0** |
| Assets de marca base | 2 SVG |

Peso: 0,7 MB nas 46 próprias + 2,4 MB nos 120 frames da biblioteca = **3,1 MB** para o catálogo inteiro, contra os
69 MB que os PNG master ocupavam sozinhos.

### 22 exercícios adicionados ao catálogo

O seed tinha lacunas grandes para um app de academia — **não havia levantamento terra**, nem barra fixa pronada,
nem encolhimento, nem nada de glúteo, abdutor ou adutor. Como a biblioteca já traz imagem e metadados, entraram
junto:

| Grupo | Adicionados |
|---|---|
| Costas | Levantamento Terra, Barra Fixa Pronada, Encolhimento com Barra, Encolhimento com Halteres, Hiperextensão Lombar, Power Clean |
| Pernas | Levantamento Terra Sumô, Elevação Pélvica (Hip Thrust), Ponte de Glúteo, Agachamento Sumô, Cadeira Abdutora, Cadeira Adutora, Good Morning, Step Up |
| Core | Mountain Climber, Roda Abdominal, Elevação de Pernas na Barra |
| Cardio | Escada (Stairmaster), Caminhada na Esteira, Farmer's Walk |
| Peito | Supina Declinada com Halteres |
| Bíceps | Rosca Inversa |

Todos com descrição em PT-BR escrita à mão em `scripts/seed_exercise_descriptions.py`, e com `modality` /
`tracking_type` corretos (cardio por tempo ou distância, Mountain Climber como HIIT, Farmer's Walk e Power Clean
como funcional).

Ainda faltam grupos musculares próprios para **glúteos**, **antebraço** e **trapézio** — hoje esses exercícios
ficam sob pernas, bíceps e costas. Criar os grupos é decisão de produto: mexe nas cores, nos filtros do app e no
dashboard, então ficou de fora.

### Problemas encontrados no pipeline atual

1. ~~**Peso.**~~ **Resolvido.** As 46 masters somavam 69 MB (~1,5 MB cada). `scripts/optimize_exercise_images.py` gera WebP 512×512 e derruba para 0,7 MB. Os PNG seguem versionados como fonte.
2. **O prompt pede 512×512, os arquivos saíram 1024×1024.** O `api/assets/exercise_generation.csv` especifica `512x512` em todos os 85 prompts, mas os PNGs entregues são 1024×1024.
3. **O CSV nunca foi atualizado.** Os 85 registros estão como `Pendente`, incluindo os 46 já gerados. Não dá para saber pelo arquivo o que falta — tive que cruzar com o disco.
4. **Divergência de cor de fundo.** Os prompts pedem `#0B1220` (navy). As imagens entregues têm fundo roxo escuro. Um dos dois está errado; decida qual é o correto antes de gerar os 39 restantes, senão a inconsistência aumenta.

---

## 3. Cobertura de imagem por exercício

Reproduzir com `python scripts/import_free_exercise_db.py`; o mapeamento id-a-id vive no próprio script e foi
conferido um a um, porque nomes parecidos escondem movimentos diferentes.

| Grupo | Ilustração própria | Biblioteca | Sem imagem | Total |
|---|---|---|---|---|
| Peito | 10 | 1 | — | 11 |
| Costas | 10 | 6 | — | 16 |
| Bíceps | 10 | 1 | — | 11 |
| Cardio | 6 | 3 | — | 9 |
| Pernas | — | 22 | — | 22 |
| Ombros | — | 10 | — | 10 |
| Tríceps | — | 10 | — | 10 |
| Core / mobilidade | 10 | 7 | 1 | 18 |
| **Total** | **46** | **60** | **1** | **107** |

Verificado com o seeder em dry-run: 166 arquivos, 0 não encontrados.

### Dois casos onde o equivalente não é exato

- **`ex_bulgarian_split`** → `Split_Squat_with_Dumbbells`. O búlgaro tem o pé traseiro elevado; a biblioteca só
  tem a versão no plano.
- **`ex_landmine_press`** → `Landmine_Linear_Jammer`. Não há "landmine press"; o jammer é o movimento de empurrar
  mais próximo (o `Landmine_180s` é rotação, não serve).

### O único sem imagem

`ex_thoracic_rotation` (Rotação Torácica) não tem equivalente na biblioteca — segue com o ícone de modalidade até
ganhar arte própria. É o único item da lista de encomenda, se você quiser fechar 100%.

---

## 4. Especificação técnica

### Imagem de exercício

| Atributo | Valor |
|---|---|
| Formato de entrega | PNG 1024×1024 (master, sem perda) |
| Formato de distribuição | **WebP 512×512, qualidade 82** |
| Peso alvo | **≤ 80 KB** por imagem no WebP |
| Fundo | Sólido, sem transparência — decidir entre o navy `#0B1220` do prompt e o roxo entregue |
| Acento | `#FF6B35` (laranja da marca), aplicado ao equipamento ou ao músculo trabalhado |
| Enquadramento | Isométrico 3/4, figura centralizada, margem de respiro em todos os lados |
| Proibido | Texto, marca d'água, logotipo de equipamento, rosto identificável de pessoa real |

O passo de conversão para WebP não existe hoje e é o que separa 69 MB de ~4 MB:

```bash
# de api/assets/exercises/
for f in *.png; do
  cwebp -q 82 -resize 512 512 "$f" -o "../exercises_webp/${f%.png}.webp"
done
```

### Nomenclatura

Os arquivos hoje usam o nome em português com slug (`supino_reto_barra.png`), e o seeder casa por nome do exercício. Isso é frágil: renomear o exercício quebra o vínculo.

**Sugestão:** nomear pelo `id` do exercício (`ex_bench_barbell.webp`). O id é estável, já é chave primária, e elimina o casamento por string. Migração é um rename em lote mais um ajuste no seeder.

### Ícones de modalidade (já existem)

SVG, usados como fallback quando o exercício não tem ilustração. Manter — são o placeholder correto para a cauda longa do catálogo.

---

## 5. Animações a solicitar

Nenhuma existe hoje. Duas categorias, com pesos bem diferentes.

### 5.1 Animação de exercício — a mais importante

**Formato: 2 frames em loop, não vídeo.** Peça ao ilustrador a mesma cena em duas posições:

- `{id}_0.webp` — posição inicial (contração alongada)
- `{id}_1.webp` — posição final (contração encurtada)

O app alterna entre as duas com crossfade de ~600 ms. Vantagens sobre GIF ou Lottie aqui: peso quase igual ao de uma imagem estática, reaproveita o mesmo pipeline, e é como praticamente todo app de treino faz. É também a convenção da `free-exercise-db`, então se um dia importar a cauda longa, o formato já bate.

Aplicar primeiro nos 20 exercícios mais usados; o resto pode seguir estático.

### 5.2 Micro-animações de interface — Lottie (JSON)

Peças curtas, ≤ 50 KB cada:

| Animação | Onde | Duração |
|---|---|---|
| Conclusão de treino | Ao finalizar sessão | 1,5 s, sem loop |
| Conquista desbloqueada | Modal de achievement | 2 s, sem loop |
| Subida de nível | Perfil / gamificação | 2 s, sem loop |
| Streak em chamas | Home, contador de sequência | loop 2 s |
| Estado vazio — sem treinos | Histórico vazio | loop suave |
| Estado vazio — sem conexão | Erro de rede | estático ou loop leve |
| Loading / sincronizando | Sync em andamento | loop 1 s |
| Pull-to-refresh | Listas | atrelado ao gesto |

Lottie porque escala sem perda, aceita recolorir pela cor primária do tenant em runtime (essencial no white-label) e pesa uma fração de um GIF equivalente.

---

## 6. Assets de marca e white-label

O modelo `gym_brandings` já tem as colunas; o que falta é o kit que cada academia precisa entregar no onboarding. Vale virar um checklist no dashboard.

| Asset | Coluna no banco | Especificação |
|---|---|---|
| Logo do dashboard | `dashboard_logo_url` | SVG ou PNG, altura 40 px @1x |
| Logo do dashboard @2x | `dashboard_logo_2x_url` | PNG, altura 80 px |
| Favicon | `favicon_url` | PNG 32×32 e 16×16 |
| Logo do app | `app_logo_url` | PNG, altura 48 px @1x |
| Logo do app @2x | `app_logo_2x_url` | PNG, altura 96 px |
| Ícone do app | `app_icon_1024_url` | **PNG 1024×1024** — a API já gera 192 e 512 automaticamente via `upload_and_resize` |
| Ícone adaptativo — fundo | `app_adaptive_bg_url` | PNG 432×432, cor sólida ou gradiente |
| Ícone adaptativo — frente | `app_adaptive_fg_url` | PNG 432×432, **com transparência**, símbolo dentro dos 66% centrais |

As duas últimas são exigência do Android: fora dos 66% centrais o launcher corta.

### Assets genéricos do produto (marca IronLog, modo central)

| Asset | Uso | Formato |
|---|---|---|
| Ícone do app | Store | PNG 1024×1024 |
| Splash screen | Boot do app | PNG 1242×2688 + versão dark |
| Feature graphic | Play Store | PNG 1024×500 |
| Screenshots | Play Store / App Store | 6 a 8 por plataforma, nas resoluções exigidas |
| Open Graph | Compartilhamento de link | PNG 1200×630 |
| Card de treino compartilhado | `workout_share_service` | Template 1080×1920 (stories) e 1080×1080 (feed) |

O card de compartilhamento é o único com retorno de aquisição direto — é o que sai do app para o Instagram do aluno. Vale priorizar acima dos screenshots de store.

---

## 7. Ordem sugerida

1. **Decidir a cor de fundo** (navy do prompt vs. roxo entregue) e corrigir o CSV. Sem isso, os 39 novos entram inconsistentes.
2. **Converter as 46 existentes para WebP 512.** Ganho imediato de ~65 MB, sem depender de ninguém.
3. **Gerar os 39 pendentes** no padrão corrigido.
4. **Renomear tudo por `id`** e ajustar o seeder para casar por id em vez de nome.
5. **Importar os dados da `free-exercise-db`** para expandir catálogo e preencher `description` com instruções de fonte pública.
6. **Segundo frame dos 20 exercícios mais usados** para virar animação.
7. **Lottie das micro-animações**, começando por conclusão de treino e conquista.
8. **Kit de white-label** como checklist no onboarding da academia.

---

## 8. Onde ficam os arquivos

```
api/assets/exercises/          PNG master 1024×1024 (fonte)
api/assets/exercises_webp/     WebP 512×512 (distribuição) — a criar
api/assets/exercise_generation.csv   prompts + status (corrigir status)
app/assets/exercises/          SVG de modalidade (fallback)
app/assets/branding/           marca IronLog padrão
app/assets/animations/         Lottie JSON — a criar
app/assets/logos/              logos por academia (white-label)
```

Em produção as imagens vão para o MinIO via `app/services/storage.py`; `api/assets/` é a fonte versionada que alimenta o seeder.
