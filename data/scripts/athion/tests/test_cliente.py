# SPDX-FileCopyrightText: 2026 Jasson Junior
# SPDX-License-Identifier: GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
"""1.1-UNIT-005 e a base do cliente (reaproveitada no Épico 2)."""
import json

import pytest

import cliente
from conftest import SENTINELA, AthionFalso


def test_endereco_do_gateway_e_o_da_casa():
    assert cliente.GATEWAY == "http://127.0.0.1:8010"


def test_o_perfil_versionado_e_o_do_kdenlive():
    perfil = json.loads(cliente.PERFIL.read_text(encoding="utf-8"))
    assert perfil["perfil"] == "kdenlive" and perfil["habilidades"] == ["narrate", "transcribe"] and perfil["demandas"]


def test_cofre_em_memoria():
    cofre = cliente.CofreEmMemoria()
    assert cofre.ler() is None
    cofre.gravar("abc")
    assert cofre.ler() == "abc"
    cofre.gravar("def")
    assert cofre.ler() == "def"


def test_narrar_entrega_os_pedacos_com_o_indice():
    falso = AthionFalso()
    pedacos = cliente.narrar("http://falso", SENTINELA, "fernando", "oi", transporte=falso.transporte())
    assert [i for i, _ in pedacos] == [0, 1]


def test_falha_traz_so_a_mensagem_legivel():
    falso = AthionFalso(recusa=(403, "voz-de-outro-satelite", "não"))
    with pytest.raises(cliente.FalhaDoAthion) as erro:
        cliente.narrar("http://falso", SENTINELA, "fernando", "oi", transporte=falso.transporte())
    assert "voz-de-outro-satelite" in str(erro.value) and SENTINELA not in str(erro.value)
    assert erro.value.__cause__ is None


def test_sem_token_e_falha_propria():
    with pytest.raises(cliente.SemToken):
        cliente.token_do(cliente.CofreEmMemoria(None))


def test_mascara_tira_o_token_de_qualquer_texto():
    assert cliente.mascarar(f"a {SENTINELA} b", SENTINELA) == "a *** b"
    assert cliente.mascarar("nada", "") == "nada"


def test_resposta_fora_do_contrato_vira_falha():
    falso = AthionFalso()
    original = falso.responder

    def responder(metodo, caminho, cab, corpo):
        if metodo == "PUT":
            return 200, "application/json", b"[]"
        return original(metodo, caminho, cab, corpo)

    falso.responder = responder
    with pytest.raises(cliente.FalhaDoAthion) as erro:
        cliente.narrar("http://falso", SENTINELA, "fernando", "oi", transporte=falso.transporte())
    assert "fora do contrato" in str(erro.value)
