# SPDX-FileCopyrightText: 2026 Jasson Junior
# SPDX-License-Identifier: GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
"""Ligação (task 1.9): o job que o instalador grava, rodado como o `CustomJobTask` o rodaria, narra de verdade.

A linha de comando sai do `.rc` gravado: `Binary` + `Parameters` com as trocas de `src/jobs/customjobtask.cpp:220-276`
(aspas, espaços, `{source}`, `{output}`, `{param1}` = a voz da lista, `{param2}` = o arquivo de texto).
"""
import json
import os
import subprocess
import sys
import wave
from pathlib import Path

import instalar_job
from conftest import SENTINELA, AthionFalso
from test_instalar_job import entradas

AQUI = Path(__file__).resolve().parent


def linha_do_custom_job(binary: str, parametros: str, source: str, output: str, p1: str, p2: str) -> list[str]:
    """O mesmo corte do `CustomJobTask::run`: entre aspas fica inteiro; fora, divide por espaço."""
    if '"' in parametros:
        pedacos = []
        for i, parte in enumerate(parametros.split('"')):
            pedacos += parte.split() if i % 2 == 0 else [" ".join(parte.split())]
    else:
        pedacos = parametros.split()
    trocas = {"{output}": output, "{source}": source, "{param1}": p1, "{param2}": p2}
    saida = []
    for p in pedacos:
        for marca, valor in trocas.items():
            p = p.replace(marca, valor)
        saida.append(p)
    return [binary, *saida]


def test_o_job_instalado_narra_pelo_athion(tmp_path, clipe, texto):
    rc = tmp_path / "clipjobsettings.rc"
    pasta = tmp_path / "com espaço"
    pasta.mkdir()
    script = pasta / "narrar_de_teste.py"
    script.write_text((AQUI / "narrar_de_teste.py").read_text(encoding="utf-8").replace(
        "Path(__file__).resolve().parent.parent", repr(str(AQUI.parent))), encoding="utf-8")
    instalar_job.gravar_job(rc, Path(sys.executable), script, ["fernando", "thanos-2"])
    e = entradas(rc.read_text(encoding="utf-8"))
    voz = e["Param1List"].split("  ")[0]
    saida = tmp_path / "clipe.wav"
    falso = AthionFalso()
    servidor, url = falso.servir()
    try:
        r = subprocess.run(linha_do_custom_job(e["Binary"], e["Parameters"], str(clipe), str(saida), voz, str(texto)),
                           env={**os.environ, "ATHION_FALSO_URL": url, "ATHION_FALSO_TOKEN": SENTINELA},
                           capture_output=True, text=True, timeout=60)
    finally:
        servidor.shutdown()
    assert r.returncode == 0, r.stderr
    with wave.open(str(saida), "rb") as w:
        assert w.getnframes() > 0
    assert len(falso.pedidos_de("POST", "/v2/habilidades/narrate")) == 1
    corpo = json.loads(falso.pedidos_de("POST", "/v2/habilidades/narrate")[0]["corpo"])
    assert corpo["entradas"] == {"voice_id": voz, "text": texto.read_text(encoding="utf-8")}
