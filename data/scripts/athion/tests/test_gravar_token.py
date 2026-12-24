# SPDX-FileCopyrightText: 2026 Jasson Junior
# SPDX-License-Identifier: GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
"""1.1-INT-007 — o token é colado (getpass), nunca passado por argumento."""
import cliente
import gravar_token
from conftest import SENTINELA


def test_grava_o_token_colado_e_substitui_o_anterior(capsys):
    cofre = cliente.CofreEmMemoria("antigo")
    perguntas = []
    assert gravar_token.main([], cofre=cofre, ler=lambda p: perguntas.append(p) or f"  {SENTINELA}\n") == 0
    assert cofre.ler() == SENTINELA
    assert perguntas and "token" in perguntas[0].lower()
    saida = capsys.readouterr()
    assert SENTINELA not in saida.out + saida.err and "gravado" in saida.out


def test_token_por_argumento_e_recusado(capsys):
    cofre = cliente.CofreEmMemoria(None)
    assert gravar_token.main([SENTINELA], cofre=cofre, ler=lambda p: "nao-deveria-perguntar") != 0
    assert cofre.ler() is None
    err = capsys.readouterr().err
    assert "colado" in err and SENTINELA not in err


def test_token_vazio_nao_grava(capsys):
    cofre = cliente.CofreEmMemoria("antigo")
    assert gravar_token.main([], cofre=cofre, ler=lambda p: "   ") != 0
    assert cofre.ler() == "antigo"


def test_cancelar_com_ctrl_c(capsys):
    def ler(p):
        raise KeyboardInterrupt

    cofre = cliente.CofreEmMemoria("antigo")
    assert gravar_token.main([], cofre=cofre, ler=ler) != 0
    assert cofre.ler() == "antigo"
