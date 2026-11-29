# Plan: the quality tooling of the C++ projects

**Status:** planned (written 2026-11-27, with the user), not started: measure first (Q0), then decide (Q1). Pilot: csLie
(PLAN-libraries LB2), after its 0.2.0 release. The generic parts go in csCMake and cs-project-template, the content
in each project.

## 0. Why

csCMake has a documentation site, a release process and its own checks; the C++ libraries have tests and, since
LB2, accuracy tests against exact references, but nothing that publishes or measures them:

- **No documentation for the C++ libraries** beyond READMEs and header comments. The format was left to LB1
  (PLAN-libraries §1): Markdown in `docs/`, or a site like csCMake's.
- **No static analysis.** `cscmake_clang_tidy` exists in csCMake, but there is no `.clang-tidy` and no CI job
  (PLAN-cpp-rules §5, PLAN-libraries §3.1 B6).
- **No coverage.** No profile in csCMake, no report: whether a branch (the near-π branch of `so3Log`, the second
  chart of `s2Frame`) is exercised is not known.
- **Sanitizers partly:** Paranoid builds with UBSan; no AddressSanitizer job.

## 1. Proposals

### 1.1 Documentation

- **One toolchain in the organisation:** Sphinx + MyST, as csCMake (`docs/conf.py`, `docs.yml`, GitHub Pages). The
  guide in Markdown under `docs/`; the reference from the header comments (Doxygen XML, rendered by Breathe in the
  same site).
- **The guide is what is missing**, more than the reference. For csLie: the conventions (tangent order (ρ, ω),
  left / right, frames, radians, the S2 chart), which function for what, examples, and **an accuracy page**: the
  measured worst errors per function, generated from the accuracy tests (never out of date).
- **Documentation that checks itself:** the site builds with warnings as errors (`-W`, as csCMake); Clang
  `-Wdocumentation` in the warnings (a `@param` naming no parameter is a warning); the examples in `examples/`,
  compiled as tests.
- **Where:** the `docs.yml` workflow in the template (every C++ repository can use it), the pages in each library,
  linked from the distribution's skill (PLAN-libraries D2). One site per library (each has its own version), or one
  per distribution: Q1.

### 1.2 clang-tidy

- The `.clang-tidy` in the template; a starting set: `bugprone-*`, `performance-*`, `clang-analyzer-*`, a part of
  `readability-*` / `modernize-*`, `misc-include-cleaner`; the set from the measurement (Q0), not by taste.
- A header-only library is analysed through the files that include it (its tests, the instantiation check), with
  `HeaderFilterRegex` on the library's folder.
- One CI job in the outer repository (a Linux Clang build with `cscmake_clang_tidy`). The rules it turns from review
  rules into tool rules: PLAN-cpp-rules §5.

### 1.3 Coverage

- **csCMake:** a `cscmake_coverage` profile (`--coverage` on GCC; `-fprofile-instr-generate -fcoverage-mapping` on
  Clang). Generic: it belongs in csCMake.
- **Report:** gcovr (one pip package): HTML and a summary; line and branch coverage.
- **CI:** one Linux GCC Debug job in the outer repository; the report as an artifact, the summary in the job summary.
  No external service (Codecov and the like: seen by others, tokens), unless decided otherwise.

### 1.4 Other

- **AddressSanitizer:** one job (`cscmake_sanitize_address`, the profile exists).
- **Randomized property tests:** thousands of random inputs per identity (exp / log round trips, Jr = Jlᵀ, the
  finite-difference jacobians), next to the fixed quad-precision tables; also inputs slightly off a valid rotation
  (the open finding 6 of csLie's review).
- **Benchmarks:** needed by PLAN-libraries L6b; nanobench (one header) or Google Benchmark; optionally against Sophus
  / manif on the same machine.
- **A public-API snapshot:** a committed list of the public signatures, generated from the headers; CI fails when it
  changes without a version bump (the semver rule of CONTRIBUTING.md, mechanical).
- `[[nodiscard]]`, `noexcept`, `constexpr`: PLAN-libraries §3.1 B5 (phase 2, with the types).
- README badges: CI, docs, coverage.

## 2. Questions

- **Q1.** One documentation site per library or per distribution? Proposal: per library.
- **Q2.** The clang-tidy set and whether its findings are errors in CI (after Q0).
- **Q3.** A coverage threshold that fails CI, or a report only? Proposal: a report first.
- **Q4.** Which jobs run on every push and which on demand or weekly (each job is CI time on every outer project).

## 3. Steps

| # | Step | Content | Status |
|---|---|---|---|
| Q0 | Measure | On csLie, locally, nothing committed: clang-tidy findings per check with the starting set; line and branch coverage of its tests (gcov); what `-Wdocumentation` reports | todo |
| Q1 | Decide | Q1–Q4, this plan updated | todo |
| Q2 | csCMake | `cscmake_coverage`; `-Wdocumentation` in the Clang warnings; docs; a release candidate | todo |
| Q3 | Template | `.clang-tidy`, `docs.yml` for C++ repositories; a template release | todo |
| Q4 | csLie (pilot) | The docs site (guide, conventions, accuracy page, reference), the examples as tests, the clang-tidy findings fixed, the property tests, the coverage report; the CI jobs in csfoundation (tidy, coverage, ASan) | todo |
| Q5 | Benchmarks | csLie benchmarks with L6b | todo |
| Q6 | The other libraries | The same, library by library, with their PLAN-libraries steps | todo |
