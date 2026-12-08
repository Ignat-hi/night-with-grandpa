#pragma once
// Deliberate OUT-OF-PROJECT finding: same defect, header outside SourceRoot.
inline int ExternalBoom()
{
    int* Pointer = nullptr;
    *Pointer = 2;
    return *Pointer;
}
