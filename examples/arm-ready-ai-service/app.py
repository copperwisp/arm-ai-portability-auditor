"""Tiny portable sample for the auditor demo."""


def summarize(text: str) -> str:
    return text[:120]


if __name__ == "__main__":
    print(summarize("sample"))
