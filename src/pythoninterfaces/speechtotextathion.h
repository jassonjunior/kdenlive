/*
    SPDX-FileCopyrightText: 2026 Jasson Junior
    SPDX-License-Identifier: GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
*/

#pragma once

#include "speechtotext.h"

#include <QObject>

/** @class SpeechToTextAthion
 *  @brief Speech to text through the Athion gateway: the audio is transcribed on the
 *  DGX Spark (vllm-whisper-large-v3-turbo), no local model and no torch.
 *  The scripts run in the athion-venv created by data/scripts/athion/instalar_job.py.
 */
class SpeechToTextAthion : public SpeechToText
{
    Q_OBJECT
public:
    explicit SpeechToTextAthion(QObject *parent = nullptr);
    /** @brief The only model: the transcription recipe of the Spark. */
    static const QString modelName();
    QString subtitleScript() override;
    QString speechScript() override;
    /** @brief The script that checks the gateway and the token (Plugins settings). */
    QString connectionScript();
    const QString modelFolder(bool mainFolder = true, bool create = false) override;
    const QStringList getInstalledModels() override;
    bool installNewModel(const QString &modelName = QString()) override;
    /** @brief Visible name → ISO 639-1 code; "Autodetect" is empty. */
    QMap<QString, QString> speechLanguages() override;
    const QString getVenvPath() override;
    /** @brief python3 and pip3 of the athion-venv, only if they exist: the venv is never
     *  recreated here (it needs Python ≥ 3.12, see instalar_job.py). */
    AbstractPythonInterface::PythonExec venvPythonExecs(bool checkPip = false) override;
    bool useSystemPython() override;
    const QString installMessage() const override;
    bool installRequirements(const QString reqFile) override;
    /** @brief The message shown when the athion-venv is missing. */
    static const QString setupHint();
};
