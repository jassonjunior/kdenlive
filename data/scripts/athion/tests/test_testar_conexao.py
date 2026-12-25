# SPDX-FileCopyrightText: 2026 Jasson Junior
# SPDX-License-Identifier: GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
"""2.1-UNIT-004, 2.1-INT-001..004 — o `testar_conexao.py` como a tela de Plugins o chama (contrato C++ → script)."""
import os
import socket
import subprocess
import sys
from pathlib import Path

from conftest import SENTINELA, AthionFalso

AQUI = Path(__file__).resolve().parent


def rodar(*args, token: str | None = SENTINELA) -> subprocess.CompletedProcess:
    env = {**os.environ, "ATHION_FALSO_TOKEN": token or ""}
    return subprocess.run([sys.executable, str(AQUI / "rodar_de_teste.py"), "testar_conexao", *map(str, args)],
                          env=env, capture_output=True, text=True, timeout=60)


def com_falso(falso: AthionFalso, *args, **opcoes) -> subprocess.CompletedProcess:
    servidor, url = falso.servir()
    try:
        return rodar(f"address={url}", *args, **opcoes)
    finally:
        servidor.shutdown()


def porta_fechada() -> str:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return f"http://127.0.0.1:{s.getsockname()[1]}"


def test_athion_no_ar():
    falso = AthionFalso(faixa=("2.0", "2.5"))
    r = com_falso(falso)
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "Athion ok — contrato 2.0 a 2.5"
    [vozes] = falso.pedidos_de("GET", "/v2/vozes")
    assert vozes["cabecalhos"]["authorization"] == f"Bearer {SENTINELA}"
    assert SENTINELA not in r.stdout + r.stderr


def test_athion_fora_do_ar():
    url = porta_fechada()
    r = rodar(f"address={url}")
    assert r.returncode != 0
    assert r.stdout.strip().startswith(f"o Athion não respondeu em {url}")


def test_token_recusado():
    r = com_falso(AthionFalso(recusa_nas_vozes=(401, "token-invalido", "não conheço")))
    assert r.returncode != 0
    assert r.stdout.strip() == "o token do Kdenlive não foi aceito"
    assert SENTINELA not in r.stdout + r.stderr


def test_sem_token():
    r = com_falso(AthionFalso(), token=None)
    assert r.returncode != 0
    assert "gravar_token.py" in r.stdout


def test_contrato_antigo():
    r = com_falso(AthionFalso(faixa=("2.0", "2.2")))
    assert r.returncode != 0
    assert r.stdout.strip() == "o Athion anuncia contrato abaixo de 2.3 — atualize o Athion"


def test_gateway_so_v1():
    r = com_falso(AthionFalso(faixa=None))
    assert r.returncode != 0
    assert "abaixo de 2.3" in r.stdout


def test_endereco_padrao_e_barra_no_fim():
    import testar_conexao
    assert testar_conexao.argumentos([])["address"] == "http://127.0.0.1:8010"
    falso = AthionFalso()
    servidor, url = falso.servir()
    try:
        r = rodar(f"address={url}/")
    finally:
        servidor.shutdown()
    assert r.returncode == 0, r.stdout + r.stderr


def test_token_por_argumento_e_chave_desconhecida_sao_uso_errado():
    assert rodar("token=abc").returncode == 2
    assert rodar("porta=1").returncode == 2
    assert rodar("sem-igual").returncode == 2


# ── os mesmos casos em processo (o subprocesso prova o contrato; aqui a cobertura enxerga o código) ──
import cliente  # noqa: E402
import testar_conexao  # noqa: E402


def em_processo(falso: AthionFalso, *args, token: str | None = SENTINELA, capsys=None) -> tuple[int, str]:
    codigo = testar_conexao.main(["address=http://athion.falso", *args], cofre=cliente.CofreEmMemoria(token),
                                 transporte=falso.transporte())
    return codigo, capsys.readouterr().out.strip() if capsys else ""


def test_em_processo_ok(capsys):
    assert em_processo(AthionFalso(faixa=("2.0", "2.5")), capsys=capsys) == (0, "Athion ok — contrato 2.0 a 2.5")


def test_em_processo_faixa_antiga(capsys):
    codigo, linha = em_processo(AthionFalso(faixa=("2.0", "2.2")), capsys=capsys)
    assert codigo == 1 and "abaixo de 2.3" in linha


def test_em_processo_token_recusado(capsys):
    codigo, linha = em_processo(AthionFalso(recusa_nas_vozes=(401, "token-invalido", "não")), capsys=capsys)
    assert (codigo, linha) == (1, "o token do Kdenlive não foi aceito")


def test_em_processo_outra_recusa_sem_token_na_linha(capsys):
    codigo, linha = em_processo(AthionFalso(recusa_nas_vozes=(503, "fora", f"x {SENTINELA}")), capsys=capsys)
    assert codigo == 1 and SENTINELA not in linha


def test_em_processo_sem_token(capsys):
    codigo, linha = em_processo(AthionFalso(), token=None, capsys=capsys)
    assert codigo == 1 and "ainda não tem o token" in linha


def test_em_processo_uso_errado(capsys):
    assert testar_conexao.main(["token=x"], cofre=cliente.CofreEmMemoria(SENTINELA)) == 2
    assert SENTINELA not in capsys.readouterr().err
