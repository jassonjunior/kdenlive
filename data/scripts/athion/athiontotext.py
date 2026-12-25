# SPDX-FileCopyrightText: 2026 Jasson Junior
# SPDX-License-Identifier: GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
"""A edição por texto pelo Athion (Story 2.3) — o par do `whispertotext.py` para o motor Athion.

    athiontotext.py <wav> [address=<url>] [language=<iso>]

Para cada frase: `[início>fim]` e, na linha seguinte, `[início>fim]<frase>` — o formato que o
`TextBasedEdit::slotProcessWhisperSpeech` lê. Sem tempo por palavra no Whisper do Spark, é um trecho por frase (NFR9):
o corte pelo texto é por frase. Falha → código 1, sem nenhuma linha `[` no stdout.
"""
from __future__ import annotations

import sys
from typing import Any

import transcrever


def linhas(segmentos: list[transcrever.Segmento]) -> list[str]:
    saida = []
    for s in segmentos:
        tempo = f"[{s.start}>{s.end}]"
        saida += [tempo, tempo + s.text]
    return saida


def main(argv: list[str], *, cofre: Any = None, transporte: Any = None) -> int:
    def entregar(segmentos, posicao, opcoes) -> None:
        # tudo de uma vez, só depois do resultado: falha no meio não deixa texto parcial
        print("\n".join(linhas(segmentos)), flush=True)

    return transcrever.executar("athiontotext.py <wav> [chave=valor…]", argv, 1, set(), cofre, transporte, entregar)


if __name__ == "__main__":  # pragma: no cover — a edição por texto chama pelo python do athion-venv
    sys.exit(main(sys.argv[1:]))
