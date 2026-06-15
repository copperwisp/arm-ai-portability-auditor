# Arm64 Validation Evidence

The project was validated on GitHub's hosted `ubuntu-24.04-arm` runner after the repository was published.

- Public workflow run: <https://github.com/copperwisp/arm-ai-portability-auditor/actions/runs/27362801588>
- Initial commit: `9af2d5f03cd14c0a29263125396ec4d386151d22`
- Job: `Tests and reports on Ubuntu Arm64`
- Result: success

## Public Repo Workflow

The repository includes `.github/workflows/arm64-validation.yml`, which runs on GitHub's `ubuntu-24.04-arm` hosted runner.

The workflow verifies:

- the unit test suite passes on Arm64;
- the intentionally non-portable sample still produces findings;
- the Arm-ready sample produces zero findings and a 100 score;
- CI gate mode fails on high-severity blockers or score regressions when enabled;
- GitHub Actions summary output shows the report counts directly in the run page;
- generated Markdown and JSON reports are uploaded as workflow artifacts.

This does not prove real-world model performance. It does show that the developer workflow itself runs on Arm64 and produces reproducible migration reports there.

## Captured Report Expectations

- Risky sample: `6` findings, portability score `24/100`.
- Arm-ready sample: `0` findings, portability score `100/100`.
- Arm-ready CI gate: `--fail-on high --fail-under-score 100`.
- Uploaded artifact name: `arm64-validation-reports`.
- Generated reports: `audit-report.md`, `audit-report.json`, `arm-ready-report.md`, `arm-ready-report.json`.

## Note

The workflow is useful challenge evidence because the successful run URL and uploaded artifacts can be shared with reviewers. It should still be paired with real workload benchmarks before a production migration decision.
