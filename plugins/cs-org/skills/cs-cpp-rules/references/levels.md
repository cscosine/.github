# The levels: which clang-tidy findings are errors

The `.clang-tidy` of every repository (a shared file of cs-project-template: [`template/.clang-tidy`](https://github.com/cscosine/cs-project-template/blob/main/template/.clang-tidy)) is the
list of checks every level runs. The level decides which findings are
errors, through clang-tidy's `--warnings-as-errors`, the same rule as the compiler warnings: one set of checks, the
level decides the errors. csCMake's `cscmake_checks_<level>` profiles give clang-tidy these values (its `tidy`
target); a project never writes `WarningsAsErrors` in its `.clang-tidy`.

| Level | `--warnings-as-errors` |
|---|---|
| none | clang-tidy does not run |
| basic | T1 |
| standard | T1, T2 |
| strict | `*` |

**T1**, bugs (errors from `basic`):

```text
clang-analyzer-core.*,clang-analyzer-cplusplus.*,clang-analyzer-deadcode.*,bugprone-use-after-move,bugprone-dangling-handle,bugprone-undefined-memory-manipulation,bugprone-sizeof-expression,bugprone-infinite-loop,bugprone-macro-repeated-side-effects,bugprone-move-forwarding-reference,bugprone-integer-division,bugprone-incorrect-roundings,bugprone-unchecked-optional-access,misc-redundant-expression
```

**T2**, likely bugs, costs, ownership, naming (errors from `standard`):

```text
bugprone-*,performance-*,modernize-use-override,cppcoreguidelines-owning-memory,cppcoreguidelines-no-malloc,readability-identifier-naming
```

**T3**, rigour and modern style (errors in `strict`): every other check of `.clang-tidy`:

```text
modernize-type-traits,modernize-use-nullptr,modernize-use-using,modernize-use-equals-default,modernize-use-equals-delete,modernize-loop-convert,modernize-make-unique,modernize-use-nodiscard,readability-else-after-return,readability-redundant-*,readability-container-size-empty,readability-make-member-function-const,readability-implicit-bool-conversion,google-readability-casting,cppcoreguidelines-pro-type-cstyle-cast,google-build-using-namespace,misc-const-correctness,misc-include-cleaner
```

**Off** (measured as noise on numeric and Eigen code, 2026-11-30): `readability-identifier-length`,
`readability-magic-numbers`, `readability-math-missing-parentheses`, `readability-function-cognitive-complexity`,
`cppcoreguidelines-avoid-magic-numbers`, `cppcoreguidelines-avoid-c-arrays`, `cppcoreguidelines-pro-bounds-*`,
`cppcoreguidelines-macro-usage`, `modernize-use-trailing-return-type`, `modernize-use-auto`,
`modernize-avoid-c-arrays`, `bugprone-easily-swappable-parameters`, `performance-enum-size`,
`modernize-concat-nested-namespaces` (a preference: `namespace a { namespace b {` and `namespace a::b {` are both
allowed); the `hicpp-*` and `cert-*` aliases (each repeats a check above), `fuchsia-*`, `llvm-*`, `altera-*`,
`abseil-*`, the rest of `google-*`.
Braces: clang-format `InsertBraces`, not `readability-braces-around-statements`.

**How it runs**: the csCMake target `tidy` over the compile database of one configuration (default `Paranoid`, where
the most asserts are compiled), with the clang-tidy of the project's `.venv` (one pinned version: the findings
change between versions); on request locally (and in the editor through clangd), always in CI (the quality job, no
option to skip: an error fails the run, the tag build included). Copied third-party code (a test suite taken from
upstream) is at level `none` and outside clang-tidy.
