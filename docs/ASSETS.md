# IronLog — Especificação de Assets Visuais

> Inventário verificado do que existe, do que falta, e como pedir. Levantado em 2026-08-23 lendo `api/assets/`, `app/assets/`, `api/app/core/seed_data.py` e o banco após o seed.

---

## 1. Resposta rápida: usar biblioteca pública do GitHub?

**Sim para os dados. Não para as imagens.** Os dois casos são diferentes e a resposta não é a mesma.

### Dados — vale muito a pena

A [`free-exercise-db`](https://github.com/yuhonas/free-exercise-db) está sob **Unlicense (domínio público)**, tem **800+ exercícios** e traz por exercício: nome, músculos primários e secundários, equipamento, nível, mecânica (composto/isolado), categoria e **instruções passo a passo em array**.

Domínio público importa aqui: o IronLog é SaaS comercial com white-label revendido para academias. Licenças CC-BY-SA (que é o caso do [everkinetic/opentraining-exercises](https://github.com/chaosbastler/opentraining-exercises)) exigem atribuição e propagam share-alike para derivados — atrito real num produto que academias revendem com a marca delas. A [wger](https://github.com/wger-project/wger) tem código AGPL-3.0, o que é pior ainda se algum código for aproveitado; os dados dela são CC, mas variam por item.

O catálogo atual tem **85 exercícios**. A biblioteca levaria isso para a casa das centenas sem custo nem risco jurídico, e preencheria o campo `description`, que hoje é gerado sem fonte.

### Imagens — não misturar

Comparei as duas de fato, lado a lado:

| | IronLog hoje | free-exercise-db |
|---|---|---|
| Registro | Ilustração vetorial estilizada | Fotografia de modelo real |
| Enquadramento | Isométrico 3/4 | Foto frontal/lateral em academia |
| Fundo | Roxo escuro sólido | Academia real, parede vermelha, piso de madeira |
| Formato | PNG 1024×1024 quadrado | JPG 850×567 paisagem |
| Frames | 1 (posição única) | 2 (início e fim do movimento) |

Colocar foto de academia real ao lado das 46 ilustrações existentes quebra a identidade visual do app — e quebra pior ainda no white-label, onde a academia cliente espera um app que pareça dela. **Recomendo manter o estilo ilustrado e completar os 39 que faltam no mesmo padrão.**

Há uma exceção que vale considerar: se você expandir o catálogo para as centenas de exercícios da biblioteca, a cauda longa não vai ter ilustração tão cedo. Aí um caminho honesto é **ilustração para o catálogo curado, e nenhuma imagem (só o ícone de modalidade) para a cauda** — melhor um placeholder consistente do que uma foto destoante.

### O que copiar da biblioteca mesmo sem usar as imagens

A convenção de **dois frames por exercício** (`0.jpg` = posição inicial, `1.jpg` = posição final). É exatamente o que falta para ter animação: duas posições em loop já leem como movimento, e é o padrão que todo app de treino usa. Detalhes na seção 5.

---

## 2. Estado atual verificado

| Item | Situação |
|---|---|
| Exercícios no catálogo | 85 |
| Com ilustração real | **46** |
| Sem ilustração (usam ícone genérico de modalidade) | **39** |
| Ícones de modalidade | 6 SVG (`cardio`, `functional`, `hiit`, `mobility`, `recovery`, `strength`) |
| Animações | **0** |
| Assets de marca base | 2 SVG (`icon.svg`, `logo.svg`) |

### Problemas encontrados no pipeline atual

1. **Peso.** As 46 imagens somam **69 MB** — média de ~1,5 MB cada, em PNG 1024×1024. Para 85 exercícios daria ~128 MB. É inviável para app mobile e caro em banda. Ver seção 4 para o formato correto.
2. **O prompt pede 512×512, os arquivos saíram 1024×1024.** O `api/assets/exercise_generation.csv` especifica `512x512` em todos os 85 prompts, mas os PNGs entregues são 1024×1024.
3. **O CSV nunca foi atualizado.** Os 85 registros estão como `Pendente`, incluindo os 46 já gerados. Não dá para saber pelo arquivo o que falta — tive que cruzar com o disco.
4. **Divergência de cor de fundo.** Os prompts pedem `#0B1220` (navy). As imagens entregues têm fundo roxo escuro. Um dos dois está errado; decida qual é o correto antes de gerar os 39 restantes, senão a inconsistência aumenta.

---

## 3. Imagens de exercício a solicitar — 39 pendentes

Mesmo estilo das 46 existentes. Ordenadas por grupo muscular.

### Pernas — 14

| ID | Exercício | Grupo |
|---|---|---|
| `ex_squat_barbell` | Agachamento Livre | legs |
| `ex_front_squat` | Agachamento Frontal | legs |
| `ex_leg_press` | Leg Press 45° | legs |
| `ex_leg_extension` | Cadeira Extensora | legs |
| `ex_leg_curl_lying` | Mesa Flexora | legs |
| `ex_leg_curl_seated` | Cadeira Flexora | legs |
| `ex_stiff` | Stiff | legs |
| `ex_rdl` | RDL (Romanian Deadlift) | legs |
| `ex_lunge` | Afundo / Passada | legs |
| `ex_bulgarian_split` | Bulgarian Split Squat | legs |
| `ex_calf_raise_standing` | Panturrilha em Pé | legs |
| `ex_calf_raise_seated` | Panturrilha Sentado | legs |
| `ex_hack_squat` | Hack Squat | legs |
| `ex_sissy_squat` | Sissy Squat | legs |

### Ombros — 10

| ID | Exercício | Grupo |
|---|---|---|
| `ex_ohp_barbell` | Desenvolvimento Militar | shoulders |
| `ex_ohp_dumbbell` | Desenvolvimento com Halteres | shoulders |
| `ex_lateral_raise` | Elevação Lateral | shoulders |
| `ex_front_raise` | Elevação Frontal | shoulders |
| `ex_reverse_fly` | Crucifixo Inverso | shoulders |
| `ex_arnold_press` | Arnold Press | shoulders |
| `ex_usher` | Remada Alta | shoulders |
| `ex_face_pull` | Face Pull | shoulders |
| `ex_shoulder_press_machine` | Desenvolvimento Máquina | shoulders |
| `ex_landmine_press` | Landmine Press | shoulders |

### Tríceps — 10

| ID | Exercício | Grupo |
|---|---|---|
| `ex_triceps_pushdown` | Tríceps Pulley | triceps |
| `ex_rope_pushdown` | Tríceps Corda | triceps |
| `ex_skull_crusher` | Tríceps Testa | triceps |
| `ex_overhead_extension` | Tríceps Francês | triceps |
| `ex_close_grip_bench` | Supina Fechada | triceps |
| `ex_dips` | Mergulho / Paralelas | triceps |
| `ex_kickback` | Tríceps Coice | triceps |
| `ex_diamond_pushup` | Flexão Diamante | triceps |
| `ex_bench_dips` | Tríceps Banco | triceps |
| `ex_jm_press` | JM Press | triceps |

### Core / Mobilidade — 5

| ID | Exercício | Grupo |
|---|---|---|
| `ex_plank` | Prancha Frontal | core |
| `ex_side_plank` | Prancha Lateral | core |
| `ex_russian_twist` | Russian Twist | core |
| `ex_thoracic_rotation` | Rotação Torácica | core |
| `ex_worlds_greatest_stretch` | World's Greatest Stretch | core |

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
