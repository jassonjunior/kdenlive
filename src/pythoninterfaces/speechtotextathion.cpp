/*
    SPDX-FileCopyrightText: 2026 Jasson Junior
    SPDX-License-Identifier: GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
*/

#include "speechtotextathion.h"

#include <KLocalizedString>

#include <QDir>
#include <QFileInfo>
#include <QStandardPaths>

SpeechToTextAthion::SpeechToTextAthion(QObject *parent)
    : SpeechToText(SpeechToTextEngine::EngineAthion, parent)
{
    // No m_dependencies: the athion-venv is filled by instalar_job.py, never by pip from here
    addScript(QStringLiteral("athion/athiontosrt.py"));
    addScript(QStringLiteral("athion/athiontotext.py"));
    addScript(QStringLiteral("athion/testar_conexao.py"));
}

const QString SpeechToTextAthion::modelName()
{
    return QStringLiteral("whisper-large-v3-turbo (Spark)");
}

QString SpeechToTextAthion::subtitleScript()
{
    return m_scripts.value(QStringLiteral("athion/athiontosrt.py"));
}

QString SpeechToTextAthion::speechScript()
{
    return m_scripts.value(QStringLiteral("athion/athiontotext.py"));
}

QString SpeechToTextAthion::connectionScript()
{
    return m_scripts.value(QStringLiteral("athion/testar_conexao.py"));
}

const QString SpeechToTextAthion::modelFolder(bool, bool)
{
    return {};
}

const QStringList SpeechToTextAthion::getInstalledModels()
{
    return {modelName()};
}

bool SpeechToTextAthion::installNewModel(const QString &)
{
    return false;
}

const QString SpeechToTextAthion::getVenvPath()
{
    return QStringLiteral("athion-venv");
}

AbstractPythonInterface::PythonExec SpeechToTextAthion::venvPythonExecs(bool checkPip)
{
    QDir pluginDir(QStandardPaths::writableLocation(QStandardPaths::AppLocalDataLocation));
    if (!pluginDir.cd(getVenvBinPath())) {
        return {};
    }
#ifdef Q_OS_WIN
    const QString pythonName = QStringLiteral("python");
    const QString pipName = QStringLiteral("pip");
#else
    const QString pythonName = QStringLiteral("python3");
    const QString pipName = QStringLiteral("pip3");
#endif
    const QStringList paths = {pluginDir.absolutePath()};
    const QString pythonExe = QStandardPaths::findExecutable(pythonName, paths);
    QString pipExe;
    if (checkPip) {
        pipExe = QStandardPaths::findExecutable(pipName, paths);
    }
    return {pythonExe, pipExe};
}

bool SpeechToTextAthion::useSystemPython()
{
    return false;
}

const QString SpeechToTextAthion::installMessage() const
{
    return i18n("Install the Athion job");
}

bool SpeechToTextAthion::installRequirements(const QString)
{
    return false;
}

const QString SpeechToTextAthion::setupHint()
{
    return i18n("The Athion engine needs its own Python environment. Run data/scripts/athion/instalar_job.py once, then try again.");
}

QMap<QString, QString> SpeechToTextAthion::speechLanguages()
{
    // The codes Whisper accepts that are ISO 639-1 (D11: Hawaiian, "haw", has none); the names follow the Whisper engine list
    static const QList<QPair<const char *, const char *>> codes = {
        {"Afrikaans", "af"},  {"Albanian", "sq"},   {"Amharic", "am"},    {"Arabic", "ar"},     {"Armenian", "hy"},    {"Assamese", "as"},
        {"Azerbaijani", "az"}, {"Bashkir", "ba"},   {"Basque", "eu"},     {"Belarusian", "be"}, {"Bengali", "bn"},     {"Bosnian", "bs"},
        {"Breton", "br"},     {"Bulgarian", "bg"},  {"Burmese", "my"},    {"Catalan", "ca"},    {"Chinese", "zh"},     {"Croatian", "hr"},
        {"Czech", "cs"},      {"Danish", "da"},     {"Dutch", "nl"},      {"English", "en"},    {"Estonian", "et"},    {"Faroese", "fo"},
        {"Finnish", "fi"},    {"French", "fr"},     {"Galician", "gl"},   {"Georgian", "ka"},   {"German", "de"},      {"Greek", "el"},
        {"Gujarati", "gu"},   {"Haitian Creole", "ht"}, {"Hausa", "ha"},  {"Hebrew", "he"},      {"Hindi", "hi"},
        {"Hungarian", "hu"},  {"Icelandic", "is"},  {"Indonesian", "id"}, {"Italian", "it"},    {"Japanese", "ja"},    {"Javanese", "jw"},
        {"Kannada", "kn"},    {"Kazakh", "kk"},     {"Khmer", "km"},      {"Korean", "ko"},     {"Lao", "lo"},         {"Latin", "la"},
        {"Latvian", "lv"},    {"Lingala", "ln"},    {"Lithuanian", "lt"}, {"Luxembourgish", "lb"}, {"Macedonian", "mk"}, {"Malagasy", "mg"},
        {"Malay", "ms"},      {"Malayalam", "ml"},  {"Maltese", "mt"},    {"Maori", "mi"},      {"Marathi", "mr"},     {"Mongolian", "mn"},
        {"Nepali", "ne"},     {"Norwegian", "no"},  {"Nynorsk", "nn"},    {"Occitan", "oc"},    {"Pashto", "ps"},      {"Persian", "fa"},
        {"Polish", "pl"},     {"Portuguese", "pt"}, {"Punjabi", "pa"},    {"Romanian", "ro"},   {"Russian", "ru"},     {"Sanskrit", "sa"},
        {"Serbian", "sr"},    {"Shona", "sn"},      {"Sindhi", "sd"},     {"Sinhala", "si"},    {"Slovak", "sk"},      {"Slovenian", "sl"},
        {"Somali", "so"},     {"Spanish", "es"},    {"Sundanese", "su"},  {"Swahili", "sw"},    {"Swedish", "sv"},     {"Tagalog", "tl"},
        {"Tajik", "tg"},      {"Tamil", "ta"},      {"Tatar", "tt"},      {"Telugu", "te"},     {"Thai", "th"},        {"Tibetan", "bo"},
        {"Turkish", "tr"},    {"Turkmen", "tk"},    {"Ukrainian", "uk"},  {"Urdu", "ur"},       {"Uzbek", "uz"},       {"Vietnamese", "vi"},
        {"Welsh", "cy"},      {"Yiddish", "yi"},    {"Yoruba", "yo"}};
    QMap<QString, QString> languages;
    languages.insert(i18n("Autodetect"), QString());
    for (const auto &c : codes) {
        languages.insert(i18n(c.first), QString::fromLatin1(c.second));
    }
    return languages;
}
