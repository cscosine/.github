# Plan: C++ rules of the organisation

**Status:** the levels and their compiler part decided (2026-11-29, with the user: §2, §3.1, §4, Q1–Q3, Q6); the
review rules (§3.2, Q4, Q5) still to discuss. Next: C2 (csCMake 1.2.0), then the standard's text, the template, and
each project's adoption.

## 0. Why

- **Most code compiles without warnings.** `cscmake_default`, the default profile of `cs_initialize_project`, has
  only MSVC options (`/MP`, `/Zc:__cplusplus`). A target that does not opt in builds with the compiler's defaults:
  - GCC 11, no flags: misordered member initialisers, unused variables and uninitialised reads all pass silently.
  - Clang 14, no flags: only one uninitialised read is reported.
  - The same file with `-Wall`: GCC 3 × `-Wreorder`, `-Wuninitialized`, `-Wunused-variable`; Clang the same set.
  - Measured 2026-11-27 with a 3-line file. Today only a few targets opt in (`cscmake_warnings` /
    `cscmake_strict_warnings`), mostly the installed-header checks.
- **Some rules can't be checked by any compiler.** Two arose in a library's accuracy work (PLAN-libraries, LB2 / L0):
  - `S(1)` against `static_cast<S>(x)` in code templated on a scalar type.
  - The fixed-width `float32_t` / `float64_t` instead of `float` / `double`.

  These are aliases or cast spellings: the compiler sees the same thing. Only a reviewer, a person or an agent, can
  check them.
- **Not every project needs the same rigour.** A quick experimental app shouldn't carry the rules of a released
  library. But even the quick one should get the checks that catch real bugs for free (initialisation order,
  unused and uninitialised variables, a missing return).

The goal: **one C++ standard for the organisation.** It is written once, enforced by the compiler wherever a flag
exists and by review everywhere else. It has levels, and each project declares the one it follows.

## 1. Principles (proposed)

- **P1. The standard names no project.** The rules, the levels and the review procedure are generic. A project
  declares its level; the standard never lists who follows what. The same rule as csCMake and csorchestrator,
  which never contain the names of cscosine projects.
- **P2. A rule is enforced by the cheapest reliable means.**
  - First choice, a compiler flag in a csCMake profile: every build checks it, in CI too.
  - Then clang-tidy (later, §5).
  - Last, review by a person or an agent against the written rule.

  Every rule says how it is enforced. A rule that a flag covers is not repeated as a review item.
- **P3. Levels, not per-rule switches.** Three levels, each one including the one below. A project picks one; a
  folder of it (tests, tools, a generator) may pick a lower one. No per-rule opt-outs, so a project's level means the
  same everywhere.
- **P4. One declaration, read by both enforcers.** The level is written once, in the project's build, and csCMake
  applies the matching profiles. An agent reviewing the code reads the same declaration, so the two can't drift
  (§4).
- **P5. Existing code is brought to its level in a dedicated step**, as LB2 / L0 did for csLie's warnings. Until
  then a review reports only the lines a change touches.

## 2. The levels

csCMake compile profiles. `none` has no checks: it declares that the code is not to be changed. From `basic` up,
**every level turns on the same full set of warnings; a level decides which of them are errors.** The warnings left at a level are what it takes to move to the next one.

| Level | Profile | For | Errors (§3.1) | Warnings | Review |
|---|---|---|---|---|---|
| none | `cscmake_checks_none` | code that is not to be changed (a third-party library built with csCMake) | | | none |
| basic | `cscmake_checks_basic` | everything, experimental apps and quick tools included; the default | E1 | E2, E3 | none required |
| standard | `cscmake_checks_standard` | applications, the tests of a library | E1, E2 | E3 | the S-rules (§3.2) |
| strict | `cscmake_checks_strict` | libraries with a stable API | every warning (E1–E3) | | the S- and L-rules (§3.2) |

Decided (2026-11-29):
- **Q1. `basic` is the default** of `cs_initialize_project` (`DEFAULT_COMPILE_PROFILES cscmake_checks_basic`): every
  project gets it with csCMake 1.2.0. No measurement first (C0 dropped): the projects
  were written without these checks and are reworked as needed, csCore and csLie first. A project names one level and
  nothing else: every level has the MSVC basics (`/MP`, `/Zc:__cplusplus`), `cscmake_default` is removed.
- **Q2. The errors of `basic` (E1)**: always a bug, or a time sink, and never in the way of quick coding: commenting
  code out must not break the build, so unused and uninitialised variables are only warnings there (uninitialised:
  an error from `standard`; unused: from `strict`).
- **Q3. No csCMake switch for warnings as errors.** To list every warning at once, the build keeps going after a
  failing file (`cmake --build ... -- -k 0` with Ninja); csorchestrator can offer it as an option of its CMake build
  step (later a checkbox of its GUI).
- **Never errors, at any level**: the warnings that depend on the optimiser (`-Warray-bounds`, `-Wstringop-overflow`,
  `-Wmaybe-uninitialized`): false positives in header code inlined at `-O2` (Eigen). `-Wnull-dereference` is not used
  at all (the same false positives, an error under strict warnings in csLie: csCMake 1.1.1), nor `-Wuseless-cast`
  (fires on `static_cast<S>` with `S = double`, bad for generic scalar code).
- **The old profiles go**: `cscmake_warnings`, `cscmake_strict_warnings`, `cscmake_warnings_as_errors` are removed in
  csCMake 1.2.0 (a minor: only csCore and csLie use them, and move with it).

## 3. The rules (draft catalogue)

Each rule: an ID, the level it starts at, how it is enforced, the reason, a good and a bad example, its exceptions.
The full text goes into the standard (§4). This table is the list to discuss.

### 3.1 Compiler-enforced

Every level turns on all the warnings below (`-Wall -Wextra -Wpedantic` and the flags listed; MSVC `/W4
/permissive-` and the `/w1…` listed). The sets say from which level a warning is an error. A set's rows are its named
checks; what a compiler cannot turn into an error one by one (MSVC `/W4`) is in E3 (`-Werror` / `/WX`).

**E1, errors from `basic`**: bugs and time sinks.

| ID | Rule | GCC / Clang | MSVC |
|---|---|---|---|
| E1.1 | Every path of a non-void function returns | `-Werror=return-type` | `/we4715` |
| E1.2 | Members initialised in declaration order | `-Werror=reorder` | `/we5038` |
| E1.3 | No `delete` through a base without a virtual destructor | `-Werror=delete-non-virtual-dtor` | none |
| E1.4 | No address of a local returned | GCC `-Werror=return-local-addr`, Clang `-Werror=return-stack-address` | `/we4172` |
| E1.5 | No non-literal `printf` format | `-Werror=format-security` | none |
| E1.6 | Overriding functions say `override` (or `final`) | `-Werror=suggest-override` (C++) | none |
| E1.7 | No shadowed names (GCC: also a constructor parameter named like a member, so members `m_x` / `x_`) | `-Werror=shadow` | `/we4456 /we4457 /we4458 /we4459` |
| E1.8 | No unsequenced modification (`i = i++`) | GCC `-Werror=sequence-point`, Clang `-Werror=unsequenced` | none |

**E2, errors from `standard`**: likely bugs, each one named. Not `-Werror=all -Werror=extra` with
`-Wno-error=unused`: a `-Wno-error=` of `standard` would also apply to a target having `strict` too (a folder at
`standard`, one target raised), and GCC and Clang disagree on a group after `-Werror` (measured 2026-11-29). The
only `-Wno-error=` is GCC's `maybe-uninitialized`, which `-Werror=uninitialized` makes an error and which is a warning
in every level.

| ID | Rule | GCC / Clang | MSVC |
|---|---|---|---|
| E2.1 | No read of an uninitialised variable | `-Werror=uninitialized` (GCC `maybe-uninitialized` stays a warning) | `/we4700 /we4701` |
| E2.2 | No implicit fallthrough in `switch` | `-Werror=implicit-fallthrough` | none |
| E2.3 | Virtual functions need a virtual destructor; no hidden virtual functions | `-Werror=non-virtual-dtor -Werror=overloaded-virtual` | `/we4265 /we4263 /we4264` |
| E2.4 | Format strings checked | `-Werror=format -Werror=format-nonliteral` | none |
| E2.5 | No undefined macro in `#if` | `-Werror=undef` | none |
| E2.6 | Suspicious expressions | `-Werror=cast-align`; GCC `-Werror=logical-op -Werror=duplicated-cond -Werror=duplicated-branches`; Clang `-Werror=comma` | `/we4062 /we4296 /we4905 /we4906 /we4928 /we4640 /we4287 /we4289 /we4545 /we4546 /we4547 /we4549 /we4555 /we4619` |

**E3, errors in `strict`**: rigour; `-Werror` / `/WX`, every warning but the optimiser-dependent ones. clang-cl:
the MSVC warning level, and `/WX` in `strict` (no E1 / E2 errors).

| ID | Rule | GCC / Clang | MSVC |
|---|---|---|---|
| E3.1 | No implicit narrowing, sign conversion, float → double promotion | `-Wconversion -Wsign-conversion -Wdouble-promotion` | `/w14242 /w14254 /w14826` |
| E3.2 | No C-style casts; `nullptr`, not `0`; no cast dropping `const` | `-Wold-style-cast -Wzero-as-null-pointer-constant -Wcast-qual` | none |
| E3.3 | Standard C++ only | `-Wpedantic` | `/permissive-` |
| E3.4 | No exact `==` / `!=` on floating point; write the intent (`!(x > 0)`, `std::fpclassify`, a tolerance) | `-Wfloat-equal` | none |
| E3.5 | No unused variables, parameters, functions | `-Wunused` | `/W4` (C4100, C4189) |
| E3.6 | Tidy declarations: no stray `;`, no redundant or missing declarations | `-Wextra-semi -Wredundant-decls -Wmissing-declarations`; Clang `-Wextra-semi-stmt` | none |
| E3.7 | No unreachable code; `NULL` sentinels | Clang `-Wunreachable-code`; GCC `-Wstrict-null-sentinel` | none |

### 3.2 Review-enforced (S = standard, L = strict)

| ID | Rule | Level | Why no flag |
|---|---|---|---|
| S1 | Floating-point types are `float32_t` / `float64_t`, never `float` / `double`. Exceptions: the alias definitions, wider-than-double code (`__float128`), type names written into generated text | standard | Aliases: the compiler sees the same type |
| S2 | Casts: `static_cast<T>(x)` for a value computed at run time; `T(literal)` for a constant of a scalar type parameter (`S(1)`, `S(1) / S(6)`, not `S(1.0 / 6.0)`, which divides in double); never `T{x}` as a conversion | standard | Functional casts pass `-Wold-style-cast` |
| L1 | In code templated on a scalar type: `using std::sin; using std::sqrt; …` in the function and unqualified calls (`float` stays `float`; a scalar type with its own overloads finds them); literals as `S(…)`, never a bare `double` | strict | Unqualified `sin(float)` silently calls the C `double` function; a warning (E3.1) sees only part of it |
| L2 | Every public function template is instantiated by a test over `float32_t` and `float64_t` (where it is generic on the scalar) | strict | A template body is compiled, and warned about, only where it is instantiated |
| L3 | Public headers are self-contained | strict | Enforced already: `cs_target_check_installed_headers` |

To discuss:
- **Q4. Candidates for more S- / L-rules.** Owning raw `new` / `delete` (RAII), `[[nodiscard]]` on pure functions
  (PLAN-libraries §3.1 B5), `const` correctness, `noexcept` on moves, include order (clang-format already sorts),
  naming. Proposal: start with S1, S2, L1–L3 and add a rule only when a review finds the same problem twice.
- **Q5. Where `float32_t` / `float64_t` come from.**
  - Today: a base library defines them as aliases of `float` / `double`.
  - In C++23, `std::float32_t` / `std::float64_t` (`<stdfloat>`) are *distinct* types, not aliases. The names
    would collide in meaning, and in name under `using namespace std`.
  - Options:
    - Keep the aliases, and plan the switch when the ecosystem moves to C++23.
    - Rename them now.

  This affects S1's text.

## 4. Where it lives (proposed)

- **The standard's text: a skill in the organisation's plugin** (`cs-org`, `skills/cs-cpp-rules/SKILL.md`). Rules
  with IDs, levels, examples, exceptions, and the review procedure: read the project's level, check only the S- /
  L-rules of that level, report each finding with its rule ID. It is used both when writing C++ code and when
  reviewing it. It names no project (P1).
- **The compiler part: csCMake.** One profile per level, `cscmake_checks_basic`, `cscmake_checks_standard`,
  `cscmake_checks_strict` (§2), chosen with the existing mechanism, no new command: `DEFAULT_COMPILE_PROFILES` of
  `cs_initialize_project`, lowered for a folder with `set(CSCMAKE_DEFAULT_COMPILE_PROFILES ...)` before its targets (as
  csLie's tests do), or `cs_target_use_compile_profiles` for one target.
- **The declaration: one place (P4).** The `cscmake_checks_*` profile in `DEFAULT_COMPILE_PROFILES` of the
  project's `cs_initialize_project` and in any folder's `CSCMAKE_DEFAULT_COMPILE_PROFILES`. The agent reads the level
  there. The template's rules file (`.claude/cscosine-rules.md`, every repository) gets one line: "C++ code follows
  cs-cpp-rules at the level of the `cscmake_checks_*` profile of `cs_initialize_project` (a folder may lower it with
  `CSCMAKE_DEFAULT_COMPILE_PROFILES`)". `/code-review` then sees the rule through `CLAUDE.md` in every repository.
- **Q6, decided (2026-11-29): the CMake declaration** (enforced by the build, covers folders), no copier answer.

## 5. clang-tidy

PLAN-libraries §3.1 B6 (the `.clang-tidy` in the template, a `Tidy` configuration, one CI job in an outer repository)
moves here. Some checks would turn review rules into tool rules:
- `cppcoreguidelines-pro-type-cstyle-cast` / `google-readability-casting` for part of S2.
- `modernize-use-override` to add the `override` of E1.6 to existing code.
- `cppcoreguidelines-owning-memory` for RAII.

S1 has no check (a custom one is not worth it). Not before the levels are in place.

## 6. Steps

| # | Step | Content | Status |
|---|---|---|---|
| C0 | Measure | Dropped (2026-11-29): the projects are reworked as needed, no measurement first | dropped |
| C1 | Decide | Q1–Q6, the rule catalogue (§3), the profile names; this plan updated | done 2026-11-29 for §2, §3.1, Q1–Q3, Q6; open: §3.2, Q4, Q5 |
| C2 | csCMake | `cscmake_checks_basic` / `_standard` / `_strict` (§2, §3.1), `basic` in the default of `cs_initialize_project`, the old warning profiles removed; docs (compile-profiles guide, the `cscmake-usage` skill); v1.2.0 with position independent code and the `-Wnull-dereference` drop; a release candidate | todo |
| C2b | csorchestrator | An option of the CMake build step: keep going after a failing file (Ninja `-k 0`), to list every warning (Q3) | todo |
| C3 | The standard | `cs-org` skill `cs-cpp-rules`: the rules of §3 as decided, the levels, the review procedure | todo |
| C4 | Template | The line in `.claude/cscosine-rules.md` (§4); a template release; `copier update` everywhere | todo |
| C5 | Pilot | A library already clean under strict warnings declares `strict` (its project-specific rule text in `AGENTS.md` replaced by the level); an agent reviews a real diff with the skill; the skill corrected | todo |
| C6 | Adoption | Each project declares its level and is brought to it in its own step (libraries: in their PLAN-libraries LB step; applications: their own plan or TODO). csCore and csLie first; every project gets `basic` with C2's release | todo |
| C7 | clang-tidy | §5, after C6 | todo |

Order: C2 (C2b any time) → C3 → C4 → C5 → C6; C1's open questions (§3.2, Q4, Q5) before C3.
