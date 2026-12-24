## Origem

- História: `_bmad-output/planning-artifacts/epics-motor-athion.md` · Epic 1 · Story 1.1 (WB #2800)
- História: `_bmad-output/planning-artifacts/epics-motor-athion.md` · Epic 1 · Story 1.2 (WB #2801) — entrou nesta change (D7, resposta do dono de 24/12/2026)
- Épico: `_bmad-output/planning-artifacts/epics-motor-athion.md` · Epic 1 — Narração com as vozes do Polyvox (WB #2799)
- Test design: `_bmad-output/test-artifacts/test-design-epic-1-story-1.1.md`
- Pré-requisito no Athion (✅ entregue): `../WB-Athion/Athion/docs/bmalph/planning-artifacts/iniciativa-agente-no-satelite.md` · épico 8 (PR WB-Athion #389)

## Why

O Kdenlive não narra texto, e o dono hoje narra no Polyvox, exporta e importa. O Athion já narra (`narrate`) e já tem
a política do satélite `kdenlive`; falta o lado do Kdenlive: um token guardado com segurança, um cliente que peça a
narração ao gateway desta máquina e um job do Bin que devolva o WAV. Sem C++ (AD1): o job de clipe personalizado do
Kdenlive já roda qualquer executável e põe a saída no Bin (`src/jobs/customjobtask.cpp:244-265`, `:321`).

Alternativas descartadas: tela própria em C++ (AD1, o dono não mexe em C++); falar direto com o Spark (AD2 — tudo pelo
Athion); script no venv do Kdenlive (é Python 3.9 e o `athion-client` exige ≥ 3.12 — D1 do dono).

## What Changes

> **Ajuste do smoke (24/12/2026, D7 e D8 no card):** a voz de sistema (`preset-*`) roda sempre no Mac (oMLX — regra RN4
> da 1.7 do Athion), e o dono não usa o oMLX. A lista do job passa a ter as vozes do Polyvox (a Story 1.2 entra aqui) e,
> antes de narrar, o Kdenlive entra na mesma receita de voz do Spark que o Polyvox usa (`omnivoice`) — sem ela no ar, o
> job falha em vez de cair no Mac.

- `data/scripts/athion/` (novo): `cliente.py` (token do Keychain, perfil, a voz no Spark, as vozes liberadas, `narrate`, artefatos — base do Épico 2),
  `narrar.py` (o executável do job), `gravar_token.py` (cola o token sem eco), `instalar_job.py` (cria o venv próprio e
  instala o job em `clipjobsettings.rc` sem tocar nos outros), `perfil_athion.json`, `requirements.txt`, testes.
- `data/scripts/CMakeLists.txt`: instala a pasta `athion/`.
- Nenhum `.cpp`/`.h` muda.

### Acceptance Criteria (VERBATIM)

```
**Given** o Athion no ar com a política `kdenlive` e o token gravado no Keychain
**When** o editor roda "Narração (Athion)" num clipe do Bin com um arquivo de texto de um parágrafo e a voz de sistema [ajustado por D7: uma voz do Polyvox]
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
```

### Acceptance Criteria da Story 1.2 (VERBATIM, com o ajuste do D7)

```
**Given** o Athion com a regra de compartilhamento e duas vozes do Polyvox
**When** o editor roda o comando de atualizar vozes
**Then** a lista do job mostra a voz de sistema e as duas vozes do Polyvox   [D7: só as vozes do Polyvox]

**Given** a lista atualizada
**When** o editor roda o job escolhendo uma voz do Polyvox
**Then** o WAV no Bin é narrado com essa voz

**Given** uma voz apagada no Polyvox depois da atualização
**When** o editor roda o job com ela
**Then** o job falha sem arquivo e o log manda atualizar a lista
```

O comando de atualizar vozes é o próprio `instalar_job.py` (roda de novo, reaproveita o venv). O quarto critério da 1.2
(Athion sem a regra de compartilhamento) não se aplica: a regra já está no Athion (épico 8).

## Capabilities

### New Capabilities
- `narracao-pelo-athion`: o job "Narração (Athion)" do Bin, o cliente do Athion do Kdenlive (token, perfil, narração),
  a gravação do token e a instalação do job.

### Modified Capabilities
Nenhuma (não há spec viva neste repositório).

## Impact

- Código novo em `data/scripts/athion/`; `data/scripts/CMakeLists.txt`.
- Máquina do dono (pelo instalador, só quando ele roda): venv `~/Library/Application Support/kdenlive/athion-venv`
  e o job em `~/Library/Application Support/kdenlive/clipjobsettings.rc` (com backup).
- Keychain: serviço `org.kdenlive.athion`, conta `token` (só pelo `gravar_token.py`).

## Contracts / Boundaries

1. **Kdenlive → `narrar.py`** (o contrato do `CustomJobTask`): `narrar.py {source} {output} {param2} {param1}` —
   `{param2}` é o arquivo de texto, `{param1}` a voz (D5: o `{param1}` do tipo `file` perde o valor no
   `CustomJobTask`, `src/jobs/customjobtask.cpp:101-108`); código 0 só com `{output}` gravado.
2. **`cliente.py` → Athion V2** (`http://127.0.0.1:8010`): `PUT /v2/perfis/kdenlive`, `POST /v2/habilidades/narrate`
   (SSE), `GET`/`DELETE /v2/artefatos/{id}`, pelo `athion-client`; `POST /v2/spark/receitas/omnivoice/subir` e
   `GET /v2/spark/receitas/omnivoice` (D8), `GET /v2/vozes` (D7).
3. **Instalador → `clipjobsettings.rc`**: grupos `Ids`, `Binary`, `Parameters`, `Output`, `Param1Type`, `Param1Name`,
   `Param1List`, `Param2Type`, `Param2Name`, `EnabledTypes`, `Description` com a chave `athion-narracao`; o `Param1List` vem do `GET /v2/vozes`.

## Scope / Build Gate

Scope: LARGE — cria contrato com um processo externo (o job do Kdenlive) e com o Athion. Build: `compileall` dos
scripts no Python do venv; o `CMakeLists.txt` não é compilado (o build do Kdenlive não existe nesta máquina, D3). Smoke:
`narrar.py` com os argumentos do job contra o gateway real, depois do token gravado pelo dono (D4).
