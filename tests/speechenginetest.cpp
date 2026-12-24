/*
    SPDX-FileCopyrightText: 2026 Jasson Junior
    SPDX-License-Identifier: GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
*/

#include "catch.hpp"
#include "test_utils.hpp"
// test specific headers
#include "definitions.h"
#include "pythoninterfaces/speechtotextathion.h"
#include "pythoninterfaces/speechtotextfactory.h"

#include <memory>

// Cenários 2.1-UNIT-001..003 (_bmad-output/test-artifacts/test-design-epic-2.md)
TEST_CASE("A escolha do motor de fala passa por uma função só", "[SpeechEngine]")
{
    SECTION("fromSetting reconhece os três motores")
    {
        REQUIRE(SpeechToTextEngine::fromSetting(QStringLiteral("athion")) == SpeechToTextEngine::EngineAthion);
        REQUIRE(SpeechToTextEngine::fromSetting(QStringLiteral("vosk")) == SpeechToTextEngine::EngineVosk);
        REQUIRE(SpeechToTextEngine::fromSetting(QStringLiteral("whisper")) == SpeechToTextEngine::EngineWhisper);
    }

    SECTION("valor desconhecido vira Whisper, o padrão do kcfg")
    {
        REQUIRE(SpeechToTextEngine::fromSetting(QStringLiteral("xyz")) == SpeechToTextEngine::EngineWhisper);
    }

    SECTION("valor vazio, o que a tela gravava para o Vosk, continua Vosk (D13)")
    {
        REQUIRE(SpeechToTextEngine::fromSetting(QString()) == SpeechToTextEngine::EngineVosk);
    }

    SECTION("toSetting é o inverso de fromSetting")
    {
        for (auto engine : {SpeechToTextEngine::EngineAthion, SpeechToTextEngine::EngineVosk, SpeechToTextEngine::EngineWhisper}) {
            REQUIRE(SpeechToTextEngine::fromSetting(SpeechToTextEngine::toSetting(engine)) == engine);
        }
        REQUIRE(SpeechToTextEngine::toSetting(SpeechToTextEngine::EngineAthion) == QStringLiteral("athion"));
    }

    SECTION("createSpeechToText devolve a subclasse de cada motor")
    {
        for (auto engine : {SpeechToTextEngine::EngineAthion, SpeechToTextEngine::EngineVosk, SpeechToTextEngine::EngineWhisper}) {
            std::unique_ptr<SpeechToText> stt(createSpeechToText(engine));
            REQUIRE(stt != nullptr);
            REQUIRE(stt->engineType() == engine);
        }
        std::unique_ptr<SpeechToText> athion(createSpeechToText(SpeechToTextEngine::EngineAthion));
        REQUIRE(qobject_cast<SpeechToTextAthion *>(athion.get()) != nullptr);
    }
}

TEST_CASE("O motor Athion não usa modelo local", "[SpeechEngine]")
{
    SpeechToTextAthion athion;

    SECTION("o venv é o athion-venv, o mesmo do job de narração")
    {
        REQUIRE(athion.getVenvPath() == QStringLiteral("athion-venv"));
    }

    SECTION("nenhuma dependência do Whisper é pedida")
    {
        REQUIRE(athion.listDependencies().isEmpty());
    }

    SECTION("um só modelo, o do Spark, sem pasta e sem download")
    {
        const QStringList models = athion.getInstalledModels();
        REQUIRE(models.size() == 1);
        REQUIRE(models.first().contains(QStringLiteral("whisper-large-v3-turbo")));
        REQUIRE(athion.modelFolder().isEmpty());
        REQUIRE_FALSE(athion.installNewModel());
    }

    SECTION("os idiomas vão em ISO 639-1, e Autodetect vale vazio")
    {
        const QMap<QString, QString> languages = athion.speechLanguages();
        REQUIRE(languages.value(QStringLiteral("Portuguese")) == QStringLiteral("pt"));
        REQUIRE(languages.value(QStringLiteral("English")) == QStringLiteral("en"));
        REQUIRE(languages.contains(QStringLiteral("Autodetect")));
        REQUIRE(languages.value(QStringLiteral("Autodetect")).isEmpty());
        for (auto it = languages.cbegin(); it != languages.cend(); ++it) {
            if (!it.value().isEmpty()) {
                REQUIRE(it.value().size() == 2);
            }
        }
    }

    SECTION("os scripts são os do Athion")
    {
        REQUIRE((athion.subtitleScript().isEmpty() || athion.subtitleScript().endsWith(QStringLiteral("athion/athiontosrt.py"))));
        REQUIRE((athion.speechScript().isEmpty() || athion.speechScript().endsWith(QStringLiteral("athion/athiontotext.py"))));
    }
}
