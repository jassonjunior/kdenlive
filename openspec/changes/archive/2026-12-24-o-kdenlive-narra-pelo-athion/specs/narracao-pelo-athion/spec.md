<!-- Rastreabilidade: AC → cenário → teste -->
| AC (proposal) | Cenário | Teste |
|---|---|---|
| AC1 — WAV no Bin, satélite `kdenlive` | Narração com uma voz do Polyvox · Pedaços na ordem | 1.1-INT-001, 1.1-UNIT-002, 1.1-E2E-001, 1.1-MAN-001 |
| AC2 — sem token | Sem token no Keychain | 1.1-UNIT-003 |
| AC3 — `gravar_token.py` | Gravar o token sem eco · Token por argumento é recusado | 1.1-INT-007 |
| AC4 — Athion fora do ar | Athion fora do ar | 1.1-INT-002 |
| AC5 — texto vazio | Texto vazio | 1.1-UNIT-001 |
| AC6 — instalar duas vezes | Instalar sem tocar nos outros jobs | 1.1-INT-006 |
| (RN5) recusa / erro no meio | Recusa do Athion · Erro no meio | 1.1-INT-003, 1.1-INT-004 |
| (RN7/NFR1) token fora das saídas | O token não aparece em saída nenhuma | 1.1-UNIT-004 |
| (RN2) só o gateway da casa | Endereço do gateway | 1.1-UNIT-005 |
| (RN10) venv próprio | Venv próprio do script | 1.1-INT-008 |
| (D8) voz só no Spark | Entrar na voz do Spark · Spark fora | test_voz_no_spark.py |
| 1.2 — lista e voz sumida | Lista das vozes do Polyvox · Voz que sumiu | test_voz_no_spark.py, test_instalar_job.py |

## ADDED Requirements

### Requirement: Narração pelo job do Bin
O `narrar.py` SHALL receber `<source> <output> <texto> <voz>` do job (`{source} {output} {param2} {param1}`), ler o texto de `{param2}`, registrar o perfil
`kdenlive` no Athion (habilidades `narrate`) e pedir `narrate` com `voice_id = {param1}`; SHALL ler cada artefato `audio`,
liberá-lo no Athion e juntar os pedaços na ordem do `indice` num único WAV em `{output}`, saindo com 0. Em qualquer
falha SHALL sair com código ≠ 0, escrever a mensagem em stderr e não deixar `{output}`.

#### Scenario: Narração com uma voz do Polyvox
- **GIVEN** o Athion com a política `kdenlive` (`vozes_de: [polyvox]`), o token no cofre e um arquivo com um parágrafo
- **WHEN** o job roda `narrar.py <clipe> <saida.wav> <texto.txt> fernando`
- **THEN** `<saida.wav>` é um WAV com todos os pedaços, o perfil `kdenlive` foi registrado com `narrate`, e cada artefato foi lido e liberado
- **AND** o pedido foi feito com o token do `kdenlive`

#### Scenario: Pedaços na ordem do índice
- **GIVEN** o Athion entregando os pedaços com `indice` 1, 0, 2
- **WHEN** a narração termina
- **THEN** o WAV tem os pedaços na ordem 0, 1, 2

#### Scenario: Pedaço com formato diferente
- **GIVEN** um pedaço com taxa de amostragem diferente dos outros
- **WHEN** a narração termina
- **THEN** o script sai com código ≠ 0 e não há `{output}`

#### Scenario: Texto vazio
- **GIVEN** um arquivo de texto vazio ou só com espaços
- **WHEN** o job roda
- **THEN** stderr diz "o arquivo de texto está vazio", o código é ≠ 0, não há `{output}` e o Athion não é chamado

#### Scenario: Sem token no Keychain
- **GIVEN** o cofre sem o token do `kdenlive`
- **WHEN** o job roda
- **THEN** stderr diz que o Kdenlive ainda não tem o token do Athion e cita `gravar_token.py`; código ≠ 0; sem `{output}`

#### Scenario: Athion fora do ar
- **GIVEN** nada escutando no endereço do gateway
- **WHEN** o job roda
- **THEN** stderr diz "o Athion não respondeu em <endereço>", o código é ≠ 0 dentro do tempo limite do cliente e não há `{output}`

#### Scenario: Recusa do Athion
- **GIVEN** o Athion recusando com `{codigo, motivo}` (ex.: `401 token-invalido`, `403 voz-de-outro-satelite`)
- **WHEN** o job roda
- **THEN** stderr traz o código da recusa e o motivo; código ≠ 0; sem `{output}`

#### Scenario: Erro no meio
- **GIVEN** o Athion entregando um `audio` e depois um evento `erro`
- **WHEN** o job roda
- **THEN** o código é ≠ 0, stderr traz o código do erro e não há `{output}` (nada parcial)

#### Scenario: Voz que sumiu
- **GIVEN** a lista do job com uma voz que o Polyvox apagou depois
- **WHEN** o job roda com ela e o Athion recusa `voz-desconhecida`
- **THEN** o código é ≠ 0, não há `{output}` e stderr manda atualizar a lista rodando o `instalar_job.py`

### Requirement: A voz roda no Spark
Antes de pedir `narrate`, o cliente SHALL entrar na receita de voz `omnivoice` do Spark pelo Athion
(`POST /v2/spark/receitas/omnivoice/subir`, a mesma receita do Polyvox) e SHALL esperar o estado `no_ar`
(consultando `GET /v2/spark/receitas/omnivoice`) até o prazo. Sem a voz no ar, SHALL falhar sem pedir a narração — o
pedido não vai ao Mac (oMLX).

#### Scenario: Entrar na voz do Spark
- **GIVEN** a receita `omnivoice` no ar no Spark, de outro dono
- **WHEN** o job roda
- **THEN** o `kdenlive` entra como consumidor da mesma instância e a narração é pedida depois disso

#### Scenario: Voz subindo
- **GIVEN** a receita `omnivoice` subindo
- **WHEN** o job roda
- **THEN** o cliente consulta até ela ficar no ar e só então narra; passando do prazo, falha sem `{output}`

#### Scenario: Spark fora
- **GIVEN** o Athion recusando a subida (`spark-fora`) ou a receita em `erro`
- **WHEN** o job roda
- **THEN** o código é ≠ 0, stderr traz o motivo, `narrate` não é pedido e não há `{output}`

### Requirement: O token não sai do cofre
O token SHALL ser lido do Keychain (serviço `org.kdenlive.athion`, conta `token`) e SHALL NOT aparecer em stdout, stderr,
mensagem de exceção, argumento de processo nem em `clipjobsettings.rc`. O `gravar_token.py` SHALL ler o token com
`getpass` e SHALL recusar token passado por argumento.

#### Scenario: O token não aparece em saída nenhuma
- **GIVEN** um token-sentinela no cofre e o Athion falso respondendo sucesso, recusa e erro de transporte
- **WHEN** o job roda em cada caso
- **THEN** o token-sentinela não aparece em stdout, stderr nem na mensagem de nenhuma exceção

#### Scenario: Gravar o token sem eco
- **GIVEN** o dono com um token gerado no Observatório
- **WHEN** roda `gravar_token.py` e cola o token
- **THEN** o token é lido por `getpass` e gravado no cofre, substituindo o anterior, e a saída só confirma a gravação

#### Scenario: Token por argumento é recusado
- **GIVEN** `gravar_token.py <qualquer-coisa>`
- **WHEN** roda
- **THEN** sai com código ≠ 0 sem gravar nada e diz que o token é colado, não passado por argumento

### Requirement: Endereço do gateway
O cliente SHALL falar só com `http://127.0.0.1:8010` (o gateway do LaunchAgent, o mesmo da Monetária); SHALL NOT falar
com o Spark nem com outro endereço. Os testes SHALL apontar para o Athion falso por parâmetro, não por configuração do
usuário.

#### Scenario: Endereço do gateway
- **GIVEN** o cliente sem parâmetro de teste
- **WHEN** monta o endereço
- **THEN** é `http://127.0.0.1:8010`

### Requirement: Instalação do job
O `instalar_job.py` SHALL criar (ou reaproveitar) o venv `~/Library/Application Support/kdenlive/athion-venv` com Python
≥ 3.12 por `uv`, instalar o `athion-client`, e gravar o job `athion-narracao` ("Narração (Athion)") em
`clipjobsettings.rc` do usuário: `Binary` = o python do venv, `Parameters` = `narrar.py {source} {output} {param2}
{param1}`, `Output` = `wav`, `Param1Type` = `list` com as vozes que o Athion libera ao `kdenlive` (`Param1List`, de `GET /v2/vozes`), `Param2Type` = `file` (o texto). SHALL fazer backup do
arquivo antes de gravar, SHALL NOT alterar nenhuma linha de outro job, e rodar de novo SHALL NOT duplicar.

#### Scenario: Instalar sem tocar nos outros jobs
- **GIVEN** um `clipjobsettings.rc` com outros jobs e comentários
- **WHEN** o instalador roda duas vezes
- **THEN** existe uma só entrada `athion-narracao` em cada grupo, todas as linhas dos outros jobs continuam iguais byte a byte, e há um backup do arquivo original

#### Scenario: Arquivo ainda não existe
- **GIVEN** nenhum `clipjobsettings.rc` do usuário
- **WHEN** o instalador roda
- **THEN** o arquivo é criado só com o job `athion-narracao`

#### Scenario: Lista das vozes do Polyvox
- **GIVEN** o token gravado e o Athion liberando as vozes do Polyvox ao `kdenlive`
- **WHEN** o instalador roda
- **THEN** o `Param1List` tem os ids dessas vozes, na ordem do Athion; sem token ou sem vozes, o instalador falha e não grava o job

#### Scenario: Venv próprio do script
- **GIVEN** `uv` disponível
- **WHEN** o instalador roda
- **THEN** o venv tem Python ≥ 3.12 com o `athion-client`, e o `Binary` do job aponta para o python dele

## Edge Cases
- Texto com acentos e quebras de linha: lido em UTF-8, enviado como está.
- voz (`{param1}`) vazia: erro "escolha uma voz", sem chamar o Athion.
- `{output}` já existente: sobrescrito só no fim, por arquivo temporário renomeado (o job já escolhe um nome livre).
- Nenhum pedaço `audio` antes do `fim`: erro, sem `{output}`.

## Test Data
- Token-sentinela: a constante `SENTINELA` de `data/scripts/athion/tests/conftest.py` (um valor falso, nunca um token real).
- Pedaços: WAV PCM 16 bits mono 24 kHz de 0,1 s cada; um pedaço a 16 kHz para o caso divergente.
- `.rc` de teste: os jobs `stabilize`, `custom` e um comentário, copiados de `data/clipjobsettings.rc`.
