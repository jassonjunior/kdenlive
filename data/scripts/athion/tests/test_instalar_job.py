# SPDX-FileCopyrightText: 2026 Jasson Junior
# SPDX-License-Identifier: GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
"""1.1-INT-006 e 1.1-INT-008 — o job no `clipjobsettings.rc` do usuário e o venv próprio."""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import instalar_job

RAIZ = Path(__file__).resolve().parents[4]          # o repositório do Kdenlive
RC_DO_SISTEMA = RAIZ / "data" / "clipjobsettings.rc"
CLIENTE_LOCAL = Path(os.environ.get("ATHION_CLIENT_LOCAL", RAIZ.parent / "WB-Athion" / "Athion" / "packages" / "athion-client"))

#: As chaves que o `ClipJobManager::getJobParameters`/`loadJobs`/`getClipJobNames` leem (src/dialogs/clipjobmanager.cpp).
GRUPOS_LIDOS_PELO_KDENLIVE = {"Ids", "EnabledTypes", "Binary", "Parameters", "Output", "Param1Type", "Param1List",
                              "Param1Name", "Param2Type", "Param2List", "Param2Name", "Description"}
VOZES = ["fernando", "thanos-2"]
FONTE_DO_MANAGER = RAIZ / "src" / "dialogs" / "clipjobmanager.cpp"


def grupos(texto: str) -> dict[str, list[str]]:
    atual, saida = None, {}
    for linha in texto.splitlines():
        m = re.match(r"^\[(.+)\]\s*$", linha)
        if m:
            atual = m.group(1)
            saida.setdefault(atual, [])
        elif atual is not None and linha.strip() and not linha.startswith("#"):
            saida[atual].append(linha)
    return saida


def entradas(texto: str, chave: str = instalar_job.CHAVE) -> dict[str, str]:
    return {g: l.split("=", 1)[1] for g, ls in grupos(texto).items() for l in ls if l.split("=", 1)[0] == chave}


@pytest.fixture
def rc(tmp_path) -> Path:
    arquivo = tmp_path / "clipjobsettings.rc"
    shutil.copy(RC_DO_SISTEMA, arquivo)
    with arquivo.open("a", encoding="utf-8") as f:
        f.write("\n[Binary]\ncustom=/usr/bin/ffmpeg\n\n[Parameters]\ncustom=-i {source} {output}\n")
    return arquivo


def test_instalar_duas_vezes_nao_toca_nos_outros_jobs(rc, tmp_path):
    original = rc.read_text(encoding="utf-8")
    python, script = tmp_path / "venv" / "bin" / "python", tmp_path / "narrar.py"
    instalar_job.gravar_job(rc, python, script, VOZES)
    primeiro = rc.read_text(encoding="utf-8")
    instalar_job.gravar_job(rc, python, script, VOZES)
    assert rc.read_text(encoding="utf-8") == primeiro
    # as linhas que não são do job continuam iguais, na mesma ordem
    novas = primeiro.splitlines()
    posicao = 0
    for linha in original.splitlines():   # o original é uma subsequência do novo, byte a byte e na ordem
        posicao = novas.index(linha, posicao) + 1
    assert all(l.startswith(f"{instalar_job.CHAVE}=") or l.startswith("[") or not l.strip()
               for l in [n for n in novas if n not in original.splitlines()])
    # uma só entrada por grupo
    for g, ls in grupos(primeiro).items():
        assert sum(l.startswith(f"{instalar_job.CHAVE}=") for l in ls) <= 1, g
    # um backup do original, e só um (a segunda rodada não mudou nada)
    backups = list(tmp_path.glob("clipjobsettings.rc.antes-athion-*"))
    assert len(backups) == 1 and backups[0].read_text(encoding="utf-8") == original


def test_o_job_tem_o_que_o_kdenlive_le(rc, tmp_path):
    python, script = tmp_path / "venv" / "bin" / "python", tmp_path / "narrar.py"
    instalar_job.gravar_job(rc, python, script, VOZES)
    e = entradas(rc.read_text(encoding="utf-8"))
    assert e["Binary"] == str(python)
    assert e["Parameters"] == f"{script} {{source}} {{output}} {{param2}} {{param1}}"
    assert e["Output"] == "wav"
    assert e["Param1Type"] == "list" and e["Param2Type"] == "file"
    assert e["Param1List"].split("  ") == VOZES
    assert e["Ids"] == "Narração (Athion)"
    assert set(e) <= GRUPOS_LIDOS_PELO_KDENLIVE
    fonte = FONTE_DO_MANAGER.read_text(encoding="utf-8")
    for grupo in e:
        assert f'"{grupo}"' in fonte, f"o Kdenlive não lê o grupo {grupo}"


def test_entrada_que_ja_existia_e_substituida(rc, tmp_path):
    rc.write_text(rc.read_text(encoding="utf-8") + f"\n[Output]\n{instalar_job.CHAVE}=mp3\n", encoding="utf-8")
    instalar_job.gravar_job(rc, tmp_path / "py", tmp_path / "narrar.py", VOZES)
    texto = rc.read_text(encoding="utf-8")
    assert entradas(texto)["Output"] == "wav"
    assert texto.count(f"{instalar_job.CHAVE}=mp3") == 0


def test_grupo_repetido_no_arquivo_tem_a_chave_substituida_em_todos(tmp_path):
    rc = tmp_path / "clipjobsettings.rc"
    rc.write_text(f"[Output]\n{instalar_job.CHAVE}=mp3\n\n[Output]\nx=y\n", encoding="utf-8")
    instalar_job.gravar_job(rc, tmp_path / "py", tmp_path / "narrar.py", VOZES)
    texto = rc.read_text(encoding="utf-8")
    assert f"{instalar_job.CHAVE}=mp3" not in texto and texto.count(f"{instalar_job.CHAVE}=wav") == 1


def test_arquivo_que_ainda_nao_existe(tmp_path):
    rc = tmp_path / "sub" / "clipjobsettings.rc"
    instalar_job.gravar_job(rc, tmp_path / "py", tmp_path / "narrar.py", VOZES)
    texto = rc.read_text(encoding="utf-8")
    assert set(grupos(texto)) == set(entradas(texto))
    assert all(len(ls) == 1 for ls in grupos(texto).values())
    assert list(rc.parent.glob("*.antes-athion-*")) == []


def test_arquivo_sem_quebra_de_linha_no_fim(tmp_path):
    rc = tmp_path / "clipjobsettings.rc"
    rc.write_text("[Ids]\ncustom=Meu job", encoding="utf-8")
    instalar_job.gravar_job(rc, tmp_path / "py", tmp_path / "narrar.py", VOZES)
    linhas = rc.read_text(encoding="utf-8").splitlines()
    assert "custom=Meu job" in linhas and f"{instalar_job.CHAVE}=Narração (Athion)" in linhas


def test_caminho_do_script_com_espaco_vai_entre_aspas(tmp_path):
    rc = tmp_path / "clipjobsettings.rc"
    script = tmp_path / "com espaço" / "narrar.py"
    instalar_job.gravar_job(rc, tmp_path / "py", script, VOZES)
    assert entradas(rc.read_text(encoding="utf-8"))["Parameters"].startswith(f'"{script}" ')


def test_backup_com_nome_que_ja_existe(rc, tmp_path, monkeypatch):
    monkeypatch.setattr(instalar_job, "_carimbo", lambda: "20261224-000000")
    (tmp_path / "clipjobsettings.rc.antes-athion-20261224-000000").write_text("outro", encoding="utf-8")
    instalar_job.gravar_job(rc, tmp_path / "py", tmp_path / "narrar.py", VOZES)
    assert (tmp_path / "clipjobsettings.rc.antes-athion-20261224-000000-1").exists()


def test_o_padrao_e_o_checkout_local_com_o_v2():
    padrao = Path(instalar_job.ATHION_CLIENT)
    assert padrao.name == "athion-client" and padrao.parent.name == "packages"
    if (padrao / "pyproject.toml").exists():
        assert (padrao / "athion" / "client" / "v2.py").exists()


@pytest.mark.skipif(not Path("/usr/bin/python3").exists(), reason="sem um python sem o athion-client")
def test_athion_client_sem_o_v2_e_recusado(tmp_path, capsys):
    """O que quebrou o primeiro smoke: o venv com um athion-client sem `athion.client.v2` (a tag antiga)."""
    uv = tmp_path / "uv"
    uv.write_text("#!/bin/sh\nexit 0\n")
    uv.chmod(0o755)
    venv = tmp_path / "v"
    (venv / "bin").mkdir(parents=True)
    os.symlink("/usr/bin/python3", venv / "bin" / "python")   # um python que não tem o athion-client
    assert instalar_job.main(["--rc", str(tmp_path / "rc"), "--venv", str(venv), "--uv", str(uv)]) != 0
    assert "import athion.client.v2" in capsys.readouterr().err
    assert not (tmp_path / "rc").exists()


def test_main_sem_uv_falha_com_mensagem(tmp_path, capsys):
    assert instalar_job.main(["--rc", str(tmp_path / "rc"), "--venv", str(tmp_path / "v"),
                              "--uv", str(tmp_path / "nao-existe")]) != 0
    assert "uv" in capsys.readouterr().err
    assert not (tmp_path / "rc").exists()


def test_main_com_falha_do_uv(tmp_path, capsys):
    falso = tmp_path / "uv"
    falso.write_text("#!/bin/sh\necho 'deu ruim' >&2\nexit 3\n")
    falso.chmod(0o755)
    assert instalar_job.main(["--rc", str(tmp_path / "rc"), "--venv", str(tmp_path / "v"), "--uv", str(falso)]) != 0
    assert "deu ruim" in capsys.readouterr().err
    assert not (tmp_path / "rc").exists()


@pytest.mark.skipif(not (CLIENTE_LOCAL / "pyproject.toml").exists() or not shutil.which("uv")
                    and not (Path.home() / ".local/bin/uv").exists(), reason="sem uv ou sem o athion-client local")
def test_venv_proprio_com_o_athion_client(tmp_path, capsys):
    rc, venv = tmp_path / "clipjobsettings.rc", tmp_path / "athion-venv"
    assert instalar_job.main(["--rc", str(rc), "--venv", str(venv), "--athion-client", str(CLIENTE_LOCAL)],
                             listar=lambda py: VOZES) == 0
    python = venv / "bin" / "python"
    versao = subprocess.run([str(python), "-c", "import sys, athion.client.v2; print(sys.version_info[:2] >= (3, 12))"],
                            capture_output=True, text=True, check=True).stdout.strip()
    assert versao == "True"
    # Épico 2: o motor Athion do Kdenlive confere o pip3 do venv (`AbstractPythonInterface::checkSetup`) e o .srt usa o srt
    assert (venv / "bin" / "pip3").exists()
    subprocess.run([str(python), "-c", "import srt"], check=True)
    assert entradas(rc.read_text(encoding="utf-8"))["Binary"] == str(python)
    # segunda rodada reaproveita o venv; a lista do Athion é lida pelo cliente no python do venv (sem token: falha clara)
    assert instalar_job.main(["--rc", str(rc), "--venv", str(venv), "--athion-client", str(CLIENTE_LOCAL)],
                             listar=lambda py: VOZES) == 0
    assert "pronto" in capsys.readouterr().out
    # um venv antigo, sem pip3 (criado antes do Épico 2), ganha o pip3 na próxima rodada
    (venv / "bin" / "pip3").unlink()
    assert instalar_job.main(["--rc", str(rc), "--venv", str(venv), "--athion-client", str(CLIENTE_LOCAL)],
                             listar=lambda py: VOZES) == 0
    assert (venv / "bin" / "pip3").exists()


def test_sem_vozes_nao_grava_o_job(tmp_path, capsys, monkeypatch):
    uv = tmp_path / "uv"
    uv.write_text("#!/bin/sh\nexit 0\n")
    uv.chmod(0o755)
    venv = tmp_path / "v"
    monkeypatch.setattr(instalar_job, "preparar_venv", lambda v, a, u: v / "bin" / "python")

    def listar(py):
        raise RuntimeError("o Kdenlive ainda não tem o token do Athion")

    assert instalar_job.main(["--rc", str(tmp_path / "rc"), "--venv", str(venv), "--uv", str(uv)], listar=listar) != 0
    assert "token" in capsys.readouterr().err
    assert not (tmp_path / "rc").exists()


def test_ler_vozes_pelo_python_do_venv(tmp_path):
    """O `ler_vozes` roda `cliente.py vozes` no python indicado: aqui, um falso que imprime duas vozes."""
    falso = tmp_path / "python"
    falso.write_text("#!/bin/sh\nprintf 'fernando\\nthanos-2\\n'\n")
    falso.chmod(0o755)
    assert instalar_job.ler_vozes(falso) == ["fernando", "thanos-2"]


def test_ler_vozes_vazio_ou_com_erro(tmp_path):
    vazio, erro = tmp_path / "vazio", tmp_path / "erro"
    vazio.write_text("#!/bin/sh\nexit 0\n")
    erro.write_text("#!/bin/sh\necho 'sem token' >&2\nexit 1\n")
    for f in (vazio, erro):
        f.chmod(0o755)
    with pytest.raises(RuntimeError, match="nenhuma voz"):
        instalar_job.ler_vozes(vazio)
    with pytest.raises(RuntimeError, match="sem token"):
        instalar_job.ler_vozes(erro)
