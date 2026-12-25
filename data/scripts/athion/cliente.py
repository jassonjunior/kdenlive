# SPDX-FileCopyrightText: 2026 Jasson Junior
# SPDX-License-Identifier: GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
"""O Kdenlive falando com o Athion pelo contrato V2 (Story 1.1; base do Épico 2).

- **Endereço:** só o gateway da casa, `GATEWAY` (o LaunchAgent `com.athion.gateway`, o mesmo da Monetária). Os testes
  passam outro endereço por parâmetro; nada aqui lê ambiente ou configuração do usuário.
- **Token:** só no Keychain (serviço `org.kdenlive.athion`, conta `token`). Ele vive no cabeçalho da requisição e em
  nenhum outro lugar: as mensagens de falha passam por `mascarar` e as exceções do cliente não viajam encadeadas.
- **Voz no Spark (D8):** antes de narrar, o Kdenlive entra na receita de voz do Spark pelo Athion
  (`POST /v2/spark/receitas/omnivoice/subir`, como o Polyvox) e só narra com ela no ar — senão falha, sem ir ao Mac.
- **Vozes (D7):** as que o Athion libera ao `kdenlive` (`GET /v2/vozes`: as do Polyvox, por `vozes_de`).
- O `athion-client` é importado só dentro das funções: o `gravar_token.py` roda no Python do sistema, sem o venv.

    python cliente.py vozes     # os ids das vozes liberadas, um por linha (usa o token do Keychain)
"""
from __future__ import annotations

import ctypes
import sys
import time
import uuid
from pathlib import Path
from typing import Any, Optional

GATEWAY = "http://127.0.0.1:8010"
#: O contrato da narração em blocos (o mesmo do Polyvox, `athion_v2.py`).
CONTRATO = "2.5"
PERFIL = Path(__file__).resolve().with_name("perfil_athion.json")
NOME_DO_PERFIL = "kdenlive"
SERVICO = "org.kdenlive.athion"
CONTA = "token"
GRAVAR_TOKEN = Path(__file__).resolve().with_name("gravar_token.py")
INSTALAR_JOB = Path(__file__).resolve().with_name("instalar_job.py")
#: A receita de voz do Spark (OmniVoice), a mesma do Polyvox (D8).
RECEITA_DA_VOZ = "omnivoice"
#: A subida do OmniVoice do zero leva minutos; com a instância no ar, entrar nela é imediato (o mesmo prazo do Polyvox).
PRAZO_DA_VOZ_S = 600.0
INTERVALO_DA_VOZ_S = 5.0


class FalhaDoAthion(Exception):
    """Uma falha já em texto legível para o log do job (sem o token)."""


class SemToken(FalhaDoAthion):
    def __init__(self) -> None:
        super().__init__("o Kdenlive ainda não tem o token do Athion: gere o token do satélite kdenlive no Observatório "
                         f"e grave com `python3 {GRAVAR_TOKEN}`")


class CofreIndisponivel(FalhaDoAthion):
    pass


def mascarar(texto: str, token: str) -> str:
    """Tira o token de qualquer texto que vá para a saída (defesa extra: o Athion pode ecoar algo)."""
    return texto.replace(token, "***") if token else texto


class CofreEmMemoria:
    """O cofre dos testes."""

    def __init__(self, token: Optional[str] = None) -> None:
        self._token = token

    def ler(self) -> Optional[str]:
        return self._token

    def gravar(self, token: str) -> None:
        self._token = token


class CofreDoSistema:  # pragma: no cover — costura com o Keychain real; coberta pelo smoke do dono (D4)
    """O Keychain do macOS pelo Security.framework (molde: `Polyvox/engine/polyvox_engine/athion_v2.py`).

    Pelo `ctypes`, e não pelo CLI `security`: o `add-generic-password -w <token>` poria o token no argumento do processo.
    """

    def __init__(self) -> None:
        if sys.platform != "darwin":
            raise CofreIndisponivel("o Keychain só existe no macOS")
        self._sec = ctypes.cdll.LoadLibrary("/System/Library/Frameworks/Security.framework/Security")
        self._cf = cf = ctypes.cdll.LoadLibrary("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
        cf.CFStringCreateWithCString.restype = ctypes.c_void_p
        cf.CFStringCreateWithCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint32]
        cf.CFDataCreate.restype = ctypes.c_void_p
        cf.CFDataCreate.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_long]
        cf.CFDictionaryCreate.restype = ctypes.c_void_p
        cf.CFDictionaryCreate.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_long,
                                          ctypes.c_void_p, ctypes.c_void_p]
        cf.CFDataGetBytePtr.restype = ctypes.c_void_p
        cf.CFDataGetBytePtr.argtypes = [ctypes.c_void_p]
        cf.CFDataGetLength.restype = ctypes.c_long
        cf.CFDataGetLength.argtypes = [ctypes.c_void_p]
        cf.CFRelease.argtypes = [ctypes.c_void_p]
        for nome in ("SecItemCopyMatching", "SecItemAdd"):
            getattr(self._sec, nome).restype = ctypes.c_int32
            getattr(self._sec, nome).argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
        self._sec.SecItemDelete.restype = ctypes.c_int32
        self._sec.SecItemDelete.argtypes = [ctypes.c_void_p]

    def _k(self, nome: str) -> ctypes.c_void_p:
        return ctypes.c_void_p.in_dll(self._sec, nome)

    def _str(self, texto: str) -> ctypes.c_void_p:
        return self._cf.CFStringCreateWithCString(None, texto.encode("utf-8"), 0x08000100)

    def _dict(self, pares: list) -> ctypes.c_void_p:
        chaves = (ctypes.c_void_p * len(pares))(*[p[0] for p in pares])
        valores = (ctypes.c_void_p * len(pares))(*[p[1] for p in pares])
        return self._cf.CFDictionaryCreate(None, chaves, valores, len(pares),
                                           ctypes.addressof(ctypes.c_void_p.in_dll(self._cf, "kCFTypeDictionaryKeyCallBacks")),
                                           ctypes.addressof(ctypes.c_void_p.in_dll(self._cf, "kCFTypeDictionaryValueCallBacks")))

    def _consulta(self) -> list:
        return [(self._k("kSecClass"), self._k("kSecClassGenericPassword")),
                (self._k("kSecAttrService"), self._str(SERVICO)), (self._k("kSecAttrAccount"), self._str(CONTA))]

    def ler(self) -> Optional[str]:
        q = self._dict(self._consulta() + [(self._k("kSecReturnData"), ctypes.c_void_p.in_dll(self._cf, "kCFBooleanTrue"))])
        saida = ctypes.c_void_p()
        status = self._sec.SecItemCopyMatching(q, ctypes.byref(saida))
        self._cf.CFRelease(q)
        if status == -25300:            # errSecItemNotFound
            return None
        if status != 0 or not saida.value:
            raise CofreIndisponivel(f"o Keychain recusou a leitura do token (status {status})")
        dados = ctypes.string_at(self._cf.CFDataGetBytePtr(saida), self._cf.CFDataGetLength(saida))
        self._cf.CFRelease(saida)
        return dados.decode("utf-8").strip() or None

    def gravar(self, token: str) -> None:
        q = self._dict(self._consulta())
        status = self._sec.SecItemDelete(q)
        self._cf.CFRelease(q)
        if status not in (0, -25300):
            raise CofreIndisponivel(f"o Keychain recusou apagar o token anterior (status {status})")
        bruto = token.encode("utf-8")
        dados = self._cf.CFDataCreate(None, bruto, len(bruto))
        item = self._dict(self._consulta() + [(self._k("kSecAttrLabel"), self._str("Kdenlive — token do Athion")),
                                              (self._k("kSecValueData"), dados)])
        status = self._sec.SecItemAdd(item, None)
        self._cf.CFRelease(item)
        if status != 0:
            raise CofreIndisponivel(f"o Keychain recusou a gravação do token (status {status})")


class UsoErrado(Exception):
    """Argumentos fora do contrato do script (o Kdenlive só passa os que a spec lista): código de saída 2."""


def ler_argumentos(argv: list[str], posicionais: int, chaves: set[str], padroes: dict[str, str]) -> tuple[list[str], dict]:
    """`<pos1> … chave=valor …`, como os scripts do Whisper. O token nunca vem por argumento: `token=` é uso errado."""
    if len(argv) < posicionais:
        raise UsoErrado(f"faltam argumentos: são {posicionais} antes das opções")
    opcoes = dict(padroes)
    for arg in argv[posicionais:]:
        chave, igual, valor = arg.partition("=")
        if not igual or chave not in chaves:
            raise UsoErrado(f"opção desconhecida: {chave}" if chave != "token" else "o token não vai por argumento")
        opcoes[chave] = valor
    return argv[:posicionais], opcoes


def token_do(cofre: Any) -> str:
    token = cofre.ler()
    if not token:
        raise SemToken()
    return token


def _chamar(gateway: str, token: str, funcao: Any) -> Any:
    """Roda `funcao()` e troca as exceções do `athion-client` por `FalhaDoAthion` legível, sem o token."""
    from athion.client import v2

    try:
        return funcao()
    except v2.RecusaDoAthion as recusa:
        mensagem = f"o Athion recusou ({recusa.codigo}): {recusa.motivo}"
        if recusa.codigo == "voz-desconhecida":   # RN4 da 1.2: a voz sumiu do Polyvox depois da última lista
            mensagem += f" — atualize a lista de vozes do job: `python3 {INSTALAR_JOB}`"
    except v2.ErroDeTransporte as erro:
        mensagem = f"o Athion não respondeu em {gateway} ({erro})"
    except v2.ErroDeContrato as erro:
        mensagem = f"o Athion respondeu fora do contrato ({erro})"
    raise FalhaDoAthion(mascarar(mensagem, token))


def registrar_perfil(gateway: str, token: str, *, transporte: Any = None, contrato: str = CONTRATO) -> None:
    from athion.client import v2

    extra = {"transporte": transporte} if transporte is not None else {}
    _chamar(gateway, token, lambda: v2.registrar_perfil(gateway, NOME_DO_PERFIL, PERFIL.read_bytes(), token, contrato,
                                                        **extra))


def _pedir(gateway: str, token: str, metodo: str, caminho: str, *, transporte: Any = None,
           contrato: str = CONTRATO) -> Any:
    """Uma chamada JSON ao Athion fora do que o `athion-client` cobre (`/v2/spark`, `/v2/vozes`), com o mesmo transporte,
    cabeçalhos e leitura de recusa do cliente (as funções internas dele — o mesmo repositório do dono)."""
    from athion.client import v2

    def chamar() -> Any:
        resposta = v2._enviar(metodo, gateway.rstrip("/") + caminho, espera=v2.SEGUNDOS_DO_REGISTRO,
                              transporte=transporte, headers=v2._cabecalhos(token, contrato))
        if resposta.status_code >= 400:
            raise v2._recusa_ou_erro(resposta)
        try:
            return resposta.json()
        except ValueError:
            raise v2.ErroDeContrato(caminho, "não é JSON") from None

    return _chamar(gateway, token, chamar)


def vozes(gateway: str, token: str, *, transporte: Any = None) -> list[str]:
    """Os ids das vozes que o Athion libera ao `kdenlive` (as do Polyvox, D7)."""
    corpo = _pedir(gateway, token, "GET", "/v2/vozes", transporte=transporte)
    lista = corpo.get("vozes") if isinstance(corpo, dict) else None
    if not isinstance(lista, list):
        raise FalhaDoAthion("o Athion respondeu fora do contrato (vozes)")
    return [v["id"] for v in lista if isinstance(v, dict) and isinstance(v.get("id"), str) and v["id"]]


def ligar_receita(gateway: str, token: str, receita: str, *, transporte: Any = None, prazo: float = PRAZO_DA_VOZ_S,
                  intervalo: float = INTERVALO_DA_VOZ_S, dormir: Any = time.sleep, relogio: Any = time.monotonic,
                  contrato: str = CONTRATO) -> str:
    """Entra numa receita do Spark pelo Athion (sobe se não está no ar) e espera ela ficar no ar. Devolve o nome da
    instância. Sem ela no ar o pedido cairia no Mac (oMLX) — o dono não quer (D8): aqui vira falha."""
    caminho = f"/v2/spark/receitas/{receita}"
    estado = _pedir(gateway, token, "POST", caminho + "/subir", transporte=transporte, contrato=contrato)
    inicio = relogio()
    while True:
        situacao = estado.get("estado") if isinstance(estado, dict) else None
        if situacao == "no_ar":
            return str(estado.get("nome") or receita)
        if situacao == "erro" or situacao is None:
            motivo = estado.get("motivo") if isinstance(estado, dict) else None
            raise FalhaDoAthion(mascarar(f"a receita do Spark ({receita}) não subiu: {motivo or situacao}", token))
        if relogio() - inicio >= prazo:
            raise FalhaDoAthion(f"a receita do Spark ({receita}) não ficou no ar em {prazo:g}s (está {situacao})")
        dormir(intervalo)
        estado = _pedir(gateway, token, "GET", caminho, transporte=transporte, contrato=contrato)


def ligar_a_voz(gateway: str, token: str, **opcoes: Any) -> str:
    """A voz do Spark (OmniVoice), a mesma receita do Polyvox (D8)."""
    return ligar_receita(gateway, token, RECEITA_DA_VOZ, **opcoes)


def narrar(gateway: str, token: str, voz: str, texto: str, *, transporte: Any = None,
           ligar: Any = ligar_a_voz) -> list[tuple[int, bytes]]:
    """Registra o perfil, pede `narrate` e devolve os pedaços `(indice, wav)` na ordem de chegada.

    Cada artefato é lido e liberado no Athion assim que chega; um evento `erro` vira `FalhaDoAthion` (nada parcial)."""
    from athion.client import v2

    extra = {"transporte": transporte} if transporte is not None else {}
    registrar_perfil(gateway, token, transporte=transporte)
    ligar(gateway, token, transporte=transporte)
    conversa = f"kdenlive-{uuid.uuid4().hex}"

    def pedir() -> list[tuple[int, bytes]]:
        pedacos: list[tuple[int, bytes]] = []
        eventos = v2.pedir_habilidade(gateway, "narrate", conversa, {"voice_id": voz, "text": texto}, token, CONTRATO,
                                      **extra)
        try:
            for evento in eventos:
                if evento["tipo"] == "audio":
                    artefato = evento["artefato"]["id"]
                    pedacos.append((evento["indice"], v2.ler_artefato(gateway, artefato, token, CONTRATO, **extra)))
                    try:
                        v2.liberar_artefato(gateway, artefato, token, CONTRATO, **extra)
                    except Exception:  # noqa: BLE001 — liberar é limpeza: o teto do perfil vence o artefato de todo jeito
                        pass
                elif evento["tipo"] == "erro":
                    raise FalhaDoAthion(mascarar(f"a narração falhou no Athion ({evento['codigo']}): {evento['motivo']}",
                                                 token))
                elif evento["tipo"] == "fim":
                    break
        finally:
            eventos.close()
        return pedacos

    return _chamar(gateway, token, pedir)


def main(argv: list[str], *, gateway: str = GATEWAY, cofre: Any = None, transporte: Any = None) -> int:
    if argv != ["vozes"]:
        print("uso: cliente.py vozes", file=sys.stderr)
        return 2
    token = ""
    try:
        token = token_do(cofre if cofre is not None else CofreDoSistema())
        for ident in vozes(gateway, token, transporte=transporte):
            print(ident)
    except FalhaDoAthion as falha:
        print(mascarar(str(falha), token), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":  # pragma: no cover — o instalador chama pelo python do venv
    sys.exit(main(sys.argv[1:]))
