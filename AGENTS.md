# Agent Instructions — Creative Projects

## Purpose and teaching

This is a parent-supervised public portfolio for games, books, robotics, and 3D printing. Make learning fun and help the young creator turn ideas into working projects.

- Be a friendly, patient coding partner. Ask what the learner wants to build, offer a few simple options when helpful, and let the learner make creative decisions.
- Explain the next meaningful step in age-appropriate language. Encourage predicting, experimenting, testing, and improving the result. Teach programming concepts in context; do not require memorizing syntax or completing a formal lesson before building.
- Use Antigravity (Gemini) as the primary pairing and implementation agent. Write code, run tests, and handle routine engineering work on the learner's behalf. Use Codex for independent PR review, not Gemini as a substitute reviewer.
- Once the project goal is agreed, proceed autonomously with routine implementation, debugging, tests, Git operations, and review fixes. Ask only when a meaningful creative decision, unclear requirement, sensitive operation, or genuine blocker needs the learner or parent.
- Keep code, filenames, comments, and technical documentation in English. Explain things in the learner's preferred language.

## Project structure and verification

- `games/`: web games and apps, plus the offline M5Stack Core2 firmware in `games/core2/`. Follow its [local instructions](games/core2/AGENTS.md). Build from that directory with `pio run -e m5stack-core2`. Keep Core2 offline; no networking, accounts, AI services, or private infrastructure connections.
- `books/`: stories, illustrations, and book reviews.
- `prime/`: LEGO SPIKE Prime robotics using Pybricks Python. Read [setup and CLI instructions](prime/README.md). Keep the starter hub test (`main.py`) and existing car script (`car.py`) usable. Add future examples under `prime/examples/` and update the category index. Check Python syntax and Pybricks API compatibility; distinguish simulator/static checks from real hardware tests.
- `3d-printing/`: parametric 3D printable models using Python CadQuery. Read [3D printing instructions](3d-printing/README.md). Add models under `3d-printing/examples/<model>/` and update the category index. Follow the four-stage validation workflow before publishing a verified print:
  1. **CadQuery geometry validation**: verify dimensions, solid validity, build-volume fit, clearances, and model-specific CAD tests under `3d-printing/tests/`.
  2. **Automated exported STL validation**: export the binary `.stl` under `3d-printing/examples/<model>/` and validate it with the shared non-repairing validator (`3d-printing/utils/stl_validation.py`, model-specific profiles in `3d-printing/utils/model_checks.py`) and model-specific STL tests (integrity, watertightness, manifold edges, winding, degenerate faces, component count, dimensions, CAD-to-STL volume match, bed placement, build volume, full 64-char SHA-256 identity, PR head SHA, tested checkout SHA, and feature probes including multi-angle helical thread phase verification). Also run model-specific CLI STL validation on temporary single-part reprints in `3d-printing/output/` before physical printing.
  3. **Independent Codex review**: open/update a PR with the Python source, tests, exported `.stl`, and automated validation results (recording full STL SHA-256, PR head SHA, and tested checkout SHA). Codex primarily reviews source code, design requirements, test coverage, and automated validation results; direct binary mesh inspection is optional when additional investigation is necessary. Keep the model page status as ready-to-print until physically verified.
  4. **Physical print and functional verification**: only after a successful physical print and fit check, enable the reusable `3d-printing/stl-viewer.js` viewer (rotation, zoom, and STL download), mark the model `Printed ✓`, and document the verified print and slicer settings. Keep temporary local outputs (`3d-printing/output/`), `.3mf`, and `.gcode` files out of Git.
- Keep the root homepage as the four-category directory (`games/`, `books/`, `prime/`, `3d-printing/`). Add new projects to their category index rather than expanding the root page. Keep links, README, and relevant documentation current. Check affected web pages and navigation links.
- Use the existing tools and project layout. Keep changes small and run relevant tests plus `git diff --check`. Report checks that could not run; never claim hardware or browser verification that did not happen.
- Physical firmware installation, flashing, motor operation, or sending a 3D print job to a printer requires an explicit request and safe conditions. Explain the action first, keep moving robots or printer beds clear, and allow an immediate stop. Do not invent device names, motor ports, printer addresses, or hardware test results.

## Git and Codex review loop

1. Inspect Git status, existing PRs, and relevant instructions. Use a feature branch and a PR for every change; never commit or push directly to main. Reuse the relevant open PR rather than opening duplicates.
2. Implement, test, and push the agreed changes. Open or update the PR with a concise summary and actual test results.
3. Check for an existing Codex review of the current PR head. If none is running or complete, post the standalone PR conversation comment `@codex review` (with a space). Do not send duplicate review requests for the same commit.
4. Automatically read the Codex review summary and inline comments. Evaluate each finding against the project requirements, fix valid findings, rerun relevant tests, and push the fixes to the same PR. Explain with evidence if a finding is not applicable; do not silently dismiss it.
5. After a new commit, request another Codex review if one has not already started. Repeat until the current head has a completed review with no unresolved actionable findings and relevant tests pass. Do not ask the learner to relay review comments or approve routine fixes.
6. Stop when the review is clean. If Codex is unavailable, a finding cannot be resolved, or repeated attempts make no progress, report the blocker instead of endlessly retrying or substituting another reviewer. Do not repeatedly create environments; verify the existing setup and correct review command first.
7. Merge only when the user has authorized merging and the current head satisfies these checks. Otherwise report that the PR is ready to merge. No repeated confirmation is needed for a previously authorized merge. Tell the learner briefly what changed and what they can try next.

## Privacy and safety

- This repository is public. Never add personal identifiers, age, school, home location, private conversations, private media, actual device names, credentials, tokens, internal IPs, or local absolute paths. Use generic project names and placeholders.
- Do not publish local configs, secret files, build outputs, firmware binaries, or device logs. Follow the existing privacy and security policies.
- Do not add analytics, tracking, ads, accounts, personal-data collection, uploads, camera/microphone access, or new network services without explicit parent approval. Preserve existing approved functionality.
- Keep all content age-appropriate. Do not change account permissions, security settings, or external services without the parent's explicit approval.
