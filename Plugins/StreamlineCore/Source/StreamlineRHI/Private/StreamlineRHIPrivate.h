/*
* Copyright (c) 2022 - 2025 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
*
* NVIDIA CORPORATION, its affiliates and licensors retain all intellectual
* property and proprietary rights in and to this material, related
* documentation and any modifications thereto. Any use, reproduction,
* disclosure or distribution of this material and related documentation
* without an express license agreement from NVIDIA CORPORATION or
* its affiliates is strictly prohibited.
*/
#pragma once

#include "CoreMinimal.h"

DECLARE_LOG_CATEGORY_EXTERN(LogStreamlineRHI, Log, All);

bool slVerifyEmbeddedSignature(const FString& PathToBinary);

bool LoadStreamlineFunctionPointers(const FString& InterposerBinaryPath);
void SetStreamlineAPILoggingEnabled(bool bEnabled);

// SL_DISABLE_DEPRECATED_WARNINGS / SL_RESTORE_DEPRECATED_WARNINGS are provided by the
// bundled SDK header ThirdParty/Streamline/include/sl_helpers.h, which every call site
// (StreamlineAPI.cpp) includes directly. A local copy here only duplicated those macros
// and shipped a dead DLSS_-prefixed MSVC variant.

