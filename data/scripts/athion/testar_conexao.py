# SPDX-FileCopyrightText: 2026 Jasson Junior
# SPDX-License-Identifier: GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
"""O "Testar conexão" do motor Athion em Configurações › Plugins (Story 2.1, RN4).

    testar_conexao.py [address=<url>]

Escreve UMA linha no stdout (a tela mostra essa linha) e sai com 0 só no "Athion ok". O token vem do Keychain.
"""
from __future__ import annotations

import sys
from typing import Any

import cliente

#: O contrato mínimo do motor de transcrição (a habilidade `transcribe` com artefatos — 2.3).
MINIMO = (2, 3)


def argumentos(argv: list[str]) -> dict:
    return cliente.ler_argumentos(argv, 0, {"address"}, {"address": cliente.GATEWAY})[1]


def _versao(par: tuple[int, int]) -> str:
    return f"{par[0]}.{par[1]}"


def testar(gateway: str, cofre: Any, *, transporte: Any = None) -> tuple[bool, str]:
    from athion.client import v2

    extra = {"transporte": transporte} if transporte is not None else {}
    try:
        faixa = v2.ler_faixa(gateway, **extra)
    except (v2.ErroDeTransporte, v2.ErroDeContrato):
        return False, f"o Athion não respondeu em {gateway}"
    if faixa is None or not faixa.min <= MINIMO <= faixa.max:
        return False, "o Athion anuncia contrato abaixo de 2.3 — atualize o Athion"
    token = ""
    try:
        token = cliente.token_do(cofre)
        cliente.vozes(gateway, token, transporte=transporte)   # a rota exige o token: é a prova de que ele vale
    except cliente.SemToken:
        return False, f"o Kdenlive ainda não tem o token — rode `python3 {cliente.GRAVAR_TOKEN}`"
    except cliente.FalhaDoAthion as falha:
        if "(token-" in str(falha) or "(401" in str(falha):
            return False, "o token do Kdenlive não foi aceito"
        return False, cliente.mascarar(str(falha), token)
    return True, f"Athion ok — contrato {_versao(faixa.min)} a {_versao(faixa.max)}"


def main(argv: list[str], *, cofre: Any = None, transporte: Any = None) -> int:
    try:
        gateway = argumentos(argv)["address"].rstrip("/")
    except cliente.UsoErrado as erro:
        print(f"uso: testar_conexao.py [address=<url>] — {erro}", file=sys.stderr)
        return 2
    ok, linha = testar(gateway, cofre if cofre is not None else cliente.CofreDoSistema(), transporte=transporte)
    print(linha, flush=True)
    return 0 if ok else 1


if __name__ == "__main__":  # pragma: no cover — a tela de Plugins chama pelo python do athion-venv
    sys.exit(main(sys.argv[1:]))
