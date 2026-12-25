/*
    SPDX-FileCopyrightText: 2026 Jasson Junior
    SPDX-License-Identifier: GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
*/

#include "speechtotextfactory.h"
#include "speechtotextathion.h"
#include "speechtotextvosk.h"
#include "speechtotextwhisper.h"

SpeechToText *createSpeechToText(SpeechToTextEngine::EngineType engine, QObject *parent)
{
    switch (engine) {
    case SpeechToTextEngine::EngineAthion:
        return new SpeechToTextAthion(parent);
    case SpeechToTextEngine::EngineVosk:
        return new SpeechToTextVosk(parent);
    case SpeechToTextEngine::EngineWhisper:
    case SpeechToTextEngine::EngineNone:
        break;
    }
    return new SpeechToTextWhisper(parent);
}
