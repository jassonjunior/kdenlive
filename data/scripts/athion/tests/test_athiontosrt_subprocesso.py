# SPDX-FileCopyrightText: 2026 Jasson Junior
# SPDX-License-Identifier: GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
"""2.2-INT-001..005 — o `athiontosrt.py` como o diálogo de legendas o chama (contratos C++ → script e script → Athion)."""
import json
import os
import re
import socket
import subprocess
import sys
from pathlib import Path

import srt

from conftest import SENTINELA, AthionFalso, wav

AQUI = Path(__file__).resolve().parent
RECEITA = "/v2/spark/receitas/vllm-whisper-large-v3-turbo"


def rodar(*args, token: str | None = SENTINELA) -> subprocess.CompletedProcess:
    env = {**os.environ, "ATHION_FALSO_TOKEN": token or ""}
    return subprocess.run([sys.executable, str(AQUI / "rodar_de_teste.py"), "athiontosrt", *map(str, args)],
                          env=env, capture_output=True, text=True, timeout=60)


def preparar(tmp_path) -> tuple[Path, Path]:
    audio = tmp_path / "zona.wav"
    audio.write_bytes(wav(taxa=16000, segundos=0.5))
    return audio, tmp_path / "zona.srt"


def com_falso(falso, *args, **opcoes):
    servidor, url = falso.servir()
    try:
        return rodar(*args, f"address={url}", **opcoes)
    finally:
        servidor.shutdown()


def test_legendas_geradas_pelo_contrato(tmp_path):
    audio, saida = preparar(tmp_path)
    falso = AthionFalso(progressos=(50,))
    r = com_falso(falso, audio, saida, "language=pt")
    assert r.returncode == 0, r.stderr
    linhas = [l for l in r.stdout.splitlines() if re.match(r"^\d{1,3}%\|", l)]
    assert linhas[0] == "50%|" and linhas[-1] == "100%|"
    legendas = list(srt.parse(saida.read_text(encoding="utf-8")))
    assert [(l.start.total_seconds(), l.end.total_seconds(), l.content) for l in legendas] == [
        (0.0, 1.5, "Olá"), (1.5, 3.0, "mundo")]
    perfil = json.loads(falso.pedidos_de("PUT", "/v2/perfis/kdenlive")[0]["corpo"])
    assert "transcribe" in perfil["habilidades"]
    ordem = [(p["metodo"], p["caminho"]) for p in falso.pedidos]
    assert ordem.index(("POST", RECEITA + "/subir")) < ordem.index(("POST", "/v2/habilidades/transcribe"))
    assert falso.enviados[0]["tamanho"] == audio.stat().st_size
    [pedido] = falso.pedidos_de("POST", "/v2/habilidades/transcribe")
    assert json.loads(pedido["corpo"])["entradas"] == {"audio_uri": "athion://artefato/up0", "model": "mlx_whisper",
                                                      "language": "pt"}
    assert "up0" in falso.liberados
    assert SENTINELA not in r.stdout + r.stderr + saida.read_text(encoding="utf-8")


def test_fora_do_ar_sugere_motor_local(tmp_path):
    audio, saida = preparar(tmp_path)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{s.getsockname()[1]}"
    r = rodar(audio, saida, f"address={url}")
    assert r.returncode == 1 and not saida.exists()
    assert f"o Athion não respondeu em {url}" in r.stderr
    assert "use um motor local (Whisper ou Vosk) em Configurações › Plugins" in r.stderr


def test_erro_na_transcricao_libera_o_audio(tmp_path):
    audio, saida = preparar(tmp_path)
    falso = AthionFalso(erro_na_transcricao=("asr-falhou", "o whisper caiu"))
    r = com_falso(falso, audio, saida)
    assert r.returncode == 1 and not saida.exists()
    assert "asr-falhou" in r.stderr and "up0" in falso.liberados


def test_recusa_403(tmp_path):
    audio, saida = preparar(tmp_path)
    r = com_falso(AthionFalso(recusa_na_transcricao=(403, "habilidade-nao-permitida", "sem transcribe")), audio, saida)
    assert r.returncode == 1 and not saida.exists()
    assert "habilidade-nao-permitida" in r.stderr and SENTINELA not in r.stderr


def test_receita_em_erro_nao_transcreve(tmp_path):
    audio, saida = preparar(tmp_path)
    falso = AthionFalso(estados_da_voz=["erro"])
    r = com_falso(falso, audio, saida)
    assert r.returncode == 1 and not saida.exists()
    assert "vllm-whisper-large-v3-turbo" in r.stderr
    assert falso.pedidos_de("POST", "/v2/habilidades/transcribe") == [] and falso.enviados == []


def test_sem_token(tmp_path):
    audio, saida = preparar(tmp_path)
    r = com_falso(AthionFalso(), audio, saida, token=None)
    assert r.returncode == 1 and "gravar_token.py" in r.stderr and not saida.exists()
