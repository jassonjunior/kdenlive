#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Jasson Junior
# SPDX-License-Identifier: GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
"""O job "Narração (Athion)" do Bin do Kdenlive (Story 1.1).

    narrar.py <source> <output> <arquivo de texto> <voz>

O `CustomJobTask` passa `{source} {output} {param2} {param1}` (D5: o `{param1}` do tipo "file" perde o valor no
Kdenlive, então a voz vai no `{param1}`, da lista, e o texto no `{param2}`). Sucesso: o WAV em `<output>` e código 0 —
o Kdenlive põe o arquivo no Bin. Qualquer falha: a mensagem em stderr (o log do job), código 1 e nenhum `<output>`.
"""
from __future__ import annotations

import io
import os
import sys
import tempfile
import wave
from pathlib import Path
from typing import Any, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))

import cliente  # noqa: E402

USO = "uso: narrar.py <source> <output> <arquivo de texto> <voz>"


def ler_texto(caminho: Path) -> str:
    try:
        texto = caminho.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise cliente.FalhaDoAthion(f"o arquivo de texto não está em UTF-8: {caminho}") from None
    except OSError as erro:
        raise cliente.FalhaDoAthion(f"não consegui ler o arquivo de texto {caminho} ({erro.strerror})") from None
    if not texto.strip():
        raise cliente.FalhaDoAthion("o arquivo de texto está vazio")
    return texto


def juntar(pedacos: list[tuple[int, bytes]], destino: Path) -> None:
    """Junta os pedaços na ordem do `indice` num WAV só, por um temporário renomeado no fim (nada parcial)."""
    if not pedacos:
        raise cliente.FalhaDoAthion("o Athion terminou a narração sem entregar nenhum áudio")
    formato: Optional[tuple] = None
    quadros: list[bytes] = []
    for indice, dados in sorted(pedacos, key=lambda p: p[0]):
        try:
            with wave.open(io.BytesIO(dados), "rb") as w:
                este = (w.getnchannels(), w.getsampwidth(), w.getframerate())
                quadros.append(w.readframes(w.getnframes()))
        except (wave.Error, EOFError):
            raise cliente.FalhaDoAthion(f"o pedaço {indice} da narração não é um WAV") from None
        if formato is None:
            formato = este
        elif este != formato:
            raise cliente.FalhaDoAthion(f"o pedaço {indice} veio num formato diferente dos outros ({este} ≠ {formato})")
    fd, temporario = tempfile.mkstemp(prefix=f".{destino.name}.", suffix=".parcial", dir=destino.parent)
    try:
        with os.fdopen(fd, "wb") as f, wave.open(f, "wb") as w:
            w.setnchannels(formato[0])
            w.setsampwidth(formato[1])
            w.setframerate(formato[2])
            for q in quadros:
                w.writeframes(q)
        os.replace(temporario, destino)
    except BaseException:
        Path(temporario).unlink(missing_ok=True)
        raise


def main(argv: list[str], *, gateway: str = cliente.GATEWAY, cofre: Any = None, transporte: Any = None) -> int:
    if len(argv) != 4:
        print(USO, file=sys.stderr)
        return 2
    _source, saida, arquivo, voz = argv
    token = ""
    try:
        voz = voz.strip()
        if not voz:
            raise cliente.FalhaDoAthion("escolha uma voz para a narração")
        texto = ler_texto(Path(arquivo))
        token = cliente.token_do(cofre if cofre is not None else cliente.CofreDoSistema())
        pedacos = cliente.narrar(gateway, token, voz, texto, transporte=transporte)
        juntar(pedacos, Path(saida))
    except cliente.FalhaDoAthion as falha:
        print(f"Narração (Athion): {cliente.mascarar(str(falha), token)}", file=sys.stderr)
        return 1
    print(f"Narração (Athion): {len(pedacos)} pedaço(s) em {saida}", file=sys.stderr)
    return 0


if __name__ == "__main__":  # pragma: no cover — o subprocesso dos testes entra pelo narrar_de_teste.py
    sys.exit(main(sys.argv[1:]))
