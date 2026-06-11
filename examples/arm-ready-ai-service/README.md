# Arm-Ready AI Service Example

This minimal example shows the expected shape of a portable inference service:

- no hard-coded x86 container platform;
- CPU-compatible dependencies;
- documented `linux/arm64` container validation;
- no CUDA-only runtime path.

Validation sketch:

```bash
docker buildx build --platform linux/arm64 -t arm-ready-ai-service .
```
