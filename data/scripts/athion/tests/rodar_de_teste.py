# SPDX-FileCopyrightText: 2026 Jasson Junior
# SPDX-License-Identifier: GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
"""Roda um script do motor de transcrição com o cofre em memória (só para os testes em subprocesso).

    python rodar_de_teste.py <modulo> <argumentos do script...>

O token vem do ambiente DESTE arquivo de teste; os scripts de produção leem só o Keychain.
"""
import importlib
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cliente  # noqa: E402

if __name__ == "__main__":
    modulo = importlib.import_module(sys.argv[1])
    token = os.environ.get("ATHION_FALSO_TOKEN") or None
    sys.exit(modulo.main(sys.argv[2:], cofre=cliente.CofreEmMemoria(token)))
