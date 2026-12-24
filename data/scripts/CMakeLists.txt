# SPDX-License-Identifier: BSD-2-Clause
# SPDX-FileCopyrightText: Jean-Baptiste Mardelle <jb@kdenlive.org>

add_subdirectory(automask)
add_subdirectory(vosk)
add_subdirectory(whisper)

# O job Narração (Athion) — Story 1.1 — e o motor de fala Athion — Épico 2 (os testes ficam fora da instalação)
INSTALL(FILES
    athion/cliente.py
    athion/narrar.py
    athion/gravar_token.py
    athion/instalar_job.py
    athion/perfil_athion.json
    athion/requirements.txt
    athion/transcrever.py
    athion/athiontosrt.py
    athion/athiontotext.py
    athion/testar_conexao.py

DESTINATION ${KDE_INSTALL_DATADIR}${DATA_INSTALL_PREFIX}/scripts/athion)

INSTALL(FILES 
    checkpackages.py
    otiointerface.py
    checkgpu.py
    generate_transition_previews.py

DESTINATION ${KDE_INSTALL_DATADIR}${DATA_INSTALL_PREFIX}/scripts)
