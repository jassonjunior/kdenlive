# SPDX-FileCopyrightText: 2026 Jasson Junior
# SPDX-License-Identifier: GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
"""O `narrar.py` com o Athion falso e o cofre em memória, passados por parâmetro (só para os testes em subprocesso).

O endereço e o token vêm do ambiente DESTE arquivo de teste; o `narrar.py` de produção não lê ambiente nenhum.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cliente  # noqa: E402
import narrar  # noqa: E402

if __name__ == "__main__":
    token = os.environ.get("ATHION_FALSO_TOKEN") or None
    sys.exit(narrar.main(sys.argv[1:], gateway=os.environ["ATHION_FALSO_URL"], cofre=cliente.CofreEmMemoria(token)))
