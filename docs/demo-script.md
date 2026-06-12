# Demo Script

Target length: under 3 minutes.

## 0:00-0:20 - Problem

Many AI services look portable until deployment time. The hidden assumptions are usually in Dockerfiles, dependency files, runtime notes, or cloud instance choices: amd64 pins, CUDA-only paths, x86 instance families, and missing Arm64 validation.

## 0:20-0:45 - Tool

Arm AI Portability Auditor is a no-dependency Python CLI that scans a repository and turns those assumptions into a practical Arm64 migration report.

Show:

```bash
python src/arm_portability_auditor.py examples/sample-ai-service --markdown audit-report.md --json audit-report.json
```

## 0:45-1:30 - Risky Sample

Open `audit-report.md`.

Call out:

- 6 findings.
- Score 24/100.
- `linux/amd64` container pin.
- CUDA/GPU-only dependency path.
- x86 cloud instance family.
- missing Arm64 validation wording.

## 1:30-2:00 - Arm-Ready Sample

Show:

```bash
python src/arm_portability_auditor.py examples/arm-ready-ai-service --markdown arm-ready-report.md --json arm-ready-report.json
```

Open `arm-ready-report.md`.

Call out:

- 0 findings.
- Score 100/100.
- documented `linux/arm64` validation sketch.
- CPU-compatible dependency set.

## 2:00-2:30 - Real Arm64 Validation

Open the public workflow run:

<https://github.com/copperwisp/arm-ai-portability-auditor/actions/runs/27362801588>

Call out that the tests and report generation passed on GitHub's hosted `ubuntu-24.04-arm` runner, with generated reports uploaded as artifacts.

## 2:30-2:55 - Close

This does not replace benchmarking, but it gives AI teams a fast preflight check before they migrate inference workloads to AWS Graviton, Azure Cobalt, GCP Axion, or Ampere-based Arm cloud infrastructure.
