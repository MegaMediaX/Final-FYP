"""C library helpers the .ino parser relies on (strcmp on a NUL-terminated buffer, toupper, atoi)."""


def toupper(c: int) -> int:
    """C-locale toupper on one byte (.ino line 445)."""
    return c - 32 if 97 <= c <= 122 else c


def to_cstr(raw: bytes) -> bytes:
    """A char buffer used as a C string ends at the first NUL byte."""
    return raw.split(b"\x00", 1)[0]


def atoi(s: bytes) -> int:
    """C atoi: skip whitespace, optional sign, leading digits, else 0 (.ino lines 459-460)."""
    i, n = 0, len(s)
    while i < n and s[i] in b" \t\n\v\f\r":
        i += 1
    sign = 1
    if i < n and s[i] in b"+-":
        sign = -1 if s[i] == ord("-") else 1
        i += 1
    val = 0
    while i < n and 48 <= s[i] <= 57:
        val = val * 10 + (s[i] - 48)
        i += 1
    return sign * val
