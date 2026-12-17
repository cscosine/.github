# Plans

The plans of the organisation and their progress: each plan has a status line, its steps a **Status** column
(`todo` / `doing` / `done` / `dropped`). The PR that completes a step updates it here. A finished plan moves to
`done/`.

| Plan | Status | Open steps |
|---|---|---|
| [PLAN-cscosine-org.md](PLAN-cscosine-org.md): templates, rules, skills, GitHub practices | approved, in progress | S6–S7 (S4, S5 done 2026-11-22; next: S6, its plan approved 2026-12-01; S7 after R4; csopencvcuda low priority) |
| [PLAN-licensing.md](PLAN-licensing.md): the open points of the licensing policy ([LICENSING.md](../LICENSING.md)) | open | L1, L3, L4, L6–L8 |
| [PLAN-csopencvcuda.md](PLAN-csopencvcuda.md): csopencvcuda back into the chain, then build time, CUDA install, Jetson | C0 done (`v5.1.0-cuda.1`, 2026-11-27); C2 and C6 written with the move to csorchestrator 1.0 (2026-12-15), to build on GitHub; the rest low priority (unused for now) | C1, C3–C5 |
| [PLAN-csorchestrator-architecture.md](PLAN-csorchestrator-architecture.md): csorchestrator as a mature framework | approved (2026-12-01): a new core, in vertical slices on a smoke project, local releases | S0–S3 done on `next`; left of S4–S6: install scripts (CUDA), the Markdown report; S7 doing: v1.0.0 released, every project has a candidate on 1.0 (2026-12-17); next B23 (D1–D6: what a build takes from the machine is declared), then the finals; S8 |
| [PLAN-libraries.md](PLAN-libraries.md): the first-party libraries: review, documentation, agent instructions | in progress: LB1 (csCore), LB3 (csCamera); LB2 (csLie) done but L6b | LB1, LB3–LB7, L6b (csLie 0.2.0 released 2026-11-30; LB4 csVis decided 2026-12-01, V-0 released 2026-12-02 in csfoundation v0.4.0, next V-1) |
| [PLAN-cpp-rules.md](PLAN-cpp-rules.md): the C++ rules of the organisation, in levels, enforced by csCMake profiles and by review | decided; adoption in progress | C6 doing (C4, C7 done 2026-12-02); C2b, C5 |
| [PLAN-cpp-quality.md](PLAN-cpp-quality.md): the quality tooling of the C++ projects (documentation site, clang-tidy, coverage, sanitizers, property tests, benchmarks), pilot csLie | in progress: csCMake `v1.3.0`, csorchestrator `v0.1.3`, csfoundation `v0.3.0` (2026-12-01); every project runs the quality job | Q3, Q4 doing (`docs.yml`, the docs sites; Q2 done), Q5, Q6 |
| [PLAN-cscmake-adoption.md](PLAN-cscmake-adoption.md): csCMake for small organisations: homepage, guides, comparison, slides, consumption without the workspace | proposed (2026-11-30), to approve | AD0–AD9 |
| [PLAN-python-bindings.md](PLAN-python-bindings.md): Python bindings of the C++ libraries (nanobind) | not started (nanobind packaged in third_party_base_libs) | P1–P5 |
| [PLAN-getting-started.md](PLAN-getting-started.md): one guide from a machine just installed (every system and version we build for) to the first build, linked by every repository | approved (2026-12-17) | G1 drafted; G2 doing (tools and third_party_base_libs followed in containers; csImgTracker after B23's D6); G3–G6 |
| [PLAN-vscode.md](PLAN-vscode.md): VS Code as an IDE on the build folders of the workspace | rolled out (template v1.2.3 on every repository, 2026-11-24) | V3 (Windows), V6, V9 (with csorchestrator R5); V4, V8, V10 parked |

This table is written by hand for now; a script may generate it later, once the plans' status lines share one structure
([TODO-org.md](TODO-org.md)).

Finished: [done/](done/) (the stable-dev round and its review, 2026-11).

Small organisation-level items: [TODO-org.md](TODO-org.md).
