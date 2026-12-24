## 1. Narração pelo job do Bin (Story 1.1)

- [x] 1.1 (CONTRACT-RED) `data/scripts/athion/tests/test_narrar_subprocesso.py`: Athion falso HTTP; `narrar.py <clipe> <saida> <texto> fernando` em subprocesso (a ordem que o job passa: `{source} {output} {param2} {param1}`, D5) — confere os pedidos (perfil `kdenlive` com `narrate`, `narrate` com `voice_id`/`text`, `GET`+`DELETE` de cada artefato) e o WAV; recusa, erro no meio e porta fechada saem ≠ 0 sem `{output}` (1.1-INT-001..004) <!-- wb:#2868 01a2a64a-75ae-713a-a923-cd0e0aef29f6 -->
- [x] 1.2 (RED) `tests/test_narrar.py` e `tests/test_cliente.py`: texto vazio sem chamar o Athion, pedaços na ordem do `indice`, formato divergente, sem token (mensagem com `gravar_token.py`), token-sentinela fora de stdout/stderr/exceção, endereço `http://127.0.0.1:8010` (1.1-UNIT-001..005) <!-- wb:#2869 01a2a64a-7661-71b6-9e56-c9d205a5471b -->
- [x] 1.3 (GREEN) `cliente.py` (cofre, `GATEWAY`, `registrar_perfil`, `narrar`), `narrar.py` (saída atômica, junção por `wave`), `perfil_athion.json`, `requirements.txt` <!-- wb:#2870 01a2a64a-7722-7034-affb-26654b90daac -->
- [x] 1.4 (RED) `tests/test_gravar_token.py`: `getpass` falso grava no cofre e substitui; argumento recusado sem gravar (1.1-INT-007) <!-- wb:#2871 01a2a64a-77da-7467-bc78-dbd187b096a2 -->
- [x] 1.5 (GREEN) `gravar_token.py` <!-- wb:#2872 01a2a64a-788b-767c-8c67-4930b4703459 -->
- [x] 1.6 (CONTRACT-RED) `tests/test_instalar_job.py`: cópia do `.rc` com outros jobs e comentários — duas rodadas, uma entrada por grupo, outras linhas iguais byte a byte, backup; arquivo inexistente; chaves iguais às que o `ClipJobManager::getJobParameters` lê; venv ≥ 3.12 com `athion-client` local e `Binary` apontando para ele (1.1-INT-006, 1.1-INT-008) <!-- wb:#2873 01a2a64a-7941-709c-8656-b6b1288bddfe -->
- [x] 1.7 (GREEN) `instalar_job.py` (edição por linhas, backup, `uv venv` + `uv pip install`) <!-- wb:#2874 01a2a64a-79f7-74f5-8f22-675e577319a3 -->
- [x] 1.8 (REFACTOR) Mensagens num lugar só; SPDX/REUSE em todos os arquivos novos <!-- wb:#2875 01a2a64a-7ab8-716d-81f0-a78d4aa4d1f7 -->
- [x] 1.9 (LIGAÇÃO) `data/scripts/CMakeLists.txt` instala `athion/` (sem os testes); teste de integração que roda o `instalar_job.py` numa pasta temporária e depois o `narrar.py` exatamente pela linha que o `.rc` gravou (`Binary` + `Parameters` com as trocas do `CustomJobTask`) contra o Athion falso <!-- wb:#2876 01a2a64a-7b69-700d-95eb-99aeade1d457 -->

## 2. Vozes do Polyvox e voz no Spark (Story 1.2)

- [x] 2.1 (RED) `tests/test_voz_no_spark.py` e os testes do instalador com a lista: entrar na receita `omnivoice` antes de narrar, esperar `no_ar`, falhar sem o Mac; `GET /v2/vozes` → `Param1List`; voz que sumiu manda atualizar a lista; o instalador sem token não grava o job (D7, D8) <!-- wb:#2878 01a2a86c-ac84-7095-814c-ce4128f436cc -->
- [x] 2.2 (GREEN) `cliente.py` (`ligar_a_voz`, `vozes`, `python cliente.py vozes`), `instalar_job.py` (lista do Athion, `athion-client` local com o V2 conferido — D6), `perfil_athion.json` (demanda no `spark`) <!-- wb:#2879 01a2a86c-b026-7567-a56e-ac5e8528efe5 -->
- [x] 2.3 (LIGAÇÃO) o `narrar.py` chama `ligar_a_voz` antes do `narrate`; o instalador grava as vozes que o cliente do venv leu <!-- wb:#2880 01a2a86c-b193-756c-903c-d5ca789ccf5e -->

## 3. Quality Gate

- [x] 3.1 `pytest data/scripts/athion/tests` — tudo verde
- [x] 3.2 (COVERAGE) `--cov=data/scripts/athion --cov-branch` ≥ 80% de linha e de branch
- [x] 3.3 (BOUNDARY-COVERAGE) As três fronteiras com positivo e negativo: job → `narrar.py` (sucesso / cada falha sem `{output}`), cliente → Athion (fluxo feliz / recusa, erro, fora do ar; voz no Spark no ar / subindo / erro / fora), instalador → `.rc` (instala / não toca nos outros)
- [x] 3.4 (BUILD) `python -m compileall -q data/scripts/athion` no venv ≥ 3.12
- [x] 3.5 (SMOKE) Depois do `gravar_token.py` do dono: `narrar.py` com os argumentos do job contra `127.0.0.1:8010` com vozes do Polyvox (fernando, thanos-2, esdras, polly) → WAV válido, vindo do Spark (oMLX fora do ar)
