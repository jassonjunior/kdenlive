# SPDX-FileCopyrightText: 2026 Jasson Junior
# SPDX-License-Identifier: GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
"""O Athion falso dos testes: o mesmo roteiro serve ao transporte em memória (httpx) e ao servidor HTTP (subprocesso)."""
from __future__ import annotations

import io
import json
import sys
import threading
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))

SENTINELA = "tok-SENTINELA-123"


def wav(taxa: int = 24000, segundos: float = 0.1, amostra: int = 1) -> bytes:
    """Um WAV PCM 16 bits mono com `amostra` repetida (o valor diferencia os pedaços na junção)."""
    quadros = int(taxa * segundos)
    saida = io.BytesIO()
    with wave.open(saida, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(taxa)
        w.writeframes(amostra.to_bytes(2, "little", signed=True) * quadros)
    return saida.getvalue()


class AthionFalso:
    """O roteiro de um Athion: os pedaços que a narração entrega e o que ela faz de errado (recusa, erro no meio)."""

    def __init__(self, pedacos=None, *, recusa=None, recusa_no_perfil=None, erro_no_meio=None, sem_fim=False,
                 estados_da_voz=None, vozes=None, recusa_no_spark=None, faixa=("2.0", "2.5"), recusa_nas_vozes=None,
                 segmentos=None, progressos=(50,), erro_na_transcricao=None, recusa_na_transcricao=None,
                 sem_verbose=False):
        #: [(indice, bytes)] na ordem em que o Athion entrega
        self.pedacos = pedacos if pedacos is not None else [(0, wav(amostra=1)), (1, wav(amostra=2))]
        self.recusa = recusa                    # (status, codigo, motivo) no pedido da narração
        self.recusa_no_perfil = recusa_no_perfil
        self.erro_no_meio = erro_no_meio        # (codigo, motivo) depois do primeiro pedaço
        self.sem_fim = sem_fim
        #: o estado da receita de voz no Spark a cada chamada (subir, depois cada consulta); o último se repete
        self.estados_da_voz = list(estados_da_voz or ["no_ar"])
        self.vozes = vozes if vozes is not None else [
            {"id": "fernando", "nome": "Fernando", "tipo": "clone", "criada_em": "2026-12-23T04:30:11+00:00", "dono": "polyvox"},
            {"id": "thanos-2", "nome": "Thanos", "tipo": "clone", "criada_em": "2026-12-23T16:15:45+00:00", "dono": "polyvox"}]
        self.recusa_no_spark = recusa_no_spark
        self.faixa = faixa                      # (min, max) do /health; None = gateway só V1
        self.recusa_nas_vozes = recusa_nas_vozes
        #: o `verbose_json` da transcrição (`segments`) e o que o `transcribe` faz de errado
        self.segmentos = segmentos if segmentos is not None else [
            {"start": 1.5, "end": 3.0, "text": "mundo"}, {"start": 0.0, "end": 1.5, "text": " Olá "},
            {"start": 3.0, "end": 3.0, "text": " "}]
        self.progressos = list(progressos)
        self.erro_na_transcricao = erro_na_transcricao
        self.recusa_na_transcricao = recusa_na_transcricao
        self.sem_verbose = sem_verbose
        self.enviados: list[dict] = []          # uploads de artefato: tipo, conversa, tamanho
        self.pedidos: list[dict] = []           # o que chegou: metodo, caminho, cabecalhos, corpo
        self.liberados: list[str] = []

    # ── o roteiro, independente do transporte ──
    def responder(self, metodo: str, caminho: str, cabecalhos: dict, corpo: bytes):
        """→ (status, content_type, corpo: bytes | list[str] de linhas SSE)."""
        self.pedidos.append({"metodo": metodo, "caminho": caminho, "cabecalhos": cabecalhos, "corpo": corpo})
        if metodo == "PUT" and caminho == "/v2/perfis/kdenlive":
            if self.recusa_no_perfil:
                st, cod, mot = self.recusa_no_perfil
                return st, "application/json", json.dumps({"codigo": cod, "motivo": mot}).encode()
            return 200, "application/json", json.dumps({"versao": 1, "hash": "h"}).encode()
        if metodo == "GET" and caminho == "/health":
            corpo = {"status": "ok"}
            if self.faixa:
                corpo["contrato_v2"] = {"min": self.faixa[0], "max": self.faixa[1]}
            return 200, "application/json", json.dumps(corpo).encode()
        if caminho.startswith("/v2/spark/receitas/"):
            receita = caminho.split("/")[4]
            if self.recusa_no_spark:
                st, cod, mot = self.recusa_no_spark
                return st, "application/json", json.dumps({"codigo": cod, "motivo": mot}).encode()
            estado = self.estados_da_voz.pop(0) if len(self.estados_da_voz) > 1 else self.estados_da_voz[0]
            corpo = {"id": receita, "tarefa": "voz" if receita == "omnivoice" else "transcricao", "dono": "kdenlive",
                     "nome": f"{receita}-observatory", "rota": f"/{receita}-observatory/v1", "estado": estado,
                     "motivo": "sem memória" if estado == "erro" else None}
            return (202 if metodo == "POST" else 200), "application/json", json.dumps(corpo).encode()
        if metodo == "GET" and caminho == "/v2/vozes":
            if self.recusa_nas_vozes:
                st, cod, mot = self.recusa_nas_vozes
                return st, "application/json", json.dumps({"codigo": cod, "motivo": mot}).encode()
            return 200, "application/json", json.dumps({"vozes": self.vozes}).encode()
        if metodo == "POST" and caminho == "/v2/habilidades/narrate":
            if self.recusa:
                st, cod, mot = self.recusa
                return st, "application/json", json.dumps({"codigo": cod, "motivo": mot}).encode()
            eventos = [{"tipo": "trabalho", "id": "t1"}]
            for n, (indice, _) in enumerate(self.pedacos):
                eventos.append({"tipo": "audio", "indice": indice, "final": n == len(self.pedacos) - 1,
                                "artefato": {"id": f"a{indice}", "uri": f"athion://artefato/a{indice}",
                                             "mime": "audio/wav"}})
                if self.erro_no_meio and n == 0:
                    cod, mot = self.erro_no_meio
                    eventos.append({"tipo": "erro", "codigo": cod, "motivo": mot})
                    break
            else:
                if not self.sem_fim:
                    eventos.append({"tipo": "fim", "artefatos": []})
            return 200, "text/event-stream", [f"data: {json.dumps(e)}" for e in eventos]
        if metodo == "POST" and caminho == "/v2/artefatos":
            ident = f"up{len(self.enviados)}"
            self.enviados.append({"id": ident, "tamanho": len(corpo)})
            return 200, "application/json", json.dumps({"id": ident, "uri": f"athion://artefato/{ident}",
                                                        "conversa": "c", "expira_em": "2026-12-25T00:00:00Z"}).encode()
        if metodo == "POST" and caminho == "/v2/habilidades/transcribe":
            if self.recusa_na_transcricao:
                st, cod, mot = self.recusa_na_transcricao
                return st, "application/json", json.dumps({"codigo": cod, "motivo": mot}).encode()
            eventos = [{"tipo": "trabalho", "id": "t2"}]
            eventos += [{"tipo": "progresso", "percentual": p} for p in self.progressos]
            if self.erro_na_transcricao:
                cod, mot = self.erro_na_transcricao
                eventos.append({"tipo": "erro", "codigo": cod, "motivo": mot})
            else:
                artefatos = [] if self.sem_verbose else [{"id": "vj", "uri": "athion://artefato/vj",
                                                          "mime": "application/json"}]
                eventos.append({"tipo": "fim", "artefatos": artefatos})
            return 200, "text/event-stream", [f"data: {json.dumps(e)}" for e in eventos]
        if caminho.startswith("/v2/artefatos/"):
            ident = caminho.rsplit("/", 1)[1]
            if metodo == "GET" and ident == "vj":
                return 200, "application/json", json.dumps({"text": "x", "segments": self.segmentos}).encode()
            if metodo == "GET":
                for indice, dados in self.pedacos:
                    if f"a{indice}" == ident:
                        return 200, "audio/wav", dados
                return 404, "application/json", json.dumps({"codigo": "artefato-inexistente", "motivo": "não"}).encode()
            if metodo == "DELETE":
                self.liberados.append(ident)
                return 204, "application/json", b""
        return 404, "application/json", json.dumps({"codigo": "rota-inexistente", "motivo": caminho}).encode()

    def pedidos_de(self, metodo: str, prefixo: str) -> list[dict]:
        return [p for p in self.pedidos if p["metodo"] == metodo and p["caminho"].startswith(prefixo)]

    # ── transporte em memória ──
    def transporte(self):
        import httpx

        def handler(req: httpx.Request) -> httpx.Response:
            st, tipo, corpo = self.responder(req.method, req.url.path, dict(req.headers), req.content)
            if isinstance(corpo, list):
                corpo = ("\n\n".join(corpo) + "\n\n").encode()
            return httpx.Response(st, headers={"content-type": tipo}, content=corpo)

        return httpx.MockTransport(handler)

    # ── servidor HTTP de verdade (para o subprocesso) ──
    def servir(self):
        falso = self

        class Manipulador(BaseHTTPRequestHandler):
            def log_message(self, *a):  # silêncio
                pass

            def _tratar(self):
                tamanho = int(self.headers.get("Content-Length") or 0)
                corpo = self.rfile.read(tamanho) if tamanho else b""
                st, tipo, saida = falso.responder(self.command, self.path.split("?")[0],
                                                  {k.lower(): v for k, v in self.headers.items()}, corpo)
                if isinstance(saida, list):
                    saida = ("\n\n".join(saida) + "\n\n").encode()
                self.send_response(st)
                self.send_header("Content-Type", tipo)
                self.send_header("Content-Length", str(len(saida)))
                self.end_headers()
                self.wfile.write(saida)

            do_GET = do_PUT = do_POST = do_DELETE = _tratar

        servidor = ThreadingHTTPServer(("127.0.0.1", 0), Manipulador)
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        return servidor, f"http://127.0.0.1:{servidor.server_address[1]}"


@pytest.fixture
def texto(tmp_path) -> Path:
    arquivo = tmp_path / "roteiro.txt"
    arquivo.write_text("Olá, mundo. Este é o roteiro da narração.\nSegunda linha com acentuação.\n", encoding="utf-8")
    return arquivo


@pytest.fixture
def clipe(tmp_path) -> Path:
    arquivo = tmp_path / "clipe.mp4"
    arquivo.write_bytes(b"\x00")
    return arquivo
