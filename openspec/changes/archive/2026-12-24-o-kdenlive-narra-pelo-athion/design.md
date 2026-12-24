## Context

Origem: `_bmad-output/planning-artifacts/epics-motor-athion.md` · Epic 1 · Story 1.1 (WB #2800); test design em
`_bmad-output/test-artifacts/test-design-epic-1-story-1.1.md`.

- O job de clipe personalizado do Kdenlive monta a linha de comando a partir de `clipjobsettings.rc` (grupos `Binary`,
  `Parameters`, `Output`, `Param1Type`…; `src/dialogs/clipjobmanager.cpp:313-337`), troca `{source}`, `{output}`,
  `{param1}`, `{param2}` (`src/jobs/customjobtask.cpp:244-265`), escolhe `{output}` livre com a extensão de `Output`
  (`:187-217`) e põe a saída no Bin; saída vazia conta como falha (`:308`). A lista de um parâmetro `list` é texto fixo
  separado por dois espaços (`:74`).
- O `.rc` do usuário fica em `~/Library/Application Support/kdenlive/` (`KConfig::CascadeConfig` + `AppDataLocation`);
  hoje não existe nesta máquina.
- O venv do Kdenlive é Python 3.9 (`~/Library/Application Support/kdenlive/venv/pyvenv.cfg`); o `athion-client` exige
  ≥ 3.12 (`../WB-Athion/Athion/packages/athion-client/pyproject.toml`). `uv` existe e tem 3.14.
- O Athion (gateway `com.athion.gateway`, `127.0.0.1:8010`) já tem a política `kdenlive` (`vozes_de: [polyvox]`); o
  preset (`preset-<voz>`) roda sempre no Mac (oMLX, RN4 da 1.7 do Athion) — por isso a lista usa as vozes do Polyvox (D7);
  (`../WB-Athion/Athion/athion/v2/habilidades.py`, change `o-kdenlive-usa-o-athion-pelo-v2`).
- Molde: a narração do Polyvox (`../WB-Athion/Polyvox/engine/polyvox_engine/athion_v2.py:515-545`: `pedir_habilidade`
  → `ler_artefato` → `liberar_artefato`) e o cofre pelo Security.framework (`:89`, `CofreDoSistema`).

## Goals / Non-Goals

**Goals:**
- Narrar um arquivo de texto com uma voz do Polyvox pelo job do Bin, no Spark, com erros legíveis no log do job.
- Token só no Keychain; base reaproveitável (`cliente.py`) para o Épico 2.
- Instalar o job sem arriscar os jobs do dono.

**Non-Goals:**
- Voz de sistema (preset): roda no Mac, que o dono não usa (D7).
- Reserva no Mac: sem a voz do Spark no ar, o job falha (D8).
- Qualquer mudança em C++.
- Provar "aparece no Bin" no editor (o Kdenlive não está instalado — D3; smoke manual do dono).

## Decisions

Os ids D1–D8 são os do card (`decisoes.py`, Story 1.1); T1–T4 são decisões técnicas desta change.

- **D1 (dono) — venv próprio ≥ 3.12** em `~/Library/Application Support/kdenlive/athion-venv`, criado pelo instalador
  com `uv venv --python ">=3.12"` (o Python ≥ 3.12 que o `uv` já tem; nesta máquina, 3.14). O `Binary` do job aponta
  para o python dele. O venv do Kdenlive (3.9) não é tocado.
- **D2 (dono) — gateway fixo `http://127.0.0.1:8010`** como constante `GATEWAY` (igual à Monetária); os testes passam o
  endereço e o transporte por parâmetro.
- **D3 (dono) — prova sem o editor:** o `narrar.py` roda como o `CustomJobTask` o chamaria; o instalador roda numa
  cópia do `.rc`.
- **D4 (dono) — o token é do dono:** `gravar_token.py` com `getpass`; o agente nunca vê o token.
- **D5 — voz no `{param1}`, texto no `{param2}`:** o `CustomJobTask::start` lê o `{param1}` do tipo `file` e logo
  depois o sobrescreve com o texto da lista oculta (vazio) — falta um `else` em `src/jobs/customjobtask.cpp:101-108`; o
  `{param2}` do tipo `file` é lido certo (`:113-118`). O job passa `narrar.py {source} {output} {param2} {param1}`, com
  `Param1Type=list` (voz) e `Param2Type=file` (texto). Corrigir o C++ fica fora; vira melhoria à parte.
- **D6 — o `athion-client` do checkout local** do WB-Athion (como a Monetária): a única tag, `athion-client-v0.4.1`, é
  anterior ao V2. O instalador confere `import athion.client.v2` no venv (o primeiro smoke quebrou por isso).
- **D7 (dono) — as vozes do Polyvox, sem preset:** o `Param1List` é a lista de `GET /v2/vozes` com o token do
  `kdenlive` (as vozes concedidas por `vozes_de`); a Story 1.2 entra nesta change. Rodar o instalador de novo atualiza a
  lista. Voz que sumiu → `voz-desconhecida` com a dica de atualizar.
- **D8 (dono) — a voz roda no Spark, sem o Mac:** antes de narrar, o cliente entra na receita `omnivoice` do Spark pelo
  Athion (`POST /v2/spark/receitas/omnivoice/subir`, como o Polyvox; o agente junta o `kdenlive` como consumidor da
  instância que já está no ar) e espera `no_ar` (até 600 s, consulta a cada 5 s). Sem a voz no ar, falha. O perfil
  declara a demanda `narracao` no provider `spark`.
- **T1 — o cofre é uma costura:** `CofreDoSistema` (Security.framework por `ctypes`, `# pragma: no cover`, como no
  Polyvox) em produção, `CofreEmMemoria` nos testes. *Descartado:* o CLI `security` — `add-generic-password -w <token>`
  põe o token no argumento do processo (viola NFR1).
- **T2 — saída atômica:** os pedaços são juntados num temporário ao lado de `{output}` e renomeados só no sucesso;
  qualquer falha apaga o temporário. Junção com o módulo `wave` (mesmos `nchannels`/`sampwidth`/`framerate`, senão erro).
- **T3 — perfil versionado no repo:** `perfil_athion.json` registrado antes do pedido (RN8); contrato `"2.5"` (o mesmo
  da narração do Polyvox); a demanda `traducao` entra no Épico 3.
- **T4 — edição do `.rc` por linhas:** sem `configparser` (reescreve o arquivo inteiro, muda maiúsculas e perde
  comentários). Troca ou acrescenta só a linha `athion-narracao=…` em cada grupo, cria o grupo no fim se faltar, e faz
  backup `clipjobsettings.rc.antes-athion-<carimbo>` antes de gravar.

## Test Strategy

- **Framework:** pytest no Python do venv próprio:
  `uv run --python ">=3.12" --with pytest --with pytest-cov --with <athion-client> python -m pytest data/scripts/athion/tests`.
- **Cobertura:** `--cov=data/scripts/athion --cov-branch` ≥ 80% de linha e de branch (o `CofreDoSistema` fica de fora,
  `pragma: no cover`).
- **Unit** (`tests/test_narrar.py`, `tests/test_cliente.py`): texto vazio, junção na ordem e formato divergente, sem
  token, token-sentinela fora das saídas, endereço fixo — Athion falso por `httpx.MockTransport`.
- **Integração:** `tests/test_narrar_subprocesso.py` roda `narrar.py` em subprocesso com os argumentos do job contra um
  Athion falso HTTP (thread com `http.server`, SSE) — fluxo feliz, recusa, erro no meio, porta fechada;
  `tests/test_instalar_job.py` (cópia do `.rc`, duas rodadas, byte a byte, backup; venv com `uv` e `athion-client`
  local); `tests/test_gravar_token.py` (`getpass` falso, argumento recusado).
- **Contrato:** o fluxo feliz confere os pedidos que o Athion falso recebeu (`PUT /v2/perfis/kdenlive` com o JSON do
  perfil, `POST /v2/habilidades/narrate` com `voice_id`/`text`, `GET` e `DELETE` de cada artefato) e o instalador confere
  as chaves do `.rc` contra as que o `ClipJobManager::getJobParameters` lê.
- **Build:** `python -m compileall -q data/scripts/athion` no venv.
- **Unit da voz no Spark** (`tests/test_voz_no_spark.py`): no ar de uma vez, subindo até no ar, erro, prazo, Spark
  fora sem pedir `narrate`, lista de vozes, voz que sumiu.
- **Smoke (LARGE):** depois do `gravar_token.py` do dono: a linha exata do `.rc` instalado, com as trocas do
  `CustomJobTask`, contra `127.0.0.1:8010`, com vozes do Polyvox → WAV válido; o oMLX fora do ar prova que o áudio veio
  do Spark.
- **Manual (dono):** 1.1-MAN-001 no Kdenlive instalado.

## Risks / Trade-offs

- [SEC-1 — token vaza] → cofre por `ctypes`, mensagens sem o token, teste com sentinela (T1).
- [DATA-1 — o `.rc` do dono estraga] → edição por linhas + backup + teste byte a byte (T4).
- [TECH-1 — WAV corrompido] → `wave` com checagem de formato (T2).
- [OPS-1 — Athion fora do ar trava o job] → tempo limite do `athion-client`; mensagem com o endereço.
- [TECH-2 — o `athion-client` instalado sem o V2 (aconteceu: a tag é antiga)] → checkout local (D6) + `import athion.client.v2` conferido pelo instalador; erro claro.
- [OPS-2 — a voz cair no Mac] → a voz do Spark no ar antes de narrar; sem ela, falha (D8).
- [OPS-3 — o Spark sobe o OmniVoice do zero] → até 600 s de espera; o job fica rodando no Bin nesse tempo.
- [Trade-off] O job não mostra progresso (só o `ffmpeg` mostra, `customjobtask.cpp:172`) — aceito: o log basta.
