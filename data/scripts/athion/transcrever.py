# SPDX-FileCopyrightText: 2026 Jasson Junior
# SPDX-License-Identifier: GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
"""A transcrição do Kdenlive pelo Athion (Épico 2): o módulo comum de `athiontosrt.py` e `athiontotext.py`.

Molde: o `TranscritorV2` do Polyvox. O WAV sobe como artefato, a habilidade `transcribe` roda no Whisper do Spark
(a receita `vllm-whisper-large-v3-turbo`, a mesma do Polyvox, ligada antes como a voz na 1.2) e devolve o
`verbose_json` como artefato. O áudio enviado é liberado no fim, com sucesso ou não.
"""
from __future__ import annotations

import json
import sys
import uuid
from pathlib import Path
from typing import Any, Callable, NamedTuple, Optional

import cliente

#: O contrato da transcrição com artefatos (o mesmo do Polyvox).
CONTRATO = "2.3"
RECEITA = "vllm-whisper-large-v3-turbo"
#: O backend de ASR que o Athion manda ao Spark (o mesmo do Polyvox); `None` cairia no provider sintético (D14).
MODELO = "mlx_whisper"
SUGESTAO = "use um motor local (Whisper ou Vosk) em Configurações › Plugins"


class Segmento(NamedTuple):
    start: float
    end: float
    text: str


def percentual(valor: float) -> int:
    return max(0, min(100, int(round(valor))))


def _idioma(language: Optional[str]) -> Optional[str]:
    """D11: código ISO 639-1; vazio ("detectar") vai como `null` e o Whisper detecta."""
    return language.strip() or None if language else None


def _segmentos(verbose: Any) -> list[Segmento]:
    try:
        brutos = verbose["segments"]
        lista = [Segmento(float(s["start"]), float(s["end"]), str(s["text"]).strip()) for s in brutos]
    except (KeyError, TypeError, ValueError):
        raise cliente.FalhaDoAthion("o Athion respondeu fora do contrato (verbose_json sem segments válidos)") from None
    return sorted((s for s in lista if s.text and s.end > s.start), key=lambda s: s.start)


def transcrever(gateway: str, token: str, audio: bytes, language: Optional[str], *,
                progresso: Callable[[int], None] = lambda p: None, transporte: Any = None,
                ligar: Any = cliente.ligar_receita) -> list[Segmento]:
    from athion.client import v2

    extra = {"transporte": transporte} if transporte is not None else {}
    cliente.registrar_perfil(gateway, token, transporte=transporte, contrato=CONTRATO)
    ligar(gateway, token, RECEITA, transporte=transporte, contrato=CONTRATO)
    conversa = f"kdenlive-{uuid.uuid4().hex}"
    enviado = cliente._chamar(gateway, token, lambda: v2.enviar_artefato(gateway, conversa, "audio/wav", audio, token,
                                                                         CONTRATO, **extra))

    def pedir() -> list[Segmento]:
        entradas = {"audio_uri": enviado["uri"], "model": MODELO, "language": _idioma(language)}
        for evento in v2.pedir_habilidade(gateway, "transcribe", conversa, entradas, token, CONTRATO, **extra):
            if evento["tipo"] == "progresso":
                progresso(percentual(evento["percentual"]))
            elif evento["tipo"] == "erro":
                raise cliente.FalhaDoAthion(cliente.mascarar(
                    f"a transcrição falhou no Athion ({evento['codigo']}): {evento['motivo']}", token))
            elif evento["tipo"] == "fim":
                saida = next((a for a in evento["artefatos"] if str(a.get("mime") or "").startswith("application/json")),
                             None)
                if saida is None:
                    raise cliente.FalhaDoAthion("o Athion não devolveu o resultado da transcrição")
                try:
                    verbose = json.loads(v2.ler_artefato(gateway, saida["id"], token, CONTRATO, **extra))
                except ValueError:
                    raise cliente.FalhaDoAthion("o Athion respondeu fora do contrato (verbose_json)") from None
                return _segmentos(verbose)
        raise cliente.FalhaDoAthion("o Athion não devolveu o resultado da transcrição")  # pragma: no cover

    try:
        return cliente._chamar(gateway, token, pedir)
    finally:
        try:
            v2.liberar_artefato(gateway, enviado["id"], token, CONTRATO, **extra)
        except Exception:  # noqa: BLE001 — liberar é limpeza: o teto do perfil vence o áudio de todo jeito
            pass


def executar(nome: str, argv: list[str], posicionais: int, chaves: set[str], cofre: Any, transporte: Any,
             entregar: Callable[[list[Segmento], list[str], dict], None], *, progresso: Callable[[int], None] = lambda p: None
             ) -> int:
    """O esqueleto dos dois executáveis: argumentos, o áudio, o token, a transcrição e a entrega. Falha → código 1."""
    try:
        posicao, opcoes = cliente.ler_argumentos(argv, posicionais, chaves | {"address", "language"},
                                                 {"address": cliente.GATEWAY, "language": ""})
    except cliente.UsoErrado as erro:
        print(f"uso: {nome} — {erro}", file=sys.stderr)
        return 2
    gateway = opcoes["address"].rstrip("/")
    audio = Path(posicao[0])
    token = ""
    try:
        if not audio.is_file():
            raise cliente.FalhaDoAthion(f"o áudio não existe: {audio}")
        token = cliente.token_do(cofre if cofre is not None else cliente.CofreDoSistema())
        segmentos = transcrever(gateway, token, audio.read_bytes(), opcoes["language"], progresso=progresso,
                                transporte=transporte)
        entregar(segmentos, posicao, opcoes)
    except cliente.FalhaDoAthion as falha:
        print(cliente.mascarar(f"{falha} — {SUGESTAO}", token), file=sys.stderr)
        return 1
    return 0
