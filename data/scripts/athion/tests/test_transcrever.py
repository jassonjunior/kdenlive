# SPDX-FileCopyrightText: 2026 Jasson Junior
# SPDX-License-Identifier: GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
"""2.2-UNIT-001..005 — o módulo comum da transcrição e o `athiontosrt.py` por dentro."""
import builtins
import sys

import pytest

import athiontosrt
import cliente
import transcrever
from conftest import SENTINELA, AthionFalso, wav


def transcrito(falso, **opcoes):
    progresso = []
    segs = transcrever.transcrever("http://athion", SENTINELA, wav(taxa=16000), opcoes.pop("language", None),
                                   progresso=progresso.append, transporte=falso.transporte(), **opcoes)
    return segs, progresso


def test_segmentos_em_ordem_sem_vazios():
    segs, progresso = transcrito(AthionFalso(progressos=(10, 60)))
    assert [(s.start, s.end, s.text) for s in segs] == [(0.0, 1.5, "Olá"), (1.5, 3.0, "mundo")]
    assert progresso == [10, 60]


@pytest.mark.parametrize("entrada, esperado", [("pt", "pt"), ("", None), (None, None), ("  ", None)])
def test_idioma(entrada, esperado):
    falso = AthionFalso()
    transcrito(falso, language=entrada)
    import json
    corpo = json.loads(falso.pedidos_de("POST", "/v2/habilidades/transcribe")[0]["corpo"])
    assert corpo["entradas"]["language"] == esperado


def test_fim_sem_verbose_json_falha_e_libera():
    falso = AthionFalso(sem_verbose=True)
    with pytest.raises(cliente.FalhaDoAthion, match="não devolveu o resultado da transcrição"):
        transcrito(falso)
    assert "up0" in falso.liberados


def test_segmentos_malformados_viram_falha():
    falso = AthionFalso(segmentos=[{"start": "x", "end": 1, "text": "a"}])
    with pytest.raises(cliente.FalhaDoAthion, match="fora do contrato"):
        transcrito(falso)


def test_liberar_que_falha_nao_esconde_o_resultado(monkeypatch):
    from athion.client import v2

    def quebra(*a, **k):
        raise v2.ErroDeTransporte(None, "caiu")

    monkeypatch.setattr(v2, "liberar_artefato", quebra)
    segs, _ = transcrito(AthionFalso())
    assert len(segs) == 2


def test_progresso_limitado():
    assert transcrever.percentual(-3) == 0 and transcrever.percentual(37.6) == 38 and transcrever.percentual(140) == 100


def test_srt_e_max_line_width(tmp_path):
    segs = [transcrever.Segmento(0.0, 2.0, "uma frase bem comprida para quebrar em duas")]
    inteiro = athiontosrt.compor(segs, None)
    assert inteiro.count("-->") == 1
    quebrado = athiontosrt.compor(segs, 10)
    try:
        import srt_equalizer  # noqa: F401
        assert quebrado.count("-->") > 1
    except ModuleNotFoundError:
        assert quebrado == inteiro


def test_sem_srt_equalizer_segue_inteiro(monkeypatch):
    real = builtins.__import__

    def sem(nome, *a, **k):
        if nome == "srt_equalizer":
            raise ModuleNotFoundError(nome)
        return real(nome, *a, **k)

    monkeypatch.setattr(builtins, "__import__", sem)
    segs = [transcrever.Segmento(0.0, 2.0, "uma frase bem comprida para quebrar em duas")]
    assert athiontosrt.compor(segs, 10).count("-->") == 1


def test_srt_equalizer_quebra(monkeypatch):
    import types

    import srt as srtmod
    falso = types.ModuleType("srt_equalizer")
    falso.split_subtitle = lambda sub, n: [sub, srtmod.Subtitle(index=0, start=sub.start, end=sub.end, content="b")]
    monkeypatch.setitem(sys.modules, "srt_equalizer", falso)
    segs = [transcrever.Segmento(0.0, 2.0, "a")]
    assert athiontosrt.compor(segs, 10).count("-->") == 2


def test_wav_inexistente_nao_chama_o_athion(tmp_path, capsys):
    r = athiontosrt.main([str(tmp_path / "nao.wav"), str(tmp_path / "s.srt"), "address=http://x"],
                         cofre=cliente.CofreEmMemoria(SENTINELA))
    assert r == 1 and "o áudio não existe" in capsys.readouterr().err


@pytest.mark.parametrize("args", [["a.wav"], ["a.wav", "b.srt", "token=x"], ["a.wav", "b.srt", "device=cpu"]])
def test_uso_errado(args):
    assert athiontosrt.main(args, cofre=cliente.CofreEmMemoria(SENTINELA)) == 2


def test_sentinela_fora_da_saida_em_falha_de_transporte(tmp_path, capsys):
    audio = tmp_path / "a.wav"
    audio.write_bytes(wav())
    falso = AthionFalso(recusa_na_transcricao=(401, "token-invalido", f"o token {SENTINELA} não vale"))
    r = athiontosrt.main([str(audio), str(tmp_path / "a.srt"), "address=http://athion"],
                         cofre=cliente.CofreEmMemoria(SENTINELA), transporte=falso.transporte())
    saida = capsys.readouterr()
    assert r == 1 and SENTINELA not in saida.out + saida.err
