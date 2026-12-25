## Origem

- Épico: `_bmad-output/planning-artifacts/epics-motor-athion.md` · Epic 2 — Legendas e edição por texto pelo Athion (WB #2802)
- História: `_bmad-output/planning-artifacts/epics-motor-athion.md` · Epic 2 · Story 2.1 (WB #2803)
- História: `_bmad-output/planning-artifacts/epics-motor-athion.md` · Epic 2 · Story 2.2 (WB #2804)
- História: `_bmad-output/planning-artifacts/epics-motor-athion.md` · Epic 2 · Story 2.3 (WB #2805)
- Test design: `_bmad-output/test-artifacts/test-design-epic-2.md`
- Base: `openspec/specs/narracao-pelo-athion/spec.md` (cliente, token e perfil da 1.1; a receita no Spark da 1.2)

## Why

O Kdenlive só transcreve com Vosk ou Whisper rodando no Mac, e o Whisper exige torch e um modelo de 1,4 GB. O Athion
já transcreve com o Whisper do Spark (a habilidade `transcribe`, que o Polyvox usa), e a política do satélite
`kdenlive` já existe. Falta o Kdenlive escolher o Athion como motor e falar com ele.

Há C++ desta vez: o motor é uma string comparada com `"whisper"` em 14 pontos, e o `else` de cada um vai para o Vosk.
Um terceiro motor obriga a mexer nesses pontos. O C++ fica restrito a esses pontos, e o trabalho com o Athion vai para
os scripts Python. Os scripts imprimem a mesma saída que os do Whisper, então os leitores C++ que já existem continuam
servindo.

## What Changes

- **C++** (Story 2.1):
  - o motor `athion` no enum e no `kcfg`, com o endereço do Athion (`athionAddress`, padrão `http://127.0.0.1:8010`, D12);
  - `SpeechToTextEngine::fromSetting()` e `createSpeechToText()`, que substituem as comparações espalhadas por um
    `switch`, com valor desconhecido indo para o Whisper;
  - a subclasse `SpeechToTextAthion`, que usa o venv `athion-venv` da 1.1 e não pede torch;
  - na tela de Plugins, o botão "Athion" e a página com o endereço e "Testar conexão".
- **C++** (Stories 2.2 e 2.3): no diálogo de legendas e na edição por texto, o ramo do Athion. Ele roda os scripts com
  o endereço e o idioma (código ISO 639-1, D11) e esconde as opções que só valem no Whisper local (dispositivo, FP16,
  Seamless, traduzir). Na edição por texto, um aviso de que o corte é por frase.
- **Python** em `data/scripts/athion/`:
  - `transcrever.py`, o módulo comum: sobe o WAV, liga a instância `vllm-whisper-large-v3-turbo` no Spark (a mesma
    receita do Polyvox), pede `transcribe`, lê o `verbose_json` e libera o artefato;
  - `athiontosrt.py`, que grava o `.srt` e imprime o progresso `NN%|`;
  - `athiontotext.py`, que imprime `[a>b]` e `[a>b]frase`;
  - `testar_conexao.py`;
  - `perfil_athion.json`, que passa a declarar `transcribe`;
  - os testes.
- **Instalador**: o `instalar_job.py` cria o venv com `--seed`, porque o Kdenlive confere o `pip3` do venv.
- **Teste C++**: `tests/speechenginetest.cpp`, que percorre os três motores e um valor desconhecido.

## Capabilities

### New Capabilities
- `transcricao-pelo-athion`: o motor Athion de reconhecimento de fala no Kdenlive. Cobre a escolha do motor, o teste
  de conexão, as legendas automáticas e a edição por texto.

### Modified Capabilities
- `narracao-pelo-athion`: o perfil que o Kdenlive registra passa a declarar `transcribe` além de `narrate`.

## Contracts / Boundaries

1. **Kdenlive (C++) → `athiontosrt.py`**: os argumentos e a saída. `<wav> <srt> address=<url> [language=<iso>]
   [max_line_width=N]`; no stdout, linhas `NN%|`; no fim, o `.srt` no caminho pedido, e código 0, ou código 1 sem
   `.srt`.
2. **Kdenlive (C++) → `athiontotext.py`**: `<wav> address=<url> [language=<iso>]`; no stdout, pares de linhas
   `[a>b]` e `[a>b]frase`, que o `slotProcessWhisperSpeech` lê.
3. **Kdenlive (C++) → `testar_conexao.py`**: `address=<url>`; uma linha de estado no stdout, com código 0 (ok) ou
   ≠ 0 (falha).
4. **Scripts → Athion V2** (contrato 2.3): os artefatos `audio/wav`, a habilidade `transcribe` com
   `{audio_uri, model, language}`, os eventos `progresso`, `erro` e `fim` com o artefato JSON `verbose_json`
   (`segments[{start,end,text}]`), e o `ler_faixa`.
5. **Scripts → agente do Spark pelo Athion**: `/v2/spark/receitas/vllm-whisper-large-v3-turbo` (subir e consultar o
   estado até `no_ar`).

Scope: LARGE

## Impact

- C++: `src/definitions.h`, `src/kdenlivesettings.kcfg`, `src/pythoninterfaces/` (subclasse nova, fábrica),
  `src/dialogs/settings/pluginssettings.cpp`, `src/ui/configspeech_ui.ui`, `src/dialogs/speechdialog.cpp`,
  `src/dialogs/textbasededit.cpp`, `tests/`.
- Python: `data/scripts/athion/`.
- Build: o Kdenlive compilado pelo KDE Craft em `~/CraftRoot` (D10). O Vosk e o Whisper locais não mudam (NFR6).
