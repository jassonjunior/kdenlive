/*
    SPDX-FileCopyrightText: 2026 Jasson Junior
    SPDX-License-Identifier: GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
*/

#pragma once

#include "definitions.h"

class QObject;
class SpeechToText;

/** @brief The speech to text engine for an engine type (Whisper for an unknown one).
 *  The caller owns the result unless a parent is given. */
SpeechToText *createSpeechToText(SpeechToTextEngine::EngineType engine, QObject *parent = nullptr);
