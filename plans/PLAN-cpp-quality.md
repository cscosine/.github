# Plan: the quality tooling of the C++ projects

**Status:** in progress (Q0 measured, Q1–Q4 decided with the user, 2026-11-30; built: §1.5): csCMake `v1.3.0`,
csorchestrator `v0.1.3`, template v1.4.2, csfoundation `v0.3.0` (2026-12-01) the first project with the quality job; every
first-party C++ project runs it since (csoptimization, csImgTracker and csSkiTracker on themselves, csVisOpenGL with
csfoundation `v0.4.0`, 2026-12-02). Q2 done; open: `docs.yml` and the docs sites (Q3, Q4). Pilot: csCore and
csLie. The generic parts go in csCMake and cs-project-template, the content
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
- **How it runs (decided 2026-11-30): a target, `tidy`**, added by csCMake to every project (the usual CMake way:
  a custom target running clang-tidy in parallel over `compile_commands.json`; not `CXX_CLANG_TIDY` in every
  compile, which makes each build several times slower). It runs on **one selected configuration** (the project
  names it, default `Paranoid`: the most asserts, so clang-tidy sees the code inside them; with Ninja Multi-Config the
  compile database has every file once per configuration and the target takes that one), with the `.clang-tidy` of
  the project and the errors of its level (PLAN-cpp-rules §5.1); it fails on an error. Not available with the Visual
  Studio and Xcode generators (no compile database). While editing: clangd shows the same findings.
- **One clang-tidy version everywhere:** the PyPI wheel `clang-tidy==<version>` in the project's `.venv` requirements
  (the template), found by csCMake there first; local runs and CI give the same findings. The rules it turns from
  review rules into tool rules: PLAN-cpp-rules §5.

### 1.3 Coverage

- **A configuration, `Coverage` (decided 2026-11-30), derived like Paranoid:** the project chooses what it is
  derived from, and csCMake adds the instrumentation (`cscmake_coverage`). Coverage must be measured where the most
  asserts are on (Paranoid: the precondition checks and their failure paths exist only there), so the usual choice is
  `Coverage` based on `Paranoid`. **csCMake today:** `CUSTOM_CONFIG ... BASED_ON` accepts only a default configuration
  (Debug, Release, ...) and copies its per-configuration variables; Paranoid's extras are profile rules with
  `CONFIGS Paranoid` and the assert defaults per configuration. **New:** a custom configuration based on another
  custom one, inheriting all of it (the copied variables, the profile rules and the assert defaults of its base),
  plus its own rules, e.g. `CUSTOM_CONFIG Coverage BASED_ON "Paranoid,Debug,Release," POSTFIX "dc"` and a rule
  `CONFIGS Coverage PROFILES cscmake_coverage`.
- **In every build folder, built only on request:** like any configuration of a Ninja Multi-Config build
  (`cmake --build <build> --config Coverage`); never in csorchestrator's release configurations, so never published
  or installed for consumers (the released Paranoid stays uninstrumented).
- **Clang source-based coverage** (`-fprofile-instr-generate -fcoverage-mapping`) and `llvm-cov` (the version of the
  compiler): counts per template instantiation and merges them (header-only template libraries), HTML and lcov by
  itself, no extra tool. GCC (`--coverage` + gcovr) only if needed later.
- **A target, `coverage`:** runs the tests of the `Coverage` configuration, merges the profiles, writes the HTML report
  and a summary (line, branch); present only where the configuration exists and the compiler is Clang.
- No external service (Codecov and the like: seen by others, tokens), unless decided otherwise.

### 1.3b CI: the quality job (decided 2026-11-30)

**CI always runs both, no option to skip.** csorchestrator generates a quality job in the workflow of every C++
project (not a setting of the project): one Linux Clang build of the `Coverage` configuration, with the providers of
the pinned releases; then the `tidy` target (its errors fail the job, the tag build included: no release with tidy
errors) and the `coverage` target (the HTML report as an artifact, the summary in the job summary; a threshold: Q3).
One job, not one per variant of the release matrix: clang-tidy's findings hardly depend on the platform (a second
platform if the code grows real platform branches). Locally the developer chooses: the targets on request, clangd
while editing.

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

### 1.5 As built (csCMake 1.3.0-rc3, csorchestrator 0.1.3-rc1, 2026-12-01)

What changed from §1.2–§1.3b while building it, agreed with the user in the csCMake work:

- **Three configurations defined by csCMake**, listed in `DEFAULT_CONFIG` (no `CUSTOM_CONFIG` any more): `Paranoid`,
  `Coverage`, `Sanitize`. Coverage and the sanitizers are **separate builds** (Q4). A custom configuration can still be
  based on another custom one: `cs_get_configuration_bases` resolves the chain (csCore's assert defaults use it).
- **`tidy`** (module `csQuality`): every build with a compile database; `Paranoid`, else `Debug` (single-config: the
  build's configuration); one command per file (its own compile database, a depfile: only changed files run again),
  then one report, each finding once, an error by the level of the target owning its file (T1 / T2 copied from the
  `cs-cpp-rules` skill's `levels.md`); `clang-diagnostic-*` left out but `clang-diagnostic-error`. clang-tidy:
  `CSCMAKE_CLANG_TIDY`, the `.venv` first (the template pins `clang-tidy==20.1.0`), 17+. The compile-time mode
  (`cscmake_clang_tidy`, `CXX_CLANG_TIDY`) is removed.
- **`coverage`**: Clang source-based; the gate is **a minimum per project** (`COVERAGE_MINIMUM_LINES` /
  `COVERAGE_MINIMUM_BRANCHES` of `cs_initialize_project`), not a committed baseline file (Q3, decided 2026-12-01).
- **Presets**: for the Linux Clang variants, `<variant>-quality.json` with `workflow-<variant>-tidy`, `-coverage`,
  `-sanitize`; `<build>/cscmake-checks.json` says which checks a build has.
- **`-Wdocumentation`** in the Clang warnings of every level.
- **csorchestrator** (the current one, not the rewrite): the quality job runs, per repository, the workflow preset of
  each check `cscmake-checks.json` lists, after the build; a check not listed is shown "not enabled"; the summaries of
  tidy and coverage in the job summary, the coverage HTML an artifact; the release job needs it; a repository's
  checks run even after another's failed. One variant (Linux x64 Clang); the recipe chooses which repositories
  (csfoundation leaves csVisOpenGL out until its revision: 193 errors at `standard`, no tests).
- **Not yet**: the docs build (with the docs sites, Q4), C2b (keep going after a failing file).

## 2. Questions

- **Q1.** One documentation site per library or per distribution? **Decided 2026-11-30: per library** (each its own
  version, published from its repository; the distribution's skill links them).
- **Q2.** The clang-tidy set and whether its findings are errors in CI (after Q0). **Decided 2026-11-30:** the sets
  T1–T3 per level, PLAN-cpp-rules §5.1; errors in CI per the level.
- **Q3.** A coverage threshold that fails CI, or a report only? **Decided 2026-12-01: a minimum per project**
  (`COVERAGE_MINIMUM_LINES` / `_BRANCHES` of `cs_initialize_project`, §1.5): simpler than a committed baseline
  (the no-regression gate decided 2026-11-30, replaced); the project raises its minimum when its coverage grows.
- **Q4.** Which jobs run on every push and which on demand or weekly (each job is CI time on every outer project).
  **Decided 2026-11-30:** tidy, coverage, **AddressSanitizer** (the tests run under ASan) and the **docs build**
  (warnings as errors) always, in the quality job (§1.3b); **benchmarks on demand** (shared runners give noisy
  numbers). ASan: in the `Coverage` configuration too if Clang's ASan and coverage instrumentation agree (they
  can; one build, one test run), else a second configuration derived the same way.

## 3. Steps

| # | Step | Content | Status |
|---|---|---|---|
| Q0 | Measure | On csCore and csLie, locally, nothing committed: clang-tidy findings per check; line and branch coverage of their tests; what `-Wdocumentation` reports | done 2026-11-30 (§4) |
| Q1 | Decide | Q1–Q4, this plan updated | done 2026-11-30 |
| Q2 | csCMake | the `tidy` target (selected configuration, the level's errors, the `.venv` clang-tidy first); a custom configuration based on a custom one (inheriting its rules and assert defaults); `cscmake_coverage` and the `coverage` target; `-Wdocumentation` in the Clang warnings; docs; a release candidate | done: csCMake `v1.3.0` (2026-12-01; §1.5) |
| Q3 | Template, csorchestrator | template: `.clang-tidy`, `clang-tidy` pinned in the `.venv` requirements, `docs.yml` for C++ repositories, a release; csorchestrator: the quality job, always generated for C++ projects (§1.3b) | doing: template v1.4.2 on every repository (`.clang-tidy`, `clang-tidy==20.1.0`), csorchestrator `v0.1.3` (the quality job, `check_self` for the applications); open: `docs.yml` (with the docs sites) |
| Q4 | csLie (pilot) | The docs site (guide, conventions, accuracy page, reference), the examples as tests, the clang-tidy findings fixed, the property tests, the coverage report; the CI jobs in csfoundation (tidy, coverage, ASan) | doing: csCore / csLie through the quality job in csfoundation `v0.3.0` (the Q0 findings fixed); open: the reflection-branch test of csCore, the docs site, the property tests |
| Q5 | Benchmarks | csLie benchmarks with L6b | todo |
| Q6 | The other libraries | The same, library by library, with their PLAN-libraries steps | todo |

## 4. Q0: the measurement (2026-11-30)

csCore 0.1.2 and csLie 0.2.0 (their `main` after the csCMake 1.2.0 round), built locally with Clang 14 against
csCMake 1.2.0 (csCore strict, csLie strict, their tests standard: clean), Debug, with source-based coverage; clang-tidy
20.1.0 (the PyPI wheel `clang-tidy`) over the compile database (csCore 69 files, csLie 27), every candidate group on,
`HeaderFilterRegex` on the two libraries. Findings deduplicated by place and check (a header is seen from many files).

### 4.1 Coverage (llvm-cov, the tests of each library)

| Library | Lines | Branch conditions | Never run |
|---|---|---|---|
| csCore | 98.5 % | 7, one never true | `eigenUtils/RotationMatrix_impl.hpp:83`: the reflection fix (`det < 0`) of the nearest rotation, **a test gap** |
| csLie | 100 % of the run-time code | 18, all both ways | only `cSeriesTerms()` (`constexpr`, evaluated at compile time) |

The near-π branch of `so3Log`, the Taylor cut-offs, the second chart of `s2Frame`: all run. **Paranoid** (the same, measured again
in Paranoid, csLie with UBSan, 2026-11-30): the same numbers, and UBSan with coverage instrumentation works. The
asserts' conditions sit inside macro expansions, so a line report does not show whether a precondition's failure
path is tested: `llvm-cov show -show-expansions`, or the tests of the asserts (`AssertCatch2`), answer it. Coverage counts only
instantiated templates: a template no test instantiates is invisible, not 0 % (the instantiation rule L2 covers it).
csCore's other headers are aliases and macros (`format`, `language`, `namedType`, `assert`): no code of their own.

### 4.2 `-Wdocumentation`

csCore 0; csLie 4: `@param x, y` / `@tparam Derived1, Derived2` on one line (one name per `@param`). Cheap: it can be
a warning of every level now (Clang only; GCC has no such flag).

### 4.3 clang-tidy

3521 findings; **2052 (58 %) in tests copied from upstream** (csCore `language/tests` = tl-optional / tl-expected,
`namedType/tests` = NamedType): code not to be changed, i.e. level `none` and excluded from clang-tidy; tl-optional's
go with its removal (TODO-org). The rest: csCore library 88, its own tests 249; csLie library 258, its tests 874.

**The bug-finding checks are almost silent on the own code**: `clang-analyzer-*` 0, `bugprone-*` 4 (an empty
`catch` in a test; `bugprone-unchecked-optional-access` at `SO3_impl.hpp:218`, a dereference correct by construction
(`so3ToRollPitchYawImpl<P, false>` always returns a value), to restructure rather than suppress; 2
`easily-swappable-parameters`), `performance-*` 1 (`performance-enum-size`). They can be errors from day one.

**The noise for this code** (own code only; the hits are the measurement):

| Check | Hits | Why off |
|---|---|---|
| `readability-identifier-length` | 298 | `R`, `J`, `x`: mathematical notation |
| `readability-magic-numbers`, `cppcoreguidelines-avoid-magic-numbers` | 178 (each) | numeric code and test tolerances |
| `modernize-use-trailing-return-type` | 151 | taste |
| `readability-math-missing-parentheses` | 66 | `a * b + c` is clear |
| `*-avoid-c-arrays`, `cppcoreguidelines-pro-bounds-*` | 93 | the reference tables of csLie's accuracy tests |
| `readability-function-cognitive-complexity` | 38 | test cases |
| `cppcoreguidelines-macro-usage` | 9 | the assert and `CS_OMP` macros are macros by design |
| `cert-err60-cpp`, `hicpp-exception-baseclass` | 1 | `AssertCatch2` throws libassert's type by design |
| `hicpp-*`, most `cert-*` | — | aliases of checks already on: every hit counted twice |

**Kept, with real hits to fix** (library code): `modernize-type-traits` (`std::is_same<…>::value` → `_v`: csCore 9,
csLie 11), `google-build-using-namespace` (`using namespace tl` in csCore's `Expected.hpp` / `Optional.hpp`: it leaks
into every includer); `modernize-concat-nested-namespaces` was dropped (2026-12-01: both forms allowed). Tests:
`misc-include-cleaner` (185; it checks only the `.cpp` files, never a header-only library's headers),
`misc-const-correctness` (40; it skips templates), `readability-braces-around-statements` (12: better done by
clang-format `InsertBraces`).

**Naming** (`readability-identifier-naming`, a config of the conventions in use: types `CamelCase`, functions,
variables, parameters `camelBack`, members `m_camelBack`, enum constants `kCamelCase`, macros `UPPER_CASE`): csCore 10
in the library, csLie 44, nearly all mathematical names (`R`, `J`, `Jl`, `Cxy`, members `A`…`K`). With three
refinements (short mathematical names allowed: an `IgnoredRegexp` such as `^[A-Z][A-Za-z0-9]{0,3}$` for variables,
parameters and public members; value template parameters `camelBack`; type traits `^[a-z0-9_]+_t$` as the standard
library's) what is left is the real thing: csCore `saved_` (a member without `m_`), csLie `dummy_precision`; in the
tests a few `snake_case` locals (`d_e_d_delta`, `expected_eye`) and `PRECISION`. Elsewhere: csCamera has `snake_case`
functions (`distort_jacobians`, `d_out_d_in`), to rename in LB3.

**Tooling**: clang-tidy's version matters (`misc-include-cleaner` needs 17+, Ubuntu 22.04 ships 14): the CI job and
the local run pin one clang-tidy, the PyPI wheel (`pip install clang-tidy==20.1.0`) is the simplest, no system
package. A Debug Clang build gives the compile database; the run is per file, parallel.

The proposed sets and their mapping to the levels: PLAN-cpp-rules §5.
