#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Jasson Junior
# SPDX-License-Identifier: GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
"""Grava no Keychain o token do satélite `kdenlive` no Athion (Story 1.1, D4).

    python3 gravar_token.py

O token é colado no terminal (sem eco). Passar o token por argumento é recusado: ele ficaria no histórico do shell e
na lista de processos.
"""
from __future__ import annotations

import getpass
import sys
from pathlib import Path
from typing import Any, Callable

sys.path.insert(0, str(Path(__file__).resolve().parent))

import cliente  # noqa: E402


def main(argv: list[str], *, cofre: Any = None, ler: Callable[[str], str] = getpass.getpass) -> int:
    if argv:
        print("o token é colado quando o script pergunta, não passado por argumento — rode só `gravar_token.py`",
              file=sys.stderr)
        return 2
    try:
        token = ler("Cole o token do Athion para o Kdenlive (não aparece na tela): ").strip()
    except (KeyboardInterrupt, EOFError):
        print("\ncancelado — nada foi gravado", file=sys.stderr)
        return 1
    if not token:
        print("token vazio — nada foi gravado", file=sys.stderr)
        return 1
    try:
        (cofre if cofre is not None else cliente.CofreDoSistema()).gravar(token)
    except cliente.FalhaDoAthion as falha:  # pragma: no cover — só o Keychain real recusa
        print(cliente.mascarar(str(falha), token), file=sys.stderr)
        return 1
    print(f"token gravado no Keychain ({cliente.SERVICO})")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main(sys.argv[1:]))
