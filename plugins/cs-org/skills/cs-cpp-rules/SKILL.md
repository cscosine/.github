---
name: cs-cpp-rules
description: The C++ rules of the cscosine organisation, in levels (none, basic, standard, strict), enforced by csCMake compile profiles, clang-tidy and review. Use when writing, changing or reviewing C++ code in a cscosine repository, when a review must report rule findings, when choosing or raising the level of a project or folder, or when a clang-tidy / compiler finding of the cscmake_checks_* profiles needs explaining.
---

# The cscosine C++ rules

Every C++ project declares a **level**; the level decides which warnings and clang-tidy findings are errors and which
review rules apply. The rules are enforced by the cheapest reliable means: the compiler first, then clang-tidy, then
review. A rule a tool enforces is not repeated as a review finding.

## Find the level

The level is written once, in the build:

- the `cscmake_checks_<level>` profile in `DEFAULT_COMPILE_PROFILES` of the project's `cs_initialize_project`
  (top `CMakeLists.txt`);
- a folder may lower it: `set(CSCMAKE_DEFAULT_COMPILE_PROFILES cscmake_checks_<level>)` before its targets (the
  tests of a library are usually `standard`); one target: `cs_target_use_compile_profiles`.

The code of a file follows the level of its target. No per-rule opt-outs: a level means the same everywhere.

| Level | For | Compiler errors | clang-tidy errors | Review rules |
|---|---|---|---|---|
| `none` | code not to be changed (third-party code built with csCMake, test suites copied from upstream) | none | not run | none |
| `basic` | everything, quick tools and experiments included; the default | E1 | T1 | none required |
| `standard` | applications, the tests of a library | E1, E2 | T1, T2 | S1–S4 |
| `strict` | libraries with a stable API | every warning | every finding | S1–S4, L1–L5 |

Every level from `basic` turns on the same warnings and the same clang-tidy checks; what is left as a warning shows
what the next level asks.

## Compiler part (csCMake profiles, no review)

- **E1 (errors from `basic`)**: every path returns; members initialised in declaration order; no `delete` through a
  base without a virtual destructor; no address of a local returned; no non-literal `printf` format; `override` on
  overriding functions; no shadowed names (members `m_x`, so a constructor parameter `x` does not shadow); no
  unsequenced modification.
- **E2 (errors from `standard`)**: no uninitialised read; no implicit `switch` fallthrough; virtual destructor with
  virtual functions, no hidden virtuals; checked format strings; no undefined macro in `#if`; suspicious expressions
  (cast alignment, duplicated conditions and branches, logical-op, comma).
- **E3 (errors in `strict`)**: no implicit narrowing, sign conversion or float → double promotion; no C-style casts,
  `nullptr` not `0`, no cast dropping `const`; standard C++ only; no exact `==` / `!=` on floating point (write the
  intent: `!(x > 0)`, `std::fpclassify`, a tolerance); nothing unused; tidy declarations; no unreachable code.
- Never errors: the warnings that depend on the optimiser (`-Warray-bounds`, `-Wstringop-overflow`,
  `-Wmaybe-uninitialized`).

## clang-tidy part

The checks: the `.clang-tidy` at the root of the repository (a shared file of cs-project-template, [its source](https://github.com/cscosine/cs-project-template/blob/main/template/.clang-tidy):
change it there, never in one repository); the
errors per level (T1 bugs, T2 likely bugs / costs / ownership / naming, T3 rigour and modern style) and how it runs:
[references/levels.md](references/levels.md). It runs through csCMake's `tidy` target on one configuration, on request
locally (and live in the editor through clangd), always in CI.

**Suppressing a finding**: restructure the code first (a dereference "correct by construction" can usually be written
so the tool sees it). Else `// NOLINT(<check>): <reason>` on the line (S4).

Until a project's build has the `tidy` target, a reviewer checks the naming rules below by hand.

## Review rules

Apply only the rules of the code's level. S = from `standard`, L = from `strict`.

| ID | Rule | Level | Why a tool does not cover it |
|---|---|---|---|
| S1 | Floating-point types are `float32_t` / `float64_t`, never `float` / `double`. Exceptions: the alias definitions, wider-than-double code (`__float128`), type names written into generated text | standard | The aliases are the same types to the compiler |
| S2 | Casts: `static_cast<T>(x)` for a value computed at run time; `T(literal)` for a constant of a scalar type parameter (`S(1)`, `S(1) / S(6)`, not `S(1.0 / 6.0)`, which divides in double); never `T{x}` as a conversion | standard | Functional casts pass `-Wold-style-cast` |
| S3 | RAII: memory and resources are owned by objects (`std::unique_ptr`, containers, a class with a destructor); no owning raw `new` / `delete` | standard | `cppcoreguidelines-owning-memory` sees only part of the ownership |
| S4 | Every `// NOLINT(<check>)` names its check and carries its reason: `// NOLINT(<check>): <why>`. A bare `NOLINT` is a finding | standard | clang-tidy accepts any `NOLINT` |
| L1 | In code templated on a scalar type: `using std::sin; using std::sqrt; …` in the function and unqualified calls (`float` stays `float`; a scalar type with its own overloads finds them); literals as `S(…)`, never a bare `double` | strict | Unqualified `sin(float)` silently calls the C `double` function; E3 sees only part of it |
| L2 | Every public function template generic on the scalar is instantiated by a test over `float32_t` and `float64_t` | strict | A template body is compiled, and warned about, only where it is instantiated |
| L3 | Public headers are self-contained | strict | Already enforced: `cs_target_check_installed_headers` |
| L4 | `[[nodiscard]]` on functions whose result is their only effect (pure computations such as an exponential map or an angle wrap, getters) | strict | `modernize-use-nodiscard` proposes only const member functions |
| L5 | Move constructors and move assignments `noexcept`; member functions, references and pointers `const` where possible | strict | `misc-const-correctness` skips templates |

`float32_t` / `float64_t` are global aliases of `float` / `double` from the organisation's base library
(`core/BasicTypes.hpp`); they stay aliases until the organisation moves to C++23 (`std::float32_t` is a distinct
type). Never `using namespace std` (T3), so the names cannot clash.

## Naming

Enforced by `readability-identifier-naming` (T2: errors from `standard`), except the file names.

| Kind | Style | Example |
|---|---|---|
| namespaces | `camelBack` (`_private` for internals) | `eigenUtils` |
| classes, structs, enums, type aliases, type template parameters | `CamelCase` | `GimbalPolicy`, `Derived` |
| functions, methods, variables, parameters, value template parameters | `camelBack` | `wrapToPi`, `gimbalTolerance` |
| private / protected members | `m_camelBack` | `m_camera` |
| constants: `constexpr` / `static const` at namespace or class scope; enum constants | `kCamelCase` | `kMaxIterations`, `kRollZero` |
| local `const` / `constexpr` variables | `camelBack` | `halfAngle` |
| macros | `UPPER_CASE` with the library prefix | `CS_DEBUG_ASSERT` |
| files | `CamelCase` after the main type or topic; `_impl` for template implementations; tests `Test<Topic>.cpp` | `SO3.hpp`, `SO3_impl.hpp`, `TestSO3.cpp` |

Exceptions: mathematical names of up to 4 characters starting upper case for variables, parameters, public members
and value template parameters (`R`, `J`, `Jl`, `Cxy`, `P`); standard-library-like traits and aliases (`float32_t`,
`is_float32_t`, `pi_v`).

## Writing code

Write to the level of the target from the start: no warning left behind in a `strict` target, the review rules of
the level followed. Before handing over, build (the compiler part) and, where the build has it, run
`cmake --build <build> --target tidy`.

## Reviewing code

1. Read the level of every file the change touches (above).
2. Report only the review rules (S / L) of that level, and naming where no `tidy` target runs yet. Do not report what
   the compiler or clang-tidy enforces in that build: the build reports it.
3. Existing code is brought to its level in a dedicated step: in a review, report only the lines the change touches.
4. Each finding: the rule ID, the place, what to write instead (e.g. "S2, `foo.hpp:42`: `S(1) / S(6)` instead of
   `S(1.0 / 6.0)`").
