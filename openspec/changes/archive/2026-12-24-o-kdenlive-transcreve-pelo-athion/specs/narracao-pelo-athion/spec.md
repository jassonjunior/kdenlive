## MODIFIED Requirements

### Requirement: Narração pelo job do Bin
O `narrar.py` SHALL receber `<source> <output> <texto> <voz>` do job (`{source} {output} {param2} {param1}`), ler o texto de `{param2}`, registrar o perfil
`kdenlive` no Athion (habilidades `narrate` e `transcribe` — o mesmo perfil serve ao motor de transcrição do Épico 2) e pedir `narrate` com `voice_id = {param1}`; SHALL ler cada artefato `audio`,
liberá-lo no Athion e juntar os pedaços na ordem do `indice` num único WAV em `{output}`, saindo com 0. Em qualquer
falha SHALL sair com código ≠ 0, escrever a mensagem em stderr e não deixar `{output}`.

#### Scenario: Narração com uma voz do Polyvox
- **GIVEN** o Athion com a política `kdenlive` (`vozes_de: [polyvox]`), o token no cofre e um arquivo com um parágrafo
- **WHEN** o job roda `narrar.py <clipe> <saida.wav> <texto.txt> fernando`
- **THEN** `<saida.wav>` é um WAV com todos os pedaços, o perfil `kdenlive` foi registrado com `narrate` e `transcribe`, e cada artefato foi lido e liberado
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
