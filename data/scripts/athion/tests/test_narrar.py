# SPDX-FileCopyrightText: 2026 Jasson Junior
# SPDX-License-Identifier: GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
"""1.1-UNIT-001..004 — o `narrar.py` com o Athion falso em memória."""
import wave

import pytest

import cliente
import narrar
from conftest import SENTINELA, AthionFalso, wav


def narrar_com(falso, clipe, saida, texto, voz="fernando", token=SENTINELA):
    return narrar.main([str(clipe), str(saida), str(texto), voz], gateway="http://falso",
                       cofre=cliente.CofreEmMemoria(token), transporte=falso.transporte())


def amostras(caminho):
    with wave.open(str(caminho), "rb") as w:
        quadros = w.readframes(w.getnframes())
    return [int.from_bytes(quadros[i:i + 2], "little", signed=True) for i in range(0, len(quadros), 2)]


def test_pedacos_na_ordem_do_indice(tmp_path, clipe, texto):
    falso = AthionFalso([(1, wav(amostra=20)), (0, wav(amostra=10)), (2, wav(amostra=30))])
    saida = tmp_path / "saida.wav"
    assert narrar_com(falso, clipe, saida, texto) == 0
    valores = amostras(saida)
    assert valores[0] == 10 and valores[2400] == 20 and valores[4800] == 30 and len(valores) == 7200


def test_pedaco_com_formato_diferente_falha_sem_saida(tmp_path, clipe, texto, capsys):
    falso = AthionFalso([(0, wav(taxa=24000)), (1, wav(taxa=16000))])
    saida = tmp_path / "saida.wav"
    assert narrar_com(falso, clipe, saida, texto) != 0
    assert not saida.exists()
    assert "formato" in capsys.readouterr().err


def test_pedaco_que_nao_e_wav(tmp_path, clipe, texto, capsys):
    falso = AthionFalso([(0, b"nao-e-wav")])
    saida = tmp_path / "saida.wav"
    assert narrar_com(falso, clipe, saida, texto) != 0
    assert not saida.exists()
    assert "WAV" in capsys.readouterr().err


def test_nenhum_pedaco_antes_do_fim(tmp_path, clipe, texto, capsys):
    falso = AthionFalso([])
    saida = tmp_path / "saida.wav"
    assert narrar_com(falso, clipe, saida, texto) != 0
    assert not saida.exists()
    assert "nenhum áudio" in capsys.readouterr().err


def test_fluxo_sem_evento_final(tmp_path, clipe, texto, capsys):
    falso = AthionFalso(sem_fim=True)
    saida = tmp_path / "saida.wav"
    assert narrar_com(falso, clipe, saida, texto) != 0
    assert not saida.exists()


@pytest.mark.parametrize("conteudo", ["", "   \n\t  \n"])
def test_texto_vazio_nao_chama_o_athion(tmp_path, clipe, conteudo, capsys):
    arquivo = tmp_path / "vazio.txt"
    arquivo.write_text(conteudo, encoding="utf-8")
    falso = AthionFalso()
    saida = tmp_path / "saida.wav"
    assert narrar_com(falso, clipe, saida, arquivo) != 0
    assert "o arquivo de texto está vazio" in capsys.readouterr().err
    assert falso.pedidos == [] and not saida.exists()


def test_texto_inexistente(tmp_path, clipe, capsys):
    falso = AthionFalso()
    assert narrar_com(falso, clipe, tmp_path / "s.wav", tmp_path / "nao-existe.txt") != 0
    assert "não consegui ler o arquivo de texto" in capsys.readouterr().err
    assert falso.pedidos == []


def test_texto_fora_de_utf8(tmp_path, clipe, capsys):
    arquivo = tmp_path / "latin1.txt"
    arquivo.write_bytes("ação".encode("latin-1"))
    falso = AthionFalso()
    assert narrar_com(falso, clipe, tmp_path / "s.wav", arquivo) != 0
    assert "UTF-8" in capsys.readouterr().err
    assert falso.pedidos == []


def test_voz_vazia(tmp_path, clipe, texto, capsys):
    falso = AthionFalso()
    assert narrar_com(falso, clipe, tmp_path / "s.wav", texto, voz="  ") != 0
    assert "escolha uma voz" in capsys.readouterr().err
    assert falso.pedidos == []


def test_argumentos_errados(capsys):
    assert narrar.main(["so-um"], gateway="http://falso", cofre=cliente.CofreEmMemoria(SENTINELA)) != 0
    assert "uso:" in capsys.readouterr().err


def test_sem_token_cita_o_gravar_token(tmp_path, clipe, texto, capsys):
    falso = AthionFalso()
    saida = tmp_path / "saida.wav"
    assert narrar_com(falso, clipe, saida, texto, token=None) != 0
    err = capsys.readouterr().err
    assert "ainda não tem o token do Athion" in err and "gravar_token.py" in err
    assert falso.pedidos == [] and not saida.exists()


def test_recusa_no_registro_do_perfil(tmp_path, clipe, texto, capsys):
    falso = AthionFalso(recusa_no_perfil=(401, "token-invalido", "token não reconhecido"))
    saida = tmp_path / "saida.wav"
    assert narrar_com(falso, clipe, saida, texto) != 0
    err = capsys.readouterr().err
    assert "token-invalido" in err and SENTINELA not in err
    assert not saida.exists()


@pytest.mark.parametrize("roteiro", [
    dict(),
    dict(recusa=(403, "voz-de-outro-satelite", f"eco do token {SENTINELA}")),
    dict(erro_no_meio=("tts-falhou", "caiu")),
    dict(recusa_no_perfil=(401, "token-invalido", "x")),
])
def test_o_token_nao_aparece_em_saida_nenhuma(tmp_path, clipe, texto, capsys, roteiro):
    falso = AthionFalso(**roteiro)
    narrar_com(falso, clipe, tmp_path / "s.wav", texto)
    capturado = capsys.readouterr()
    assert SENTINELA not in capturado.out + capturado.err


def test_saida_existente_e_substituida_so_no_fim(tmp_path, clipe, texto):
    saida = tmp_path / "saida.wav"
    saida.write_bytes(b"antigo")
    falso = AthionFalso(erro_no_meio=("tts-falhou", "caiu"))
    assert narrar_com(falso, clipe, saida, texto) != 0
    assert saida.read_bytes() == b"antigo"
    assert narrar_com(AthionFalso(), clipe, saida, texto) == 0
    assert saida.read_bytes()[:4] == b"RIFF"


def test_liberar_que_falha_nao_derruba_a_narracao(tmp_path, clipe, texto):
    falso = AthionFalso()
    original = falso.responder

    def responder(metodo, caminho, cab, corpo):
        if metodo == "DELETE":
            return 500, "text/plain", b"boom"
        return original(metodo, caminho, cab, corpo)

    falso.responder = responder
    assert narrar_com(falso, clipe, tmp_path / "s.wav", texto) == 0
