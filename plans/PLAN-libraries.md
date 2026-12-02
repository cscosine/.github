# Plan: the first-party libraries: review, documentation, agent instructions

**Status:** in progress (written 2026-11-22; independent of csorchestrator's rewrite): LB2 csLie done but L6b (csLie
0.2.0, 2026-11-30); LB1 csCore and LB3 csCamera in progress; LB4 csVis: V-0 released (csfoundation v0.4.0, 2026-12-02),
next V-1. Libraries: csCore,
csLie, csCamera, csVisOpenGL (built by csfoundation), csNelson, csBlockMatrix (built by csoptimization).

## 0. Why

Each library has a design review in its repository, with the changes it proposes:

| Library | Review | Main proposals |
|---|---|---|
| csCore | `docs/evolution-assessment.md` | slim and / or rename; keep `assert` (the most valuable part); the alias components (`format`, `language`, `namedType`, …) reconsidered |
| csLie | `docs/evolution-assessment.md` | accuracy and edge cases first, then scope / representation, then speed |
| csCamera | `docs/evolution-assessment.md` | verified defects; the camera models to support; a target design (parameter vector + pure kernels, as csLie) |
| csVisOpenGL | `docs/evolution-assessment.md` | simplicity for robotics / SLAM, cameras and interaction, 2D use (csImgTracker) |
| csNelson | `ASSESSMENT.md` | bugs found, a measured baseline, then the CPU core reworked |
| csBlockMatrix | `ASSESSMENT.md` | issues found, compile-time periodic block patterns |

Their documentation is thin (READMEs of 14–38 lines) and agents get their usage from the index skills
`csfoundation-libs` / `csoptimization-libs` (plugins `csfoundation`, `csoptimization`, PLAN-cscosine-org S4), which
say which library for what, the CMake packages and how a project gets them, not how to use each API in detail.

## 1. Decisions

- **D1. Detailed instructions are the library's documentation**, in the library's repository next to the code: a
  README that describes the components and their use, a `docs/` guide where the library is large enough, the
  reference in the headers. People and agents read the same text.
- **D2. One plugin per distribution, not per library.** The index skill of `csfoundation` / `csoptimization` stays
  short and links to each library's documentation (GitHub URLs on `main`). A plugin is one folder of one repository:
  per-library plugins would add six marketplace entries and six switches per repository for no gain.
- **D3. A library-specific skill only on evidence**: when agents repeatedly get something wrong that the documentation
  cannot fix (PLAN-cscosine-org §5.4); then a skill in the distribution's plugin (`agent-plugin/skills/<library>-…`).
- **D4. Documentation with the review, not before**: written for the API the review settles, in the same PRs as the
  changes; the rule of the distributions' `AGENTS.md` (an API change updates the skill in the same PR) extends to
  the library's documentation.
- **To decide at LB1**: the documentation format, the same for every library: Markdown in `docs/` (read on GitHub)
  or a Sphinx site as csCMake's (published on Pages); the reference from the headers (Doxygen or none). Proposal
  and pilot (csLie): [PLAN-cpp-quality.md](PLAN-cpp-quality.md) §1.1.

## 2. Steps

The order follows the dependencies (csCore is used by every other library) and the use (csImgTracker, csSkiTracker).
Each step: re-read the review, decide with the user what to do now, make the changes (tests first where the review
found defects), write the documentation (D1), update the index skill (D2), release through the distribution (the
library's own semver tag, the distribution's release, `stable`).

| # | Step | Content | Status |
|---|---|---|---|
| LB1 | csCore | the review's choice (slim / rename), the documentation format (above), README / guide | in progress: the review's §7 fixes done, csCore 0.1.2 released (tag `v0.1.2` with csfoundation v0.2.0, 2026-11-30): `angleDistance` as `wrapToPi(target − reference)` (was up to 7.5e7 ε at d = 1e-8, double: cancellation), `wrapToPi` exact for \|x\| < π, `degToRad` / `radToDeg` one rounded constant, `math` header-only, `pi_v<T>` for every floating-point T (csLie uses it, its `Constants<S>::pi` removed: csLie `72c87d5`); `nearestRotationMatrix2D` / `3D` (Frobenius-nearest rotation: closed form in 2D, SVD in 3D; input finite with det > 0); the rotation / isometry checks read their input once, reject a non-finite translation, right messages; instantiation checks under strict warnings; the assert macros name their level. Checked at L7: the CI on MSVC / AppleClang (`long double` = `double` on MSVC), csoptimization at its next build (`csCore::math` is now `INTERFACE`, was `STATIC`). Open: tests of the assert generator (single / multi config, option overrides); the slim / rename decision (review §4) and the alias components (format, language, namedType; tl-optional → `std::optional`, TODO-org.md);  the documentation format (§1); the README (components, assert levels, Paranoid) |
| LB2 | csLie | accuracy and edge cases, then the representation; guide (conventions: exp / log, Jacobians, tangent spaces) | L0–L7 done: csLie 0.2.0 released with csfoundation v0.2.0 (2026-11-30); open: L6b, the guide (PLAN-cpp-quality Q4) (§3) |
| LB3 | csCamera | the defects, the models, the target design (shared with LB2); guide (models, projection conventions) | in progress: csCamera 0.1.2 (csfoundation v0.2.0, 2026-11-30): the point Jacobian of `distort_jacobians` (the r⁴ / r⁶ terms), the pinhole camera's `epsilon()` 0, finite-difference Jacobian tests, `CHANGELOG.md`; open: round-trip tests, validity flags, the `snake_case` names (PLAN-cpp-rules §5.2), the rest of the review |
| LB4 | csVisOpenGL | the architecture changes the applications need; macOS: a 4.1 core profile, lines 1 px wide and points not smoothed (`glLineWidth` > 1 and `GL_POINT_SMOOTH` do not exist in a core profile) until the core profile everywhere with lines and points expanded in the shaders (phase 2 of its review); guide (a `Frame`, visualizers, renderers, painters, the sample) | in progress: decided 2026-12-01 (renamed csVis, Qt one host, OpenGL 3.3 core, phases V-0–V-7, §4); V-0 done (csVisOpenGL v0.3.0 in csfoundation v0.4.0, 2026-12-02); next V-1 |
| LB5 | csBlockMatrix | the issues; OpenMP on macOS (with LB6); guide (dimension descriptors, layouts) | todo |
| LB6 | csNelson | the bugs and the baseline first; OpenMP on macOS: built serial today (Apple Clang has no OpenMP runtime, no Homebrew): libomp as a package of third_party_base_libs, a thread pool given by the caller, or no OpenMP at all (measure first: `OMP_NUM_THREADS=1` against the default on Linux); guide (sections, edges, solvers, a worked problem) | todo |
| LB7 | Index skills | `csfoundation-libs`, `csoptimization-libs` rewritten as indexes linking the guides; library skills only per D3 | todo |

LB7 can follow each library step by step instead of waiting for all of them.

## 3. LB2, csLie: the steps

Done on the branch `feature/cslie-accuracy` (csLie, csfoundation, csCore), merged into `main` at L7 and deleted
(2026-11-30). Work in the local csfoundation workspace: `_csw/csLie`, built by a local run of
`csfoundation_project.py`; rebuild and test with `cmake --build _csw/build/<config dir>/csLie --config
<Release|Paranoid|...>` and `ctest`.

Decisions (2026-11-22, with the user):

- **Accuracy first, on the current matrix API.** Quaternion storage and strong types (`SO3<S>`, …) come together in
  phase 2 of the review, measured first (compose, act on points, exp, log): one API break, not two. The fixes are
  built on one internal kernel of half-angle / Jacobian coefficients with per-precision Taylor cut-offs, so a
  quaternion layer reuses them.
- **Formulas taken from the other libraries, read, not built.** Excerpts of GTSAM, Sophus, manif and symforce, with
  their licenses and source commits: `workspace/csLie/_reference_impl/` (local only, in csLie's
  `.git/info/exclude`; delete it, and that line, when LB2 ends).
- **Accuracy tests against exact results.** `csLie/tests/reference/`: `QuadReference.hpp` (`__float128`),
  `generateReferenceData.cpp` (built where `__float128` and libquadmath exist: GCC on x86-64 Linux) and its output `ReferenceData.hpp` (hexadecimal literals,
  so the tests run on every platform). Tolerances in ε of each precision; the inputs cover 0, tiny angles, 1°, the
  formula switches, π − 10⁻ᵏ and exactly π.
- **Strict warnings on every csLie target** (`cscmake_strict_warnings`, csCMake as it is). The installed-header check
  alone does not see template bodies; the tests instantiate every public function in `float32_t` and `float64_t`.
  The same line for each library in its own LB step. An explicit instantiation file only in phase 1, when other
  scalar types (Jet, SIMD batch, CUDA) come. clang-tidy (`cscmake_clang_tidy`, no `.clang-tidy` yet): an
  organisation decision, later (TODO-org).

| # | Step | Content | Status |
|---|---|---|---|
| L0 | Build rules | `DEFAULT_COMPILE_PROFILES` with `cscmake_strict_warnings` in csLie's `cs_initialize_project`; fix the 77 warnings it reveals (22 in the library: double literals and unqualified `sin` / `cos` that make float compute in double, the review's finding 3; the rest in the tests); `so3Log`'s `n == 0` as `!(n > 0)` (`-Wfloat-equal`); the reference generator under the strict flags too (`__extension__` on `__float128` for `-Wpedantic`, its 5 exact float comparisons for `-Wfloat-equal`); csLie `AGENTS.md`: every public function has a test over `float32_t, float64_t` | done (2026-11-27): `1f1bf47` on `feature/cslie-accuracy`, pushed: GCC and Clang 0 warnings, Release and Paranoid, ctest green. `__extension__` not needed (GCC 11 accepts `__float128` under `-Wpedantic`); the generator had 3 exact float comparisons, not 5 |
| L1 | `so3Log` | Shepperd's method + `θ = 2·atan2(‖v‖, w)` (GTSAM); accuracy test | done (2026-11-27): `0d4853e` on `feature/cslie-accuracy`, CI green (csfoundation `feature/cslie-accuracy`); ≤ 1.13 ε (was NaN at π, ±inf at π − 1e-8 in float, 1229 ε at 1° in float). Also the reference check (moved here from L0): the generator built where `__float128` and libquadmath exist (`check_cxx_source_compiles`; GCC on x86-64 Linux, skipped elsewhere, Clang does not find `quadmath.h`), not installed; the CTest `csLie reference data up to date` fails when the committed `ReferenceData.hpp` is not its output; the target `csLieRegenerateReferenceData` rewrites it (`tests/reference/ReferenceData.cmake`, modes CHECK / WRITE); π as `4·atanq(1)` (`M_PIq`'s `Q` literal is rejected by `-std=c++17`). Re-check under L0 |
| L2 | `so3Exp` | the shared half-angle kernel: `h = sin(θ/2)/(θ/2)`, `c = cos(θ/2)`, `A = h·c`, `B = h²/2`; `using std::` | done (2026-11-27): `aae7b24` on `feature/cslie-accuracy`, pushed: `_private::so3ExpCoeffs` (no series, no switch), used by `so3Exp`; tests against the quad reference: the coefficients ≤ 1 ε at every angle (B was up to 100 % off for ε < θ < 0.3: 4e15 ε at 1e-8), `so3Exp` ≤ 3.5 ε up to θ = 10 (was ≤ 3.05 ε: R hid B's error, multiplied by θ²), tolerance 4 ε |
| L3 | `so3J`, `so3Jinv` | `C = (θ − sin θ)/θ³` and `D = (1 − A/(2B))/θ²` with per-precision Taylor below the cut-off (GTSAM `DexpFunctor`) | done, unstaged for review (2026-11-27): `_private::so3JCoeffs` (A, B, C, D, K = 1 − Dθ²) from the half angle x = θ/2 with no cancellation, `C(θ) = (C(x) + A(x)·B(x))/4`, `D(θ) = (B(x) − C(x))/(4·A(x))`, `K = cos x / A(x)`; the only series is C(x) at x ≤ 2, its number of terms from the precision at compile time (7 float, 11 double); `J = A·I + B·W + C·ωωᵀ`, `J⁻¹ = K·I − W/2 + D·ωωᵀ` (no division by θ, no switch). Against the quad reference: J ≤ 1.5 ε, J⁻¹ ≤ 1.4 ε divided by its condition number θ/\|2π − θ\| (singular at 2π), the coefficients ≤ 1.9 ε (D 3.15 ε at θ = 10: B(x) − C(x) cancels beyond 2π); was 2.3e7 ε (J, double, 1e-8) and 3.2e7 ε (J⁻¹, double, π − 1e-8). GTSAM's formulas (upstream `9385942`, rewritten in a scratch program, θ ≤ π): J ≤ 1.5 ε, J⁻¹ 2.2e6 ε at π − 1e-4 in double (its linear expansion near π), wrong for θ > π (all of it taken as near π) |
| L4 | `se3Exp`, `se3Log` | `t = Jl(ω)·ρ`, `ρ = Jl⁻¹(ω)·t` on the shared kernel (the ~1e-11 small-angle error) | done (2026-11-27): `1ab1ab3`: `se3Exp`: R and `t = A ρ + B ω×ρ + C ω(ω·ρ)` from `jCoeffs` (the Taylor branch at θ < ε and `1 − cos` gone; `_private::so3ExpFromCoeffs` shared with `so3Exp`); `se3Log`: `ρ = K t − ω×t/2 + D ω(ω·t)`; inputs read once (also `se3Adjoint`, `se3PointJacobianRight`). Against the quad reference (new data/SE3.hpp, to θ = 10, translations to 100; the log to π − 1e-4, the SO3 log test covers π): exp ≤ 3 ε, log ≤ 1.5 ε (was 1.8e7 ε, exp, double, θ = 1e-8; 336 ε float; the log was ≤ 5 ε) |
| L5 | SO2 / SE2 | `se2Exp` without `1 − cos θ`; `se2Log` (missing): `a = (θ/2)·cot(θ/2)`, `b = θ/2` | done, unstaged for review (2026-11-27): the shared kernel in `csLie/Coefficients_impl.hpp` (`_private::expCoeffs`, `jCoeffs`, neutral names: SO3, SE2, later SE3); `se2Exp`: `t = [A, −Bθ; Bθ, A]·ρ` (no switch at ε); `se2Log` (new): `θ = so2Log(R)`, `ρ = [K, θ/2; −θ/2, K]·t`; `using std::` in SO2. Against the quad reference (new data/SE2.hpp, both signs, to θ = 10, translations to 100): exp ≤ 1.07 ε, log ≤ 0.8 ε (was 2.3e7 ε, double, θ = 1e-8; 419 ε, float, 1e-4) |
| L5b | Conversions | **SE2:** `xyYToSe2` / `se2ToxyY` renamed `xyYawToSe2` / `se2ToXyYaw` (no users outside csLie), overloads `(x, y, yawRad)` and `(xy, yawRad)`, yaw in radians in (−π, π], documented as *not* the se2 tangent (`se2Exp` follows an arc). **SO3, `rpyToSo3` / `so3ToRPY`:** the docs fixed (`rotY(roll)` → `rotX(roll)`; `so3ToRPYPair` is named but does not exist); pitch as `atan2(−R₂₀, √(R₀₀² + R₁₀²))`, not `asin` (inaccurate near ±π/2); at gimbal lock (pitch = ±π/2) only yaw ∓ roll is determined: a checked variant returning an empty optional within a tolerance, and variants that put the free angle in yaw (roll = 0) or in roll (yaw = 0, today's behaviour); the checked variant its own function, `so3ToRpyChecked(R) -> Optional<Vector3>` (the name says it can fail); the fix-ups one function with the policy as an enum template parameter, `so3ToRpy<GimbalPolicy::kRollZero>(R) -> Vector3` (`kRollZero`: the free angle in yaw, the default; `kYawZero`: in roll), the same signature for every policy (a run-time overload with the same enum only when a user needs it); the two share the core (pitch by `atan2`, the tolerance test); the gimbal tolerance a parameter (default about √ε); quad-reference tests including near and at the gimbal lock | done (2026-11-27): `94775d0`: `xyYawToSe2` (vector, `(xy, yawRad)`, `(x, y, yawRad)`), `se2ToXyYaw`; `so3ToRpy<GimbalPolicy::kRollZero / kYawZero>(R, tol = ε)` and `so3ToRpyChecked(R, tol = √ε) -> std::optional` (std, not csCore's optional, to be dropped), `rpyCheckedGimbalTolerance<S>()`; pitch by `atan2`, one angle direct and the other from R with it removed (Day 2014): the round trip ≤ 1 ε at every pitch, gimbal lock included (was 4.5e7 ε at π/2 − 1e-8, double; 839 ε, float). Two tolerances: forcing an angle to 0 drops terms of size cos(pitch), so the fix-up policies force it only below ε; the checked variant is empty below √ε (roll, yaw alone at half their digits) |
| N | Names | One naming pass before L6 / L4, so the new code is written with the final names (csSkiTracker, the only user: 5 uses, on its `feature/cslie-accuracy`, released with csfoundation). Functions: `so3J` / `so3Jinv` → `so3LeftJacobian` / `so3LeftJacobianInverse`; `so3ToRpy` / `so3ToRpyChecked` / `rpyToSo3` → `so3ToRollPitchYaw` / `so3ToRollPitchYawChecked` / `rollPitchYawToSo3` (no acronym to capitalize); `skewSymm` → `hat` (and `vee`); `s2oplus` → `s2Oplus` (g2o's word; S2 is not a group: one ⊕, a chart at v through the frame `s2Frame(v)`, no left / right), `s2_d_oplus_d_delta_0` → `s2OplusJacobianAtZero`, `s2toZAlignedSO3` → `s2Frame`; `se3JacobianLeftZeroPerturbationPointTransformation` → `se3PointJacobianLeft`; `normalize3dVectorWithJacobians` / `UnitVector3dWithJacobians {vo, d_vo_d_v}` → `normalizeWithJacobian` / `NormalizedWithJacobian {unit, jacobian}`. Types: `*Alg` → `*Tangent`, `SE3Adj` → `SE3Adjoint`, `SO3J` / `SO3Jinv` / `s2oplusJac` dropped (plain Eigen matrices). Both sides where the groups have them: `so3RightJacobian` (= `Jlᵀ`), `so3RightJacobianInverse`, `se3PointJacobianRight(T, p)`, `so3OplusLeft / Right`, `se3OplusLeft / Right`; a test relating each pair. The SE3 6×6 jacobians in L4 / L6b. Named types (NamedType) for jacobians and tangents: dropped (2026-11-27, with the user): csLie only produces them, `.get()` everywhere for no check | done (2026-11-27): `97d3b17`: the renames in csLie, its tests and the instantiation check; `vee`, `so3RightJacobian(Inverse)`, `so3OplusLeft / Right`, `se3PointJacobianRight(rot, p)`, `se3OplusLeft / Right` added, tested against their definitions (central differences) and their pairs (`Jr = Jlᵀ`, `Jr = Jl·Ad(T)` for the point jacobians). At the release (L7), with the new csfoundation: csSkiTracker `SE3Algd` → `SE3Tangentd` (PoseNode.h, there `se3OplusLeft`), `se3JacobianLeftZeroPerturbationPointTransformation` → `se3PointJacobianLeft` (Camera3dPointReprojectionError.cpp); csfoundation's `csfoundation-libs` skill (`SO3Alg` / `SE3Alg` → `SO3Tangent` / `SE3Tangent`) |
| L6 | S2 | `s2Frame(v)` without trig (`y/r`, `z/r`), two charts (the basis from the coordinate of v smallest in magnitude: well conditioned everywhere, the frame jumps between charts); `s2Exp` on the half-angle kernel (no series, no threshold); `s2OplusInverse(v, w)` (new): the δ in the basis of `s2Frame(v)` with `s2Oplus(v, δ) = w`, angle `atan2(‖v×w‖, v·w)`; at w = −v a documented direction (|δ| = π, every direction is exact), the direction jumps near it (the cut locus), no optional. Rule (2026-11-27, with the user): no minus / ominus; the groups give exp, log, ⊕ per side and the jacobians, a difference is written by the user (`log(a⁻¹ b)`, `log(b a⁻¹)`: the frame visible); only S2, not a group, has the inverse of its ⊕ at a point | done (2026-11-27): `4ebeb24`: two charts exactly (pivot e_x while v_x² ≤ ½, the frame of before; e_z near ±x): one switch, \|a×v\| ≥ 1/√2; `s2OplusInverse` with the tangent part from w − v (exact near v). Against the quad reference (new data/S2.hpp): exp ≤ 2.1 ε, frame ≤ 0.5 ε, oplus ≤ 2 ε, inverse ≤ 1.5 ε relative (times its conditioning θ/sin θ), round trip ≤ 2.8 ε, w = −v gives (π, 0). Found on the way: an Eigen expression input (`Random()`) read twice gives new values (NaN in `s2Exp` from a negative "square"): `s2Exp`, `s2Oplus`, `s2OplusInverse`, `so3Exp`, `so3Log`, `so3ToRollPitchYaw` read their inputs once; a test with `Random()` inputs. Rule for review: a function reading an input coefficient more than once evaluates it first |
| L6b | Shared evaluation | One evaluation at ω (as GTSAM's `DexpFunctor`): θ and the half-angle trigonometry computed once, then `exp()`, `Jl()`, `Jr()` (= `Jl(−ω)` = `Jlᵀ`), `Jl⁻¹()`, `applyJl(v)` without building the matrix; the log returns the same kind of object from its quaternion (cos(θ/2), sin(θ/2)·axis), so J⁻¹ after a log costs about one trig call instead of three. The free functions stay, as one-line wrappers. SO3 first, SE3 on top. With a benchmark (the free functions against the evaluation object; is the sharing worth it?) and csNelson's needs; may move to phase 2 (the full Jacobian API) | todo (2026-11-27, with the user: after L6, before the release) |
| L7 | Release | csfoundation branch → CI; merge (csLie, then csfoundation; csCore is already on `main`); csLie 0.2.0 (breaking: the names of N; v0.1.1 is already released) with csfoundation's next release, its `CHANGELOG.md` (new, with what to change); csSkiTracker and the csfoundation skill (see N); the review document updated (§2.3 findings fixed) | done (2026-11-30): csLie `v0.2.0`, csfoundation `v0.2.0` (the csCMake 1.2.0 round), csSkiTracker `v0.1.2` on it; the branches deleted |

Then phase 1 (scalar-generic kernels), phase 2 (types, quaternion storage, the full Jacobian API), with the user.
Each step: the test first (it fails on the current code), then the fix; changes left unstaged for review, one commit
per step.

Order (2026-11-26, with the user): L1 first on `feature/cslie-accuracy` (done), then L0 on top of it, then L2–L6.
Next: PLAN-cpp-quality with csCore and csLie as pilot (in progress: csfoundation 0.3.0, csCMake 1.3.0), then L6b (L3, L4, L5, L5b, N, L6 done; the csCMake / csCore follow-ups of the CI postponed, with the user, 2026-11-27). The organisation's C++ rules (levels, csCMake profiles, review rules): [PLAN-cpp-rules.md](PLAN-cpp-rules.md).

### 3.1 Build rules: measured, and the proposals to decide later

Measured on `feature/cslie-accuracy` (`1e19799`), Release, strict warnings on every target: GCC 77 unique warnings
(library 22: `SO3_impl` 14, `S2_impl` 4, `SE3_impl` 4; tests 55), Clang 66 (library 24, tests 42), a partly different
set: L0 builds clean on both. Eigen and Catch2 are system includes (no warnings from them). The library fixes: `using
std::sin; using std::cos; using std::sqrt; …` in each function (a scalar type with its own overloads, e.g. a Jet, still
finds them), literals as `S(…)`; no formula changes (L2–L6).

How csCMake applies the profiles today: `cs_add_compile_profile_rule` only defines a profile; a target gets the
default profiles of its folder (`DEFAULT_COMPILE_PROFILES` of `cs_initialize_project`, a directory variable: a
subfolder can set its own before its targets) plus those of `cs_target_use_compile_profiles(<target> …)`; options and
definitions are private (consumers never get them). In csLie, `csLie_paranoid` (UBSan) and `cscmake_strict_warnings`
were given only to the installed-header check; since L0 every target has `cscmake_strict_warnings`, UBSan is still
only on the installed-header check (B2).

To decide later. B1 and B6 now belong to [PLAN-cpp-rules.md](PLAN-cpp-rules.md) (§3.1 E2 / E3 and §5), the organisation's C++ rules;
the others stay with csLie:

| # | Proposal | Where | Note |
|---|---|---|---|
| B1 | More warnings in `cscmake_warnings`: `-Wcast-qual`, `-Wextra-semi`, `-Wundef`, `-Wmissing-declarations`, `-Wsuggest-override`; Clang `-Wcomma`, `-Wunreachable-code`, `-Wextra-semi-stmt` | csCMake (every project) | Not `-Wuseless-cast` (fires on `static_cast<S>` with `S = double`, bad for generic scalar code), not `-Weverything` |
| B2 | Paranoid of csLie on the tests too, with `cscmake_sanitize_address` and `cscmake_hardening_debug` next to UBSan | csLie | `cs_target_use_compile_profiles(csLieTest csLie_paranoid)` |
| B3 | `EIGEN_INITIALIZE_MATRICES_BY_NAN` on the test target in Paranoid | csLie (later each Eigen library) | An uninitialised matrix shows up as NaN in the tests |
| B4 | Floating-point contraction: GCC defaults to `-ffp-contract=fast` (FMA on aarch64, x86 with `-march`), which changes results at the ε the accuracy tests measure: `-ffp-contract=off` on the tests or tolerances that allow it; `-ffast-math` never | csLie tests; csCMake if it becomes a rule | Before L1's tolerances are final |
| B5 | `[[nodiscard]]`, `constexpr`, `noexcept` on the API | csLie | Phase 2 (an API change, with the types) |
| B6 | clang-tidy | template + csCMake + csfoundation CI | Below |

B6, clang-tidy (csCMake has `cscmake_clang_tidy`, no `.clang-tidy` exists yet; an organisation decision):

- One `.clang-tidy` in `cs-project-template`, the same in every repository; a repository relaxes it only in a
  `.clang-tidy` of a subfolder.
- Not in the normal builds (5–10× slower) and not in pre-commit (no build there, no `compile_commands.json`): a
  custom configuration `Tidy` (based on Debug, profile `cscmake_clang_tidy`) or `run-clang-tidy -p <build>` locally;
  in CI one job of the outer repository (csfoundation), Linux Clang, configuration `Tidy`.
- Header-only libraries: clang-tidy sees a header only through a `.cpp` that includes it (the tests, the
  installed-header check): `HeaderFilterRegex` on the project folder, Eigen and Catch2 excluded.
- First checks: `clang-analyzer-*`, `bugprone-*` without `easily-swappable-parameters` (noise in a math API),
  `performance-*`, a short list of `readability-*` / `modernize-*`; not `cppcoreguidelines-narrowing-conversions`
  (repeats `-Wconversion`) nor `misc-const-correctness` (slow, noisy with Eigen expressions). `WarningsAsErrors`
  after a clean first pass.
- csLie as the pilot (small), then the template; its own plan step, after L0.

## 4. LB4, csVisOpenGL → csVis: decisions and phases

The review is csVisOpenGL's `docs/evolution-assessment.md` (goals G1–G9, §5 open questions, §6 roadmap). Its open
questions were decided with the user on 2026-12-01; the phases below replace the review's §6 where they differ.

### 4.1 Decisions

| # | Question | Decision |
|---|---|---|
| V1 | Qt Widgets or Qt Quick | **Qt Widgets only.** csVis is **independent of Qt as far as possible; Qt is one possible host**, not the base: the core renders into the framebuffer it is given and never assumes it owns the window or the OpenGL context. A Qt Quick, SDL or headless host is a small adapter later, without changing the core |
| V2 | WebAssembly / browser | **Not a target.** |
| V3 | OpenGL version | **Modern OpenGL: core profile, baseline 3.3** (shaders, VAOs, instancing; no compatibility profile, no `#version 130`, no `glLineWidth` > 1, no `GL_POINT_SMOOTH`). 4.3+ features (debug output, compute, persistent buffers, reverse-Z) only behind a runtime check, when a measurement asks for them. Why not a 4.5 / 4.6 baseline: it adds clean code (DSA) but no functional gain the renderers need, and macOS stops at 4.1. No geometry shaders (wide lines as instanced quads: portable and usually faster). No Vulkan; a second backend (WebGPU) only on a concrete need |
| V4 | Data size | **Large point clouds** (10⁶–10⁷ points) are a goal. **Not designed for from the start**: upload on change stays; threads through the host (Qt: queued signals to the GUI thread); streaming at a higher level. From the start only what is cheap now and painful later: **setters do not upload** (the upload happens at paint time, so no `makeCurrent()` and no host in the core's API), and **double precision on the CPU, camera-relative rendering** (large or georeferenced coordinates do not jitter). Chunked buffers, append-only streaming, thread-safe setters, level of detail: a later phase, behind the same setters, with a benchmark |
| V5 | csCamera for frustums | **A minimal pinhole of csVis's own** in the core. Other models (Mei, distortion: frustums with curved edges, a "view through" by render-and-warp) only through an optional `camera` component on csCamera, when needed |
| V6 | Rename | **csVis**, components `core` (no Qt, no OpenGL: cameras, controllers, input events, scene), `gl` (renderers), `qt` (the Widgets host); later `camera`, `headless`, `sdl`, `cuda`. With the core / Qt split (phase 1); csImgTracker keeps `Frame` / `VisualizerInterface` as a compatibility layer for one release. Renaming the GitHub repository: ask the user then |
| V7 | GPU-resident data (CUDA, Jetson) | **Later, not blocked**: renderers draw from OpenGL buffers they do not have to own (a buffer source: CPU data uploaded, or an external buffer CUDA writes into). CPU data only for now |
| V8 | Plotting | **Later** (a `csPlot` module). **The 2D view is designed for it from the start**: x and y zoom independent, double offsets, axis transforms (log later), pixel-exact images (nearest filtering when zoomed in), image (y down) and plot (y up) conventions, overlays in pixels or in data units, text (an embedded SDF font). csImgTracker is its first user and its acceptance test |

### 4.2 Phases

Each phase leaves the library usable and csImgTracker working; one phase at a time, decided with the user before it
starts.

| # | Phase | Content | Status |
|---|---|---|---|
| V-0 | Stabilize | the known bugs (`Frame::event` bypasses `QOpenGLWidget::event`; depth clear 0.0 with `GL_LESS`; the shader-compile leak; GL-owning classes copyable; missing includes); the clang-tidy errors at `standard` (193 measured, 160 `bugprone-narrowing-conversions`); a Catch2 test target (camera math, controllers); `Coverage` / `Sanitize` in `DEFAULT_CONFIG` and back into csfoundation's `check_repos_quality`; a README. No API change, but for the public names renamed to the rules' style (decided 2026-12-01; csImgTracker on its `feature/v0-stabilize`). On a branch, merged after csfoundation 0.3.0 final | done (2026-12-02): csVisOpenGL v0.3.0 (CHANGELOG) released with csfoundation v0.4.0 (csVisOpenGL in `check_repos_quality`), then csoptimization v0.2.1, csImgTracker v0.2.6, csSkiTracker v0.1.4 (the renamed names). Found for V-1: the perspective `Camera` scales x twice; `Vao` takes `GLuint` locations where a shader gives -1; a dead branch of the controller's angle wrap; the camera movement differs from csSkiTracker's |
| V-1 | Core out of Qt, rename | `core` / `gl` / `qt` components (V1, V6); a standalone GL loader (glad) instead of `QOpenGLExtraFunctions`; shaders embedded instead of `.qrc`; Qt input events translated by the host; setters without upload (V4); the headless (EGL) host and the first golden-image tests | todo |
| V-2 | Core-profile rendering | 3.3 core context (V3); wide lines as instanced quads, round points; instancing for poses and frustums; MSAA; camera-relative rendering (V4); text without `QPainter` (SDF); debug output in Debug / Paranoid when available | todo |
| V-3 | Scene, cameras, 2D | a retained scene (named entities, frame hierarchy, styles, visibility); projection and controller separate, with the coordinate, zoom and near / far rules of the review §3.2; controllers (orbit, fly, 2D pan-zoom, ...); the 2D view (V8); csImgTracker migrated; buffer sources (V7) | todo |
| V-4 | Interaction, porting | ID-buffer picking, selection, gizmos; renderers of the older variants (review §3.4) | todo |
| V-5 | Scale (on need) | the benchmark (10⁷ points, a streaming rate, Jetson measured apart; PLAN-cpp-quality Q5); then chunked buffers, append-only streaming, thread-safe setters, level of detail (V4) | todo |
| V-6 | Reach (on need) | the `camera` component (V5), `cuda` (V7), an SDL host, other hosts | todo |
| V-7 | csPlot (later) | axes, ticks, legends, layouts on the 2D view | todo |
