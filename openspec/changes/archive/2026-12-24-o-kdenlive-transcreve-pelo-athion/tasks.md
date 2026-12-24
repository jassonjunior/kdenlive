## 1. O motor Athion nas Configurações (Story 2.1)

- [x] 1.1 (CONTRACT-RED) `tests/test_testar_conexao.py`: rodar `testar_conexao.py address=<url>` como subprocesso contra o Athion falso. <!-- wb:#2917 01a2a8ac-5f34-7492-a263-8ed4743fdf09 -->
  - Positivo: "Athion ok — contrato 2.0 a 2.5" e código 0.
  - Negativos, todos com código ≠ 0 e sem o token-sentinela na saída: porta fechada, `401`, cofre vazio, faixa até 2.2.
  - Sem `address`, o padrão é 8010.
  - `token=` em argumento sai com código 2.
  - Cobre 2.1-UNIT-004 e 2.1-INT-001..004.
- [x] 1.2 (GREEN) `testar_conexao.py`; `ligar_receita` no `cliente.py`; o `conftest.py` ganha `/health` e a faixa. <!-- wb:#2918 01a2a8ac-5feb-7674-8e92-c910086d143e -->
- [x] 1.3 (RED) `tests/speechenginetest.cpp` (Catch2): `fromSetting` com `athion`, `vosk`, `whisper`, vazio e `xyz`; `createSpeechToText` nos três motores; `SpeechToTextAthion` com `getVenvPath`, sem `requirements-whisper`, um modelo, idiomas em ISO (2.1-UNIT-001..003). <!-- wb:#2919 01a2a8ac-60a6-7372-a4cf-7e7022b8806b -->
- [x] 1.4 (GREEN) C++: <!-- wb:#2920 01a2a8ac-615b-7363-a269-83d1932ca0f8 -->
  - `EngineAthion` e `fromSetting` em `definitions.h/.cpp`;
  - `athionAddress` e `athionLanguage` no `kcfg`;
  - `speechtotextathion.{h,cpp}` e `speechtotextfactory.{h,cpp}`, no `CMakeLists.txt`.
- [x] 1.5 (GREEN) Os pontos de escolha do motor passam a usar o enum (`switch`), em `speechdialog.cpp`, `textbasededit.cpp` e `pluginssettings.cpp`. A tela de Plugins ganha o botão "Athion" e a página com o endereço e "Testar conexão" (`configspeech_ui.ui`; `QProcess` assíncrono). <!-- wb:#2921 01a2a8ac-6212-748a-8643-38894c405687 -->
- [x] 1.6 (GREEN) `instalar_job.py` cria o venv com `uv venv --seed` (o `pip3` que o `checkSetup` confere); `requirements.txt` com `srt`; teste do instalador atualizado. <!-- wb:#2922 01a2a8ac-62ca-716c-9aa1-9d3f9c611592 -->
- [x] 1.7 (REFACTOR) Nenhuma comparação com `"whisper"`/`"vosk"` fora do `fromSetting`, conferida por `grep`. SPDX/REUSE nos arquivos novos. <!-- wb:#2923 01a2a8ac-6380-7761-a46c-15f523332d7a -->

## 2. Legendas pelo Athion (Story 2.2)

- [x] 2.1 (CONTRACT-RED) `tests/test_athiontosrt_subprocesso.py`: rodar `athiontosrt.py a.wav a.srt address=<url> language=pt` contra o Athion falso. <!-- wb:#2924 01a2a8ac-6437-726c-a3b4-50ce647dffa2 -->
  - Na saída, `50%|` e `100%|`; o `.srt` que o `srt.parse` lê.
  - O Athion falso confere o perfil com `transcribe`, o upload `audio/wav`, o `transcribe` com `{audio_uri, model: "mlx_whisper", language: "pt"}` (D14), a receita `vllm-whisper-large-v3-turbo` ligada antes do pedido e o `DELETE` do artefato.
  - Negativos, todos com código 1 e sem `.srt`: fora do ar (a mensagem sugere um motor local), `erro` (o artefato é liberado), `403`, receita em `erro`.
  - Cobre 2.2-INT-001..005.
- [x] 2.2 (RED) `tests/test_transcrever.py`. <!-- wb:#2925 01a2a8ac-64ea-73d6-819c-82490e7a138f -->
  - Segmentos ordenados, sem os vazios.
  - `progresso` limitado entre 0 e 100.
  - `fim` sem JSON vira falha.
  - Idioma `pt`, ou `null` para vazio.
  - `max_line_width` com e sem `srt_equalizer`.
  - WAV inexistente.
  - Chave desconhecida e `token=` saem com código 2.
  - O token-sentinela não vaza.
  - Cobre 2.2-UNIT-001..005.
- [x] 2.3 (GREEN) `transcrever.py` e `athiontosrt.py`; `perfil_athion.json` com `transcribe`. <!-- wb:#2926 01a2a8ac-65a9-7102-99f5-c0ada9cbb60c -->
- [x] 2.4 (GREEN) C++: o ramo do Athion no `SpeechDialog`. <!-- wb:#2927 01a2a8ac-665d-746c-b994-4ecce0fdca33 -->
  - A lista de idiomas vem do motor (`athionLanguage`).
  - Ficam escondidos o dispositivo, o FP16, o Seamless e o traduzir.
  - Os argumentos são `subtitleScript() <wav> <m_tmpSrtPath> address=… language=… [max_line_width]`.
  - O progresso passa por `slotProcessWhisperProgress`.
- [x] 2.5 (REFACTOR) As mensagens de falha ficam num lugar só, no `cliente.py`, e a sugestão de motor local aparece uma vez só. <!-- wb:#2928 01a2a8ac-6716-774b-9ba3-9fbf297ebf94 -->

## 3. Edição por texto pelo Athion (Story 2.3)

- [x] 3.1 (CONTRACT-RED) `tests/test_athiontotext_subprocesso.py`: rodar `athiontotext.py a.wav address=<url>` como subprocesso. <!-- wb:#2929 01a2a8ac-67cb-712d-9fb9-bca193c05e1f -->
  - Positivo: a saída passa no leitor que imita o `slotProcessWhisperSpeech` (frase `[a>b]` e trecho `[a>b]txt`).
  - Negativo: `403` sai com código 1, sem nenhuma linha `[` no stdout.
  - Cobre 2.3-INT-001 e 2.3-UNIT-002.
- [x] 3.2 (RED) `tests/test_athiontotext.py`: formato byte a byte (`[0.0>1.5]`, `[0.0>1.5]Olá`), ordem e token-sentinela (2.3-UNIT-001 e 2.3-UNIT-003). <!-- wb:#2930 01a2a8ac-6883-774b-bc7c-78b413cfb23f -->
- [x] 3.3 (GREEN) `athiontotext.py`. <!-- wb:#2931 01a2a8ac-693e-727a-8ea5-b6909c20e46b -->
- [x] 3.4 (GREEN) C++: o ramo do Athion no `TextBasedEdit` (`startRecognition`, `updateEngine`, a lista de idiomas), o aviso "corte por frase" e o "traduzir" desligado. <!-- wb:#2932 01a2a8ac-69f0-7046-ab36-0ef4dccc4ce3 -->
- [x] 3.5 (REFACTOR) Os dois executáveis compartilham a leitura de argumentos (`transcrever.py`). <!-- wb:#2933 01a2a8ac-6aa9-7788-aaf3-cd6f7d6200d1 -->

## 4. Quality Gate

- [x] 4.1 Suíte inteira verde: `pytest data/scripts/athion/tests` e `ctest` no build do Craft.
- [x] 4.2 (COVERAGE) `--cov=data/scripts/athion --cov-branch` ≥ 80% de linha e de branch.
- [x] 4.3 (BOUNDARY-COVERAGE) As cinco fronteiras da proposal, cada uma com positivo e negativo verdes: C++→`athiontosrt.py`, C++→`athiontotext.py`, C++→`testar_conexao.py`, scripts→Athion V2, scripts→agente do Spark.
- [x] 4.4 (BUILD) `cmake --build build-craft` sem erro (Kdenlive compilado pelo KDE Craft, D10).
- [x] 4.5 (SMOKE)
  - `build-craft/bin/kdenlive --version` sai sem crash.
  - `athiontosrt.py` contra `127.0.0.1:8010` com um WAV de fala gera um `.srt` com texto, vindo do Spark (2.2-E2E-001). O tempo vai para o card (NFR4).

### Resultado do Quality Gate (24/12/2026)

- 4.1: `pytest` 106 verdes. `ctest` (MLT do Craft) 38 de 42 verdes, com o `speechenginetest`; `effectstest`, `filetest`,
  `mixtest` e `titlertest` falham igual no `master` (base tirada por `git archive master`, mesmo build), então não vêm
  desta change.
- 4.2: 97% de linha e branch em `data/scripts/athion/` (sem `tests/`); `testar_conexao.py` 95% com os casos em processo.
- 4.3: as cinco fronteiras com positivo e negativo nos testes; as três dos scripts também contra o Athion real (smoke).
- 4.4: `cmake --build` sem erro no build do Craft.
- 4.5: `kdenlive --version` → `kdenlive 27.03.70`. `athiontosrt.py` contra a 8010: o `.srt` trouxe o texto falado, com
  o oMLX do Mac fora do ar (veio do Spark). NFR4: 10 min de áudio em 12 s (71 legendas). O primeiro smoke mostrou o
  `model: null` caindo no provider sintético do Athion → D14 (`model: "mlx_whisper"`).
