---
workflow: bmad-testarch-test-design
mode: epic-level
epic: "Epic 2 — Legendas e edição por texto pelo Athion"
stories: ["2.1 — Escolher o motor Athion nas Configurações", "2.2 — Gerar legendas pelo Athion", "2.3 — Editar por texto pelo Athion"]
fonte: _bmad-output/planning-artifacts/epics-motor-athion.md · Epic 2 (WB #2802; 2.1 #2803, 2.2 #2804, 2.3 #2805)
data: 2026-12-24
---

# Test design — Epic 2: Legendas e edição por texto pelo Athion

## Resumo

24 cenários (P0 11 · P1 9 · P2 4). Três riscos altos (score 6):
- **R4/TECH-1**: um `else` esquecido manda o motor Athion para o caminho do Vosk.
- **R7/SEC-2**: o perfil do `kdenlive` não declara `transcribe` e o Athion recusa.
- **SEC-1**: o token vaza para o log do diálogo, o `kdenliverc` ou os argumentos do processo.

O C++ só se prova compilando (decisão D10 do dono: KDE Craft em `~/CraftRoot`). Por isso a escolha do motor fica numa
função livre, testada no `ctest` pelos três valores e por um valor desconhecido. As telas (Plugins, legendas, edição
por texto) não têm teste de UI automático neste fork: viram smoke manual do dono, no Kdenlive compilado.

## Riscos

| ID | Categoria | Risco | P | I | Score | Mitigação | Cenários |
|---|---|---|---|---|---|---|---|
| TECH-1 (R4) | TECH | Um ponto de escolha do motor cai no Vosk (ou no Athion) por `else` | 2 | 3 | 6 | `SpeechToTextEngine::fromSetting()` e `createSpeechToText()` únicos; todo ponto usa o enum em `switch`; valor desconhecido → Whisper | 2.1-UNIT-001, 2.1-UNIT-002, 2.1-MAN-002 |
| SEC-2 (R7) | SEC | O perfil `kdenlive` sem `transcribe` → `403` | 2 | 3 | 6 | `perfil_athion.json` declara `narrate` e `transcribe`; teste confere o perfil registrado | 2.2-INT-001, 2.2-E2E-001 |
| SEC-1 | SEC | O token aparece em stdout/stderr (que o diálogo mostra no log), em argumento ou no `kdenliverc` (NFR1) | 2 | 3 | 6 | os scripts leem o Keychain; mensagens sem o token; token-sentinela nas saídas | 2.2-UNIT-004, 2.3-UNIT-003, 2.1-INT-003 |
| TECH-2 (R6) | TECH | O venv do motor Athion pede torch ou o `requirements-whisper.txt` | 2 | 2 | 4 | `SpeechToTextAthion` sem dependências pesadas; usa o `athion-venv` da 1.1 (`getVenvPath`) | 2.1-UNIT-003 |
| TECH-3 | TECH | A saída do script não bate com o leitor C++ (`NN%|`, `[a>b]`), e a legenda ou o texto saem vazios | 2 | 2 | 4 | formato fixado em teste byte a byte contra os leitores atuais | 2.2-UNIT-002, 2.3-UNIT-001 |
| TECH-4 (R5) | TECH | Sem tempo por palavra, o corte por texto é por frase | 3 | 1 | 3 | aceito (NFR9); um trecho por frase; aviso na tela | 2.3-UNIT-001, 2.3-MAN-001 |
| OPS-1 | OPS | A instância de transcrição no Spark está parada, ou o `kdenlive` não é consumidor dela | 2 | 2 | 4 | o cliente liga a receita `vllm-whisper-large-v3-turbo` antes de pedir, como a voz na 1.2 | 2.2-INT-005, 2.2-E2E-001 |
| DATA-1 | DATA | Um artefato de áudio fica no Athion depois de falha ou cancelamento | 2 | 1 | 2 | liberar no `finally`; o cancelamento conta com o teto do perfil (RN7) | 2.2-INT-003 |
| PERF-1 | PERF | Tempo para transcrever 10 min de áudio (NFR4) | — | — | — | `UNKNOWN`: medir no E2E-001 e registrar | 2.2-E2E-001 |

TECH-1, SEC-2 e SEC-1: MITIGATE. TECH-2, TECH-3 e OPS-1: MONITOR. TECH-4 e DATA-1: DOCUMENT.

## NFR

| Categoria | Requisito | Limite | Cenário |
|---|---|---|---|
| Segurança | NFR1: token fora de toda saída e de argumento | zero ocorrências do token-sentinela | 2.2-UNIT-004, 2.3-UNIT-003 |
| Segurança | NFR2: o áudio vai só ao Athion configurado | base = endereço do argumento (padrão `127.0.0.1:8010`, D12) | 2.1-UNIT-004 |
| Confiabilidade | NFR3: a interface não congela | o trabalho roda em `QProcess`; o teste de conexão é assíncrono | 2.1-MAN-001 |
| Desempenho | NFR4: 10 min de áudio | `UNKNOWN` (medir) | 2.2-E2E-001 |
| Compatibilidade | NFR6: `whisper`/`vosk` continuam iguais | `fromSetting("vosk")` e `""` (o valor antigo do Vosk, D13) dão Vosk; `"whisper"` e `"xyz"` dão Whisper | 2.1-UNIT-001 |
| Manutenibilidade | NFR8: `pytest` contra Athion falso e `ctest` verde | suíte inteira verde | todos UNIT/INT |

## Cenários

| ID | Cenário | Nível | Prio | Risco | Origem |
|---|---|---|---|---|---|
| 2.1-UNIT-001 | `SpeechToTextEngine::fromSetting`: `"athion"`→Athion, `"vosk"` e `""`→Vosk (D13), `"whisper"` e `"desconhecido"`→Whisper | Unit (ctest) | P0 | TECH-1 | RN1, RN2 |
| 2.1-UNIT-002 | `createSpeechToText` devolve a subclasse certa para os três motores (`engineType()` confere) | Unit (ctest) | P0 | TECH-1 | RN2 |
| 2.1-UNIT-003 | `SpeechToTextAthion`: `getVenvPath()=="athion-venv"`, sem dependência de `requirements-whisper.txt`, `getInstalledModels()` não vazio, `speechLanguages()` em ISO 639-1 com "detectar" vazio | Unit (ctest) | P0 | TECH-2 | RN5, D11 |
| 2.1-UNIT-004 | `testar_conexao.py` usa o endereço recebido em argumento, com padrão `http://127.0.0.1:8010` | Unit | P1 | — | RN3, D12 |
| 2.1-INT-001 | `testar_conexao.py` contra o Athion falso no ar → "Athion ok — contrato X a Y", código 0 | Integração | P0 | — | RN4, AC2 |
| 2.1-INT-002 | Porta fechada → "o Athion não respondeu em <endereço>", código ≠ 0 | Integração | P0 | — | RN4, AC3 |
| 2.1-INT-003 | Sem token → mensagem que aponta o `gravar_token.py`; token recusado (`401`) → "o token do Kdenlive não foi aceito"; nenhum dos dois imprime o token | Integração | P1 | SEC-1 | RN4 |
| 2.1-INT-004 | Faixa anunciada abaixo de 2.3 → "o Athion anuncia contrato abaixo de 2.3 — atualize o Athion" | Integração | P1 | — | RN4 |
| 2.1-MAN-001 | Kdenlive compilado: Plugins › marcar "Athion" → página com endereço e "Testar conexão"; nada pede torch; o teste roda sem travar a tela | Manual (dono) | P1 | TECH-2 | AC1, AC2 |
| 2.1-MAN-002 | `kdenliverc` com `speechEngine=vosk` abre igual; com `athion`, legendas e edição por texto não mostram nada do Vosk | Manual (dono) | P1 | TECH-1 | AC4, AC5 |
| 2.2-UNIT-001 | Segmentos `verbose_json` → `.srt` (índice, início, fim, texto), em ordem de início; segmento sem texto é pulado | Unit | P0 | — | RN2 |
| 2.2-UNIT-002 | Evento `progresso` 37.6 → linha `38%|` no stdout, com flush; `fim` → `100%|` | Unit | P0 | TECH-3 | RN3 |
| 2.2-UNIT-003 | `language=Portuguese`/`pt` → `"pt"` no pedido; vazio ou "detectar" → campo vazio | Unit | P1 | — | RN4, D11 |
| 2.2-UNIT-004 | O token-sentinela não aparece em stdout/stderr no sucesso, na recusa e no erro de transporte | Unit | P0 | SEC-1 | RN1, NFR1 |
| 2.2-UNIT-005 | `max_line_width=N` quebra as legendas com `srt_equalizer` quando ele existe, e sem ele segue inteiro | Unit | P2 | — | RN5 |
| 2.2-INT-001 | Fluxo feliz por subprocesso, com os argumentos do diálogo: registra o perfil com `transcribe`, sobe o WAV, pede `transcribe` com `{audio_uri, model, language}`, lê o `verbose_json`, grava o `.srt`, libera o artefato | Integração | P0 | SEC-2 | RN1, RN2, AC1 |
| 2.2-INT-002 | Athion fora do ar → código 1, sem `.srt`, a mensagem diz que o Athion não respondeu e sugere um motor local | Integração | P0 | — | RN6, AC4 |
| 2.2-INT-003 | Evento `erro` ou recusa `403` → código 1, sem `.srt`, e o artefato do áudio é liberado | Integração | P1 | DATA-1 | RN2, RN6 |
| 2.2-INT-005 | A instância de transcrição é ligada (`POST …/receitas/vllm-whisper-large-v3-turbo/subir`, espera `no_ar`) antes do pedido | Integração | P1 | OPS-1 | D7/D8 (mesma receita do Polyvox) |
| 2.2-E2E-001 | Smoke real: `athiontosrt.py` com um WAV de fala em pt contra o gateway 8010 → `.srt` com texto; traços com `transcribe`; tempo medido (NFR4) | E2E | P1 | SEC-2, OPS-1, PERF-1 | AC1 |
| 2.2-MAN-001 | Kdenlive compilado: legendas de uma zona pelo Athion → aparecem na trilha; cancelar não importa nada | Manual (dono) | P2 | — | AC1, AC2 |
| 2.3-UNIT-001 | Para cada segmento: `[a>b]` e, na linha seguinte, `[a>b]texto`, com tempos em segundos e em ordem | Unit | P0 | TECH-3, TECH-4 | RN2 |
| 2.3-UNIT-002 | Falha → código 1 e nada no stdout que o leitor tome por texto | Unit | P1 | — | RN6, AC4 |
| 2.3-UNIT-003 | Token-sentinela fora de stdout/stderr | Unit | P0 | SEC-1 | RN1 |
| 2.3-INT-001 | `athiontotext.py` por subprocesso contra o Athion falso → a saída passa num leitor Python que imita `slotProcessWhisperSpeech` | Integração | P1 | TECH-3 | AC1 |
| 2.3-MAN-001 | Kdenlive compilado: transcrever um clipe → frases com tempo e o aviso de corte por frase; apagar duas frases e criar a sequência → os trechos somem; zona marcada → tempos batem | Manual (dono) | P2 | TECH-4 | AC1–AC3 |

## Execução

- `pytest data/scripts/athion/tests`, com o mesmo Python do `athion-venv` (≥ 3.12) e o `athion-client` do checkout
  local (como na 1.1). Cobertura ≥ 80% de linha e de branch sobre `data/scripts/athion/`.
- `ctest` no build do Craft: o teste novo do motor entra em `tests/`, ao lado dos testes atuais.
- O E2E-001 roda com o token do Keychain (já gravado na 1.1); o resultado e o tempo voltam para o card.
- Os MAN-* ficam com o dono, no Kdenlive compilado pelo Craft.

## Ajustes do modo autônomo

- A ligação da instância de transcrição (2.2-INT-005) não estava nas histórias. Entrou pela D7/D8 da 1.2: a mesma
  receita do Polyvox, no Spark.
- O idioma em ISO 639-1 vem da D11, e o endereço 8010 da D12.
