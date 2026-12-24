# SPDX-FileCopyrightText: 2026 Jasson Junior
# SPDX-License-Identifier: GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
"""D7/D8 — as vozes do Polyvox e a voz no Spark (a mesma receita do Polyvox), sem cair no Mac."""
import pytest

import cliente
import narrar
from conftest import SENTINELA, AthionFalso


class Relogio:
    def __init__(self):
        self.agora = 0.0

    def __call__(self):
        return self.agora

    def dormir(self, s):
        self.agora += s


def ligar(falso, **kw):
    r = Relogio()
    return cliente.ligar_a_voz("http://falso", SENTINELA, transporte=falso.transporte(), dormir=r.dormir, relogio=r, **kw)


def test_voz_ja_no_ar_entra_na_instancia_de_uma_vez():
    falso = AthionFalso()
    assert ligar(falso) == "omnivoice-observatory"
    assert [(p["metodo"], p["caminho"]) for p in falso.pedidos] == [("POST", "/v2/spark/receitas/omnivoice/subir")]


def test_voz_subindo_espera_ficar_no_ar():
    falso = AthionFalso(estados_da_voz=["subindo", "subindo", "no_ar"])
    assert ligar(falso) == "omnivoice-observatory"
    assert len(falso.pedidos_de("GET", "/v2/spark/receitas/omnivoice")) == 2


def test_voz_com_erro_falha_com_o_motivo():
    with pytest.raises(cliente.FalhaDoAthion, match="sem memória"):
        ligar(AthionFalso(estados_da_voz=["erro"]))


def test_voz_que_nao_sobe_no_prazo():
    with pytest.raises(cliente.FalhaDoAthion, match="não ficou no ar"):
        ligar(AthionFalso(estados_da_voz=["subindo"]), prazo=12, intervalo=5)


def test_resposta_sem_estado_e_falha():
    falso = AthionFalso()
    falso.responder = lambda *a: (202, "application/json", b"{}")
    with pytest.raises(cliente.FalhaDoAthion, match="não subiu"):
        ligar(falso)


def test_resposta_que_nao_e_json():
    falso = AthionFalso()
    falso.responder = lambda *a: (202, "text/plain", b"oi")
    with pytest.raises(cliente.FalhaDoAthion, match="fora do contrato"):
        ligar(falso)


def test_spark_fora_nao_narra_pelo_mac(tmp_path, clipe, texto, capsys):
    falso = AthionFalso(recusa_no_spark=(503, "spark-fora", "o agente do Spark não respondeu"))
    saida = tmp_path / "s.wav"
    assert narrar.main([str(clipe), str(saida), str(texto), "fernando"], gateway="http://falso",
                       cofre=cliente.CofreEmMemoria(SENTINELA), transporte=falso.transporte()) != 0
    assert "spark-fora" in capsys.readouterr().err
    assert falso.pedidos_de("POST", "/v2/habilidades/narrate") == [] and not saida.exists()


def test_vozes_liberadas_ao_kdenlive():
    assert cliente.vozes("http://falso", SENTINELA, transporte=AthionFalso().transporte()) == ["fernando", "thanos-2"]


def test_vozes_fora_do_contrato():
    falso = AthionFalso()
    falso.responder = lambda *a: (200, "application/json", b'{"x": 1}')
    with pytest.raises(cliente.FalhaDoAthion, match="vozes"):
        cliente.vozes("http://falso", SENTINELA, transporte=falso.transporte())


def test_cli_vozes(capsys):
    assert cliente.main(["vozes"], gateway="http://falso", cofre=cliente.CofreEmMemoria(SENTINELA),
                        transporte=AthionFalso().transporte()) == 0
    assert capsys.readouterr().out.split() == ["fernando", "thanos-2"]


def test_cli_vozes_sem_token(capsys):
    assert cliente.main(["vozes"], gateway="http://falso", cofre=cliente.CofreEmMemoria(None),
                        transporte=AthionFalso().transporte()) != 0
    assert "gravar_token.py" in capsys.readouterr().err


def test_cli_uso(capsys):
    assert cliente.main([], cofre=cliente.CofreEmMemoria(SENTINELA)) != 0
    assert "uso:" in capsys.readouterr().err


def test_voz_que_sumiu_manda_atualizar_a_lista(tmp_path, clipe, texto, capsys):
    falso = AthionFalso(recusa=(404, "voz-desconhecida", "a voz 'frank' não existe no Athion"))
    assert narrar.main([str(clipe), str(tmp_path / "s.wav"), str(texto), "frank"], gateway="http://falso",
                       cofre=cliente.CofreEmMemoria(SENTINELA), transporte=falso.transporte()) != 0
    err = capsys.readouterr().err
    assert "voz-desconhecida" in err and "instalar_job.py" in err
