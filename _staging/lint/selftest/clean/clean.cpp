// Selftest fixture: a clean translation unit. The lint gate must exit 0.
int Add(int a, int b)
{
    return a + b;
}

int main()
{
    return Add(1, 2) == 3 ? 0 : 1;
}
