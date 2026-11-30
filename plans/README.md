# Plans

The plans of the organisation and their progress: each plan has a status line, its steps a **Status** column
(`todo` / `doing` / `done` / `dropped`). The PR that completes a step updates it here. A finished plan moves to
`done/`.

| Plan | Status | Open steps |
|---|---|---|
| [PLAN-cscosine-org.md](PLAN-cscosine-org.md): templates, rules, skills, GitHub practices | approved, in progress | S6–S7 (S4, S5 done 2026-11-22; next: S6, after approving the csorchestrator plan; S7 after R4; csopencvcuda low priority) |
| [PLAN-licensing.md](PLAN-licensing.md): the open points of the licensing policy ([LICENSING.md](../LICENSING.md)) | open | L1, L3, L4, L6–L8 |
| [PLAN-csopencvcuda.md](PLAN-csopencvcuda.md): csopencvcuda back into the chain, then build time, CUDA install, Jetson | C0 done (`v5.1.0-cuda.1`, 2026-11-27); the rest low priority (unused for now) | C1–C6 |
| [PLAN-csorchestrator-architecture.md](PLAN-csorchestrator-architecture.md): csorchestrator as a mature framework | to approve | R0–R9 |
| [PLAN-libraries.md](PLAN-libraries.md): the first-party libraries: review, documentation, agent instructions | in progress: LB1 (csCore), LB2 (csLie) | LB1–LB7 (LB1: csCore 0.1.2 on `main`; LB2: L0–L6 done on `feature/cslie-accuracy`, next L7, the release) |
| [PLAN-cpp-rules.md](PLAN-cpp-rules.md): the C++ rules of the organisation, in levels, enforced by csCMake profiles and by review | decided (levels, review rules, clang-tidy sets, naming: 2026-11-30) | C4–C7 (C2 csCMake v1.2.0 and C3 the `cs-cpp-rules` skill done; next: C4 template, C7 with PLAN-cpp-quality Q2) |
| [PLAN-cpp-quality.md](PLAN-cpp-quality.md): the quality tooling of the C++ projects (documentation site, clang-tidy, coverage, sanitizers, property tests, benchmarks), pilot csLie | decided (2026-11-30) | Q2–Q6 (Q0, Q1 done; next: Q2, csCMake: `tidy` / `coverage` targets, the `Coverage` configuration) |
| [PLAN-cscmake-adoption.md](PLAN-cscmake-adoption.md): csCMake for small organisations: homepage, guides, comparison, slides, consumption without the workspace | proposed (2026-11-30), to approve | AD0–AD9 |
| [PLAN-python-bindings.md](PLAN-python-bindings.md): Python bindings of the C++ libraries (nanobind) | not started (nanobind packaged in third_party_base_libs) | P1–P5 |
| [PLAN-vscode.md](PLAN-vscode.md): VS Code as an IDE on the build folders of the workspace | rolled out (template v1.2.3 on every repository, 2026-11-24) | V3 (Windows), V6, V9 (with csorchestrator R5); V4, V8, V10 parked |

This table is written by hand for now; a script may generate it later, once the plans' status lines share one structure
([TODO-org.md](TODO-org.md)).

Finished: [done/](done/) (the stable-dev round and its review, 2026-11).

Small organisation-level items: [TODO-org.md](TODO-org.md).
