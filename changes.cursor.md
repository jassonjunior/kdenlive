# changes.cursor.md — fork pessoal do Kdenlive

## 23/12/2026 — `/athion:flow-init` (fluxo Athion: BMAD + OpenSpec + CodeGraph)

Objetivo do fork (decisão do dono): **customização pessoal**, sem compromisso de upstream.

Feito:
- **OpenSpec 1.6.0**: `openspec init --tools claude` → `openspec/`; `config.yaml` trocado de `spec-driven`
  para **`spec-driven-tdd`**, com `context:` (stack C++17/Qt6/KF6/MLT, CMake, testes) e `rules:` do CodeGraph
  em proposal/design/tasks.
- **BMAD 6.12.4** (core + bmm + tea 1.27.2) em `_bmad/`, 39 skills em `.claude/skills/`. Idioma reposto
  para "Português do Brasil" em `_bmad/*/config.yaml` e `_bmad/config*.toml`.
  - ⚠️ O `bmad-method` global está na **7.2.1** (atualizado em 20/12), que instala outro layout (sem `_bmad/`,
    skills `bmod-*`) que o fluxo Athion não lê. Essa instalação foi desfeita. O `npx bmad-method@6.10.0` travou
    sem rede, então foi usada a 6.12.4 do cache do npx (`~/.npm/_npx/97b9fa5d63a0e2ff`).
  - Na 6.12.4 não existem `bmad-document-project`, `bmad-technical-research`, `bmad-create-story` e
    `bmad-quick-dev`. Os overrides do CodeGraph (`_bmad/custom/*.toml`, `[workflow] activation_steps_prepend`)
    foram gravados nas equivalentes que leem código: `bmad-architecture`, `bmad-deep-recon`, `bmad-build`,
    `bmad-build-auto`, `bmad-project-context`. Conferido pelo resolver: 1 entrada em cada uma.
- **CodeGraph 1.6.3**: `codegraph init` (1.317 arquivos, 26.030 nós, 73.437 arestas) e MCP local em `.mcp.json`.
- **Diagramas**: `.athion/diagramas/kdenlive_vs_1.drawio` (C1, C2, C3, C4 = `src/assets`, Sequência = renderizar
  o projeto) + `.modelo.json`. O `conferir` deu zero problema nas 5 abas.
- **Guarda do fluxo**: `.athion/flow.json` (`guarda: obrigatoria`).

Pendente / decisões do dono:
- Nada commitado. `.codegraph/` (92 MB) adicionado ao `.gitignore` (23/12, pedido do dono).
- Próximo passo: `/athion:flow-demand` para a primeira customização.

## 23/12/2026 — Planejamento do Motor Spark (BMAD `bmad-create-epics-and-stories`, etapa 1)

- Artefato: `_bmad-output/planning-artifacts/epics-motor-athion.md` (requisitos RF1–RF13, NFR1–NFR9; sem PRD,
  origem = levantamento técnico + Observatory + dev-docs).
- **AD1 decidida pelo dono: cliente do Spark em script Python** (o dono não trabalha em C++). RF10 ajustado.
- Levantados os pontos de entrada de IA no fluxo MLT/FFmpeg; o mais barato é o **Job de clipe personalizado**
  (`src/dialogs/clipjobmanager.cpp`, `src/jobs/customjobtask.cpp`): roda qualquer binário com `{source}`/`{output}`
  e adiciona o arquivo gerado ao Bin, sem C++.
- Etapa 1 aguardando o [C] do dono (e a decisão de escopo dos pontos de integração).
- Regra do dono: **o Kdenlive passa pelo Athion, nunca direto no Spark** (AD2). Kdenlive = satélite próprio
  `kdenlive` (AD3). Vozes do Polyvox são do satélite `polyvox` → usar no Kdenlive exige mudança no Athion (AD4).
  Artefato renomeado para `_bmad-output/planning-artifacts/epics-motor-athion.md`.

## 23/12/2026 — BMAD etapa 3: Épico 1 escrito
- `_bmad-output/planning-artifacts/epics-motor-athion.md`: Épico 1 (template Athion completo) + Story 1.1 (voz de sistema `preset-…` pelo Athion, job "Narração (Athion)", token `kdenlive` no Keychain) + Story 1.2 (vozes do Polyvox, lista atualizada por comando — depende da AD4).
- Achados registrados: Athion exige `politicas/kdenlive.yaml` antes do token (bloqueante R1); `athion-client` pede Python ≥ 3.12 (R2); lista de voz do clip job é estática (`customjobtask.cpp:74`).
- Pendente: revisão do dono → Épicos 2 e 3 → etapa 4 (validação final). Sem commit.

## 23/12/2026 — BMAD etapa 3: Épico 2 escrito
- Épico 2 + Stories 2.1 (motor Athion em Plugins, teste de conexão), 2.2 (legendas via `athiontosrt.py`, progresso `NN%|`), 2.3 (edição por texto via `athiontotext.py`, uma linha de trecho por frase → leitor C++ reaproveitado).
- Achado: 14 comparações `speechEngine == "whisper"` com `else` = Vosk (R4) — 2.1 troca por tratamento explícito dos 3 motores.
- Story 1.1 ganhou RN8: registrar o perfil `kdenlive` com as habilidades (`narrate`, depois `transcribe`).
- Pendente: revisão → Épico 3 → etapa 4.

## 23/12/2026 — BMAD etapa 3: Épico 3 escrito
- Épico 3 + Stories 3.1 (traduzir ao gerar legendas, demanda `traducao`, lotes JSON numerados com conferência 1:1) e 3.2 (traduzir camada existente na tela Gerenciar legendas → camada nova, desfazer único).
- Requisitos novos FR18 (traduzir camada) e FR19 (sem resultado parcial) incluídos no inventário e no mapa.
- Demanda paralela do Athion ganha: demanda `traducao` no perfil `kdenlive`.
- Etapa 3 completa (3 épicos, 7 histórias). Próximo: etapa 4 (validação final). Sem commit.

## 23/12/2026 — BMAD etapa 4: validação final
- Cobertura: FR1–FR19 todos com história; NFR1–NFR9 distribuídos.
- Corrigido na validação: comandos provisórios `<comando…>` da 1.1/1.2 viraram `gravar_token.py` e `atualizar_vozes.py`; Story 1.1 ganhou RN9 (gravar o token sem eco) e um critério de aceite.
- Sem dependência para frente; churn de arquivos (speechdialog.cpp em 2.1/2.2/3.1) justificado.
- status: draft até o dono escolher [C].

## 23/12/2026 — BMAD concluído e vinculado ao WB
- `epics-motor-athion.md`: `status: final`, `stepsCompleted: [1, 2, 3, 4]`.
- Projeto novo "Kdenlive" no quadro Projetos Dashboard: opção adicionada ao campo Projeto dos 7 tipos (ids opt-0..17 preservados, Kdenlive = opt-18) e ao mapa `PROJETOS` de `athion-skills/skills/athionspec/assets/board/quadro_wb.py` (alteração não commitada no athion-skills, junto da "Video Project" que já estava pendente).
- Cards: Iniciativa #2798; Epic 1 #2799 (1.1 #2800, 1.2 #2801); Epic 2 #2802 (2.1 #2803, 2.2 #2804, 2.3 #2805); Epic 3 #2806 (3.1 #2807, 3.2 #2808).
- Próximo: /athion:flow-test-design; demanda paralela no Athion. Sem commit.

## 23/12/2026 — Demanda no Athion (flow-demand), investigação
- Athion já tem o precedente da política (change arquivada `2026-12-12-o-omnia-tem-politica-no-athion`: só `politicas/omnia.yaml` + teste).
- O perfil é do PRÓPRIO satélite (o satélite registra `demandas.<nome>.modelo`; o Athion só valida) → a demanda `traducao` e as habilidades NÃO exigem mudança no Athion; ficam no perfil do Kdenlive (Story 1.1 RN8). FR12 precisa de ajuste de redação: o modelo vem do perfil do Kdenlive.
- A posse das vozes foi decisão do dono (change `2026-10-10-o-v2-da-dono-as-vozes`, spec viva `vozes-do-satelite`: "só o token do dono lista e fala") → compartilhar exige delta MODIFIED.
- O Hermes usa vozes do Polyvox pelo V1 (`/v1/audio/speech`, sem conferência de dono) e entra como consumidor do conjunto `sistema-voz` no Spark (`athion/v2/hermes_voz.py`). Sem isso, a voz do `kdenlive` roda no Mac (`dono_do_pedido.py`).
- Decisão do fluxo: BMAD (Arquiteto + QA com decisão em aberto). Épico novo proposto na iniciativa `docs/bmalph/planning-artifacts/iniciativa-agente-no-satelite.md` (Épico 8).
- Decisão do dono (23/12/2026): a permissão das vozes fica na política do Kdenlive (`vozes_de: [polyvox]`).
- Criado no Athion: `docs/bmalph/planning-artifacts/iniciativa-agente-no-satelite.md` · Épico 8 (WB #2809) com Story 8.1 política (#2810) e Story 8.2 vozes concedidas (#2811). Vínculo de volta gravado nas Stories 1.1 e 1.2 do Kdenlive; FR12 reescrito (o modelo vem do perfil do Kdenlive).
- Próximo no Athion: /athion:flow-test-design (Épico 8) → /athion:flow-create. Sem commit em nenhum dos repositórios.

## 23/12/2026 — Test design do Épico 8 (Athion)
- `../WB-Athion/Athion/_bmad-output/test-artifacts/test-design-epic-agente-no-satelite-8.md` (+ checkpoint `test-design-progress-epic-agente-no-satelite-8.md`): 19 cenários (P0 10 · P1 7 · P2 2), 2 riscos altos (SEC-A vazamento da concessão; SEC-B o DELETE herdar a concessão porque `conferir_voz` serve remoção e narração — `vozes.py:48`).
- Cenários levados às Stories 8.1 e 8.2 em `docs/bmalph/planning-artifacts/iniciativa-agente-no-satelite.md`.
- Achados: schema `v2_vozes.schema.json` com `additionalProperties: false` (o `dono` precisa entrar); 3 asserts fixos de `max: "2.10"`; o Polyvox tolera campo a mais; o Kinogen não tem política no repo (testes usam diretório próprio).
- Próximo: /athion:flow-create do Épico 8.

## 23/12/2026 — flow-create do Épico 8 (Athion)
- Change `../WB-Athion/Athion/openspec/changes/o-kdenlive-usa-o-athion-pelo-v2` (schema bmad-story): explore, proposal, specs (MODIFIED em `perfil-de-satelite`, `vozes-do-satelite`, `habilidades-do-satelite`), design (D1 `vozes_de` na política com checagem cruzada; D2 conferência de uso ≠ conferência de posse — só a listagem e o `narrate` aceitam a concessão, DELETE e `speak` não; D3 sem bump do contrato, 2.11 reservada pela `o-observatory-treina-no-spark`; D4 o áudio é de quem pede), tasks (20: grupo 1 = Story 8.1, grupo 2 = Story 8.2, grupo 3 = Quality Gate). `openspec validate` OK.
- Planejamento e test design alinhados à D3 (RN7, NFR8.2, TECH-B, 8.2-CONT-002); `Change do OpenSpec` preenchido no Épico 8 e nas Stories 8.1/8.2.
- Board WB: Epic 8, Story 8.1 e 8.2 → Pronto; 15 Tarefas criadas sob as histórias.
- `.athion/trabalho-atual.json` do Athion agora aponta para esta change (antes: `o-observatory-segue-com-o-athion-fora`, 0/37 tasks, desde 13/12).
- Próximo: /athion:flow-apply no Athion. Sem commit.

## 23/12/2026 — Épico 8 do Athion entregue (flow-create-and-develop, modo autônomo)
- Change `o-kdenlive-usa-o-athion-pelo-v2` implementada, verificada e arquivada (`../WB-Athion/Athion/openspec/changes/archive/2026-12-23-o-kdenlive-usa-o-athion-pelo-v2`).
- Athion agora tem: `politicas/kdenlive.yaml` (`somente_local: true`, `vozes_de: [polyvox]`); `GET /v2/vozes` com o campo `dono` e as vozes concedidas; `narrate` com voz do Polyvox; DELETE e `speak` só do dono. Contrato segue 2.0–2.10.
- PR https://github.com/jassonjunior/WB-Athion/pull/389 (branch `feat/o-kdenlive-usa-o-athion-pelo-v2`, 4 commits). Merge com o dono (mexe em autorização). Depois do merge: reiniciar o gateway (`com.athion.gateway`, roda do próprio repo WB-Athion/Athion), que lê as políticas só no boot.
- Destrava no Kdenlive: Stories 1.1 (token/perfil) e 1.2 (vozes do Polyvox) de `_bmad-output/planning-artifacts/epics-motor-athion.md`. Para listar, o script do Kdenlive deve usar o campo `dono` para separar as vozes.

## 24/12/2026 — Story 1.1 (WB #2800): o Kdenlive narra pelo Athion — change `o-kdenlive-narra-pelo-athion`

Modo autônomo (`/athion:flow-create-and-develop Story 1.1 do Kdenlive`). Decisões do dono D1–D4 (venv próprio ≥ 3.12;
gateway `127.0.0.1:8010`; prova pelo script + instalador, editor depois; o dono grava o token).

- Test design: `_bmad-output/test-artifacts/test-design-epic-1-story-1.1.md`; cenários na Story 1.1.
- Change: `openspec/changes/o-kdenlive-narra-pelo-athion/` (schema `spec-driven-tdd`, válida).
- **D5 (nova):** o `CustomJobTask::start` perde o valor do `{param1}` do tipo "file" (`src/jobs/customjobtask.cpp:101-108`,
  falta um `else`): a voz vai no `{param1}` (lista) e o texto no `{param2}` (arquivo); o job chama
  `narrar.py {source} {output} {param2} {param1}`. Corrigir o C++ é melhoria à parte.
- Código em `data/scripts/athion/`: `cliente.py` (gateway, cofre Keychain por ctypes, narrate + artefatos), `narrar.py`
  (junção WAV por `indice`, saída atômica), `gravar_token.py` (getpass), `instalar_job.py` (venv por `uv`, edição do `.rc`
  linha a linha com backup), `perfil_athion.json`, `requirements.txt`, `tests/` (47 testes, cobertura 98%/97% branch).
  `data/scripts/CMakeLists.txt` instala `athion/` sem os testes; `REUSE.toml` anota os `.json`.
- Rodar os testes: `cd data/scripts/athion && uv run --python ">=3.12" --with pytest --with pytest-cov --with
  ../../../../WB-Athion/Athion/packages/athion-client python -m pytest tests`.
- **Parado antes do smoke (2.5):** falta o dono instalar o job e gravar o token; depois o smoke contra a 8010, o verify,
  o archive, o commit e o PR.

### 24/12/2026 (cont.) — smoke, ajuste para o Spark e entrega

- O primeiro smoke mostrou dois problemas: (1) a tag `athion-client-v0.4.1` não tem o V2 → **D6**: o instalador usa o
  checkout local do WB-Athion e confere `import athion.client.v2`; (2) a voz `preset-*` roda sempre no Mac (oMLX), que o
  dono não usa → **D7** (dono: "puxar a 1.2"): a lista do job são as vozes do Polyvox (`GET /v2/vozes`); **D8** (dono:
  "a mesma receita do Polyvox"): antes de narrar, `POST /v2/spark/receitas/omnivoice/subir` (o kdenlive entrou como
  consumidor da `omnivoice-observatory`) e só narra com ela `no_ar`; o perfil declara a demanda no `spark`.
- Smoke real, pela linha exata do `.rc` instalado: fernando, thanos-2, esdras e polly → WAV de 5–7 s, com o oMLX fora
  do ar (o áudio veio do Spark). 65 testes, cobertura 99%.
- Change arquivada: `openspec/changes/archive/2026-12-24-o-kdenlive-narra-pelo-athion/`; spec viva
  `openspec/specs/narracao-pelo-athion/spec.md`. Epic 1 concluído (1.1 e 1.2).
- Pendente manual do dono: 1.1-MAN-001 (ver o WAV no Bin com o Kdenlive instalado). Melhoria sugerida: o `{param1}`
  "file" do `CustomJobTask`.

### 24/12/2026 — Epic 2: legendas e edição por texto pelo Athion (`o-kdenlive-transcreve-pelo-athion`)

Modo autônomo (`/athion:flow-create-and-develop Epic 2 do Kdenlive`). Decisões: D10 (Kdenlive compilado pelo KDE Craft
em `~/CraftRoot`), D11 (idioma em ISO 639-1), D12 (endereço padrão 8010), D13 (`speechEngine` vazio = Vosk, o valor que
a tela gravava; desconhecido = Whisper), D14 (`transcribe` com `model: "mlx_whisper"`, o backend que o Athion manda ao
Spark; `null` caía no provider sintético).

- Build: `/private/tmp/.../scratchpad/build.sh` (Craft, `CMAKE_IGNORE_PREFIX_PATH=/usr/local`, e um `-I` só com o
  `Imath` do Craft na frente do Imath 3.2 do Homebrew). Build em `~/CraftRoot/build-kdenlive-fork`.
- ctest precisa de `CRAFT_ROOT=<raiz com lib/mlt -> ~/CraftRoot/plugins/mlt e share/mlt>` e do link
  `build/tests/dataset`; 38 de 42 verdes; `effectstest`, `filetest`, `mixtest`, `titlertest` falham igual no master.
- C++: `SpeechToTextEngine::fromSetting/toSetting` (`definitions.*`), `createSpeechToText`
  (`pythoninterfaces/speechtotextfactory.*`), `SpeechToTextAthion` (venv `athion-venv`, sem recriar o venv, um modelo,
  idiomas ISO), `athionAddress`/`athionLanguage` no kcfg; `SpeechDialog`, `TextBasedEdit` (WAV pelo melt com a zona,
  leitura no fim, aviso "corte por frase") e Plugins (botão Athion, página com o endereço e "Testar conexão").
- Python: `transcrever.py`, `athiontosrt.py`, `athiontotext.py`, `testar_conexao.py`; 106 testes, 97% de cobertura.
- Smoke: `kdenlive --version` ok; `.srt` real do Spark; NFR4 = 10 min de áudio em 12 s.
- Pendências do dono: rodar de novo `python3 data/scripts/athion/instalar_job.py` (o `athion-venv` real precisa do
  `pip3` e do `srt`); conferir as telas (2.1-MAN-*, 2.2-MAN-001, 2.3-MAN-001). Melhoria sugerida no Athion: o
  `transcribe` com `model` nulo usa `ATHION_AUDIO_PROVIDER` e ignora o `athion.yaml` (cai no sintético).
