#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Jasson Junior
# SPDX-License-Identifier: GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
"""Instala o job "Narração (Athion)" no Kdenlive do usuário (Story 1.1, RN10).

    python3 instalar_job.py [--athion-client <caminho ou requisito>]

1. O venv próprio (`~/Library/Application Support/kdenlive/athion-venv`, Python >= 3.12) pelo `uv`, com o
   `athion-client` — o venv do Kdenlive (3.9) não é tocado.
2. As vozes que o Athion libera ao `kdenlive` (as do Polyvox, D7) — o token já precisa estar gravado.
3. O job `athion-narracao` no `clipjobsettings.rc` do usuário, editado linha a linha (design, "edição do .rc por linhas"): só as linhas
   `athion-narracao=…` mudam, o resto fica byte a byte; backup antes de gravar; rodar de novo não duplica.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Optional

AQUI = Path(__file__).resolve().parent
PASTA_DO_KDENLIVE = Path.home() / "Library" / "Application Support" / "kdenlive"
RC = PASTA_DO_KDENLIVE / "clipjobsettings.rc"
VENV = PASTA_DO_KDENLIVE / "athion-venv"
#: D6: o checkout local do WB-Athion, ao lado do repositório do Kdenlive (como a Monetária) — a tag
#: `athion-client-v0.4.1` é anterior ao contrato V2 e não tem `athion.client.v2`.
ATHION_CLIENT = str(AQUI.parents[2].parent / "WB-Athion" / "Athion" / "packages" / "athion-client")
CHAVE = "athion-narracao"


def valores_do_job(python: Path, script: Path, vozes: list[str]) -> dict[str, str]:
    """Grupo do `.rc` → valor da chave `athion-narracao` (os grupos que o `ClipJobManager` lê)."""
    caminho = f'"{script}"' if " " in str(script) else str(script)
    return {
        "Ids": "Narração (Athion)",
        "EnabledTypes": "avi",
        "Binary": str(python),
        # D5: a voz no {param1} (lista), o texto no {param2} (arquivo); o narrar.py recebe texto antes da voz.
        "Parameters": f"{caminho} {{source}} {{output}} {{param2}} {{param1}}",
        "Output": "wav",
        "Param1Type": "list",
        "Param1Name": "Voz",
        # D7: as vozes que o Athion libera ao kdenlive (as do Polyvox); rodar o instalador de novo atualiza a lista
        "Param1List": "  ".join(vozes),
        "Param2Type": "file",
        "Param2Name": "Arquivo de texto",
        "Description": "Narra um arquivo de texto com uma voz do Athion e põe o WAV no Bin.",
    }


def _cabecalho(linha: str) -> Optional[str]:
    s = linha.strip()
    return s[1:-1] if s.startswith("[") and s.endswith("]") and len(s) > 2 else None


def _editar(linhas: list[str], valores: dict[str, str]) -> list[str]:
    linhas = list(linhas)
    if linhas and not linhas[-1].endswith("\n"):
        linhas[-1] += "\n"
    for grupo, valor in valores.items():
        nova = f"{CHAVE}={valor}\n"
        # as faixas [início, fim) de cada ocorrência do grupo (o KConfig junta grupos repetidos)
        faixas, i = [], 0
        while i < len(linhas):
            if _cabecalho(linhas[i]) == grupo:
                fim = i + 1
                while fim < len(linhas) and _cabecalho(linhas[fim]) is None:
                    fim += 1
                faixas.append((i, fim))
                i = fim
            else:
                i += 1
        if not faixas:
            if linhas and linhas[-1].strip():
                linhas.append("\n")
            linhas += [f"[{grupo}]\n", nova]
            continue
        achou = False
        for inicio, fim in reversed(faixas):     # de trás para a frente: os índices das anteriores não mudam
            for j in range(fim - 1, inicio, -1):
                if linhas[j].split("=", 1)[0].strip() == CHAVE:
                    if achou:
                        del linhas[j]           # repetida: fica só uma
                    else:
                        linhas[j], achou = nova, True
        if not achou:
            inicio, fim = faixas[-1]
            pos = fim
            while pos - 1 > inicio and not linhas[pos - 1].strip():
                pos -= 1                         # antes das linhas em branco que separam do próximo grupo
            linhas.insert(pos, nova)
    return linhas


def _carimbo() -> str:
    return time.strftime("%Y%m%d-%H%M%S")


def _backup(rc: Path) -> Path:
    base = rc.with_name(f"{rc.name}.antes-athion-{_carimbo()}")
    destino, n = base, 0
    while destino.exists():
        n += 1
        destino = base.with_name(f"{base.name}-{n}")
    shutil.copy2(rc, destino)
    return destino


def gravar_job(rc: Path, python: Path, script: Path, vozes: list[str]) -> Optional[Path]:
    """Grava o job no `.rc` (backup antes, se o arquivo existe e muda). Devolve o backup, ou `None`."""
    original = rc.read_text(encoding="utf-8") if rc.exists() else ""
    novo = "".join(_editar(original.splitlines(keepends=True), valores_do_job(python, script, vozes)))
    if novo == original:
        return None
    backup = _backup(rc) if rc.exists() else None
    rc.parent.mkdir(parents=True, exist_ok=True)
    fd, temporario = tempfile.mkstemp(prefix=f".{rc.name}.", dir=rc.parent)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(novo)
    os.replace(temporario, rc)
    return backup


def _uv(indicado: Optional[str]) -> Optional[str]:
    if indicado:
        return indicado if Path(indicado).exists() else None
    return shutil.which("uv") or next((str(p) for p in [Path.home() / ".local" / "bin" / "uv"] if p.exists()), None)


def preparar_venv(venv: Path, athion_client: str, uv: str) -> Path:
    """O venv >= 3.12 com o `athion-client` (reaproveitado se já existe). Devolve o python dele."""
    python = venv / "bin" / "python"
    # --seed: o motor Athion do Kdenlive (Épico 2) aceita o venv só com o pip3 nele (`AbstractPythonInterface::checkSetup`)
    passos = [] if python.exists() else [[uv, "venv", "--seed", "--python", ">=3.12", str(venv)]]
    if python.exists() and not (venv / "bin" / "pip").exists():
        passos.append([str(python), "-m", "ensurepip", "--default-pip"])   # venv de antes do Épico 2, sem pip
    # --reinstall: o checkout local muda sem mudar a versão; rodar o instalador de novo traz o código atual.
    # srt: o .srt das legendas pelo Athion (athiontosrt.py)
    passos.append([uv, "pip", "install", "--reinstall-package", "athion-client", "--python", str(python), athion_client,
                   "srt"])
    passos.append([str(python), "-c", "import athion.client.v2"])   # o V2 precisa estar lá (D6)
    # sem o venv de quem chamou: o python do job tem de achar o athion-client sozinho, como no Kdenlive
    limpo = {k: v for k, v in os.environ.items() if k not in ("VIRTUAL_ENV", "PYTHONPATH", "PYTHONHOME")}
    for passo in passos:
        r = subprocess.run(passo, capture_output=True, text=True, env=limpo)
        if r.returncode != 0:
            raise RuntimeError(f"`{' '.join(passo[:3])}` falhou:\n{r.stderr.strip() or r.stdout.strip()}")
    pip3 = venv / "bin" / "pip3"
    if not pip3.exists() and (venv / "bin" / "pip").exists():
        pip3.symlink_to("pip")   # o ensurepip não refaz o pip3 quando o pip já está lá
    return python


def ler_vozes(python: Path) -> list[str]:
    """As vozes liberadas ao kdenlive, pelo python do venv (o cliente precisa do `athion-client` e do token)."""
    limpo = {k: v for k, v in os.environ.items() if k not in ("VIRTUAL_ENV", "PYTHONPATH", "PYTHONHOME")}
    r = subprocess.run([str(python), str(AQUI / "cliente.py"), "vozes"], capture_output=True, text=True, env=limpo)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip() or "o cliente não listou as vozes")
    vozes = [linha.strip() for linha in r.stdout.splitlines() if linha.strip()]
    if not vozes:
        raise RuntimeError("o Athion não libera nenhuma voz ao kdenlive (crie uma no Polyvox)")
    return vozes


def main(argv: list[str], *, listar: Any = ler_vozes) -> int:
    p = argparse.ArgumentParser(description="Instala o job Narração (Athion) no Kdenlive.")
    p.add_argument("--rc", type=Path, default=RC)
    p.add_argument("--venv", type=Path, default=VENV)
    p.add_argument("--athion-client", default=ATHION_CLIENT,
                   help="o caminho do athion-client (padrão: o checkout local do WB-Athion) ou um requisito do pip")
    p.add_argument("--script", type=Path, default=AQUI / "narrar.py")
    p.add_argument("--uv")
    a = p.parse_args(argv)
    uv = _uv(a.uv)
    if uv is None:
        print("não achei o `uv` (https://docs.astral.sh/uv/) — ele cria o venv do job", file=sys.stderr)
        return 1
    try:
        python = preparar_venv(a.venv, a.athion_client, uv)
    except RuntimeError as erro:
        print(f"não consegui preparar o venv {a.venv}: {erro}", file=sys.stderr)
        return 1
    try:
        vozes = listar(python)
    except RuntimeError as erro:
        print(f"não consegui ler as vozes do Athion: {erro}", file=sys.stderr)
        return 1
    backup = gravar_job(a.rc, python, a.script.resolve(), vozes)
    print(f"{len(vozes)} voz(es): {', '.join(vozes)}")
    print(f"job pronto em {a.rc}" + (f" (backup: {backup})" if backup else ""))
    print("reabra o Kdenlive; para atualizar a lista de vozes, rode o instalador de novo")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main(sys.argv[1:]))
