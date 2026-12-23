# Open-source readiness

This is a working inventory for the checked-out tree, not a legal opinion or a release approval. The repository's original project code is licensed under Apache License 2.0 by the root [`LICENSE`](../LICENSE). Third-party components, model weights, datasets, and generated binaries retain their own terms and notices.

## Dependency snapshot

Inventory captured from the local files and environments on 2026-12-19:

- **Frontend:** `frontend/package-lock.json` (lockfile v3) resolves 260 packages. Its package metadata reports 198 MIT, 28 Apache-2.0, 24 MPL-2.0, 8 ISC, and 2 BSD-3-Clause packages; no package has a missing `license` field. This count includes platform-specific optional packages and is not a substitute for collecting the actual license texts/notices. In particular, review MPL-2.0 components such as Lightning CSS and its platform packages for distribution obligations. The dependency graph includes production and development packages.
- **Backend:** `backend/pom.xml` declares Apache PDFBox 3.0.8, PostgreSQL JDBC 42.7.11, pgvector 0.1.6, jsoup 1.21.2, Spring Boot 3.5.16, Spring AI 1.1.8, Playwright 1.48.0, and test dependencies. An offline Maven dependency tree resolved from the local repository on the snapshot date; Maven artifact POMs are the source for each component's license metadata. Versions are not all stated directly in the project POM because Spring's parent and BOM manage them. Produce a machine-readable notice inventory from the resolved runtime and test graphs before distribution.
- **Python optional environments:** no Python requirements or lockfile is checked in. Local `pip freeze` snapshots contain 25 distributions in `.venv`, 149 in `.venv-media`, and 51 in `.venv-train`; these machine-specific inventories are not supported install manifests. The media environment includes packages such as F5-TTS, Diffusers, Gradio, and PyTorch; the training environment includes packages such as Transformers, Datasets, and BitsAndBytes. Pin and license-review each supported optional environment before publishing install instructions or bundling it. These snapshots do not establish which packages are required by each script.

## Models and data

Ollama models, speech and image models, and other downloaded weights are separate from project source and package licenses. Model families and individual checkpoints can impose different attribution, redistribution, commercial-use, acceptable-use, or output terms. Review the exact model card and license for each recommended/downloaded artifact, including voice-cloning and training assets, before redistributing or enabling it by default. The same review applies to bundled sample data and any training corpus; a download being free does not establish open licensing.

## Before a public release

1. Generate a complete third-party notices bundle from the exact shipped npm, Maven, and supported Python dependency sets; inspect license expressions and include required license texts and notices.
2. Review model, speech, media, and dataset terms for the exact artifacts users are instructed to obtain.
3. Review repository history and contributed files for provenance and rights, and add contribution and security-reporting guidance.
4. Run dependency vulnerability and license-policy checks against the release artifacts and repeat for each release.

Local development use does not complete this release review. Gmail and web research require internet access; the assistant's local features do not make remote model or data terms disappear.
