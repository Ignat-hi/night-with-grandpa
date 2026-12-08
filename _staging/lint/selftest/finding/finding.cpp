// Selftest fixture: two deliberate findings that the seeded checks must catch:
// clang-analyzer-core.NullDereference in NullDeref(), and
// bugprone-use-after-move in UseAfterMove(). No line numbers here on purpose.
#include <string>
#include <utility>

int NullDeref()
{
    int* p = nullptr;
    return *p;
}

int UseAfterMove()
{
    std::string a = "x";
    std::string b = std::move(a);
    return static_cast<int>(a.size() + b.size());
}

int main()
{
    return NullDeref() + UseAfterMove();
}
