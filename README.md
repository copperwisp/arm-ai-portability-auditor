# Arm AI Portability Auditor

Arm AI Portability Auditor scans AI/ML repositories for common blockers that make a project harder to run on Arm-based cloud infrastructure.

It is designed as a lightweight migration aid for teams preparing inference services for platforms such as AWS Graviton, Azure Cobalt, GCP Axion, or Ampere-based instances.

## Challenge Fit

For the Arm Create: AI Optimization Challenge, this project targets Track 2: Cloud AI. Its strongest angle is developer experience and migration/adoption value: it creates a reusable preflight workflow that helps teams find x86, CUDA-only, and cloud-instance assumptions before moving AI services to Arm64 cloud infrastructure.

The included GitHub Actions workflow runs the tests and report generation on GitHub's hosted `ubuntu-24.04-arm` runner. See `docs/arm64-validation.md`.

## Submission Evidence

- Devpost project: <https://devpost.com/software/arm-ai-portability-auditor>
- Public repository: <https://github.com/copperwisp/arm-ai-portability-auditor>
- Arm64 validation run: <https://github.com/copperwisp/arm-ai-portability-auditor/actions/runs/27362801588>
- Risky sample report: 6 findings, portability score 24/100.
- Arm-ready sample report: 0 findings, portability score 100/100.

## What Reviewers Can Verify Quickly

1. Run the unit tests with `python -m unittest discover -s tests -v`.
2. Generate the risky sample report and confirm it surfaces amd64, CUDA/GPU, dependency, cloud-instance, and missing-validation issues.
3. Generate the Arm-ready sample report and confirm it scores 100.
4. Use CI gate mode to fail on high-severity blockers or score regressions.
5. Open the public Arm64 validation run to verify the same flow passed on an actual Arm64 runner.

## Demo Walkthrough

![Demo walkthrough](docs/demo-walkthrough.gif)

## What It Finds

- hard-coded `linux/amd64`, `amd64`, `x86_64`, or other x86 platform assumptions;
- CUDA/NVIDIA-only runtime paths;
- Intel, MKL, AVX, SSE, or oneAPI-specific optimization assumptions;
- architecture-sensitive AI dependencies such as `bitsandbytes`, `triton`, `faiss-gpu`, `flash-attn`, or `deepspeed`;
- x86-shaped cloud instance families;
- weak or missing Arm64 validation notes.

## Quick Start

Run the auditor against the intentionally non-portable sample service:

```bash
python src/arm_portability_auditor.py examples/sample-ai-service --markdown audit-report.md --json audit-report.json
```

Run it against your own project:

```bash
python src/arm_portability_auditor.py /path/to/your/project --markdown arm-portability-report.md --json arm-portability-report.json
```

Use it as a CI gate:

```bash
python src/arm_portability_auditor.py . --markdown arm-portability-report.md --json arm-portability-report.json --fail-on high --fail-under-score 80
```

Exclude generated files, fixtures, or known demo directories when they would create noise:

```bash
python src/arm_portability_auditor.py . --exclude "examples/*" --exclude "tests/*" --markdown self-audit-report.md
```

## Report Output

The Markdown report includes:

- files scanned and text files skipped by exclusion rules;
- severity counts and a portability score;
- recommended next actions;
- line-level findings with excerpts and remediation notes;
- a short Arm migration checklist.

JSON output contains the same structured findings for CI, dashboards, or downstream automation.

CI gate mode can fail builds when high-severity findings are present or when the portability score drops below a chosen threshold. See `docs/ci-gate.md`.

## Examples

- `examples/sample-ai-service` is intentionally non-portable and should produce high/medium findings.
- `examples/arm-ready-ai-service` is a minimal positive example and should score 100 with the current rules.

## Development

Run the regression tests:

```bash
python -m unittest discover -s tests -v
```

Generate the two validation reports locally:

```bash
python src/arm_portability_auditor.py examples/sample-ai-service --markdown audit-report.md --json audit-report.json
python src/arm_portability_auditor.py examples/arm-ready-ai-service --markdown arm-ready-report.md --json arm-ready-report.json
```

Optional editable install:

```bash
python -m pip install -e .
arm-portability-auditor examples/sample-ai-service --markdown audit-report.md
```

## Limitations

This tool is a static preflight check. It does not prove runtime performance, benchmark a model, provision Arm hardware, or guarantee that every dependency has a production-ready Arm64 build. Treat the report as a practical migration checklist, then validate on a real Arm64 runner or cloud instance before production use.

The current version is intentionally lightweight and no-dependency. A stronger production version would add framework-specific rules, CI annotations, and benchmark hooks that connect static findings to real Arm cloud performance data.

## License

MIT.
