// Night with Grandpa — the project's shared log category.
//
// LogGNLog used to be declared in GNAudioDirector.h, which forced every file
// that logs the mixer to include the whole audio director. It is declared here
// so a translation unit can take the category without taking the subsystem.
// DEFINE_LOG_CATEGORY must appear exactly once in the module, so the definition
// stays at GNAudioDirector.cpp:35 — do not add a second one.

#pragma once

#include "CoreMinimal.h"

DECLARE_LOG_CATEGORY_EXTERN(LogGNLog, Log, All);
