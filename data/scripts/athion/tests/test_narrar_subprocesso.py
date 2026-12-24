# SPDX-FileCopyrightText: 2026 Jasson Junior
# SPDX-License-Identifier: GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
"""1.1-INT-001..004 — o `narrar.py` em subprocesso, como o `CustomJobTask` o chama, contra o Athion falso HTTP."""
import json
import os
import socket
import subprocess
import sys
import wave
from pathlib import Path

from conftest import SENTINELA, AthionFalso, wav

AQUI = Path(__file__).resolve().parent
PERFIL = json.loads((AQUI.parent / "perfil_athion.json").read_text(encoding="utf-8"))


def rodar(url: str, *args, token: str | None = SENTINELA) -> subprocess.CompletedProcess:
    env = {**os.environ, "ATHION_FALSO_URL": url, "ATHION_FALSO_TOKEN": token or ""}
    return subprocess.run([sys.executable, str(AQUI / "narrar_de_teste.py"), *map(str, args)], env=env,
                          capture_output=True, text=True, timeout=60)


def test_fluxo_feliz_grava_o_wav_e_cumpre_o_contrato(tmp_path, clipe, texto):
    falso = AthionFalso()
    servidor, url = falso.servir()
    saida = tmp_path / "clipe.wav"
    try:
        r = rodar(url, clipe, saida, texto, "fernando")
    finally:
        servidor.shutdown()
    assert r.returncode == 0, r.stderr
    with wave.open(str(saida), "rb") as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, 24000)
        assert w.getnframes() == 2 * 2400
    perfis = falso.pedidos_de("PUT", "/v2/perfis/kdenlive")
    assert len(perfis) == 1 and json.loads(perfis[0]["corpo"]) == PERFIL
    assert "narrate" in PERFIL["habilidades"]
    ordem = [(p["metodo"], p["caminho"]) for p in falso.pedidos]
    assert ordem.index(("POST", "/v2/spark/receitas/omnivoice/subir")) < ordem.index(("POST", "/v2/habilidades/narrate"))
    [pedido] = falso.pedidos_de("POST", "/v2/habilidades/narrate")
    corpo = json.loads(pedido["corpo"])
    assert corpo["entradas"] == {"voice_id": "fernando", "text": texto.read_text(encoding="utf-8")}
    assert corpo["conversa"].startswith("kdenlive-")
    assert pedido["cabecalhos"]["authorization"] == f"Bearer {SENTINELA}"
    assert [p["caminho"] for p in falso.pedidos_de("GET", "/v2/artefatos/")] == ["/v2/artefatos/a0", "/v2/artefatos/a1"]
    assert sorted(falso.liberados) == ["a0", "a1"]
    assert SENTINELA not in r.stdout + r.stderr


def test_recusa_do_athion_sai_com_o_codigo_e_sem_saida(tmp_path, clipe, texto):
    falso = AthionFalso(recusa=(403, "voz-de-outro-satelite", "a voz não é do kdenlive"))
    servidor, url = falso.servir()
    saida = tmp_path / "clipe.wav"
    try:
        r = rodar(url, clipe, saida, texto, "fernando")
    finally:
        servidor.shutdown()
    assert r.returncode != 0
    assert "voz-de-outro-satelite" in r.stderr and "a voz não é do kdenlive" in r.stderr
    assert not saida.exists()
    assert SENTINELA not in r.stdout + r.stderr


def test_erro_no_meio_nao_deixa_saida_parcial(tmp_path, clipe, texto):
    falso = AthionFalso(erro_no_meio=("tts-falhou", "o modelo caiu"))
    servidor, url = falso.servir()
    saida = tmp_path / "clipe.wav"
    try:
        r = rodar(url, clipe, saida, texto, "fernando")
    finally:
        servidor.shutdown()
    assert r.returncode != 0
    assert "tts-falhou" in r.stderr
    assert not saida.exists()
    assert list(tmp_path.glob("*.wav*")) == []


def test_athion_fora_do_ar(tmp_path, clipe, texto):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        porta = s.getsockname()[1]
    url = f"http://127.0.0.1:{porta}"
    saida = tmp_path / "clipe.wav"
    r = rodar(url, clipe, saida, texto, "fernando")
    assert r.returncode != 0
    assert f"o Athion não respondeu em {url}" in r.stderr
    assert not saida.exists()
    assert SENTINELA not in r.stdout + r.stderr
