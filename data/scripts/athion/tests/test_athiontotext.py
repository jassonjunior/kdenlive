# SPDX-FileCopyrightText: 2026 Jasson Junior
# SPDX-License-Identifier: GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
"""2.3-UNIT-001..003 e 2.3-INT-001 — o `athiontotext.py` (contrato com o `TextBasedEdit::slotProcessWhisperSpeech`)."""
import os
import re
import subprocess
import sys
from pathlib import Path

import athiontotext
import cliente
from conftest import SENTINELA, AthionFalso, wav

AQUI = Path(__file__).resolve().parent
FRASE = re.compile(r"^\[(\d+(?:\.\d+)?)>(\d+(?:\.\d+)?)\]$")
TRECHO = re.compile(r"^\[(\d+(?:\.\d+)?)>(\d+(?:\.\d+)?)\](.+)$")


def ler_como_o_kdenlive(saida: str) -> list[tuple[float, float, list[tuple[float, float, str]]]]:
    """A regra do `slotProcessWhisperSpeech`: `[a>b]` abre uma frase; `[a>b]txt` é um trecho dela."""
    frases = []
    for linha in saida.splitlines():
        if m := FRASE.match(linha):
            frases.append((float(m[1]), float(m[2]), []))
        elif m := TRECHO.match(linha):
            assert frases, "trecho antes de qualquer frase"
            frases[-1][2].append((float(m[1]), float(m[2]), m[3]))
        else:
            raise AssertionError(f"linha fora do contrato: {linha!r}")
    return frases


def test_formato_byte_a_byte(capsys, tmp_path):
    audio = tmp_path / "a.wav"
    audio.write_bytes(wav())
    falso = AthionFalso(segmentos=[{"start": 2.0, "end": 3.25, "text": "mundo"},
                                   {"start": 0.0, "end": 1.5, "text": " Olá "}])
    r = athiontotext.main([str(audio), "address=http://athion"], cofre=cliente.CofreEmMemoria(SENTINELA),
                          transporte=falso.transporte())
    saida = capsys.readouterr()
    assert r == 0
    assert saida.out == "[0.0>1.5]\n[0.0>1.5]Olá\n[2.0>3.25]\n[2.0>3.25]mundo\n"
    assert SENTINELA not in saida.out + saida.err


def test_subprocesso_passa_no_leitor_do_kdenlive(tmp_path):
    audio = tmp_path / "a.wav"
    audio.write_bytes(wav())
    falso = AthionFalso()
    servidor, url = falso.servir()
    try:
        r = subprocess.run([sys.executable, str(AQUI / "rodar_de_teste.py"), "athiontotext", str(audio),
                            f"address={url}", "language=pt"], env={**os.environ, "ATHION_FALSO_TOKEN": SENTINELA},
                           capture_output=True, text=True, timeout=60)
    finally:
        servidor.shutdown()
    assert r.returncode == 0, r.stderr
    frases = ler_como_o_kdenlive(r.stdout)
    assert frases == [(0.0, 1.5, [(0.0, 1.5, "Olá")]), (1.5, 3.0, [(1.5, 3.0, "mundo")])]


def test_recusa_sem_texto_parcial(tmp_path):
    audio = tmp_path / "a.wav"
    audio.write_bytes(wav())
    falso = AthionFalso(recusa_na_transcricao=(403, "habilidade-nao-permitida", "sem transcribe"))
    servidor, url = falso.servir()
    try:
        r = subprocess.run([sys.executable, str(AQUI / "rodar_de_teste.py"), "athiontotext", str(audio),
                            f"address={url}"], env={**os.environ, "ATHION_FALSO_TOKEN": SENTINELA},
                           capture_output=True, text=True, timeout=60)
    finally:
        servidor.shutdown()
    assert r.returncode == 1
    assert not any(l.startswith("[") for l in r.stdout.splitlines())
    assert "habilidade-nao-permitida" in r.stderr and SENTINELA not in r.stdout + r.stderr


def test_uso_errado_e_wav_inexistente(tmp_path, capsys):
    assert athiontotext.main([], cofre=cliente.CofreEmMemoria(SENTINELA)) == 2
    assert athiontotext.main(["a.wav", "token=x"], cofre=cliente.CofreEmMemoria(SENTINELA)) == 2
    assert athiontotext.main([str(tmp_path / "nao.wav")], cofre=cliente.CofreEmMemoria(SENTINELA)) == 1
