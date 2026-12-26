# CI/CD Release Pipeline Lab

A small infrastructure-oriented release pipeline implementing test gates, immutable-by-convention release artifacts, checksum verification, smoke tests, activation and rollback. Python standard library, no Docker daemon or external service needed.

```mermaid
flowchart LR
    A[Source] --> B[Unit tests]
    B -->|Pass| C[Versioned deterministic zipapp]
    B -->|Fail| X[Stop]
    C --> D[SHA-256 + package check]
    D --> E[Execute smoke test]
    E -->|Pass| F[Atomic active version pointer]
    E -->|Fail| X
    F --> G[Rollback to verified prior release]
```

## Run

```bash
python3 -m unittest -v
python3 pipeline.py drill
python3 pipeline.py build --version 1.0.0 --work releases
python3 pipeline.py deploy --version 1.0.0 --work releases
python3 pipeline.py current --work releases
```

The demo builds and executes real Python zipapps, checks their digests, activates two valid releases, rejects a deliberately corrupted disposable release and rolls back to an earlier version. No live service is modified. See the actual `evidence.txt` test log and `demo-result.json`.

## Release exercise

| Failure | Expected behavior |
| --- | --- |
| Unit test fails | No release artifact is built |
| An existing version is selected for build | Refuse overwrite |
| Artifact checksum changes | Block activation |
| New release fails validation | Retain prior active version |
| Rollback requested | Verify prior artifact before pointer change |

Act as a junior release engineer: introduce a failing assertion in a temporary copy, run the tests, fix it, build a new version, and document the before/after checks and rollback decision.

## GitHub Actions

`ci-workflow.example.yml` is an optional manual workflow template; review the included action versions and your account's current usage/billing policy before placing it in `.github/workflows/ci.yml`. It uses read-only repository permissions and no deployment credentials. The template has **not** been activated or executed on GitHub. All reported evidence comes from local execution.

## Limitations

This prototype intentionally uses a trusted local artifact directory. A plain checksum is not a signature or proof of provenance; never execute artifacts from unknown sources. It lacks artifact signing, parallel build coordination, service orchestration, container builds, real traffic switching, approval gates and production deployment. The current pointer is atomic, but not a running-service switch. Real CI/CD uses protected branches, reviewed/pinned dependencies and actions, signed attestations, separate environments, scoped credentials and monitoring.

AI-assisted implementation; independently demonstrate release troubleshooting before claiming DevOps experience.
