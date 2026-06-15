# CI Gate Mode

Arm AI Portability Auditor can act as a lightweight CI gate for repositories preparing AI services for Arm64 cloud infrastructure.

## Why This Matters

Static checks are most useful before migration work starts. A CI gate lets teams catch hard-coded x86, CUDA-only, Intel-specific, or missing-validation assumptions when a pull request changes deployment files, dependencies, or runtime notes.

## Example GitHub Actions Step

```yaml
- name: Arm portability gate
  run: |
    python src/arm_portability_auditor.py . \
      --exclude "tests/*" \
      --exclude "examples/*" \
      --markdown arm-portability-report.md \
      --json arm-portability-report.json \
      --fail-on high \
      --fail-under-score 80 \
      --github-summary
```

`--fail-on high` exits non-zero when high-severity blockers are present.

`--fail-under-score 80` exits non-zero when the repository's portability score drops below the threshold.

`--github-summary` appends a compact report to the GitHub Actions run summary when `GITHUB_STEP_SUMMARY` is available.

## Suggested Policy

- Use `--fail-on high` first, because high findings usually represent hard platform blockers.
- Add `--fail-under-score` only after the repository has a known baseline.
- Keep exclusions explicit for generated reports, vendored fixtures, and intentional negative examples.
- Treat medium and info findings as migration backlog unless the team wants a stricter gate.

## Challenge Validation

The public Arm64 validation workflow uses this gate on the Arm-ready sample and publishes GitHub Actions summary output for reviewer visibility.
