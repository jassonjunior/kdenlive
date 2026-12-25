---
status: final
stepsCompleted: [1, 2, 3, 4]
inputDocuments:
  - "levantamento técnico (conversa de 23/12/2026): src/pythoninterfaces/, src/dialogs/speechdialog.cpp, src/dialogs/textbasededit.cpp, src/dialogs/settings/pluginssettings.cpp, src/dialogs/clipjobmanager.cpp, src/jobs/, src/kdenlivesettings.kcfg, src/definitions.h"
  - "inventário do DGX Spark (MCP observatory, 23/12/2026): receita vllm-whisper-large-v3-turbo, providers e modelos baixados"
  - "Polyvox como satélite do Athion: ../WB-Athion/Polyvox/engine/polyvox_engine/athion_v2.py, ../WB-Athion/Polyvox/config.yaml"
  - "Athion V2: ../WB-Athion/Athion/athion/v2/vozes.py, athion/v2/tokens.py, athion/v2/admin.py, athion/packs/audio/voices.py, politicas/"
  - dev-docs/architecture.md
  - dev-docs/mlt-intro.md
card_no_wb: "#2798 · 01a2a4a9-87b8-71f5-a8a0-f260d6643d1a"
---

# kdenlive — Quebra em épicos: Motor Athion

> **Iniciativa:** IA do Spark no Kdenlive — o Kdenlive usa os modelos do DGX Spark (o servidor de modelos do dono)
> **sempre pelo Athion**, como satélite dele, no lugar dos modelos que hoje rodam no próprio Mac.
>
> | Campo | Valor |
> |---|---|
> | Projeto | fork pessoal do Kdenlive (`github.com/jassonjunior/kdenlive`), sem compromisso de upstream |
> | Iniciativa no BusinessMap | não se aplica (projeto pessoal) |
> | Card no WB | #2798 · `01a2a4a9-87b8-71f5-a8a0-f260d6643d1a` (quadro `01a12cdf-b9ab-7390-9179-f02984fc5eac`, Projetos Dashboard) |

## Overview

Este documento quebra em épicos e histórias o trabalho de criar o **motor Athion** no Kdenlive: o Kdenlive vira um
satélite do Athion e pede a ele voz, transcrição e texto; o Athion decide onde cada pedido roda (Spark ou Mac).

**Regra do dono (23/12/2026): o Kdenlive não vai direto no Spark.** Todo pedido de IA passa pelo Athion, como o
Polyvox já faz.

**Origem dos requisitos — não há PRD.** Os requisitos vêm de um levantamento técnico (o código do Kdenlive, do
Polyvox e do Athion lido nesta data, com `arquivo:linha`), do inventário do Spark e da documentação de
desenvolvimento do upstream (`dev-docs/`). As decisões que um PRD teria fechado estão registradas como **AD**
(seção "Additional Requirements"), com quem decidiu e quando.

## Requirements Inventory

### Functional Requirements

**Narração com as vozes do Polyvox, como job de clipe personalizado** (ordem decidida pelo dono, 23/12/2026: vem
primeiro; não exige C++)

- FR14: Um job de clipe personalizado "Narração (Athion)", cadastrado em "Configure Clip Jobs…", gera um arquivo
  de áudio a partir de um texto, narrado pelo Athion com uma voz criada ou clonada no Polyvox, e o arquivo entra no
  Bin.
- FR15: O texto vem de um arquivo (`{param1}`, tipo "file") e a voz é escolhida numa lista (`{param2}`, tipo
  "list") com as vozes do Polyvox que o Athion libera para o Kdenlive.
- FR16: Com o Athion fora do ar, sem token, texto vazio ou voz que o Kdenlive não pode usar, o script termina com
  erro, não deixa arquivo de saída, e a mensagem legível aparece no log do job no Bin.
- FR17: O mesmo módulo Python cliente do Athion serve à narração, à transcrição e ao texto (LLM) — as histórias
  seguintes o reaproveitam.

**Motor de transcrição**

- FR1: Configurações › Plugins oferece um terceiro motor de reconhecimento de fala, **Athion**, ao lado de Vosk e
  Whisper; o motor escolhido vale para legendas e para a edição por texto.
- FR2: Com o motor Athion, a geração automática de legendas transcreve o áudio da zona escolhida pela habilidade de
  transcrição do Athion e insere o resultado como legendas na timeline, como os motores locais fazem hoje.
- FR3: Com o motor Athion, a edição por texto transcreve o clipe pelo Athion e mostra o texto ligado ao tempo de cada
  trecho, de modo que apagar texto continue cortando o vídeo.
- FR4: Com o motor Athion, o idioma de origem continua escolhível.
- FR5: A transcrição pelo Athion mostra progresso e pode ser cancelada pelo usuário.

**Configuração e conexão**

- FR6: O usuário configura o endereço do Athion (padrão `http://127.0.0.1:8010`, o gateway — D12).
- FR7: O token do satélite `kdenlive`, gerado no Observatório do Athion, fica no Keychain do macOS; nunca em
  arquivo de configuração em texto.
- FR8: Um botão "Testar conexão" informa se o Athion responde, se o token vale e qual faixa de contrato ele anuncia.
- FR9: Com o Athion fora do ar, sem token ou com contrato antigo, a ação falha com a mensagem do estado (como o
  Polyvox mostra), sem travar o editor, e indica os motores locais como alternativa.
- FR10: O motor Athion funciona sem instalar torch nem modelos no computador do usuário (usa só o Python do venv do
  Kdenlive, com dependências leves — decisão AD1).

**Tradução de legendas**

- FR11: O usuário traduz as legendas geradas para outro idioma por um LLM, pedido ao Athion, como alternativa à
  tradução Seamless local.
- FR12: O modelo do LLM é o que o perfil do satélite `kdenlive` declara (arquivo do Kdenlive, registrado no
  Athion pelo cliente); o pedido de tradução leva só a demanda `traducao`, nunca o modelo. (Redação ajustada em
  23/12/2026: o perfil é do satélite, o Athion só o valida — `../WB-Athion/Athion/athion/v2/perfil.py:50-108`.)
- FR13: A tradução preserva o tempo de cada legenda: uma legenda traduzida para cada legenda de origem.
- FR18: Uma camada de legendas que já está no projeto pode ser traduzida para uma camada nova, sem alterar a
  original (incluído na etapa 3, 23/12/2026).
- FR19: Se a tradução não mantiver uma legenda para cada legenda de origem, ou o Athion falhar, nada parcial entra no
  projeto e a mensagem diz o porquê (incluído na etapa 3, 23/12/2026).

### NonFunctional Requirements

- NFR1 (segurança): o token nunca aparece em log, em mensagem de erro, no `kdenliverc` nem na linha de comando de um
  processo (o Polyvox lê o Keychain pelo Security.framework pelo mesmo motivo — `athion_v2.py:1-10`).
- NFR2 (destino dos dados): áudio e texto só vão ao Athion configurado; o Kdenlive **nunca** chama o Spark nem
  serviço de terceiros diretamente. Onde cada pedido roda é decisão do Athion.
- NFR3 (responsividade): a interface não congela enquanto o Athion processa.
- NFR4 (desempenho): tempo para transcrever 10 minutos de áudio — `UNKNOWN`, medir pelo Athion antes de fixar a
  meta (referência do Polyvox, 30/11/2026: Whisper do Spark em 0,37 s por fala, `config.yaml`).
- NFR5 (resiliência): tempo limite por pedido — `UNKNOWN`; Athion fora do ar, recusa (`voz-de-outro-satelite`,
  `token-invalido`), tempo esgotado e resposta inválida viram mensagem legível, nunca travamento nem legenda vazia
  silenciosa.
- NFR6 (compatibilidade): os motores Vosk e Whisper locais e os projetos existentes continuam funcionando sem
  mudança de comportamento.
- NFR7 (manutenção do fork): código novo isolado (scripts próprios em `data/scripts/athion/`, poucos pontos de toque
  em C++), seguindo `.clang-format`, `.clang-tidy` e o cabeçalho SPDX/REUSE.
- NFR8 (testes): o cliente Python do Athion tem testes `pytest` contra um Athion falso, cobrindo sucesso, Athion
  fora do ar, recusa, resposta inválida e cancelamento; os toques em C++ mantêm os testes Catch2 de `tests/` verdes.
- NFR9 (precisão de tempo) — **confirmado**: o Whisper do Spark, pelo Athion, não devolve tempo por palavra
  (`../WB-Athion/Polyvox/config.yaml`, comentário da Melhoria ASR1: "legenda e cortes vão por frase até a Melhoria
  NM2 do Athion (WB #1794)"). A edição por texto corta por frase, e a interface diz isso ao usuário.

### Additional Requirements

**Verificado no código do Kdenlive**

- Os motores de fala são subclasses de `SpeechToText`, que herda de `AbstractPythonInterface`
  (`src/pythoninterfaces/speechtotext.h`); a interface é centrada em script: `subtitleScript()`/`speechScript()`
  devolvem o caminho de um `.py` (`speechtotext.h:23-24`) que quem chama roda com o Python do venv
  (`src/dialogs/speechdialog.cpp:396-417`, `src/dialogs/textbasededit.cpp:1198`).
- Contrato de saída dos scripts: progresso no stdout no formato `NN%| texto`; resultado em `.srt` ao lado do áudio
  (`data/scripts/whisper/whispertosrt.py`).
- O motor é a string `KdenliveSettings::speechEngine()` (`src/kdenlivesettings.kcfg:1677`); enum `EngineType` em
  `src/definitions.h:208`. Pontos que instanciam ou comparam o motor: `src/dialogs/speechdialog.cpp:56-62` e `:384`,
  `src/dialogs/textbasededit.cpp:939-959` e `:1194`, `src/dialogs/settings/pluginssettings.cpp:60-61`, `:113-129`,
  `:764`, `:934-941`; o sinal `pCore->speechEngineChanged()` avisa a troca.
- Job de clipe personalizado: menu "Configure Clip Jobs…" (`src/mainwindow.cpp:2759`); executável + parâmetros com
  `{source}`, `{output}`, `{param1}`, `{param2}` (`src/dialogs/clipjobmanager.cpp:44`); tipos de parâmetro `list`,
  `file` e `frame` (`clipjobmanager.cpp:367-368`); um processo por clipe selecionado
  (`src/jobs/customjobtask.cpp:42`, `:298`); a saída entra no Bin (`:321`). Limites: progresso só para saída de
  `ffmpeg` (`:172`, `:341`); arquivo vazio conta como falha (`:308`).

**Verificado no Polyvox e no Athion**

- O Polyvox é satélite do Athion V2: token no Keychain (serviço `com.polyvox.athion`), lido pelo Security.framework
  (`../WB-Athion/Polyvox/engine/polyvox_engine/athion_v2.py:1-23`, `:89`); perfil com demandas de texto e as
  habilidades `transcribe` e `narrate` (`polyvox_engine/ia/perfil_athion_2_5.json`); cliente Python
  `athion.client.v2`.
- Narrar = pedir a habilidade `narrate` com `voice_id` e `text`; o Athion devolve eventos `audio` com artefatos que
  o satélite lê e libera (`athion_v2.py:487-552`). Listar vozes = `GET /v2/vozes` (contrato 2.8,
  `athion_v2.py:663-680`).
- **Cada voz tem um satélite dono; só o token dele lista e usa a voz** — a recusa é `voz-de-outro-satelite`
  (`../WB-Athion/Athion/athion/v2/vozes.py:21-28`; listagem `WHERE dono = ?` em
  `athion/packs/audio/voices.py:126-132`). Não existe compartilhamento de voz entre satélites hoje.
- Token por satélite, gerado pelo Observatório (`athion/v2/tokens.py`, rotas `/v2/admin/*` em `athion/v2/admin.py`);
  cada satélite tem política em `../WB-Athion/Athion/politicas/` (hoje: hermes, monetaria, omnia, polyvox).

**Decisões**

- AD1 — **cliente em script Python — DECIDIDA (dono, 23/12/2026).** O dono não trabalha em C++: o cliente é um
  script Python fino (sem torch) no contrato dos scripts atuais; o C++ fica nos pontos de toque mínimos. Descartada:
  cliente C++ com `QNetworkAccessManager`.
- AD2 — **o Kdenlive passa pelo Athion, nunca direto no Spark — DECIDIDA (dono, 23/12/2026).** O contrato é o
  Athion V2 (cliente `athion.client.v2`), não a API do vLLM. Descartada: chamar o vLLM/OmniVoice do Spark direto.
- AD3 — **o Kdenlive é um satélite próprio do Athion (`kdenlive`)**, com token e política próprios, como o Polyvox —
  segue a regra "token por satélite" do Athion (AD-5 de `athion/v2/tokens.py`). Descartada: o Kdenlive usar o token
  do Polyvox (apareceria como Polyvox, pediria acesso ao item de outro app no Keychain, quebraria na rotação).
- AD4 — **usar as vozes do Polyvox no Kdenlive exige mudança no Athion** (dependência externa): hoje uma voz só
  serve ao satélite dono. O Athion precisa de uma regra para o satélite `kdenlive` usar (listar e narrar, sem
  apagar) as vozes do `polyvox`. É uma demanda no projeto Athion, não neste fork.

### UX Design Requirements

Não se aplica: não há documento de UX. As decisões de experiência (onde o motor é escolhido, o teste de conexão,
as mensagens de Athion fora do ar e de corte por frase) estão em FR1, FR8, FR9 e NFR9 e serão detalhadas nos
critérios de aceite das histórias.

### FR Coverage Map

- FR14, FR15, FR16, FR17: Epic 1 — narração com as vozes do Polyvox (job de clipe personalizado)
- FR1, FR2, FR3, FR4, FR5: Epic 2 — motor de transcrição Athion
- FR6, FR7, FR8, FR9, FR10: Epic 2 — configuração e conexão com o Athion (o token e o cliente nascem no Epic 1;
  a tela de Plugins e o teste de conexão, no Epic 2)
- FR11, FR12, FR13, FR18, FR19: Epic 3 — tradução de legendas por LLM

## Epic List

Ordem decidida pelo dono (23/12/2026). Opção (a) da etapa 2: a mudança do Athion que libera as vozes do Polyvox
(AD4) corre em paralelo, como demanda no projeto Athion; o Epic 1 começa pelo que não depende dela.

### Epic 1: Narração com as vozes do Polyvox
O usuário seleciona um clipe no Bin, roda o job "Narração (Athion)" com um arquivo de texto e escolhe uma voz do
Polyvox; o áudio narrado pelo Athion entra no Bin, pronto para a timeline. Sem C++. Aqui nascem o satélite
`kdenlive` no Athion, o token no Keychain e o cliente Python que os épicos seguintes reaproveitam.
**FRs covered:** FR14, FR15, FR16, FR17
**Depende de:** AD4 (demanda no Athion) só para a voz do Polyvox; o resto começa hoje.

### Epic 2: Legendas e edição por texto pelo Athion
O usuário escolhe o motor Athion em Configurações › Plugins; legendas automáticas e edição por texto passam a
transcrever pelo Athion, sem torch nem modelos no Mac, com teste de conexão e mensagem clara quando o Athion não
responde. O corte da edição por texto é por frase (NFR9).
**FRs covered:** FR1, FR2, FR3, FR4, FR5, FR6, FR7, FR8, FR9, FR10

#### Decisões do agente 🤖

- **D10 — montar o KDE Craft em ~/CraftRoot e compilar o Kdenlive antes da 2.1; o épico só fecha com build e ctest verdes** (24/12/2026)
  - Alternativas descartadas: montar o Craft antes; só o Python agora (C++ numa change futura); C++ sem compilar
  - Motivo: resposta do dono (24/12/2026): único caminho que fecha o épico; o R4 (else esquecido) só se prova compilando
  - Caminho de volta: `comando: rm -rf ~/CraftRoot`
- **D12 — o endereço padrão do motor Athion é http://127.0.0.1:8010 (não 8000), como o cliente da 1.1** (24/12/2026)
  - Alternativas descartadas: 8010 do gateway; 8000 do texto original
  - Motivo: D2 do dono (usar o que os outros satélites usam = gateway 8010); o RF6/RN3 com 8000 contradizia a 1.1
  - Caminho de volta: `git checkout 7dacfa5c8f -- _bmad-output/planning-artifacts/epics-motor-athion.md`
- **D15 — merge com o dono: o PR #2 fica aberto** (24/12/2026)
  - Alternativas descartadas: merge pelo agente; merge com o dono
  - Motivo: as telas (2.1-MAN-*, 2.2-MAN-001, 2.3-MAN-001) só o dono confere, o athion-venv real precisa do instalar_job.py de novo, e a change lê o token do Keychain (credencial): na dúvida, do dono
  - Caminho de volta: `comando: gh pr close 2 --repo jassonjunior/kdenlive`

### Epic 3: Tradução de legendas por LLM, pelo Athion
O usuário traduz as legendas geradas para outro idioma por um LLM pedido ao Athion, como alternativa ao Seamless
local; cada legenda mantém o seu tempo.
**FRs covered:** FR11, FR12, FR13, FR18, FR19

**Fora desta iniciativa por ora (próximos):** corte por LLM a partir da transcrição e marcadores por IA de visão —
ambos dependem do Epic 2.

---

## Epic 1: Narração com as vozes do Polyvox

### Descrição 📝

Este épico entrega a narração de texto dentro do Kdenlive com as vozes que o dono cria e clona no Polyvox. O usuário
seleciona um clipe no Bin, roda o job "Narração (Athion)", aponta um arquivo de texto e escolhe a voz; um script
Python pede a narração ao Athion e o áudio gerado entra no Bin como um clipe novo, pronto para a timeline. Nada do
editor em C++ muda: o caminho usa o job de clipe personalizado que o Kdenlive já tem.

Para quem edita, a narração deixa de ser um trabalho fora do editor (gerar no Polyvox, exportar, importar) e passa a
ser um passo dentro do projeto, com a mesma voz que o dono já usa. Para o resto da iniciativa, este épico cria a base:
o satélite `kdenlive` no Athion, o token no Keychain e o cliente Python que a transcrição e a tradução reaproveitam.

### Contexto 🗺️

**Verificado:**

- O Kdenlive não tem narração nem TTS: nenhuma ocorrência de `tts`, `text to speech`, `openai` ou `/v1/` em `src/` e
  `data/scripts/` (busca de 23/12/2026).
- O job de clipe personalizado roda qualquer executável sobre o clipe selecionado, troca `{source}`, `{output}`,
  `{param1}` e `{param2}` (`src/jobs/customjobtask.cpp:244-265`), e adiciona a saída ao Bin
  (`src/jobs/customjobtask.cpp:321`). A definição dos jobs fica em `clipjobsettings.rc`, lido em cascata do diretório
  de dados (`src/dialogs/clipjobmanager.cpp:315-335`, `KConfig::CascadeConfig`), com grupos `Ids`, `Binary`,
  `Parameters`, `Output`, `Param1Type`, `Param2Type`, `Param2List` etc. A lista de um parâmetro `list` é texto fixo
  separado por dois espaços (`src/jobs/customjobtask.cpp:74`) — não é preenchida em tempo de execução.
- Limites do job: progresso só para saída de `ffmpeg` (`customjobtask.cpp:172`, `:341`); arquivo de saída vazio
  conta como falha e é apagado (`:308`).
- As vozes do Polyvox moram no Athion, cada uma com o satélite dono `polyvox`; só o token do dono lista e usa a voz
  (`../WB-Athion/Athion/athion/v2/vozes.py:21-28`). Vozes de sistema (`preset-<ref>`) não passam por essa conferência
  (`../WB-Athion/Athion/athion/v2/habilidades.py:441-442`).
- A narração pelo V2 é a habilidade `narrate` com `voice_id` e `text`; o Athion devolve um evento `audio` por pedaço
  do texto (`../WB-Athion/Polyvox/engine/polyvox_engine/athion_v2.py:525-552`).
- Satélite sem política em `../WB-Athion/Athion/politicas/` não recebe token nem registra perfil
  (`../WB-Athion/Athion/athion/v2/politica.py:1-5`); o token é gerado pelo Observatório ou por
  `python -m athion.v2 token gerar` (`athion/v2/__main__.py:51-52`).
- O cliente `athion-client` exige Python ≥ 3.12 e depende só de `httpx` e `websockets`
  (`../WB-Athion/Athion/packages/athion-client/pyproject.toml`); o Polyvox o instala pela tag
  `athion-client-v0.4.1`.

**Inferido (a conferir na primeira história):**

- Que o Python do venv do Kdenlive nesta máquina é ≥ 3.12 — não verificado; se não for, o cliente não instala.
- Que a voz no Spark acha a "instância do satélite" também para o `kdenlive` (`habilidades.py:460`, comentário
  "Story 1.7") — pode exigir configuração no Athion para o satélite novo.

### Propósito 🎯

Levar as vozes do Polyvox para dentro do Kdenlive pelo Athion, sem C++, para que narrar um vídeo seja um passo do
projeto e não uma ida e volta entre dois apps — e, no caminho, provar o trajeto Kdenlive → Athion → Spark que a
transcrição e a tradução vão usar.

### Análise de complexidade ⚖️

| Pergunta | Resposta |
|---|---|
| Histórias geradas | 2 |
| Critério de quebra | por recurso: a narração com voz de sistema (não depende do Athion mudar) e a escolha de uma voz do Polyvox (depende da AD4) |
| Considerou virar história? | sim — descartado: as duas partes têm dependências externas diferentes e critérios de aceite independentes |
| História mais pesada | 1.1 (cria o satélite, o token, o cliente e o job) |

### Escopo 📦

| **Está dentro** | **Está fora** |
|---|---|
| Script cliente do Athion em Python (token no Keychain, `narrate`, juntar os pedaços num WAV) | Criar ou clonar vozes no Kdenlive — continua no Polyvox, por decisão do dono (23/12/2026) |
| Job "Narração (Athion)" instalado em `clipjobsettings.rc` | Narração lida da legenda ou da timeline — fica para um próximo épico, se pedido |
| Lista das vozes do Polyvox no job, atualizada por comando | Tela própria de narração em C++ — não será feita (AD1) |
| Mensagens de erro legíveis no log do job | Política `kdenlive` e compartilhamento de vozes no Athion — vão para a demanda do Athion (AD4) |

### Requisitos funcionais 👍

**Narração**
- RF14: o job "Narração (Athion)" gera um WAV a partir de um texto, narrado pelo Athion, e o arquivo entra no Bin.
- RF15: o texto vem de um arquivo (`{param1}`, "file"); a voz vem de uma lista (`{param2}`, "list") com as vozes do
  Polyvox que o Athion libera para o Kdenlive.

**Falhas**
- RF16: Athion fora do ar, sem token, texto vazio ou voz não liberada → o script sai com código de erro, sem arquivo
  de saída, e a mensagem aparece no log do job.

**Base reaproveitável**
- RF17: o cliente Python do Athion é um módulo único usado por narração, transcrição e texto.

### Requisitos não funcionais 🖊️

- NFR1: o token nunca vai para log, mensagem, `clipjobsettings.rc` ou argumento de processo.
- NFR2: o script só fala com o Athion configurado; nunca com o Spark direto (AD2).
- NFR5: tempo limite por narração — `UNKNOWN` (medir na 1.1).
- NFR8: `pytest` do cliente contra um Athion falso (sucesso, fora do ar, recusa, resposta inválida).

### Critérios para Data Analytics 🎯

Não se aplica: fork pessoal de um usuário só, sem telemetria. O que se observa é o log do job no Bin e os traços do
próprio Athion (o Athion já registra cada pedido por satélite).

### Indicadores de sucesso 📈

- O dono narra um texto com uma voz do Polyvox sem sair do Kdenlive.
- Nos traços do Athion, os pedidos aparecem como satélite `kdenlive`, não `polyvox`.

### Contexto técnico compartilhado 🔧

| Item | Conteúdo |
|---|---|
| Arquivos e símbolos | `src/jobs/customjobtask.cpp` (`CustomJobTask::start`, `run`), `src/dialogs/clipjobmanager.cpp` (`getJobParameters`), `clipjobsettings.rc` |
| Código novo | `data/scripts/athion/` (cliente, `narrar.py`, instalador do job), testes em `data/scripts/athion/tests/` |
| Endpoints | Athion V2 em `http://127.0.0.1:8000`: habilidade `narrate`, `GET /v2/vozes`, artefatos |
| Padrões do projeto | SPDX/REUSE no cabeçalho de todo arquivo novo; scripts em `data/scripts/<tema>/` como os do Whisper |
| O que **não** mudar | `customjobtask.cpp` e `clipjobmanager.cpp` (o épico não toca C++); os jobs que o usuário já cadastrou em `clipjobsettings.rc` |
| Ferramentas | `pytest` para o cliente; o Kdenlive compilado pelo `dev-docs/build.md` só para o teste de ponta a ponta |

### Riscos e bloqueantes 🛑

| ID | Risco | Score | Mitigação | Resolve-se em |
|---|---|---|---|---|
| R1 | Athion sem política `kdenlive` → sem token, nada funciona | 9 | demanda no Athion (política + token) antes da 1.1 | demanda do Athion, antes da 1.1 |
| R2 | Python do venv do Kdenlive < 3.12 → `athion-client` não instala | 6 | conferir na 1.1; se faltar, venv próprio do script | 1.1 |
| R3 | Compartilhamento de vozes (AD4) atrasar | 4 | a 1.1 entrega com voz de sistema; a 1.2 espera a AD4 | 1.2 |

**Bloqueante:** R1. O épico não entra em execução sem a política `kdenlive` no Athion.

### Histórias 📋

1. **1.1 Narrar um texto com uma voz de sistema pelo Athion** — cria o satélite do lado do Kdenlive (token no
   Keychain), o cliente Python e o job; destrava a 1.2 e o Épico 2.
2. **1.2 Narrar com uma voz do Polyvox** — lista e usa as vozes do Polyvox no job; fecha o propósito do épico.

### Dependências e sequenciamento 🔗

- **Depende de:** demanda no projeto Athion — (1) política `politicas/kdenlive.yaml` e token do satélite (bloqueia a
  1.1); (2) regra para o `kdenlive` usar as vozes do `polyvox` (bloqueia só a 1.2) — aberta como
  `../WB-Athion/Athion/docs/bmalph/planning-artifacts/iniciativa-agente-no-satelite.md` · Épico 8 (WB #2809: 8.1 #2810,
  8.2 #2811).
- **Destrava:** Épico 2 (o cliente e o token) e Épico 3.
- **Estimativa:** UNKNOWN em dias corridos — depende da demanda do Athion; o trabalho no fork cabe em 30 dias.

### Rastreabilidade 🧭

| Campo | Valor |
|---|---|
| Iniciativa | IA do Spark no Kdenlive (cabeçalho deste documento) |
| Épico no BusinessMap | não criado (só sob pedido) |
| Origem | levantamento técnico de 23/12/2026; RF14–RF17 deste documento |
| Documentos de apoio | `dev-docs/architecture.md`; `../WB-Athion/Polyvox/docs/api-contracts-engine.md` |
| Change do OpenSpec | 1.1 e 1.2: `o-kdenlive-narra-pelo-athion` — ✅ arquivada em 2026-12-24 (`openspec/changes/archive/2026-12-24-o-kdenlive-narra-pelo-athion/`) — a 1.2 entrou na change da 1.1 (D7) |
| Situação | ✅ concluído em 2026-12-24 |
| Card no WB | #2799 · `01a2a4a9-8b02-7726-a0e0-a4357189af1e` (quadro `01a12cdf-b9ab-7390-9179-f02984fc5eac`, Projetos Dashboard) |

### Story 1.1: Narrar um texto com uma voz de sistema pelo Athion

As a editor de vídeo do fork,
I want rodar o job "Narração (Athion)" num clipe e receber no Bin o áudio narrado com uma voz de sistema do Athion,
So that eu narre um roteiro sem sair do Kdenlive e o trajeto Kdenlive → Athion fique provado.

#### Contexto 🗺️

O Kdenlive não narra texto. O job de clipe personalizado já roda qualquer executável e põe a saída no Bin
(`src/jobs/customjobtask.cpp:298`, `:321`), e o Athion já narra com vozes de sistema (`preset-<ref>`) sem exigir dono
da voz (`../WB-Athion/Athion/athion/v2/habilidades.py:441-442`). Falta o Kdenlive ser um satélite do Athion, com
token, e um script que peça a narração e devolva um arquivo.

> **Ajuste de 24/12/2026 (D6–D8, smoke):** a voz de sistema (`preset-*`) roda sempre no Mac (oMLX) e o dono não usa o
> oMLX — a lista passa a ter as vozes do Polyvox (a 1.2 entrou nesta change) e a narração roda na receita `omnivoice` do
> Spark, a mesma do Polyvox. O `athion-client` vem do checkout local do WB-Athion (a tag é anterior ao V2).

#### Regras de negócio 📋

- RN1: o script lê o token do satélite `kdenlive` do Keychain do macOS (serviço `org.kdenlive.athion`, conta `token`)
  pelo Security.framework; nunca por argumento, variável de ambiente persistida ou arquivo em texto.
- RN2: o script só chama o gateway do Athion desta máquina, `http://127.0.0.1:8010` (o LaunchAgent `com.athion.gateway`,
  o mesmo endereço que a Monetária usa em `monetaria_engine/conexao_athion.py:29`); nunca o Spark. Decisão do dono
  (24/12/2026): "usar o que os outros satélites usam".
- RN3: o texto vem do arquivo do `{param2}` (tipo "file"; a voz vai no `{param1}`, tipo "list" — D5 de 24/12/2026: o
  `{param1}` do tipo "file" perde o valor em `src/jobs/customjobtask.cpp:101-108`); arquivo vazio ou só com espaços → erro "o arquivo de texto está vazio",
  sem chamar o Athion.
- RN4: os pedaços de áudio que o Athion devolve são juntados na ordem do `indice` num único WAV gravado em
  `{output}`; os artefatos lidos são liberados no Athion.
- RN5: sem token → erro "o Kdenlive ainda não tem o token do Athion — gere no Observatório e grave com
  `python3 data/scripts/athion/gravar_token.py`"; Athion fora do ar → "o Athion não respondeu em <endereço>"; recusa → a mensagem com o
  código da recusa. Em todos os casos o script sai com código ≠ 0 e não deixa `{output}`.
- RN6: um comando instala o job "Narração (Athion)" em `clipjobsettings.rc` do usuário sem apagar nem alterar os
  jobs já cadastrados; rodar de novo não duplica.
- RN7: o token não aparece em nenhuma saída do script (stdout, stderr, exceção).
- RN9: `gravar_token.py` lê o token colado pelo dono sem eco no terminal (`getpass`) e o grava no Keychain
  (serviço `org.kdenlive.athion`, conta `token`), substituindo o anterior; nunca o recebe por argumento.
- RN10: o script roda num venv próprio com Python ≥ 3.12 (`~/Library/Application Support/kdenlive/athion-venv`,
  criado com `uv` pelo instalador, com o `athion-client` pela tag); o job aponta para o `python` desse venv. O venv do
  Kdenlive (Python 3.9, Whisper/Vosk/SAM) não é tocado. Decisão do dono (24/12/2026), resolve o R2.
- RN8: antes do primeiro pedido, o cliente registra o perfil do satélite `kdenlive` no Athion (`registrar_perfil`)
  declarando as habilidades que usa (`narrate`; `transcribe` entra no Épico 2) — sem isso o Athion recusa a habilidade.

#### Critérios de aceite ✅

**Given** o Athion no ar com a política `kdenlive` e o token gravado no Keychain
**When** o editor roda "Narração (Athion)" num clipe do Bin com um arquivo de texto de um parágrafo e a voz de sistema
**Then** um WAV com a narração do texto inteiro aparece no Bin
**And** os traços do Athion mostram o pedido como satélite `kdenlive`

**Given** o Keychain sem o token do `kdenlive`
**When** o editor roda o job
**Then** nenhum arquivo é criado no Bin
**And** o log do job diz como gerar e gravar o token

**Given** um token gerado no Observatório para o `kdenlive`
**When** o dono roda `gravar_token.py` e cola o token
**Then** o token fica no Keychain
**And** não aparece no terminal, no histórico do shell nem em arquivo

**Given** o Athion fora do ar
**When** o editor roda o job
**Then** o job termina com erro em menos do tempo limite configurado
**And** o log do job diz que o Athion não respondeu, com o endereço

**Given** um arquivo de texto vazio
**When** o editor roda o job
**Then** o job falha sem chamar o Athion e o log diz que o arquivo está vazio

**Given** o editor já tem outros jobs em `clipjobsettings.rc`
**When** ele roda o comando de instalação duas vezes
**Then** existe um só job "Narração (Athion)" e os outros jobs continuam iguais

#### Cenários de teste 🧪

Do `_bmad-output/test-artifacts/test-design-epic-1-story-1.1.md` (24/12/2026). Só o que os critérios não dizem:

| ID | Cenário | Nível | Prio | Risco |
|---|---|---|---|---|
| 1.1-UNIT-002 | pedaços fora de ordem → WAV na ordem do `indice`; formato divergente → erro sem `{output}` | Unit | P0 | TECH-1 |
| 1.1-UNIT-004 | token-sentinela fora de stdout, stderr e exceção (também na recusa e no erro de transporte) | Unit | P0 | SEC-1 (6) |
| 1.1-UNIT-005 | endereço fixo `http://127.0.0.1:8010` | Unit | P1 | — |
| 1.1-INT-001 | argumentos do job, Athion falso: perfil `kdenlive` registrado, cada artefato lido e liberado | Integração | P0 | — |
| 1.1-INT-003/004 | recusa com código; `erro` no meio → nada parcial | Integração | P1 | — |
| 1.1-INT-006 | instalador 2× numa cópia do `.rc`: os outros jobs iguais byte a byte, backup antes | Integração | P0 | DATA-1 (6) |
| 1.1-INT-007 | `gravar_token.py` recusa token por argumento | Integração | P1 | SEC-1 |
| 1.1-INT-008 | venv ≥ 3.12 criado pelo instalador; o job aponta para ele | Integração | P2 | TECH-2 |
| 1.1-E2E-001 | smoke contra o gateway real com cada voz de sistema da lista | E2E | P2 | OPS-2 |
| 1.1-MAN-001 | "aparece no Bin" no Kdenlive instalado (dono, D3) | Manual | — | — |

#### Onde mexer 🔧

| Item | Conteúdo |
|---|---|
| Arquivos | novos (venv próprio, RN10): `data/scripts/athion/cliente.py`, `data/scripts/athion/narrar.py`, `data/scripts/athion/instalar_job.py`, `data/scripts/athion/gravar_token.py`, `data/scripts/athion/requirements.txt`, `data/scripts/athion/tests/`; `data/scripts/CMakeLists.txt` para instalar a pasta |
| Símbolos | `CustomJobTask::run` (só leitura: o contrato de `{source}`/`{output}`/`{param1}`/`{param2}`) |
| Endpoints | Athion V2: habilidade `narrate` (`voice_id`, `text`), leitura e liberação de artefato |
| Componentes disponíveis | `athion-client` (`athion.client.v2.pedir_habilidade`, `ler_artefato`, `liberar_artefato`); o leitor do Keychain do Polyvox como molde (`../WB-Athion/Polyvox/engine/polyvox_engine/athion_v2.py:89`) |
| **O que não mexer** | qualquer `.cpp`/`.h`; os jobs existentes do usuário; o venv dos plugins Whisper/Vosk/SAM |
| Build | `pytest data/scripts/athion/tests`; `cmake --build` se o `CMakeLists.txt` mudar |

#### Dependências 🔗

- **Depende de:** nada neste documento.
- **Pré-requisito externo (✅ entregue em 24/12/2026):** política `kdenlive` no Athion — `../WB-Athion/Athion/docs/bmalph/planning-artifacts/iniciativa-agente-no-satelite.md`, épico 8, história 8.1 (WB #2810), PR WB-Athion #389.
- **Bloqueia:** 1.2; Épico 2.
- **Decisões do dono (24/12/2026):** venv próprio ≥ 3.12 (RN10, resolve o R2); gateway `127.0.0.1:8010` (RN2); prova pelo script com os argumentos do job + instalador numa cópia do `clipjobsettings.rc` — o "aparece no Bin" fica como smoke manual do dono quando o Kdenlive estiver instalado (ele não está nesta máquina); o dono gera o token no Observatório e o grava com `gravar_token.py` antes do smoke real.

#### Decisões do agente 🤖

- **D1 — venv próprio ≥3.12 em ~/Library/Application Support/kdenlive/athion-venv (uv + athion-client pela tag)** (24/12/2026)
  - Alternativas descartadas: venv próprio; stdlib no 3.9; recriar o venv do Kdenlive
  - Motivo: resposta do dono
  - Caminho de volta: `git checkout 42d8b540be -- _bmad-output/planning-artifacts/epics-motor-athion.md`
- **D2 — gateway http://127.0.0.1:8010, como os outros satélites (Monetária)** (24/12/2026)
  - Alternativas descartadas: 8010; 8000 do athion-client
  - Motivo: resposta do dono: usar o que os outros satélites usam
  - Caminho de volta: `git checkout 42d8b540be -- _bmad-output/planning-artifacts/epics-motor-athion.md`
- **D3 — prova pelo script com os argumentos do job + instalador numa cópia do clipjobsettings.rc; 'aparece no Bin' é smoke manual do dono** (24/12/2026)
  - Alternativas descartadas: script + instalador; instalar o Kdenlive; compilar o fork
  - Motivo: resposta do dono (o Kdenlive não está instalado)
  - Caminho de volta: `git checkout 42d8b540be -- _bmad-output/planning-artifacts/epics-motor-athion.md`
- **D4 — o dono gera e grava o token com gravar_token.py; o agente para antes do smoke real** (24/12/2026)
  - Alternativas descartadas: dono grava; smoke só com Athion falso
  - Motivo: resposta do dono
  - Caminho de volta: `git checkout 42d8b540be -- _bmad-output/planning-artifacts/epics-motor-athion.md`
- **D5 — Voz no {param1} (list) e texto no {param2} (file): o job chama narrar.py {source} {output} {param2} {param1}** (24/12/2026)
  - Alternativas descartadas: texto no {param1} file como planejado (o CustomJobTask perde o valor: customjobtask.cpp:101-108 sobrescreve o file com o texto da lista oculta, vazio); corrigir o C++ (fora do escopo: 'sem C++'); trocar os parâmetros
  - Motivo: bug do Kdenlive no {param1} do tipo file; o {param2} file é lido certo (customjobtask.cpp:113-118); sem mexer em C++
  - Caminho de volta: `git checkout 42d8b540be -- _bmad-output/planning-artifacts/epics-motor-athion.md openspec/changes/o-kdenlive-narra-pelo-athion`
- **D6 — O instalador instala o athion-client do checkout local (../WB-Athion/Athion/packages/athion-client), não da tag** (24/12/2026)
  - Alternativas descartadas: tag athion-client-v0.4.1 (não tem o V2); fixar um commit do main por git+ssh; checkout local como a Monetária
  - Motivo: a única tag é anterior ao V2; a Monetária usa o checkout local (pyproject: path ../../Athion/packages/athion-client); o dono pediu 'o que os outros satélites usam'
  - Caminho de volta: `comando: python3 data/scripts/athion/instalar_job.py --athion-client <requisito>`
- **D7 — A lista do job tem as vozes do Polyvox (GET /v2/vozes com o token do kdenlive); a Story 1.2 entra nesta change; sem vozes preset** (24/12/2026)
  - Alternativas descartadas: vozes desenhadas (instruct); puxar a 1.2; preset no Spark
  - Motivo: resposta do dono (24/12): 'Puxar a 1.2 para agora' — o preset vai sempre ao Mac (RN4 da 1.7 do Athion), e o dono não quer o oMLX
  - Caminho de volta: `git checkout 42d8b540be -- _bmad-output/planning-artifacts/epics-motor-athion.md openspec/changes/o-kdenlive-narra-pelo-athion data/scripts`
- **D8 — Antes de narrar, o kdenlive entra na receita omnivoice do Spark pelo Athion (POST /v2/spark/receitas/omnivoice/subir, como o Polyvox) e só narra com ela no_ar; senão falha (não vai ao Mac). O perfil troca a demanda de omlx para spark** (24/12/2026)
  - Alternativas descartadas: o dono adiciona à mão; o job pede ao Athion; sem reserva no Mac mexendo no Athion
  - Motivo: resposta do dono: 'faça o kdenlive usar a mesma receita do polyvox' e 'não vamos usar o omlx'
  - Caminho de volta: `git checkout 42d8b540be -- _bmad-output/planning-artifacts/epics-motor-athion.md openspec/changes/o-kdenlive-narra-pelo-athion data/scripts`
- **D9 — merge com o dono** (24/12/2026)
  - Alternativas descartadas: merge pelo agente; merge com o dono
  - Motivo: a mudança mexe em credencial (token no Keychain) e grava na configuração do usuário (clipjobsettings.rc) — critério da fase Entregar
  - Caminho de volta: `comando: gh pr close 1 --repo jassonjunior/kdenlive`

#### Rastreabilidade 🧭

| Campo | Valor |
|---|---|
| Épico | Epic 1 — Narração com as vozes do Polyvox |
| Requisitos | RF14 (voz de sistema), RF16, RF17; NFR1, NFR2, NFR5, NFR8 |
| Risco | R1 (pressupõe resolvido), R2 (resolve) |
| Change do OpenSpec | `o-kdenlive-narra-pelo-athion` — ✅ arquivada em 2026-12-24 (`openspec/changes/archive/2026-12-24-o-kdenlive-narra-pelo-athion/`) |
| Card no board | `_bmad-output/planning-artifacts/epics-motor-athion.md · Epic 1 · Story 1.1` |
| Card no WB | #2800 · `01a2a4a9-8e3b-751a-bc71-bf42c174dc81` (quadro `01a12cdf-b9ab-7390-9179-f02984fc5eac`, Projetos Dashboard) |

### Story 1.2: Narrar com uma voz do Polyvox

As a editor de vídeo do fork que cria e clona vozes no Polyvox,
I want escolher, no job "Narração (Athion)", uma das minhas vozes do Polyvox,
So that a narração no Kdenlive saia com a mesma voz que eu uso no Polyvox, sem recriá-la.

#### Contexto 🗺️

Depois da 1.1, o job narra só com voz de sistema. As vozes do Polyvox têm dono `polyvox` no Athion e hoje são
recusadas para outro satélite (`voz-de-outro-satelite`, `../WB-Athion/Athion/athion/v2/vozes.py:21-28`). Com a regra
de compartilhamento da AD4 no Athion, o `kdenlive` passa a listar e usar essas vozes. A lista do parâmetro do job é
texto fixo em `clipjobsettings.rc` (`src/jobs/customjobtask.cpp:74`), então ela precisa ser atualizada por comando.

> **Ajuste de 24/12/2026 (D7 e D8 da 1.1, resposta do dono):** a 1.2 entrou na change da 1.1. Não há voz de sistema
> (o preset roda no Mac/oMLX, que o dono não usa): a lista é só das vozes do Polyvox, com o id da voz (ids já são
> legíveis, ex.: `fernando`, `thanos-2`; RN2 e RN3 viram o próprio id). O comando de atualizar a lista é o
> `instalar_job.py` (roda de novo). Antes de narrar, o Kdenlive entra na receita de voz `omnivoice` do Spark, a mesma do
> Polyvox; sem ela no ar, o job falha (não vai ao Mac).

#### Regras de negócio 📋

- RN1: um comando lê as vozes que o Athion libera para o `kdenlive` e grava os nomes no `Param1List` do job (D5 da 1.1)
  "Narração (Athion)", na ordem que o Athion devolve; o primeiro item é sempre a voz de sistema da 1.1.
- RN2: o job recebe o nome da voz e o script resolve o nome para o `voice_id` no Athion no momento da narração.
- RN3: nomes repetidos entre vozes → o item da lista leva um sufixo que os distingue (ex.: a data de criação).
- RN4: voz que sumiu do Athion depois da última atualização → erro "a voz '<nome>' não existe mais no Athion —
  atualize a lista com `python3 data/scripts/athion/atualizar_vozes.py`", sem arquivo de saída.
- RN5: o Kdenlive só lista e narra; nunca cria, altera ou apaga voz (criar e clonar continuam no Polyvox).
- RN6: atualizar a lista não mexe nos outros campos do job nem nos outros jobs.

#### Critérios de aceite ✅

**Given** o Athion com a regra de compartilhamento e duas vozes do Polyvox
**When** o editor roda o comando de atualizar vozes
**Then** a lista do job mostra a voz de sistema e as duas vozes do Polyvox

**Given** a lista atualizada
**When** o editor roda o job escolhendo uma voz do Polyvox
**Then** o WAV no Bin é narrado com essa voz

**Given** uma voz apagada no Polyvox depois da atualização
**When** o editor roda o job com ela
**Then** o job falha sem arquivo e o log manda atualizar a lista

**Given** o Athion ainda sem a regra de compartilhamento
**When** o editor roda o comando de atualizar vozes
**Then** a lista fica só com a voz de sistema
**And** o comando avisa que o Athion ainda não libera as vozes do Polyvox para o Kdenlive

#### Cenários de teste 🧪

A preencher pelo `/athion:flow-test-design`.

#### Onde mexer 🔧

| Item | Conteúdo |
|---|---|
| Arquivos | `data/scripts/athion/cliente.py` (listar vozes), `data/scripts/athion/narrar.py` (nome → id), novo `data/scripts/athion/atualizar_vozes.py`, testes em `data/scripts/athion/tests/` |
| Símbolos | o grupo `Param1List` de `clipjobsettings.rc` (formato: itens separados por dois espaços) |
| Endpoints | `GET /v2/vozes` com o contrato que a demanda do Athion definir para vozes compartilhadas |
| Componentes disponíveis | o cliente da 1.1; `VozesV2.listar` do Polyvox como molde (`../WB-Athion/Polyvox/engine/polyvox_engine/athion_v2.py:663-680`) |
| **O que não mexer** | C++; as vozes no Athion (só leitura) |
| Build | `pytest data/scripts/athion/tests` |

#### Dependências 🔗

- **Depende de:** 1.1.
- **Pré-requisito externo (✅ entregue em 24/12/2026):** a regra de compartilhamento de vozes no Athion (AD4) — `../WB-Athion/Athion/docs/bmalph/planning-artifacts/iniciativa-agente-no-satelite.md`, épico 8, história 8.2 (WB #2811), PR WB-Athion #389.
- **Bloqueia:** nada.
- **Decidido no Athion:** `GET /v2/vozes` devolve as vozes próprias e as concedidas por `vozes_de`, cada uma com `dono`; o `narrate` aceita a voz concedida (change `o-kdenlive-usa-o-athion-pelo-v2`, arquivada em 2026-12-23).

#### Rastreabilidade 🧭

| Campo | Valor |
|---|---|
| Épico | Epic 1 — Narração com as vozes do Polyvox |
| Requisitos | RF14 (voz do Polyvox), RF15; NFR2, NFR8 |
| Risco | R3 |
| Change do OpenSpec | `o-kdenlive-narra-pelo-athion` — ✅ arquivada em 2026-12-24 (`openspec/changes/archive/2026-12-24-o-kdenlive-narra-pelo-athion/`) — junto com a 1.1 (D7) |
| Card no board | `_bmad-output/planning-artifacts/epics-motor-athion.md · Epic 1 · Story 1.2` |
| Card no WB | #2801 · `01a2a4a9-91a7-76fc-8230-8a48c8d3eec3` (quadro `01a12cdf-b9ab-7390-9179-f02984fc5eac`, Projetos Dashboard) |

---

## Epic 2: Legendas e edição por texto pelo Athion

### Descrição 📝

Este épico põe o Athion como terceiro motor de reconhecimento de fala do Kdenlive, ao lado de Vosk e Whisper. Com
ele escolhido em Configurações › Plugins, a geração automática de legendas e a edição por texto mandam o áudio ao
Athion — que transcreve com o Whisper do Spark — em vez de rodar um modelo no Mac. O usuário não instala torch nem
baixa modelo: precisa só do endereço do Athion e do token do satélite `kdenlive`, e um botão "Testar conexão" diz se
está tudo certo.

Para quem edita, a transcrição fica mais rápida e não pesa a máquina enquanto o projeto está aberto. A diferença
visível é na edição por texto: o Athion devolve o tempo de cada frase, não de cada palavra, então o corte pelo texto
é por frase (NFR9). A tela avisa isso.

Ao contrário do Épico 1, aqui **há C++**: o Kdenlive só conhece os motores `whisper` e `vosk`, e a escolha do motor
está espalhada pelas telas. O C++ fica restrito aos pontos de escolha do motor; todo o trabalho com o Athion fica nos
scripts Python, que imitam a saída dos scripts do Whisper para reaproveitar os leitores que já existem.

### Contexto 🗺️

**Verificado:**

- O motor é uma string em `speechEngine` (`src/kdenlivesettings.kcfg:1677-1680`, padrão `whisper`) e um enum
  `EngineNone, EngineVosk, EngineWhisper` (`src/definitions.h:208`).
- A escolha é feita comparando com `"whisper"` e caindo no Vosk no `else`: `src/dialogs/speechdialog.cpp:56`, `:149`,
  `:384`; `src/dialogs/textbasededit.cpp:679`, `:743`, `:753`, `:938`, `:1078`, `:1195`, `:1257`, `:1313`, `:1355`;
  `src/dialogs/settings/pluginssettings.cpp:125`, `:934`, `:940`. Um terceiro valor cai no ramo do Vosk em todos eles.
- A tela de Plugins tem dois botões de motor num `QButtonGroup` e uma página por motor num `speech_stack`
  (`src/dialogs/settings/pluginssettings.cpp:113-131`; layout em `src/ui/configspeech_ui.ui`).
- Cada motor é uma subclasse de `SpeechToText` (`src/pythoninterfaces/speechtotext.h:16-31`), que herda de
  `AbstractPythonInterface` (venv, dependências). O Whisper declara `requirements-whisper.txt` como dependência
  (`src/pythoninterfaces/speechtotextwhisper.cpp:37-52`) — é isso que puxa o torch.
- **Legendas:** o diálogo roda o script com o áudio da zona e lê o progresso do texto `NN%|`
  (`src/dialogs/speechdialog.cpp:384-418`, leitor em `slotProcessWhisperProgress`); o resultado é o `.srt` em
  `m_tmpSrtPath` (`:304-306`), importado em `:454`. O cancelamento mata o processo (`:162`).
- **Edição por texto:** o script escreve no stdout uma linha `[início>fim]` por frase seguida de linhas
  `[início>fim]palavra` (`data/scripts/whisper/whispertotext.py:177-188`); o leitor
  `TextBasedEdit::slotProcessWhisperSpeech` (`src/dialogs/textbasededit.cpp:1364-1430`) liga cada trecho ao tempo.
  **Uma frase com um único "trecho" do tamanho da frase é aceita pelo leitor** — é assim que o corte por frase entra
  sem mudar o C++ do leitor.
- **Athion:** a transcrição é a habilidade `transcribe` (contrato 2.3): o áudio sobe como artefato `audio/wav`,
  o pedido leva `{audio_uri, model, language}`, chegam eventos `progresso` com `percentual` e, no `fim`, um artefato
  `verbose_json` com os segmentos (`../WB-Athion/Polyvox/engine/polyvox_engine/athion_v2.py:413-460`). O teste de
  conexão tem o `ler_faixa` do cliente (`../WB-Athion/Athion/packages/athion-client/athion/client/v2.py:144`).
- O Whisper do Spark pelo Athion não devolve tempo por palavra (`../WB-Athion/Polyvox/config.yaml`, comentário do
  ASR; melhoria NM2 no WB #1794).

**Inferido (a conferir na 2.1):**

- Que `AbstractPythonInterface` aceita uma subclasse sem dependências pesadas (só `httpx`/`websockets`) e reaproveita
  o venv sem pedir o torch.
- Que o idioma escolhido chega ao Whisper do Spark pelo campo `language` do pedido no formato que o Athion espera
  (nome ou código ISO) — o Whisper local usa o nome em inglês (`speechtotextwhisper.cpp:57-170`).

### Propósito 🎯

Transcrever no Kdenlive pelo Athion — legendas e edição por texto — sem instalar modelos nem torch no Mac, mantendo
Vosk e Whisper locais funcionando como hoje.

### Análise de complexidade ⚖️

| Pergunta | Resposta |
|---|---|
| Histórias geradas | 3 |
| Critério de quebra | por etapa da jornada: configurar o motor → legendas → edição por texto |
| Considerou virar história? | não — três telas diferentes, cada uma com critérios de aceite próprios |
| História mais pesada | 2.1 (C++ na tela de Plugins, a subclasse do motor e a revisão de todos os `else` do Vosk) |

### Escopo 📦

| **Está dentro** | **Está fora** |
|---|---|
| Motor "Athion" em Configurações › Plugins, com endereço e "Testar conexão" | Tempo por palavra — depende da NM2 no Athion (WB #1794) |
| Legendas automáticas pelo Athion, com idioma, progresso e cancelar | Tradução das legendas — é o Épico 3 |
| Edição por texto pelo Athion, com corte por frase | Remover o Vosk ou o Whisper locais — continuam como estão (NFR6) |
| Scripts `athiontosrt.py` e `athiontotext.py` com a mesma saída dos do Whisper | Mudar o leitor de legendas ou de edição por texto em C++ |
| Mensagens de falha legíveis (fora do ar, sem token, contrato antigo) | Gravar o token pela tela do Kdenlive — usa o comando do Épico 1 |

### Requisitos funcionais 👍

**Configuração**
- RF1: Configurações › Plugins oferece o motor **Athion** ao lado de Vosk e Whisper.
- RF6: o usuário configura o endereço do Athion (padrão `http://127.0.0.1:8010`, o gateway — D12).
- RF7: o token do `kdenlive` é lido do Keychain (gravado pelo comando do Épico 1); nunca aparece na tela.
- RF8: "Testar conexão" informa se o Athion responde, se o token vale e a faixa de contrato anunciada.
- RF10: o motor Athion não exige torch nem modelos locais.

**Transcrição**
- RF2: com o motor Athion, as legendas automáticas da zona escolhida são transcritas pelo Athion.
- RF3: com o motor Athion, a edição por texto transcreve o clipe pelo Athion e liga cada frase ao seu tempo.
- RF4: o idioma de origem continua escolhível (inclusive "detectar").
- RF5: a transcrição mostra progresso e pode ser cancelada.

**Falhas**
- RF9: Athion fora do ar, sem token ou com contrato abaixo de 2.3 → a ação falha com a mensagem do estado e aponta os
  motores locais como alternativa.

### Requisitos não funcionais 🖊️

- NFR1: o token nunca vai para log, `kdenliverc` ou argumento de processo.
- NFR2: o áudio só vai ao Athion configurado; nunca ao Spark direto (AD2).
- NFR3: a interface não congela enquanto o Athion transcreve (o trabalho roda num `QProcess`, como hoje).
- NFR4: tempo para transcrever 10 minutos de áudio — `UNKNOWN`; medir na 2.2.
- NFR6: projetos e configurações existentes com `whisper`/`vosk` abrem e funcionam igual.
- NFR7: C++ só nos pontos de escolha do motor; lógica do Athion só em `data/scripts/athion/`.
- NFR8: `pytest` dos scripts contra um Athion falso; `ctest` do Kdenlive verde.
- NFR9: corte por frase na edição por texto, avisado na tela.

### Critérios para Data Analytics 🎯

Não se aplica: fork pessoal sem telemetria. A observação fica nos traços do Athion (pedidos de `transcribe` do
satélite `kdenlive`) e no log do diálogo de legendas.

### Indicadores de sucesso 📈

- Legendas de um vídeo geradas pelo Athion sem torch instalado no venv do Kdenlive.
- Edição por texto com corte por frase funcionando num clipe real.
- Vosk e Whisper locais continuam passando nos mesmos fluxos depois da mudança.

### Contexto técnico compartilhado 🔧

| Item | Conteúdo |
|---|---|
| Arquivos e símbolos | `src/definitions.h` (`SpeechToTextEngine::EngineType`), `src/kdenlivesettings.kcfg` (`speechEngine`, novo `athionAddress`), `src/pythoninterfaces/speechtotext*.{h,cpp}`, `src/dialogs/settings/pluginssettings.cpp`, `src/ui/configspeech_ui.ui`, `src/dialogs/speechdialog.cpp`, `src/dialogs/textbasededit.cpp` |
| Código novo | `src/pythoninterfaces/speechtotextathion.{h,cpp}`; `data/scripts/athion/athiontosrt.py`, `athiontotext.py`, `testar_conexao.py` |
| Endpoints | Athion V2: `ler_faixa` (saúde/contrato), `enviar_artefato`, habilidade `transcribe`, `ler_artefato`, `liberar_artefato` |
| Padrões do projeto | `.clang-format`/`.clang-tidy`, SPDX/REUSE, `i18n()` em todo texto visível, nada de `qDebug` com o token |
| O que **não** mudar | os leitores `slotProcessWhisperProgress` e `slotProcessWhisperSpeech`; o comportamento dos motores Vosk e Whisper |
| Ferramentas | build do `dev-docs/build.md`; `ctest`; `pytest data/scripts/athion/tests` |

### Riscos e bloqueantes 🛑

| ID | Risco | Score | Mitigação | Resolve-se em |
|---|---|---|---|---|
| R4 | Um `else` esquecido manda o motor Athion para o caminho do Vosk | 6 | trocar cada comparação por um `switch` sobre o enum, e um teste que percorre os três motores | 2.1 |
| R5 | Sem tempo por palavra, a edição por texto corta só por frase | 4 | aceito (NFR9); aviso na tela; volta quando a NM2 sair | 2.3 |
| R6 | O venv do Kdenlive insiste em pedir as dependências do Whisper | 4 | a subclasse declara só o `requirements-athion.txt` | 2.1 |
| R7 | O perfil `kdenlive` sem a habilidade `transcribe` → recusa | 6 | o perfil registrado pelo cliente declara `transcribe` (demanda do Athion confere) | 2.2 |

**Bloqueante:** a Story 1.1 (cliente, token e perfil do `kdenlive`).

### Histórias 📋

1. **2.1 Escolher o motor Athion nas Configurações** — o motor existe, tem endereço e teste de conexão; destrava 2.2
   e 2.3.
2. **2.2 Gerar legendas pelo Athion** — legendas da zona pelo Athion, com idioma, progresso e cancelar.
3. **2.3 Editar por texto pelo Athion** — transcrição do clipe com corte por frase.

### Dependências e sequenciamento 🔗

- **Depende de:** Story 1.1 (cliente Python, token no Keychain, perfil do `kdenlive`); perfil com `transcribe` aceito
  pela política do Athion.
- **Destrava:** Épico 3 (a tradução usa as legendas geradas aqui).
- **Estimativa:** UNKNOWN — o build do Kdenlive na máquina ainda não foi feito; 2.2 e 2.3 podem correr em paralelo
  depois da 2.1.

### Rastreabilidade 🧭

| Campo | Valor |
|---|---|
| Iniciativa | IA do Spark no Kdenlive (cabeçalho deste documento) |
| Épico no BusinessMap | não criado (só sob pedido) |
| Origem | levantamento técnico de 23/12/2026; RF1–RF10 deste documento |
| Documentos de apoio | `dev-docs/architecture.md`; `../WB-Athion/Polyvox/engine/polyvox_engine/athion_v2.py` (o transcritor V2 como molde) |
| Change do OpenSpec | 2.1, 2.2 e 2.3: `o-kdenlive-transcreve-pelo-athion` — ✅ arquivada em 2026-12-24 (`openspec/changes/archive/2026-12-24-o-kdenlive-transcreve-pelo-athion/`) |
| Test design | `_bmad-output/test-artifacts/test-design-epic-2.md` |
| Situação | ✅ concluído em 2026-12-24 |
| Card no WB | #2802 · `01a2a4a9-94ee-72e8-8754-fea729d65c2d` (quadro `01a12cdf-b9ab-7390-9179-f02984fc5eac`, Projetos Dashboard) |

### Story 2.1: Escolher o motor Athion nas Configurações

As a editor de vídeo do fork,
I want escolher "Athion" como motor de reconhecimento de fala e testar a conexão na própria tela,
So that legendas e edição por texto passem a usar o Whisper do Spark sem eu instalar nada pesado no Mac.

#### Contexto 🗺️

A tela de Plugins tem só Vosk e Whisper (`src/dialogs/settings/pluginssettings.cpp:113-131`), e todo o código decide
o motor comparando com `"whisper"` e caindo no Vosk no `else` (14 pontos listados no Contexto do épico). Um terceiro
motor exige o valor novo, a página dele na tela e a revisão desses pontos para que nenhum caia no Vosk.

#### Regras de negócio 📋

- RN1: `speechEngine` aceita `athion` além de `whisper` e `vosk`; o enum ganha `EngineAthion`.
- RN2: todo ponto que escolhe o motor trata os três valores explicitamente; valor desconhecido cai no Whisper (o
  padrão do `kcfg`), nunca no Athion.
- RN3: a página do Athion mostra o endereço (`athionAddress`, padrão `http://127.0.0.1:8010` — D12) e o botão "Testar
  conexão"; não mostra campo de token.
- RN4: "Testar conexão" roda `testar_conexao.py` fora da thread da interface e mostra um de: "Athion ok — contrato
  X.Y a Z.W", "o Athion não respondeu em <endereço>", "o token do Kdenlive não foi aceito", "o Athion anuncia contrato
  abaixo de 2.3 — atualize o Athion", "o Kdenlive ainda não tem o token — veja o comando do Épico 1".
- RN5: o motor Athion declara só `requirements-athion.txt` (`httpx`, `websockets`, `athion-client`); escolher Athion
  não instala nem pede torch.
- RN6: trocar de motor emite `speechEngineChanged` como hoje, e a edição por texto refaz a lista de modelos/idiomas.

#### Critérios de aceite ✅

**Given** a tela Configurações › Plugins
**When** o editor marca "Athion"
**Then** a página do Athion aparece com o endereço e "Testar conexão"
**And** nenhuma dependência do Whisper é pedida

**Given** o Athion no ar e o token gravado
**When** o editor clica em "Testar conexão"
**Then** a tela mostra "Athion ok" com a faixa de contrato
**And** a interface continua respondendo durante o teste

**Given** o Athion fora do ar
**When** o editor clica em "Testar conexão"
**Then** a tela diz que o Athion não respondeu no endereço configurado

**Given** um `kdenliverc` antigo com `speechEngine=vosk`
**When** o Kdenlive abre depois da mudança
**Then** o motor continua Vosk e tudo funciona como antes

**Given** o motor Athion escolhido
**When** o editor abre as legendas automáticas ou a edição por texto
**Then** nenhuma das duas telas cai no caminho do Vosk

#### Cenários de teste 🧪

De `_bmad-output/test-artifacts/test-design-epic-2.md` (rastreio completo lá; cada um aponta a RN ou o critério de origem).

- **P0:** 2.1-UNIT-001 (`fromSetting` com os três valores e um desconhecido, que cai no Whisper); 2.1-UNIT-002 (`createSpeechToText` devolve a subclasse certa); 2.1-UNIT-003 (`athion-venv`, sem torch, idiomas em ISO); 2.1-INT-001 e 2.1-INT-002 (`testar_conexao.py` com o Athion no ar e fora do ar).
- **P1:** 2.1-UNIT-004 (endereço padrão 8010, D12); 2.1-INT-003 (sem token / token recusado, sem vazar); 2.1-INT-004 (contrato < 2.3); 2.1-MAN-001 e 2.1-MAN-002 (tela e `kdenliverc` antigo, no Kdenlive compilado).
- **Risco:** TECH-1/R4 (score 6), TECH-2/R6.

#### Onde mexer 🔧

| Item | Conteúdo |
|---|---|
| Arquivos | `src/definitions.h:208`; `src/kdenlivesettings.kcfg` (`speechEngine`, `athionAddress`); novo `src/pythoninterfaces/speechtotextathion.{h,cpp}` + `CMakeLists.txt`; `src/dialogs/settings/pluginssettings.cpp:113-131`, `:934-941`; `src/ui/configspeech_ui.ui`; `src/dialogs/speechdialog.cpp:56`, `:149`; `src/dialogs/textbasededit.cpp:679`, `:743-753`, `:938`; novos `data/scripts/athion/testar_conexao.py`, `requirements-athion.txt` |
| Símbolos | `SpeechToText` (subclasse nova), `PluginsSettings`, `TextBasedEdit::updateEngine`, `SpeechDialog::SpeechDialog` |
| Endpoints | `ler_faixa` do Athion |
| Componentes disponíveis | o cliente e o leitor do Keychain da 1.1 |
| **O que não mexer** | `SpeechToTextWhisper`, `SpeechToTextVosk`; os leitores de saída dos scripts |
| Build | `cmake --build`; `ctest`; `pytest data/scripts/athion/tests` |

#### Dependências 🔗

- **Depende de:** 1.1.
- **Bloqueia:** 2.2, 2.3.
- **Decisão pendente:** nenhuma.

#### Decisões do agente 🤖

- **D13 — speechEngine vazio vira Vosk (o valor que o Kdenlive grava hoje para o Vosk, pluginssettings.cpp:940-944); desconhecido segue Whisper; a tela passa a gravar 'vosk'** (24/12/2026)
  - Alternativas descartadas: vazio vira Whisper, como dizia a spec (quem usa Vosk passaria a Whisper sem aviso); vazio vira Vosk (compatível com o kdenliverc atual)
  - Motivo: a spec partiu de premissa errada: o applySettings grava QString() para o Vosk; o Migration Plan do design exige que o kdenliverc antigo continue igual
  - Caminho de volta: `git checkout 7dacfa5c8f -- src/definitions.cpp`

#### Rastreabilidade 🧭

| Campo | Valor |
|---|---|
| Épico | Epic 2 — Legendas e edição por texto pelo Athion |
| Requisitos | RF1, RF6, RF7, RF8, RF9 (teste de conexão), RF10; NFR1, NFR3, NFR6, NFR7 |
| Risco | R4, R6 |
| Change do OpenSpec | `o-kdenlive-transcreve-pelo-athion` — ✅ arquivada em 2026-12-24 (`openspec/changes/archive/2026-12-24-o-kdenlive-transcreve-pelo-athion/`) |
| Card no board | `_bmad-output/planning-artifacts/epics-motor-athion.md · Epic 2 · Story 2.1` |
| Card no WB | #2803 · `01a2a4a9-9810-7520-bcb6-61b22f57c178` (quadro `01a12cdf-b9ab-7390-9179-f02984fc5eac`, Projetos Dashboard) |

### Story 2.2: Gerar legendas pelo Athion

As a editor de vídeo do fork,
I want gerar as legendas automáticas da zona escolhida pelo motor Athion,
So that eu legende um vídeo com o Whisper do Spark, sem esperar o Mac transcrever.

#### Contexto 🗺️

O diálogo de legendas renderiza o áudio da zona num WAV temporário, roda o script do motor e importa o `.srt` de
`m_tmpSrtPath` (`src/dialogs/speechdialog.cpp:296-306`, `:384-418`, `:454`). O progresso vem do texto `NN%|` no
stdout. O Athion transcreve pela habilidade `transcribe` e manda eventos de progresso e, no fim, os segmentos.

#### Regras de negócio 📋

- RN1: com o motor Athion, o diálogo roda `athiontosrt.py` com o WAV da zona, o caminho do `.srt`, o endereço e o
  idioma; o token não vai em argumento — o script lê do Keychain.
- RN2: o script sobe o WAV como artefato, pede `transcribe` e grava cada segmento do `verbose_json` como uma legenda
  (início, fim, texto) no `.srt`; libera o artefato no fim, com sucesso ou não.
- RN3: cada evento `progresso` vira uma linha `NN%|` no stdout, para o leitor que já existe.
- RN4: o idioma escolhido vai no campo `language`; "detectar" vai vazio.
- RN5: o limite de caracteres por linha (`max_line_width`), quando marcado, quebra as legendas como no Whisper.
- RN6: falha (fora do ar, sem token, recusa, contrato antigo) → código de saída 1, sem `.srt`, e a mensagem legível
  no log do diálogo, com a sugestão de usar um motor local.
- RN7: cancelar mata o processo; o artefato que ficar no Athion expira pelo teto do perfil.
- RN8: as opções do Whisper local que não valem para o Athion (dispositivo, FP16, Seamless) ficam escondidas.

#### Critérios de aceite ✅

**Given** o motor Athion e o Athion no ar
**When** o editor gera legendas de uma zona com fala
**Then** as legendas aparecem na trilha de legendas, alinhadas à zona
**And** a barra de progresso avança durante a transcrição

**Given** a transcrição em andamento
**When** o editor cancela
**Then** o processo para e nenhuma legenda é importada

**Given** o idioma "Português" escolhido
**When** o editor gera legendas
**Then** o pedido ao Athion leva o idioma escolhido

**Given** o Athion fora do ar
**When** o editor gera legendas
**Then** nenhuma legenda é importada e o log diz que o Athion não respondeu e sugere um motor local

#### Cenários de teste 🧪

De `_bmad-output/test-artifacts/test-design-epic-2.md` (rastreio completo lá; cada um aponta a RN ou o critério de origem).

- **P0:** 2.2-UNIT-001 (`verbose_json` → `.srt`); 2.2-UNIT-002 (`NN%|` para o leitor atual); 2.2-UNIT-004 (token-sentinela); 2.2-INT-001 (fluxo feliz por subprocesso, perfil com `transcribe`); 2.2-INT-002 (fora do ar).
- **P1:** 2.2-UNIT-003 (idioma ISO, D11); 2.2-INT-003 (erro ou recusa liberam o artefato); 2.2-INT-005 (liga a instância `vllm-whisper-large-v3-turbo` no Spark); 2.2-E2E-001 (smoke real e o tempo da NFR4).
- **P2:** 2.2-UNIT-005 (`max_line_width`); 2.2-MAN-001 (legendas na trilha).
- **Risco:** SEC-2/R7 e SEC-1 (score 6), OPS-1, DATA-1, PERF-1.

#### Onde mexer 🔧

| Item | Conteúdo |
|---|---|
| Arquivos | `src/dialogs/speechdialog.cpp:149`, `:384-431` (ramo do Athion); `src/pythoninterfaces/speechtotextathion.cpp` (`subtitleScript`, `speechLanguages`); novo `data/scripts/athion/athiontosrt.py`; testes em `data/scripts/athion/tests/` |
| Símbolos | `SpeechDialog::slotProcessSpeech`, `slotProcessWhisperProgress` (só reaproveitado), `slotProcessSpeechStatus` |
| Endpoints | `enviar_artefato`, `pedir_habilidade("transcribe")`, `ler_artefato`, `liberar_artefato` (contrato 2.3) |
| Componentes disponíveis | `TranscritorV2.transcrever` do Polyvox como molde (`../WB-Athion/Polyvox/engine/polyvox_engine/athion_v2.py:413-460`); `srt` e `srt_equalizer` já usados pelo `whispertosrt.py` |
| **O que não mexer** | os ramos do Whisper e do Vosk no diálogo; a importação do `.srt` |
| Build | `cmake --build`; `pytest data/scripts/athion/tests` |

#### Dependências 🔗

- **Depende de:** 2.1; perfil `kdenlive` com `transcribe`.
- **Bloqueia:** Épico 3.
- **Decisão pendente:** nenhuma — resolvida em D11 (código ISO 639-1; "detectar" vai vazio).

#### Decisões do agente 🤖

- **D11 — o idioma vai ao Athion como código ISO 639-1 (Portuguese → pt); 'detectar' vai vazio** (24/12/2026)
  - Alternativas descartadas: código ISO 639-1; nome em inglês
  - Motivo: resposta do dono; evidência: athion/packs/audio/provider.py:367 repassa language ao servidor OpenAI-compatível (vLLM Whisper aceita ISO 639-1)
  - Caminho de volta: `git checkout 7dacfa5c8f -- _bmad-output/planning-artifacts/epics-motor-athion.md`
- **D14 — o transcribe vai com model='mlx_whisper' (o backend que o Athion manda ao Spark), não null** (24/12/2026)
  - Alternativas descartadas: model null (o Athion cai no provider sintético: resolve_provider_kind só lê ATHION_AUDIO_PROVIDER); model mlx_whisper como o Polyvox (asr.py:219)
  - Motivo: smoke 2.2-E2E-001: com null o texto veio do SyntheticAudioProvider, não do Spark
  - Caminho de volta: `git checkout 7dacfa5c8f -- data/scripts/athion/transcrever.py`

#### Rastreabilidade 🧭

| Campo | Valor |
|---|---|
| Épico | Epic 2 — Legendas e edição por texto pelo Athion |
| Requisitos | RF2, RF4, RF5, RF9; NFR1, NFR2, NFR3, NFR4, NFR8 |
| Risco | R7 |
| Change do OpenSpec | `o-kdenlive-transcreve-pelo-athion` — ✅ arquivada em 2026-12-24 (`openspec/changes/archive/2026-12-24-o-kdenlive-transcreve-pelo-athion/`) |
| Card no board | `_bmad-output/planning-artifacts/epics-motor-athion.md · Epic 2 · Story 2.2` |
| Card no WB | #2804 · `01a2a4a9-9b5a-7411-bb57-8ed1dd00fb2e` (quadro `01a12cdf-b9ab-7390-9179-f02984fc5eac`, Projetos Dashboard) |

### Story 2.3: Editar por texto pelo Athion

As a editor de vídeo do fork,
I want transcrever um clipe na edição por texto pelo motor Athion e cortar o vídeo apagando frases,
So that eu monte o corte pelo texto sem rodar o Whisper no Mac.

#### Contexto 🗺️

A edição por texto lê do stdout do script uma linha `[início>fim]` por frase seguida dos trechos `[início>fim]texto`
(`src/dialogs/textbasededit.cpp:1364-1430`). Como o Athion não devolve tempo por palavra, cada frase vira **um**
trecho do tamanho da frase — o leitor aceita isso sem mudança, e o corte passa a ser por frase.

#### Regras de negócio 📋

- RN1: com o motor Athion, a edição por texto roda `athiontotext.py` com o WAV do clipe (ou da zona), o endereço e o
  idioma; o token vem do Keychain.
- RN2: para cada segmento, o script escreve `[início>fim]` e, na linha seguinte, `[início>fim]<texto da frase>`, com
  os mesmos tempos; segmentos em ordem de início.
- RN3: com zona marcada, os tempos são relativos ao início da zona, como no Whisper (o C++ soma `m_clipOffset`).
- RN4: a tela avisa, uma vez por transcrição, que com o Athion o corte é por frase.
- RN5: os trechos sem fala entre frases continuam marcados como "Sem fala" (comportamento do leitor atual).
- RN6: falha → a mensagem legível aparece na faixa de aviso da edição por texto, sem texto parcial.
- RN7: a opção "traduzir" do Whisper local fica desligada com o motor Athion (a tradução é o Épico 3).

#### Critérios de aceite ✅

**Given** o motor Athion e um clipe com fala
**When** o editor transcreve na edição por texto
**Then** o texto aparece em frases, cada uma ligada ao seu tempo no clipe
**And** a tela avisa que o corte é por frase

**Given** o texto transcrito
**When** o editor apaga duas frases e cria a sequência
**Then** a sequência nova não tem os trechos dessas frases

**Given** uma zona marcada no clipe
**When** o editor transcreve só a zona
**Then** os tempos das frases batem com a posição no clipe

**Given** o Athion recusa o pedido
**When** o editor transcreve
**Then** a faixa de aviso mostra a recusa e nenhum texto parcial fica na tela

#### Cenários de teste 🧪

De `_bmad-output/test-artifacts/test-design-epic-2.md` (rastreio completo lá; cada um aponta a RN ou o critério de origem).

- **P0:** 2.3-UNIT-001 (`[a>b]` + `[a>b]frase`, um trecho por frase); 2.3-UNIT-003 (token-sentinela).
- **P1:** 2.3-UNIT-002 (falha sem texto parcial); 2.3-INT-001 (a saída passa num leitor que imita `slotProcessWhisperSpeech`).
- **P2:** 2.3-MAN-001 (corte por frase e zona, no Kdenlive compilado).
- **Risco:** TECH-3, TECH-4/R5.

#### Onde mexer 🔧

| Item | Conteúdo |
|---|---|
| Arquivos | `src/dialogs/textbasededit.cpp:1078`, `:1195-1260`, `:1313`, `:1355` (ramo do Athion); `src/pythoninterfaces/speechtotextathion.cpp` (`speechScript`); novo `data/scripts/athion/athiontotext.py`; testes em `data/scripts/athion/tests/` |
| Símbolos | `TextBasedEdit::startRecognition`, `slotProcessWhisperSpeech` (só reaproveitado), `createSequence` |
| Endpoints | os mesmos da 2.2 |
| Componentes disponíveis | o envio e a leitura do `verbose_json` da 2.2 (mesmo módulo) |
| **O que não mexer** | o leitor `slotProcessWhisperSpeech`; o corte por palavra do Whisper local |
| Build | `cmake --build`; `ctest`; `pytest data/scripts/athion/tests` |

#### Dependências 🔗

- **Depende de:** 2.1; o módulo de transcrição da 2.2 (pode correr em paralelo se a 2.2 entregar o módulo primeiro).
- **Bloqueia:** nada.
- **Decisão pendente:** nenhuma.

#### Rastreabilidade 🧭

| Campo | Valor |
|---|---|
| Épico | Epic 2 — Legendas e edição por texto pelo Athion |
| Requisitos | RF3, RF4, RF5, RF9; NFR3, NFR8, NFR9 |
| Risco | R5 |
| Change do OpenSpec | `o-kdenlive-transcreve-pelo-athion` — ✅ arquivada em 2026-12-24 (`openspec/changes/archive/2026-12-24-o-kdenlive-transcreve-pelo-athion/`) |
| Card no board | `_bmad-output/planning-artifacts/epics-motor-athion.md · Epic 2 · Story 2.3` |
| Card no WB | #2805 · `01a2a4a9-9eb0-73ec-865c-e994c8b48dd8` (quadro `01a12cdf-b9ab-7390-9179-f02984fc5eac`, Projetos Dashboard) |

---

## Epic 3: Tradução por LLM pelo Athion

### Descrição 📝

Este épico traduz legendas pelo Athion com um LLM do Spark. Ele aparece em dois momentos: ao gerar as legendas
pelo motor Athion (transcreve e já entrega no idioma de destino) e sobre uma camada de legendas que já está no
projeto (cria uma camada nova, traduzida, ao lado da original). Em ambos, cada legenda traduzida mantém exatamente o
início e o fim da original — a tradução troca o texto, nunca o tempo.

Hoje a tradução no Kdenlive é o Seamless M4T rodando no Mac, e só existe dentro da geração de legendas do Whisper.
Com o Athion, o modelo é escolhido pelo próprio Athion (a demanda `traducao` do perfil `kdenlive`), o Mac não carrega
nada, e passa a ser possível traduzir legendas que já foram revisadas à mão.

### Contexto 🗺️

**Verificado:**

- A tradução atual é o Seamless, só no motor Whisper: `whispertosrt.py` transcreve e, com `seamless_source`/
  `seamless_target`, traduz segmento a segmento mantendo `start`/`end` (`data/scripts/whisper/whispertosrt.py:80-106`);
  o diálogo mostra as caixas de idioma do Seamless (`src/dialogs/speechdialog.cpp:231-246`, `:403-406`) e a opção
  depende de `enableSeamless` (`src/kdenlivesettings.kcfg:1629-1636`).
- Não há tradução de legendas existentes no Kdenlive.
- As legendas ficam em camadas no `SubtitleModel` (`src/bin/model/subtitlemodel.hpp:63-71`, `:122`, `:229`); a tela
  Gerenciar legendas já cria e copia camadas (`ManageSubtitles::duplicateLayer`,
  `src/dialogs/managesubtitles.cpp:647-656`; menu da camada com "Mover para…"/"Copiar para…" em `:130-135`, que
  adiciona os eventos com `addSubtitle` em `:117-124`, marcado `TODO: undo/redo`).
- O Athion executa uma demanda do perfil com `executar(base, demanda, mensagens, token, contrato)` e devolve `texto`
  e a janela `max_tokens_entrada`; o satélite não escolhe modelo nem parâmetro (B3)
  (`../WB-Athion/Athion/packages/athion-client/athion/client/v2.py:191-228`).

**Inferido (a conferir na 3.1):**

- Que o LLM da demanda `traducao` devolve JSON estável quando pedido (lista de `{id, texto}`); se não, o script
  precisa de uma segunda tentativa por lote.
- Que o texto de um evento pode trazer marcas de estilo ASS entre chaves (`{\i1}`), e elas não devem ir ao modelo.

### Propósito 🎯

Traduzir legendas no Kdenlive com um LLM do Spark pelo Athion — na geração e sobre camadas já revisadas — sem perder
o tempo de nenhuma legenda e sem rodar o Seamless no Mac.

### Análise de complexidade ⚖️

| Pergunta | Resposta |
|---|---|
| Histórias geradas | 2 |
| Critério de quebra | por caso de uso: traduzir ao gerar × traduzir uma camada existente |
| Considerou virar história? | sim — descartado: uma é Python no fluxo das legendas (quase sem C++); a outra é uma ação nova em C++ na tela Gerenciar legendas, com critérios próprios |
| História mais pesada | 3.2 (ação nova, camada nova, desfazer) |

### Escopo 📦

| **Está dentro** | **Está fora** |
|---|---|
| "Traduzir para…" no diálogo de legendas com o motor Athion | Traduzir a edição por texto — não pedido |
| "Traduzir camada…" na tela Gerenciar legendas | Escolher o modelo no Kdenlive — o Athion decide pela demanda (B3) |
| Tradução em lotes com o tempo de cada legenda preservado (1:1) | Remover o Seamless — continua para o motor Whisper |
| Lista de idiomas de destino | Dublagem (traduzir e narrar) — candidata a um próximo épico, juntando Épicos 1 e 3 |

### Requisitos funcionais 👍

**Tradução**
- RF11: com o motor Athion, a geração de legendas pode entregar as legendas traduzidas para um idioma escolhido.
- RF12: o modelo de tradução vem da demanda `traducao` do perfil `kdenlive` no Athion; o Kdenlive não escolhe modelo.
- RF13: cada legenda traduzida mantém o início e o fim da original; o número de legendas não muda.
- RF18: uma camada de legendas existente pode ser traduzida para uma camada nova, sem alterar a original.

**Falhas**
- RF19: se a tradução não puder manter o 1:1 (o modelo devolveu linhas a mais ou a menos) ou o Athion falhar, nada
  parcial entra no projeto e a mensagem diz o porquê.

### Requisitos não funcionais 🖊️

- NFR1: o token nunca aparece em log, argumento ou configuração.
- NFR2: o texto das legendas só vai ao Athion configurado (AD2).
- NFR3: a interface não congela durante a tradução.
- NFR5: tempo limite por lote — `UNKNOWN`; medir na 3.1.
- NFR8: `pytest` do tradutor contra um Athion falso (sucesso, linhas faltando, JSON inválido, recusa).

### Critérios para Data Analytics 🎯

Não se aplica: fork pessoal sem telemetria. Os pedidos da demanda `traducao` aparecem nos traços do Athion.

### Indicadores de sucesso 📈

- Um vídeo legendado em português sai também em inglês, com as legendas nos mesmos tempos.
- Uma camada revisada à mão é traduzida sem perder as correções de tempo.

### Contexto técnico compartilhado 🔧

| Item | Conteúdo |
|---|---|
| Arquivos e símbolos | `data/scripts/athion/athiontosrt.py` (da 2.2), `src/dialogs/speechdialog.cpp`, `src/ui/speechdialog_ui.ui`, `src/dialogs/managesubtitles.cpp`, `src/bin/model/subtitlemodel.{hpp,cpp}` |
| Código novo | `data/scripts/athion/traducao.py` (lotes, 1:1, JSON), `data/scripts/athion/traduzir_srt.py`; testes em `data/scripts/athion/tests/` |
| Endpoints | `executar(…, demanda="traducao", …)` do Athion V2 |
| Padrões do projeto | `i18n()` em todo texto visível; SPDX/REUSE |
| O que **não** mudar | o Seamless do motor Whisper; a camada original na tradução de camada |
| Ferramentas | `pytest`; `cmake --build`; `ctest` |

### Riscos e bloqueantes 🛑

| ID | Risco | Score | Mitigação | Resolve-se em |
|---|---|---|---|---|
| R8 | O LLM junta ou parte frases e quebra o 1:1 | 6 | lotes numerados em JSON, conferência dos ids, uma nova tentativa do lote e, falhando, erro sem nada parcial | 3.1 |
| R9 | Perfil `kdenlive` sem a demanda `traducao` | 6 | entra na demanda paralela do Athion, com a política | antes da 3.1 |
| R10 | Lote maior que a janela do modelo | 4 | tamanho do lote pela `max_tokens_entrada` devolvida pelo Athion | 3.1 |

**Bloqueante:** a demanda `traducao` no perfil `kdenlive` (Athion).

### Histórias 📋

1. **3.1 Traduzir ao gerar legendas pelo Athion** — cria o tradutor em lotes com 1:1 e o usa na geração; destrava a
   3.2.
2. **3.2 Traduzir uma camada de legendas existente** — reaproveita o tradutor numa ação da tela Gerenciar legendas.

### Dependências e sequenciamento 🔗

- **Depende de:** Story 2.2 (o script de legendas do Athion); a demanda `traducao` no perfil `kdenlive`.
- **Destrava:** dublagem (próximo épico candidato, fora desta iniciativa).
- **Estimativa:** UNKNOWN.

### Rastreabilidade 🧭

| Campo | Valor |
|---|---|
| Iniciativa | IA do Spark no Kdenlive (cabeçalho deste documento) |
| Épico no BusinessMap | não criado (só sob pedido) |
| Origem | levantamento técnico de 23/12/2026; RF11–RF13, RF18, RF19 deste documento |
| Documentos de apoio | `data/scripts/whisper/whispertosrt.py` (a tradução do Seamless como referência de 1:1) |
| Change do OpenSpec | — (nasce no `/athion:flow-create`) |
| Situação | em planejamento |
| Card no WB | #2806 · `01a2a4a9-a23c-74fc-97ee-e842250eb0fd` (quadro `01a12cdf-b9ab-7390-9179-f02984fc5eac`, Projetos Dashboard) |

### Story 3.1: Traduzir ao gerar legendas pelo Athion

As a editor de vídeo do fork,
I want marcar "Traduzir para <idioma>" ao gerar legendas pelo motor Athion,
So that eu receba as legendas já no idioma de destino, nos tempos da fala original.

#### Contexto 🗺️

Com a 2.2, o motor Athion gera legendas no idioma falado. A tradução do Seamless só existe para o Whisper
(`src/dialogs/speechdialog.cpp:231-246`) e roda no Mac. Aqui o `athiontosrt.py` transcreve e, antes de gravar o
`.srt`, manda os textos ao Athion pela demanda `traducao`, em lotes, devolvendo cada texto no mesmo tempo.

#### Regras de negócio 📋

- RN1: com o motor Athion, o diálogo mostra "Traduzir para" e uma lista de idiomas de destino; as caixas do Seamless
  ficam escondidas.
- RN2: o diálogo passa `target_language=<idioma>` ao script; sem a opção, nada muda em relação à 2.2.
- RN3: o tradutor envia lotes numerados (`[{id, texto}]`) com a instrução de devolver o mesmo JSON traduzido; o lote
  cabe na `max_tokens_entrada` com folga para a resposta.
- RN4: cada resposta precisa ter exatamente os mesmos `id`s do lote; se não tiver ou o JSON for inválido, o lote é
  pedido de novo uma vez; falhando de novo, o script sai com erro e nenhum `.srt` é gravado (RF19).
- RN5: o texto traduzido de cada `id` entra no tempo daquele `id`; nenhum tempo é recalculado.
- RN6: o progresso cobre as duas fases (transcrição e tradução) com a mensagem da fase, no formato `NN%|`.
- RN7: o modelo não é escolhido pelo Kdenlive; o pedido leva só `demanda="traducao"`.

#### Critérios de aceite ✅

**Given** o motor Athion e "Traduzir para Inglês" marcado
**When** o editor gera legendas de uma zona falada em português
**Then** as legendas importadas estão em inglês
**And** cada uma tem o mesmo início e fim da legenda transcrita

**Given** o Athion devolve um lote com uma linha a menos duas vezes seguidas
**When** a tradução termina
**Then** nenhuma legenda é importada e o log diz que a tradução não manteve as legendas uma a uma

**Given** a tradução em andamento
**When** o editor olha o diálogo
**Then** a barra avança e a mensagem diz "Traduzindo"

**Given** o motor Whisper
**When** o editor abre o diálogo de legendas
**Then** as opções do Seamless continuam como antes

#### Cenários de teste 🧪

A preencher pelo `/athion:flow-test-design`.

#### Onde mexer 🔧

| Item | Conteúdo |
|---|---|
| Arquivos | novo `data/scripts/athion/traducao.py`; `data/scripts/athion/athiontosrt.py` (fase de tradução); `src/dialogs/speechdialog.cpp:231-246`, `:384-418` (ramo do Athion); `src/ui/speechdialog_ui.ui` (caixa "Traduzir para"); `src/kdenlivesettings.kcfg` (último idioma de destino); testes em `data/scripts/athion/tests/` |
| Símbolos | `SpeechDialog::slotProcessSpeech`, `slotProcessWhisperProgress` (reaproveitado) |
| Endpoints | `executar(…, demanda="traducao", …)` |
| Componentes disponíveis | o cliente da 1.1; o laço de tradução do Seamless como referência de 1:1 (`whispertosrt.py:89-106`) |
| **O que não mexer** | o Seamless do Whisper; os tempos das legendas |
| Build | `pytest data/scripts/athion/tests`; `cmake --build` |

#### Dependências 🔗

- **Depende de:** 2.2; demanda `traducao` no perfil `kdenlive`.
- **Bloqueia:** 3.2.
- **Decisão pendente:** nenhuma.

#### Rastreabilidade 🧭

| Campo | Valor |
|---|---|
| Épico | Epic 3 — Tradução por LLM pelo Athion |
| Requisitos | RF11, RF12, RF13, RF19; NFR1, NFR2, NFR3, NFR5, NFR8 |
| Risco | R8, R9, R10 |
| Change do OpenSpec | — |
| Card no board | `_bmad-output/planning-artifacts/epics-motor-athion.md · Epic 3 · Story 3.1` |
| Card no WB | #2807 · `01a2a4a9-a581-76aa-9953-e6469ac2dea5` (quadro `01a12cdf-b9ab-7390-9179-f02984fc5eac`, Projetos Dashboard) |

### Story 3.2: Traduzir uma camada de legendas existente

As a editor de vídeo do fork que revisa legendas à mão,
I want traduzir uma camada de legendas que já está no projeto para uma camada nova,
So that a versão traduzida aproveite as minhas correções de texto e tempo, sem estragar a original.

#### Contexto 🗺️

A tela Gerenciar legendas já cria camadas e copia eventos de uma camada para outra
(`src/dialogs/managesubtitles.cpp:115-135`, `:647-656`). Falta uma ação que pegue os eventos de uma camada, mande os
textos ao tradutor da 3.1 e grave o resultado numa camada nova.

#### Regras de negócio 📋

- RN1: o menu da camada ganha "Traduzir pelo Athion…"; só aparece com o motor Athion escolhido.
- RN2: a ação pede o idioma de destino e roda `traduzir_srt.py` fora da thread da interface, com os eventos da
  camada exportados para um `.srt` temporário.
- RN3: o resultado vira uma camada nova, com o mesmo estilo da original, e cada evento no mesmo início e fim.
- RN4: a camada original não é alterada.
- RN5: marcas de estilo ASS entre chaves (`{…}`) no texto não vão ao modelo; voltam no mesmo lugar do evento.
- RN6: se a tradução falhar ou quebrar o 1:1, nenhuma camada é criada e a mensagem diz o porquê.
- RN7: a criação da camada traduzida pode ser desfeita com um único Desfazer (não herda o `TODO: undo/redo` de
  `managesubtitles.cpp:119`).

#### Critérios de aceite ✅

**Given** uma camada com 40 legendas em português
**When** o editor escolhe "Traduzir pelo Athion…" e "Inglês"
**Then** aparece uma camada nova com 40 legendas em inglês, nos mesmos tempos
**And** a camada original continua igual

**Given** uma legenda com `{\i1}itálico{\i0}`
**When** a camada é traduzida
**Then** a legenda traduzida mantém as marcas de itálico

**Given** a camada traduzida criada
**When** o editor usa Desfazer uma vez
**Then** a camada traduzida some e o projeto volta ao estado anterior

**Given** o Athion fora do ar
**When** o editor manda traduzir
**Then** nenhuma camada é criada e a mensagem diz que o Athion não respondeu

#### Cenários de teste 🧪

A preencher pelo `/athion:flow-test-design`.

#### Onde mexer 🔧

| Item | Conteúdo |
|---|---|
| Arquivos | `src/dialogs/managesubtitles.cpp:115-135` (ação no menu da camada); `src/bin/model/subtitlemodel.{hpp,cpp}` (criar a camada e os eventos num só passo de desfazer, junto de `requestCreateLayer` `:1846`); novo `data/scripts/athion/traduzir_srt.py`; testes em `data/scripts/athion/tests/` e `tests/` (Catch2, para a camada nova) |
| Símbolos | `ManageSubtitles`, `SubtitleModel::requestCreateLayer`, `SubtitleModel::addSubtitle`, `getAllSubtitles` |
| Endpoints | `executar(…, demanda="traducao", …)` pelo tradutor da 3.1 |
| Componentes disponíveis | `traducao.py` da 3.1 |
| **O que não mexer** | "Mover para…"/"Copiar para…" existentes; a camada de origem |
| Build | `cmake --build`; `ctest`; `pytest data/scripts/athion/tests` |

#### Dependências 🔗

- **Depende de:** 3.1.
- **Bloqueia:** nada.
- **Decisão pendente:** nenhuma.

#### Rastreabilidade 🧭

| Campo | Valor |
|---|---|
| Épico | Epic 3 — Tradução por LLM pelo Athion |
| Requisitos | RF12, RF13, RF18, RF19; NFR1, NFR2, NFR3, NFR8 |
| Risco | R8 |
| Change do OpenSpec | — |
| Card no board | `_bmad-output/planning-artifacts/epics-motor-athion.md · Epic 3 · Story 3.2` |
| Card no WB | #2808 · `01a2a4a9-a8d4-765d-9960-b7aeae12c971` (quadro `01a12cdf-b9ab-7390-9179-f02984fc5eac`, Projetos Dashboard) |
