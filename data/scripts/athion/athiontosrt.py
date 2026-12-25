# SPDX-FileCopyrightText: 2026 Jasson Junior
# SPDX-License-Identifier: GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
"""As legendas automáticas pelo Athion (Story 2.2) — o par do `whispertosrt.py` para o motor Athion.

    athiontosrt.py <wav> <srt> [address=<url>] [language=<iso>] [max_line_width=N] [max_line_count=N]

Progresso no stdout como `NN%|` (o leitor `SpeechDialog::slotProcessWhisperProgress`); o `.srt` em `<srt>`, que o
diálogo importa. Falha → código 1, sem `<srt>`, a mensagem no stderr. O token vem do Keychain.
"""
from __future__ import annotations

import datetime
import os
import sys
from pathlib import Path
from typing import Any, Optional

import transcrever


def compor(segmentos: list[transcrever.Segmento], max_line_width: Optional[int]) -> str:
    import srt

    legendas = [srt.Subtitle(index=i + 1, start=datetime.timedelta(seconds=s.start),
                             end=datetime.timedelta(seconds=s.end), content=s.text) for i, s in enumerate(segmentos)]
    if max_line_width:
        try:
            import srt_equalizer
        except ModuleNotFoundError:
            pass  # como no whispertosrt.py: sem o equalizador, as legendas seguem inteiras
        else:
            legendas = [q for l in legendas for q in srt_equalizer.split_subtitle(l, int(max_line_width))]
    return srt.compose(legendas)


def _progresso(valor: int) -> None:
    print(f"{valor}%|", flush=True)


def main(argv: list[str], *, cofre: Any = None, transporte: Any = None) -> int:
    def entregar(segmentos, posicao, opcoes) -> None:
        destino = Path(posicao[1])
        largura = int(opcoes["max_line_width"]) if opcoes.get("max_line_width") else None
        temporario = destino.with_name(destino.name + ".parcial")
        temporario.write_text(compor(segmentos, largura), encoding="utf-8")
        os.replace(temporario, destino)
        _progresso(100)

    return transcrever.executar("athiontosrt.py <wav> <srt> [chave=valor…]", argv, 2,
                                {"max_line_width", "max_line_count"}, cofre, transporte, entregar,
                                progresso=_progresso)


if __name__ == "__main__":  # pragma: no cover — o diálogo de legendas chama pelo python do athion-venv
    sys.exit(main(sys.argv[1:]))
