# Arm64 Validation Plan

The project can be prepared locally, but the strongest challenge evidence should come from an actual Arm64 runner.

## Public Repo Workflow

The repository includes `.github/workflows/arm64-validation.yml`, which is intended to run on GitHub's `ubuntu-24.04-arm` hosted runner after the project is published.

The workflow verifies:

- the unit test suite passes on Arm64;
- the intentionally non-portable sample still produces findings;
- the Arm-ready sample produces zero findings and a 100 score;
- generated Markdown and JSON reports are uploaded as workflow artifacts.

This does not prove real-world model performance. It does show that the developer workflow itself runs on Arm64 and produces reproducible migration reports there.

## Submission Evidence To Capture

Before Devpost submission, capture:

- a successful public workflow run URL;
- the uploaded report artifact names;
- the risky sample finding count and score;
- the Arm-ready sample finding count and score;
- one screenshot or short clip of the report generation flow if a demo video is prepared.

## Note

The workflow is most useful once the project is hosted in a public repository, because the successful run URL and uploaded artifacts can be shared with reviewers.
