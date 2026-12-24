## Context

O Kdenlive escolhe o motor de fala por uma string, `speechEngine`, comparada com `"whisper"` em 14 pontos. O `else` de
cada um é o Vosk (`speechdialog.cpp:56`, `:149`, `:384`; `textbasededit.cpp:679`, `:743-753`, `:938`, `:1078`,
`:1195`, `:1257`, `:1313`, `:1355`; `pluginssettings.cpp:125`, `:934-941`).

Cada motor é uma subclasse de `SpeechToText`, que herda de `AbstractPythonInterface`. Essa classe base cuida do venv:
`checkSetup()` aceita o motor quando `venvPythonExecs(true)` acha `python3` e `pip3` em
`AppLocalDataLocation/<getVenvPath()>/bin` e todos os scripts de `addScript` existem.

Os leitores C++ dos resultados ficam como estão:
- `slotProcessWhisperProgress` lê `NN%|`;
- `slotProcessSpeechStatus` importa `m_tmpSrtPath`;
- `slotProcessWhisperSpeech` lê `[a>b]` seguido de `[a>b]palavra`.

O lado Python já existe desde o Épico 1, em `data/scripts/athion/cliente.py`: o cofre, `_chamar`, `_pedir`,
`registrar_perfil` e `ligar_a_voz`. Ele roda no `athion-venv` (Python ≥ 3.12) que o `instalar_job.py` cria. A
transcrição pelo V2 segue o molde do `TranscritorV2` do Polyvox (`Polyvox/engine/polyvox_engine/athion_v2.py:413-460`).

O build sai do KDE Craft em `~/CraftRoot` (D10).

## Goals / Non-Goals

**Goals:**
- O motor "Athion" na tela de Plugins, no diálogo de legendas e na edição por texto, sem torch e sem modelo local.
- Uma só função que converte `speechEngine` no enum, provada pelo `ctest`.
- Scripts com a saída que os leitores atuais já entendem.

**Non-Goals:**
- Tempo por palavra (NM2 do Athion).
- Tradução (é o Épico 3).
- Mudar os leitores C++ ou os motores Vosk e Whisper.
- Gravar o token pela tela.

## Decisions

1. **Enum por uma função única.** `SpeechToTextEngine::fromSetting(const QString&)`, em `src/definitions.h/.cpp`,
   devolve o enum, e `createSpeechToText(EngineType, QObject*)`, em `src/pythoninterfaces/speechtotextfactory.cpp`,
   devolve a subclasse certa.
   - Cada ponto de escolha passa a ler `fromSetting(KdenliveSettings::speechEngine())`, com `switch` nos três valores.
     Valor desconhecido vira Whisper (o padrão do `kcfg`). Vazio vira Vosk: era o que a tela gravava para o Vosk
     (`pluginssettings.cpp`, `applySettings`), e a tela passa a gravar `toSetting()` (D13).
   - *Alternativa descartada:* acrescentar `else if ("athion")` nos 14 pontos. Fica fácil esquecer um (R4), e nada
     testaria isso.

2. **O venv do motor é o `athion-venv`.** `SpeechToTextAthion::getVenvPath()` devolve `athion-venv`, o mesmo venv do
   job de narração.
   - O instalador passa a criar o venv com `uv venv --seed`, para o `pip3` existir e o `checkSetup()` aceitar o motor.
   - `m_dependencies` fica vazio, então nada pede torch.
   - *Alternativas descartadas:* o venv `venv` do Kdenlive, que é Python 3.9, e o `athion-client` exige ≥ 3.12 (D1);
     e sobrescrever `checkSetup`, que não é virtual.
   - *Sem venv:* o motor mostra a mensagem "rode `instalar_job.py`" da 1.1, que cria o venv e o cliente.

3. **Os idiomas vão em ISO 639-1 (D11).** `speechLanguages()` do Athion mapeia o nome visível para o código, e
   "Autodetect" vale vazio.
   - O `whisperLanguage` salvo é um nome em inglês. Por isso o diálogo, com o motor Athion, preenche a lista pelo
     `speechLanguages()` do motor e procura o código salvo numa chave própria, `athionLanguage`.

4. **O endereço** fica em `athionAddress` no `kcfg`, com padrão `http://127.0.0.1:8010` (D12). O C++ passa
   `address=<url>` a cada script, e o token fica no Keychain.

5. **Um módulo comum, `transcrever.py`**, com `transcrever(gateway, token, wav, language, *, progresso,
   transporte, ligar)` → `list[Segmento]`. Por cima dele, dois executáveis finos:
   - `athiontosrt.py <wav> <srt> chave=valor…`;
   - `athiontotext.py <wav> chave=valor…`.

   Os argumentos `chave=valor` imitam os do `whispertosrt.py`. O `ligar_a_voz` vira `ligar_receita(receita, …)`, com
   `ligar_a_voz` mantido como atalho; a transcrição liga `vllm-whisper-large-v3-turbo`.

6. **O `.srt` sai do `srt.compose`.** O `srt` vai para o `requirements.txt` do `athion-venv`. O `srt_equalizer` é
   opcional e só é usado se existir, como no Whisper.

7. **O teste de conexão roda num `QProcess` assíncrono**, dentro da tela de Plugins. Ele roda `testar_conexao.py` com
   o python do `athion-venv` e mostra a linha de stdout num `KMessageWidget`: positivo com código 0, aviso nos outros
   casos.
   - `testar_conexao.py` faz `ler_faixa` e depois `GET /v2/vozes`. A rota exige o token, então serve para dizer se o
     token vale.

8. **A edição por texto mostra um trecho por frase.** O aviso "Com o Athion, o corte é por frase" aparece uma vez por
   transcrição, na `info_message`. A opção "traduzir" fica desligada com o motor Athion.

## Test Strategy

- **Framework Python**: `pytest`, no Python 3.12 do `athion-venv`, com o `athion-client` do checkout local. Comando:
  ```
  ~/.local/bin/uv run --python 3.12 --with pytest --with pytest-cov --with srt \
      --with ../WB-Athion/Athion/packages/athion-client \
      pytest data/scripts/athion/tests --cov=data/scripts/athion --cov-branch
  ```
- **Framework C++**: o Catch2 já usado em `tests/`, com o teste novo `speechenginetest.cpp` no executável `runTests`.
  Comando: `ctest --test-dir <build> -R runTests` (ou o `runTests` direto, filtrando pelo nome do teste). Ele cobre
  `fromSetting` e `createSpeechToText` nos três motores e num valor desconhecido, além do `getVenvPath`, dos idiomas e
  do modelo da subclasse.
- **Cobertura**: `pytest-cov` com ≥ 80% de linha e de branch em `data/scripts/athion/`. Fica fora o `CofreDoSistema`
  (`# pragma: no cover`, como na 1.1). No C++ não há meta de cobertura; o gate é o `ctest` verde.
- **Dublês**: o `AthionFalso` do `conftest.py` ganha:
  - `/health`, com a faixa configurável;
  - o upload de artefato;
  - `transcribe`, com progresso, erro e fim com o artefato `verbose_json`;
  - a receita `vllm-whisper-large-v3-turbo`.

  O dublê é servido por `MockTransport`, nos unitários, e por HTTP real, nos subprocessos.
- **Contract tests de fronteira**, um por boundary da proposal:
  1. C++ → `athiontosrt.py`: subprocesso com os argumentos exatos que o diálogo monta. O oráculo é a regex `NN%|` e um
     `.srt` que o `srt.parse` aceita.
  2. C++ → `athiontotext.py`: subprocesso, e a saída passa num leitor Python que segue a regra do
     `slotProcessWhisperSpeech`: linha `[a>b]` abre a frase, `[a>b]txt` é um trecho. O oráculo é a regex da spec.
  3. C++ → `testar_conexao.py`: subprocesso; a primeira linha e o código de saída.
  4. Scripts → Athion V2: o falso confere o corpo do `transcribe` (`audio_uri`, `model`, `language`) e o `DELETE` do
     artefato; as fixtures seguem o formato do contrato 2.3, não a saída do próprio script.
  5. Scripts → agente do Spark: o falso confere `POST …/subir` e o `GET` até `no_ar`; o negativo é `erro`.
- **Boundary-coverage**: as cinco fronteiras, cada uma com um positivo e um negativo verdes.
- **Build & Smoke** (Scope LARGE):
  - Build: `source ~/CraftRoot/craft/craftenv.sh && cmake -S . -B build-craft -G Ninja -DBUILD_TESTING=ON &&
    cmake --build build-craft`.
  - Smoke: abrir o `kdenlive` do build com `--version`, que precisa sair sem crash, e rodar `athiontosrt.py` contra o
    gateway 8010 com um WAV de fala (2.2-E2E-001). As telas ficam para o dono (MAN-*).

## Risks / Trade-offs

- [O Craft não compila o fork nesta máquina, por falta de disco ou de dependência] → a task de BUILD para e vira
  pergunta ao dono; o Python segue verificável sozinho.
- [O `whisperLanguage` salvo é um nome] → chave separada, `athionLanguage`, que nunca é lida pelo Whisper.
- [A instância de transcrição do Spark é do Polyvox] → entrar como consumidor é o mesmo caminho da voz (D8). Se ela
  estiver parada, a subida leva minutos (prazo de 600 s).
- [Corte por frase] → aceito (NFR9), com o aviso na tela.

## Migration Plan

- O `kdenliverc` antigo, com `vosk` ou `whisper`, continua igual (`fromSetting`). O motor Athion só entra se o usuário
  marcar.
- Para voltar: marcar Whisper ou Vosk na tela. Para desfazer o código, `git revert` do merge.

## Open Questions

- NFR4 (tempo de 10 min de áudio): medir no smoke e registrar no card.
