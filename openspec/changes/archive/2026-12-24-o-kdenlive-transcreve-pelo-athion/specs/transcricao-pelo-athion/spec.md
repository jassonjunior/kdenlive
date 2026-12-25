## ADDED Requirements

### Requirement: Escolha do motor de reconhecimento de fala
O valor `speechEngine` SHALL ser convertido no enum por uma função única, `SpeechToTextEngine::fromSetting()`:
- `"athion"` → `EngineAthion`;
- `"vosk"` e vazio → `EngineVosk` (vazio é o valor que a tela de Plugins gravava para o Vosk; D13);
- qualquer outro valor, inclusive `"whisper"` → `EngineWhisper`, o padrão do `kcfg`.

A tela de Plugins SHALL gravar o valor por `SpeechToTextEngine::toSetting()` (`"vosk"`, `"whisper"` ou `"athion"`).

`createSpeechToText()` SHALL devolver, para cada enum, a subclasse cujo `engineType()` é esse enum. Todo ponto do
Kdenlive que escolhe o motor (diálogo de legendas, edição por texto, Configurações › Plugins) SHALL decidir por esse
enum, tratando os três valores; nenhum valor desconhecido SHALL cair no Vosk por omissão.

#### Scenario: Os três motores
- **GIVEN** `speechEngine` igual a `athion`, `vosk` ou `whisper`
- **WHEN** `fromSetting` e `createSpeechToText` são chamados
- **THEN** o enum é `EngineAthion`, `EngineVosk` ou `EngineWhisper`, e o `engineType()` do objeto criado é o mesmo enum

#### Scenario: Valor desconhecido
- **GIVEN** `speechEngine` igual a `"xyz"`
- **WHEN** `fromSetting` é chamado
- **THEN** o resultado é `EngineWhisper`, nunca `EngineVosk` nem `EngineAthion`

#### Scenario: Valor vazio de um kdenliverc antigo
- **GIVEN** `speechEngine` vazio, como a tela de Plugins gravava ao escolher o Vosk
- **WHEN** `fromSetting` é chamado
- **THEN** o resultado é `EngineVosk`, e quem usava o Vosk continua no Vosk

### Requirement: O motor Athion não pede modelo local
`SpeechToTextAthion` SHALL:
- usar o venv `athion-venv` da 1.1 (`getVenvPath()`);
- não declarar nenhum arquivo de requisitos do Whisper nem o torch;
- listar um único "modelo", `whisper-large-v3-turbo (Spark)`;
- oferecer os idiomas em código ISO 639-1, com "Autodetect" valendo vazio (D11);
- localizar os scripts `athion/athiontosrt.py`, `athion/athiontotext.py` e `athion/testar_conexao.py`.

#### Scenario: Subclasse do Athion
- **GIVEN** o motor Athion
- **WHEN** a subclasse é criada
- **THEN** `getVenvPath()` é `athion-venv`; nenhuma dependência tem `requirements-whisper`; `getInstalledModels()` tem um item; `speechLanguages()` mapeia "Portuguese" para `pt` e "Autodetect" para vazio

#### Scenario: Script ausente
- **GIVEN** a instalação sem `athion/athiontosrt.py`
- **WHEN** `subtitleScript()` é chamado
- **THEN** o resultado é vazio, e o diálogo trata isso como motor não configurado (não roda nada)

### Requirement: Testar a conexão com o Athion
`testar_conexao.py address=<url>` SHALL consultar a faixa de contrato do Athion com o token do Keychain e escrever uma
única linha no stdout:
- "Athion ok — contrato <min> a <max>" com código 0, quando a faixa cobre 2.3;
- código ≠ 0 nos demais casos: "o Athion não respondeu em <endereço>", "o token do Kdenlive não foi aceito",
  "o Athion anuncia contrato abaixo de 2.3 — atualize o Athion" e "o Kdenlive ainda não tem o token — rode
  gravar_token.py".

Sem `address`, o endereço SHALL ser `http://127.0.0.1:8010` (D12). O token SHALL NOT aparecer em nenhuma saída.

#### Scenario: Athion no ar
- **GIVEN** o Athion falso anunciando a faixa 2.0 a 2.5 e o token no cofre
- **WHEN** o script roda
- **THEN** o stdout é "Athion ok — contrato 2.0 a 2.5" e o código é 0

#### Scenario: Athion fora do ar
- **GIVEN** nada escutando no endereço
- **WHEN** o script roda
- **THEN** o stdout diz "o Athion não respondeu em <endereço>" e o código é ≠ 0

#### Scenario: Token recusado ou ausente
- **GIVEN** o Athion respondendo `401 token-invalido`, ou o cofre vazio
- **WHEN** o script roda
- **THEN** a linha é "o token do Kdenlive não foi aceito" ou a que manda rodar `gravar_token.py`; código ≠ 0; o token-sentinela não aparece

#### Scenario: Contrato antigo
- **GIVEN** o Athion anunciando a faixa 2.0 a 2.2
- **WHEN** o script roda
- **THEN** a linha manda atualizar o Athion e o código é ≠ 0

### Requirement: Transcrição pelo Athion
O módulo `transcrever.py` SHALL, nesta ordem:
1. registrar o perfil `kdenlive`;
2. entrar na receita `vllm-whisper-large-v3-turbo` do Spark e esperar `no_ar`, como a voz na 1.2;
3. subir o WAV como artefato `audio/wav`;
4. pedir `transcribe` com `{audio_uri, model: "mlx_whisper", language}` — o backend que o Athion manda ao Spark; `null` cai no provider sintético (D14), repassando cada `progresso` a quem chamou;
5. ler o artefato JSON do evento `fim` e devolver os segmentos `{start, end, text}`, ordenados por `start`, sem os de
   texto vazio.

O artefato do áudio SHALL ser liberado no fim, com sucesso ou não. `language` SHALL ir como código ISO 639-1, ou
`null` em "detectar". Recusa, evento `erro`, falta do `verbose_json`, instância em `erro` e Athion fora do ar SHALL
virar `FalhaDoAthion`, com mensagem legível e sem o token.

#### Scenario: Transcrição com sucesso
- **GIVEN** o Athion falso com a instância no ar e dois segmentos fora de ordem e um vazio
- **WHEN** `transcrever(wav, language="pt")` roda
- **THEN** o perfil foi registrado com `transcribe`, o pedido levou `language: "pt"`, voltam dois segmentos em ordem de `start`, e o artefato do áudio foi liberado

#### Scenario: Evento de erro
- **GIVEN** o Athion entregando `progresso` e depois `erro`
- **WHEN** a transcrição roda
- **THEN** sobe `FalhaDoAthion` com o código do erro, e o artefato do áudio foi liberado

### Requirement: Legendas automáticas pelo Athion
`athiontosrt.py` SHALL:
- receber `<wav> <srt> address=<url> [language=<iso>] [max_line_width=N] [max_line_count=N]`;
- escrever `NN%|`, com flush, no stdout a cada `progresso` e `100%|` no fim;
- gravar o `.srt` (`srt.compose`) em `<srt>`, quebrando as linhas com `srt_equalizer` quando `max_line_width` vem e o
  módulo existe, e sair com 0.

Em falha SHALL sair com 1, sem `<srt>`, e com a mensagem no stderr terminando em "use um motor local (Whisper ou Vosk)
em Configurações › Plugins".

#### Scenario: Legendas geradas
- **GIVEN** o Athion falso com segmentos `[0.0–1.5 "Olá"]` e `[1.5–3.0 "mundo"]` e progresso 50
- **WHEN** o diálogo roda `athiontosrt.py a.wav a.srt address=<url> language=pt`
- **THEN** o stdout tem `50%|` e `100%|`, `a.srt` tem as duas legendas com esses tempos, e o código é 0

#### Scenario: Athion fora do ar nas legendas
- **GIVEN** nada no endereço
- **WHEN** o script roda
- **THEN** o código é 1, não há `a.srt`, e o stderr diz que o Athion não respondeu e sugere um motor local

### Requirement: Edição por texto pelo Athion
`athiontotext.py <wav> address=<url> [language=<iso>]` SHALL escrever no stdout, para cada segmento em ordem, a linha
`[<start>><end>]` e, logo abaixo, `[<start>><end>]<texto>`, com os tempos em segundos e o texto sem espaços nas pontas.
É um só trecho por frase: o corte por frase da NFR9. Em falha SHALL sair com 1 sem escrever nenhuma linha `[` no stdout,
e com a mensagem no stderr.

#### Scenario: Frases com tempo
- **GIVEN** os segmentos `[0.0–1.5 " Olá "]` e `[2.0–3.25 "mundo"]`
- **WHEN** o script roda
- **THEN** o stdout é `[0.0>1.5]`, `[0.0>1.5]Olá`, `[2.0>3.25]`, `[2.0>3.25]mundo`, e o código é 0

#### Scenario: Recusa na edição por texto
- **GIVEN** o Athion recusando `403`
- **WHEN** o script roda
- **THEN** o código é 1, o stdout não tem linha começando com `[`, e o stderr traz o código da recusa

### Requirement: O token não vai para a tela do Kdenlive
Os scripts deste motor SHALL ler o token do Keychain (`org.kdenlive.athion`/`token`). O Kdenlive SHALL NOT passar
o token em argumento, gravá-lo no `kdenliverc` nem mostrá-lo na tela. Nenhuma saída dos scripts SHALL conter o
token.

#### Scenario: Sentinela fora das saídas
- **GIVEN** o token-sentinela no cofre e o Athion falso recusando, aceitando ou fora do ar
- **WHEN** `athiontosrt.py`, `athiontotext.py` e `testar_conexao.py` rodam
- **THEN** o sentinela não aparece em stdout, stderr nem nos arquivos gravados

#### Scenario: Token por argumento é ignorado
- **GIVEN** um argumento `token=<x>`
- **WHEN** um dos scripts roda
- **THEN** o script sai com 2 (uso errado) sem chamar o Athion

## Edge Cases
- Segmento com `start == end` ou texto só de espaços: é pulado.
- `progresso` acima de 100 ou negativo: limitado a 0–100.
- O `fim` sem artefato `application/json`: falha "o Athion não devolveu o resultado da transcrição".
- Endereço com barra no fim (`http://127.0.0.1:8010/`): funciona igual.
- WAV inexistente: código 1, "o áudio não existe", sem chamar o Athion.

## Test Data
- O token-sentinela fixo do `conftest.py` (`SENTINELA`) no cofre em memória.
- Segmentos: `{"start":1.5,"end":3.0,"text":"mundo"}`, `{"start":0.0,"end":1.5,"text":" Olá "}`, `{"start":3.0,"end":3.0,"text":" "}`.
- Faixas: `{"minimo":"2.0","maximo":"2.5"}` (ok) e `{"minimo":"2.0","maximo":"2.2"}` (antigo).
- Recusas: `401 token-invalido`, `403 habilidade-nao-permitida`.
- WAV: 0,5 s de silêncio, 16 kHz, mono, 16 bits (gerado pelo `wave` no teste).

## Contracts
- **C++ → athiontosrt.py**: argv[1] = WAV existente; argv[2] = caminho do `.srt`; depois, pares `chave=valor` com
  chaves em {`address`, `language`, `max_line_width`, `max_line_count`}; chave desconhecida → código 2. Progresso:
  uma linha por evento, `^\d{1,3}%\|`. Resultado: código 0 com o `.srt` válido, ou 1 sem ele.
- **C++ → athiontotext.py**: argv[1] = WAV; chaves em {`address`, `language`}. Saída: pares de linhas
  `^\[\d+(\.\d+)?>\d+(\.\d+)?\]$` e `^\[\d+(\.\d+)?>\d+(\.\d+)?\].+$`, com os mesmos tempos.
- **C++ → testar_conexao.py**: chave `address`; uma linha no stdout; código 0 só no "Athion ok".
- **Scripts → Athion V2**: o upload devolve `{id, uri}`; `transcribe` recebe `{audio_uri: uri, model: "mlx_whisper",
  language: iso|null}`; os eventos têm `tipo` em {`progresso` (`percentual`: número), `erro` (`codigo`, `motivo`),
  `fim` (`artefatos[]` com `id`, `uri`, `mime`)}; o `verbose_json` tem `segments[]` de `{start: número, end: número,
  text: texto}`.
- **Scripts → agente do Spark**: `POST /v2/spark/receitas/vllm-whisper-large-v3-turbo/subir` e depois o `GET` dela;
  o `estado` é um de {`subindo`, `no_ar`, `erro`}.
