---
workflow: bmad-testarch-test-design
mode: epic-level (escopo restrito à Story 1.1)
epic: "Epic 1 — Narração com as vozes do Polyvox"
story: "1.1 — Narrar um texto com uma voz de sistema pelo Athion"
fonte: _bmad-output/planning-artifacts/epics-motor-athion.md · Epic 1 · Story 1.1 (WB #2800)
data: 2026-12-24
---

# Test design — Story 1.1: Narrar um texto com uma voz de sistema pelo Athion

Escopo: **só a Story 1.1** (o TEA não tem modo por história; rodado em nível de épico e restrito a ela). A 1.2 terá o
seu na vez dela.

## Resumo

13 cenários (P0 7 · P1 4 · P2 2). Dois riscos altos (score 6): o token vazar (SEC-1) e o instalador estragar os jobs
que o dono já tem em `clipjobsettings.rc` (DATA-1). O critério "o WAV aparece no Bin" não é testável nesta máquina —
o Kdenlive não está instalado (decisão D3 do dono, 24/12/2026): fica no smoke manual 1.1-MAN-001; a prova automática
roda o script com os mesmos argumentos que o `CustomJobTask` passa (`src/jobs/customjobtask.cpp:244-265`).

## Riscos

| ID | Categoria | Risco | P | I | Score | Mitigação | Cenários |
|---|---|---|---|---|---|---|---|
| SEC-1 | SEC | O token aparece em stdout, stderr, exceção, argumento de processo ou `clipjobsettings.rc` (NFR1, RN7) | 2 | 3 | 6 | o token só existe na memória do processo; mensagens montadas sem ele; teste com token-sentinela em todas as saídas | 1.1-UNIT-004, 1.1-INT-007 |
| DATA-1 | DATA | O instalador apaga ou altera um job do dono em `clipjobsettings.rc` (RN6) | 2 | 3 | 6 | edição linha a linha (sem reescrever o INI), backup antes de gravar, idempotente | 1.1-INT-006 |
| TECH-1 | TECH | Pedaços de WAV com formatos diferentes, ou fora de ordem, viram um arquivo corrompido (RN4) | 2 | 2 | 4 | juntar pelo `indice`; formato divergente é erro | 1.1-UNIT-002 |
| OPS-1 | OPS | Athion fora do ar ou lento trava o job sem mensagem (RN5, NFR5) | 2 | 2 | 4 | tempo limite do cliente; mensagem com o endereço | 1.1-INT-002 |
| TECH-2 | TECH | O venv próprio não instala o `athion-client` (rede/ssh da tag) (RN10) | 2 | 2 | 4 | instalador aceita o caminho local do `athion-client`; falha clara | 1.1-INT-008 |
| OPS-2 | OPS | Uma voz de sistema da lista não existe no TTS real | 2 | 1 | 2 | o smoke real narra com cada voz da lista | 1.1-E2E-001 |

SEC-1 e DATA-1 com mitigação definida (MITIGATE). TECH-1, OPS-1, TECH-2 (MONITOR); OPS-2 (DOCUMENT).

## NFR

| Categoria | Requisito | Limite | Cenário |
|---|---|---|---|
| Segurança | NFR1/RN7 — token fora de toda saída | zero ocorrências do token-sentinela | 1.1-UNIT-004 |
| Segurança | NFR2/RN2 — só o gateway da casa | base = `http://127.0.0.1:8010` | 1.1-UNIT-005 |
| Confiabilidade | NFR5 — tempo limite da narração | `UNKNOWN` (medir no smoke real; o limite do cliente vale até lá) | 1.1-INT-002, 1.1-E2E-001 |
| Manutenibilidade | NFR8 — pytest contra Athion falso | sucesso, fora do ar, recusa, resposta inválida | 1.1-INT-001..004 |

## Cenários

| ID | Cenário | Nível | Prio | Risco | Origem |
|---|---|---|---|---|---|
| 1.1-UNIT-001 | Arquivo de texto vazio ou só espaços → "o arquivo de texto está vazio", sai ≠ 0, sem `{output}`, sem chamar o Athion | Unit | P0 | — | RN3, AC5 |
| 1.1-UNIT-002 | Pedaços entregues fora de ordem viram um WAV na ordem do `indice`; pedaço com formato diferente → erro, sem `{output}` | Unit | P0 | TECH-1 | RN4 |
| 1.1-UNIT-003 | Sem token no cofre → mensagem da RN5 com `gravar_token.py`, sai ≠ 0, sem `{output}` | Unit | P0 | — | RN5, AC2 |
| 1.1-UNIT-004 | Token-sentinela nunca aparece em stdout, stderr nem na mensagem de exceção, inclusive na recusa e no erro de transporte | Unit | P0 | SEC-1 | RN7, NFR1 |
| 1.1-UNIT-005 | O endereço é `http://127.0.0.1:8010` (igual à Monetária) | Unit | P1 | — | RN2, D2 |
| 1.1-INT-001 | Fluxo feliz contra Athion falso (subprocesso, argumentos do job): registra o perfil `kdenlive` com `narrate`, pede `narrate`, lê e libera cada artefato, grava o WAV | Integração | P0 | — | RN4, RN8, AC1 |
| 1.1-INT-002 | Athion fora do ar (porta fechada) → "o Athion não respondeu em <endereço>", sai ≠ 0 dentro do tempo limite, sem `{output}` | Integração | P0 | OPS-1 | RN5, AC4 |
| 1.1-INT-003 | Recusa do Athion (`403 voz-de-outro-satelite`, `401 token-invalido`) → mensagem com o código, sem `{output}` | Integração | P1 | — | RN5 |
| 1.1-INT-004 | Evento `erro` no meio da narração → sem `{output}` (nada parcial) | Integração | P1 | — | RN5 |
| 1.1-INT-006 | Instalador numa cópia de `clipjobsettings.rc` com outros jobs: roda 2×, existe um só "Narração (Athion)", os outros grupos e linhas ficam iguais byte a byte, backup criado | Integração | P0 | DATA-1 | RN6, AC6 |
| 1.1-INT-007 | `gravar_token.py` lê com `getpass` (sem eco), grava no cofre e recusa token por argumento | Integração | P1 | SEC-1 | RN9, AC3 |
| 1.1-INT-008 | Instalador cria o venv ≥ 3.12 com `uv` e aponta o job para o python dele (com `athion-client` por caminho local nos testes) | Integração | P2 | TECH-2 | RN10 |
| 1.1-E2E-001 | Smoke real (depois do token gravado pelo dono): `narrar.py` com os argumentos do job contra o gateway 8010 → WAV válido; traços do Athion com satélite `kdenlive` | E2E | P2 | OPS-2 | AC1 |
| 1.1-MAN-001 | No Kdenlive instalado: rodar o job num clipe → o WAV aparece no Bin | Manual (dono) | — | — | AC1 (D3) |

## Execução

- `uv run --python 3.12 --with pytest --with pytest-cov --with <athion-client> pytest data/scripts/athion/tests`
  (o mesmo Python do venv próprio).
- Cobertura ≥ 80% de linha e de branch sobre `data/scripts/athion/` (a costura com o Keychain real fica fora, como no
  Polyvox: `CofreDoSistema`).
- O E2E-001 só depois do `gravar_token.py` do dono (D4).
