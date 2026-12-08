#pragma once
inline int Boom1()
{
    int* P = nullptr;
    *P = 1;
    return *P;
}
