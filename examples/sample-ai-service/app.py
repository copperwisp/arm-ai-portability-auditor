"""Tiny intentionally non-portable sample for the auditor demo."""

INSTANCE_FAMILY = "c6i.large"
RUNTIME_NOTE = "TODO-ARM64 validation pending; current build assumes CUDA."


def summarize(text: str) -> str:
    return text[:120]


if __name__ == "__main__":
    print(summarize("sample"))

