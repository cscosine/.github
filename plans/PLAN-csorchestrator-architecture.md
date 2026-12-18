# Plan: csorchestrator, from internal tool to a mature, deployable framework

Date: 2026-11-16, reviewed 2026-12-01 · Status: **approved** (2026-12-01, with the user): a **new core**, not an
in-place refactor (§3b), built in **vertical slices** with the TUI and GUI from the first one, on a smoke project
(§5) · On `next`: S0-S3 done, the main parts of S4-S6 (what is left of each: its row in §5) · **S7 in progress**:
third_party_base_libs, csfoundation (without csVisOpenGL) and csoptimization released as rc on 1.0, csqt6 building
(2026-12-14)

Goal: csorchestrator released and pinned like any other dependency; a standard workflow per project plus optional
step actions and extras, selected through profiles (default ones and the developer's own); a plan decided before the
run (what runs on this host, and why not the rest); one event stream for every output (console, Markdown, TUI, a
desktop GUI with live output and interruption); errors always reported, never a crash; backends other than GitHub
Actions possible without touching the steps.

---

## Review (2026-12-01)

What changed since the plan was written: csorchestrator has tags (`v0.1.1`, `v0.1.2`, `v0.1.3-rc1`) and the projects
pin one (`setup.sh`, the template answer `csorchestrator_version`). Everything diagnosed in §2 is still there (a dirty
repository or a feature branch stops a local run; consumers import 12+ internal module paths each; recipes of
150–1027 lines, generated workflows of 600–1150), and the code grew on the current model (deployments, schedules,
pre-releases, the quality checks of PLAN-cpp-quality: ~10.3k lines).

Decided with the user (details in §3b, §5, §6):

- **Breaking is allowed: a new core** (csorchestrator 1.0), designed from the target architecture, instead of
  refactoring in place behind an adapter. The knowledge is ported (git, files, hashing, archives, manifests,
  deployments, quality checks, csCMake variants, the CI runner solutions, collected as a toolbox: B16); projects stay
  pinned on 0.1.x until each moves.
- **The organising concept: steps with actions and extras, run through profiles** (B15): the standard workflow, each
  step's optional actions (CMake configure / build / test / install per configuration, clean a folder, re-download a
  library), default profiles (`all`, `ci`, `build-all-debug`, …) and the developer's own.
- **The plan is decided before the run**: what is runnable on this host and why not the rest; the developer then
  chooses all, one or a subset.
- **No hidden state** (B17): no lock file; what csorchestrator writes is a cache or a log, never read to decide what
  runs.
- **Sinks stay**, as the event bus; the engine is thread-safe and cancellable; a PySide6 GUI runs it in a thread with
  live output and interruption, a Textual TUI for terminals (B18).
- **Robust by construction** (B19): expected failures are results; every boundary catches the unexpected and reports
  it as a probable bug with what a developer needs.
- **Generated workflows stay a translation, native first** (B5 amended 2026-12-09): one or more native backend
  steps per csorchestrator step (actions, `run:` of the tool's own command); `csorchestrator-ci` only for a step
  whose body is our own logic (release download and sha256 check, manifests, packaging), declared by its handler, every
  value on its line: the recipe is never read on the runner (user, 2026-12-13). A workflow without such a step never
  installs csorchestrator.
- **Distribution**: git tags, pip from the tag; a wheel only if install time matters in CI; no PyPI.
- **Backends**: GitHub only; a written feasibility assessment of GitLab and Jenkins; local containers parked
  (development and builds stay native).
- **Built in vertical slices** (§5): each slice adds one kind of step end to end (domain, local handler, GitHub
  translation, TUI and GUI) and runs it on an offline smoke project; the real projects move after the slices. The TUI
  and GUI exist from S0 as thin front ends over a shared view-model; the recipes of 0.1.x are kept as reference.
- **Local releases** (B20): a project releases into its workspace (`_csw/release/<project>-<version>/`), the same
  files and manifest as a GitHub release, and a consumer takes a provider from such a folder: the release train can be rehearsed locally (e.g. a local
  third_party_base_libs → csfoundation) before any tag. Releases are the last difference between a local run and CI.

## 0. Summary

| Topic | Today | Target |
|---|---|---|
| csorchestrator itself | 0.1.0, no tags, `pip install -e ../csorchestrator`, `portable/` copied as `csorchestratorsdk/` | Tagged releases, pinned by consumers, version stamped in workflows and manifests, no vendored SDK |
| Steps | Classes that register every backend's code (`__post_init__`) | Data (id, tags, inputs, outputs, effects, when, actions); backends own a table of handlers per step type |
| Reporting | `Report` (strings), a reporter with 15 methods, sinks, 3 result types | One event bus, `Diagnostic`, one `Result[T]`, a run record; console / Markdown / TUI as subscribers |
| Dependencies | Downloaded while `create_orchestrator()` runs; release tags typed by hand in every consumer | `configure` stage: the resolved plan (a cache, runnable-here per variant and step), no lock file (§3b); `create_orchestrator()` pure |
| Running | Everything, on every host-compatible variant | Profiles (default and local): steps, their actions and extras, variant and configuration filters, dependency awareness (B15) |
| Privileges | `sudo apt install` runs locally unless the script remembered to skip it | Steps declare effects; policy `print / ask / apply / skip`; one pre-flight before the run |
| Backends | GitHub Actions (YAML with inline Python) | Native translation, `csorchestrator-ci` only for our own logic (B5); local containers; GitLab if needed |
| Interfaces | CLI (`run`, `describe`, `generate-github-workflow`) | CLI + Textual TUI + PySide6 GUI (live output, interruption) + generated VS Code tasks |
| Checkout | A temporary clone per repository and per run to check it; a dirty repository or another branch stops the run | `git ls-remote` / one fetch, in parallel; a policy per repository (`auto`, `keep`, `update`, `strict`, `reset`); local overrides (`path`, `ref`) in a workspace file |
| Project API | Functions with up to ~26 parameters, parallel dicts keyed by name, split between `<name>_project.py` and `<name>_config.py`; build order = dict order | Objects: `Project`, `Repo`, `Provider`, `depends_on`, `build`, `publish`; build order from the graph; manifests generated from it, `*_config.py` no longer needed; low-level steps as the escape hatch |

---

## 1. Assessment

### 1.1 Purpose

csorchestrator lets you write a **build-and-release pipeline for a family of interdependent CMake repositories once,
in Python**. A project script (`<name>_project.py`, `create_orchestrator()`) is:

- **run locally** (the variants compatible with the host);
- **translated into a GitHub Actions workflow**: a matrix job (OS × architecture × compiler × generator) and, on a
  `v*` tag, a release job;
- **published as a binary distribution**: per-variant archives, a release manifest (`*.csOrchestratorManifest`), a
  bundle (with the project's `*_config.py`), attached to a GitHub Release.

Consumers download providers' releases transitively, by library and variant (`ManifestGithub`,
`resolve_libs_deps_and_install_dependencies`). In practice it is a **serverless binary package manager on GitHub
Releases plus a CI generator**, paired with csCMake (csCMake: variants, presets, packages; csorchestrator: matrix,
release, distribution, deployment runs).

Size: ~9k lines in `src/` (+ ~4.9k of tests), 331 commits since 2026-03. Consumers: third_party_base_libs, csqt6,
csopencvcpu, csopencvcuda, csfoundation, csoptimization, csImgTracker, csSkiTracker (generated workflows 470 to 940
lines each).

### 1.2 The way of working it implies

- **A release train.** A change in csCMake or csorchestrator travels in a fixed order (csorchestrator, csCMake →
  third_party_base_libs → opencv / csopencvcpu / csqt6 → csfoundation → csoptimization → applications), with a new rc
  per repository, by hand. `done/PLAN-stable-dev-ubuntu26mac-libs.md` is that train written out.
- **Pins typed by hand in every consumer.** `ManifestGithub(..., release_tag="v0.1.0-rc6")` for
  third_party_base_libs is in 5 configuration files; provider blocks are copied between consumers. Already
  inconsistent: the csopencvcpu provider has `project_version="5.0.0"` and tag `v5.0.1-rc3`.
- **Executable metadata.** A provider's `*_config.py` ships in its bundle and consumers import it: flexible, but every
  published release is tied to the csorchestrator API of the day.
- **csorchestrator is never released.** Consumers install it editable from the sibling folder and the workflows
  embed the code of whatever was checked out locally: **an old release cannot be rebuilt exactly**, and no workflow
  records which csorchestrator generated it. This is the largest maturity gap.

### 1.3 Health

| Area | State |
|---|---|
| Architecture, typing, lint | Good: layers enforced by import-linter, mypy strict, ruff, pre-commit, CI on 3 OS × Python 3.11–3.14 |
| Tests | 154 pass, 84 skipped by default (slow / git); 54% branch coverage; no coverage gate |
| Documentation | README mostly development setup and partly stale (`3rdPartyBaseLibs`, `qt6.py`); no user guide |
| Variant matrix | Hand-kept copy of csCMake's; Ubuntu 26.04 and macOS missing (`TODO-cscmake-alignment.md`) |
| Supply chain | No sha256 in manifests or on download; Mesa downloaded without a hash; no attestations |
| CI cost | No ccache / `actions/cache`; every project builds every variant |
| Public API | Consumers import internal paths (`frontend.step.step_get_precompiled_lib_github…`): a refactor breaks 8 repositories |

### 1.4 Positioning

| Alternative | What it covers | What csorchestrator does that it does not |
|---|---|---|
| Conan 2 | Version resolution, lockfiles, binary caching, profiles | Conan needs recipes (a second build description) and a binary server; csCMake's 4 configurations (incl. `paranoid`) are awkward there |
| vcpkg | Manifests, triplets, registries for forks, binary cache on GitHub Packages | Debug / Release only; ports are a parallel build description; Qt-size builds are slow |
| Pixi / conda-forge, Spack, Nix | Reproducible binaries | Weak on Windows / MSVC (Nix) or HPC-oriented (Spack); no CI generation |
| Dagger | Same pipeline locally and in CI | Generic: no C++ variants, no binary distribution |
| cibuildwheel | Variant matrix, builds, tests on clean machines | Python wheels only |
| Bazel / Buck2 | Hermetic multi-repository builds | A different world: every CMake build rewritten |

There is little room as a general product against Conan / vcpkg (they cover most of the distribution part). What is
specific: **no server** (GitHub Releases only), **pure CMake** with `find_package`, **one definition** for the local
run, the CI matrix and the release, **deployment smoke runs** on clean runners.

Fits: small teams / SMEs (vision, robotics, scientific C++) with 5–20 interdependent repositories and forked
third-party libraries, shipping prebuilt multi-platform binaries and applications, on GitHub, without an infra team.
Does not fit: organisations already on Artifactory / Conan / Bazel; ecosystems with many independent publishers that
need semver resolution.

Position: **the release pipeline for csCMake ecosystems** (csCMake + csorchestrator as a pair), not a package
manager. Mature for the own repositories first; external users second.

---

## 2. Architecture diagnosis

### A1. Visitor plus capability registry, coupled the wrong way

- `execute_orchestrator` walks phases → steps, calling a visitor (`OrchestratorVisitorLocalExecutor`,
  `OrchestratorVisitorGitHubWorkflowPreparation`) and, in lockstep, a reporter (the observer-like part: 15 abstract
  methods mixing lifecycle events with one-off `report_*` calls).
- The visitor asks the step for a capability (`step.get_capability(StepCapabilityLocalExecution)`); each step
  registers **every backend's** implementation in `__post_init__` (e.g. `StepBashScriptCommand` imports both the
  GitHub translation and local execution). Consequences:
  - a new backend means editing every step;
  - steps are not data: they cannot be serialised, compared or shown in a UI;
  - extras (`StepSkipExecutionOnLocal`, `StepExecuteOnlyOn`, `StepGithubIfAlways`) are interpreted by hand in each
    backend, with no shared meaning;
  - a backend skips unsupported steps silently ("does not support local execution": an info, not an error).
- Release creation is outside the model: special-cased at the end of `validate_and_execute_orchestrator`
  (`wf_config.create_release_on_tag`).

### A2. A linear list without inputs and outputs

Phases → steps in order; nothing declares what a step needs or produces. This blocks selection ("build only" does not
know it needs the checkout and the libraries, or whether they are there), cleaning (which folder belongs to which
step), incremental runs (is a step up to date?) and any UI beyond a list.

### A3. GitHub expressions in the domain

`repo_access_token="${{ secrets.ACTIONS_ORG_ACCESS }}"` in project scripts; `${{ matrix.os }}` in templates. A second
backend first needs backend-neutral values.

### A4. Reports are strings; three result types

`Report` = lists of strings (no step id, time, duration, exit code, command, log file, hint), plus `Expected[T,E]` and
`OptionalResultWithReport[T]`. Hard to render well (Markdown) and impossible to drive a UI from.

### A5. The project script has side effects

With `download_dependencies_manifest_and_bundle=True`, `create_orchestrator()` downloads manifests and bundles into
`dependencies/`: `describe` and `generate-github-workflow` do network I/O and write files, cannot run offline, and
their result depends on what was downloaded. It is an implicit **configure** stage.

### A6. The checkout step is slow and all-or-nothing

`StepGetRepositoryGitHub` (local), on a repository already present, runs `validate_and_sync_repo`:

1. dirty (`is_dirty(untracked_files=True)`) → **error**, the run stops (the checkout is the first phase);
2. **a full temporary clone** (`try_git_clone_checkout(..., depth_one=True)`) of the remote, only to learn the kind of
   the ref (branch / tag / commit) and its commit;
3. remote URLs compared as strings (an SSH clone against an HTTPS URL → error);
4. branch: another local branch → error; detached HEAD → error; then `fetch` and `pull --ff-only` (two more network
   operations);
5. repositories one after the other, through GitPython.

So: three network operations per repository per run, and the normal development situation (editing csCore on a
feature branch while building csfoundation) is an error. There is no option between "fail" and nothing.

### A7. The recipe API is functions and parallel dicts

- `create_default_orchestrator_and_default_checkout_build_upload` takes ~26 parameters; `checkout_repos`,
  `build_repos`, `create_and_upload_artifacts` take dicts keyed by repository name, extracted from
  `RepoRefBuildPublishConfigDict` with `extract_*` helpers.
- One repository is described in up to five places, linked by strings: the `repos` dict (ref, build configs, publish
  mode), `LIBRARY_DEPENDENCIES` / `LIBRARY_DEPENDENCIES_DEV`, `external_dependencies` / `external_dependencies_dev`
  per provider, the provider blocks (`ManifestGithub`), the system packages (`install_requirements`).
- Half of it is in `<name>_config.py`, because that file ships in the bundle and consumers import it to learn the
  provider's dependencies and system packages; each consumer re-implements `install_<name>_build_dependencies`.
- The dependency graph is known (it goes into the manifest) but **not used to order the build**: `build_repos`
  follows the order of the dict.
- Phase names are strings, with suffix parameters (`phase_name_suffix`) to keep them unique.

---

## 3. Proposals

### B1. Steps as data, backends own handlers

```python
# domain: data only
@dataclass(frozen=True)
class CMakeBuild(Step):          # id, tags, inputs, outputs, effects, when: inherited
    source_dir: Path
    config: BuildConfig

# backend: a table of handlers per step type; steps do not know backends
local = Backend("local")
@local.handles(CMakeBuild)
def _(step: CMakeBuild, ctx: LocalCtx, events: EventBus) -> StepResult: ...

github = Backend("github")
@github.handles(CMakeBuild)
def _(step: CMakeBuild, ctx: GhCtx) -> list[GhStep]: ...
```

- Validation: every step of the plan has a handler in the chosen backend, else an error listing the missing ones.
- Extras become shared, typed fields read the same way by every backend: `when: Condition` (OS / architecture /
  variant, always, CI only, local only), `once_per: "matrix" | "run"`, `effects` (B3).
- Release creation: ordinary phases of a `release` job.
- Migration: an adapter keeps today's `StepXxx(...)` constructors and recipes working; consumers move one commit
  each. **Golden tests first** (R0): the generated workflow of every consumer as a snapshot; refactors give a zero
  diff.

### B2. One event bus, structured diagnostics, a run record

- Events (as built in S0): `RunStarted`, `StepStarted`, `StepOutput(line, stream)`, `StepFinished(status, duration,
  diagnostics)`, `StepSkipped(reason)`, `StepReused(by)`, `RunNotice` (a problem of the run itself, at once),
  `RunFinished`. No phases (dropped in S0); a confirmation is not an event but the view-model's `Confirm`, asked
  before the run starts.
- Subscribers: console (plain / colored), Markdown, JSON log, `$GITHUB_STEP_SUMMARY`, TUI. They replace the reporter
  interface, the composite reporter and the sinks.
- `Diagnostic(level, code, message, step_id, hint)`; one `Result[T]` (value + diagnostics) replaces `Report`,
  `Expected`, `OptionalResultWithReport`.
- Run record: a folder per run, `workspace/.csorchestrator/runs/<id>/` (the id starts with the UTC start time, to
  the millisecond, so the folders sort by time; the last run is the newest folder, no pointer file):
  - `record.json`: the profile, the status, duration and diagnostics of each step and action, the notices, the
    run's outcome (artifacts with sha256 to come); written atomically at the start (state `running`: a crash leaves
    it so) and at the end;
  - `logs/<n>.<m>-<step>.<action>.log`: the whole output of each action (stdout and stderr, line by line, as it
    comes); `n` the step's position in the plan, `m` the action's in the step, zero-padded to what the plan needs,
    so that the files sort in the order they ran. The output is never in `record.json`.
  - `RunHistory` (engine) reads, finds (the last, or a unique start of an id), prunes and cleans them: each run
    keeps the last 50 (`KEEP`); `runs clean` deletes them all (CLI now, a button in the GUI).
  - Markdown is a rendering of it (re-renderable, comparable between runs); the TUI reads the last status of each
    step from it.

### B3. Effects, policy, inputs

- Each step declares `effects ⊆ {SYSTEM_MODIFY, PRIVILEGED, NETWORK, INTERACTIVE, DESTRUCTIVE}`.
- Policy per environment: `--system=print|ask|apply|skip`. Local default `ask`: a **pre-flight** collects every
  privileged need before the run ("missing: libxcb-cursor0 xvfb → `sudo apt install …` [apply / print script /
  skip]"), asks once, never prompts during the run. CI default `apply`. `print` writes `prerequisites.sh` / `.ps1`.
- Typed inputs: `Secret("ORG_TOKEN")` (GitHub `${{ secrets.… }}`, GitLab CI variable, locally an environment
  variable / keyring / `gh auth token`), `Param("cscmake_version", default=…)` overridable from the CLI,
  `MatrixVar("os")`.
- `doctor` (after 1.0, small): tools (cmake, compilers, ninja, git, gh), their versions, tokens.

### B4. A configure stage

| Stage | Command | Does | Writes |
|---|---|---|---|
| Declare | the project script | `create_orchestrator()`, pure, no I/O | the project model |
| **Configure** | `csorchestrator configure` | fetches provider manifests (cached), resolves the dependency graph, selects variants, checks the host | — (dropped 2026-12-14: no separate stage, the plan is made at every run) |
| Generate | `generate github \| gitlab` | translates the plan; deterministic, offline | workflow files |
| Run | `run [selection]` | executes the plan (or part of it) locally | run record |
| History | `runs`, `runs show [ID] [--log]`, `runs clean [--yes]` | lists the runs, shows one (the last by default; `--log` with each step's output), deletes them; the recipe is not loaded | — (clean deletes the run folders) |

- No lock file (amended 2026-12-01, §3b): exact tags in the recipe, sha256 from the providers' manifests; `deps outdated | bump | check` work on the recipe's pins.
- Values only known at CI run time (e.g. `cs-deployments.json` after the CMake configure) are deferred values in the
  plan, resolved by the step when it runs.
- Manifests become declarative (dependencies, system requirements, mapping); the executable `*_config.py` optional.

### B5. Other backends

| Backend | Fit | Gaps |
|---|---|---|
| GitLab CI | Good: `parallel:matrix`, stages, `needs`, artifacts, `release:` | Release assets are links (Generic Package Registry); macOS runners on paid tiers only; Windows SaaS runners limited or self-hosted |
| Jenkins | Feasible: declarative `matrix { axes }`, agent labels, `archiveArtifacts` / `stash` | No release / store concept; Groovy generation; agents always self-managed |
| Azure Pipelines | Close to GitHub | Only on demand |
| Local containers (Docker / Podman) | Very useful: the Ubuntu 22.04 / 24.04 / 26.04 variants locally; the bare-container deployment test | Linux only |

Common prerequisites: B1 (handlers), B3 (neutral values), a variant → runner table per backend, a **ReleaseStore**
abstraction (GitHub Releases, local folder; later GitLab packages, S3 / Artifactory) replacing the GitHub-specific
`ManifestGithub` / `github_release_download`.

**Our own logic on a runner** (amended 2026-12-09, native first, and 2026-12-13, no recipe there; see B5 in §4): a step translates to native backend steps
whenever it can (checkout, toolchain setup, every cmake / ctest command, `setup-msvc`, upload-artifact, cache). Only a
step whose body is our own logic (release download and sha256 check, manifests, packaging, values known on the
runner only) runs a `csorchestrator-ci` command, every value on its line, after a pinned `pip install`, instead of
inline Python and the vendored `csorchestratorsdk/` (removed). The generated workflow's snapshot shows every one.

Order: abstractions (they simplify GitHub too) → local containers → GitLab when a real user needs it → Jenkins on
demand.

### B6. Selection

- Hierarchical ids: `deps/third_party_base_libs.fmt`, `build/csCore`.
- Standard tags set by the recipes: `checkout`, `deps`, `system`, `configure`, `build`, `test`, `install`, `package`,
  `deploy`, `release`; user tags on top.
- `run -s tag:build -s 'build/csCore' --skip tag:system --from build --until test --variant '*clang*'`; `--list`
  shows what would run.
- With inputs / outputs (A2): `--only build` with the libraries missing → "inputs missing from `deps/*`: include
  them?".
- Variants selectable locally (e.g. GCC and Clang Ninja Multi-Config on the same Ubuntu host).

### B7. Actions per step, clean

| Step type | Actions |
|---|---|
| CMake | `configure`, `build`, `test`, `install`, `workflow` (all), `fresh`, `clean` |
| Repository | `checkout`, `sync`, `status`, `clean` (refused on a repository with local changes) |
| Dependencies | `download`, `verify` (sha256), `clean` |
| Archives / deployments | `create`, `run`, `clean` |

- CMake: csCMake's configure / build / test presets → `cmake --preset`, `cmake --build --preset`, `ctest --preset`;
  `workflow` stays the default.
- `csorchestrator clean build|libs|install|deploy|all|<step-id>` from the declared outputs; dry run with paths and
  sizes; only paths inside the workspace root; never a repository with local changes; confirmation for
  `DESTRUCTIVE`.
- **Decided 2026-12-04 (user)**: two kinds of clean, from the claims (B15: each step names the folders it owns).
  - **A step's own folders**: an extra per claim (a checkout `delete`; a build `clean build`, `clean install`,
    `clean all`; a download `clean`), on a step, a group or a selection; the next run makes them again.
  - **By area**, when the workspace has csCMake's layout: `clean src|libs|install|build|deploy|all`, and one
    configuration of an area (`install/<config>`); an area also takes what no step claims any more (a library
    dropped from the recipe, a configuration renamed). `all` empties the workspace; the run history
    (`.csorchestrator/`) stays unless asked.
  - Safety: a dry run first (paths, sizes); checkouts with local changes or local commits listed and kept unless
    confirmed one by one; a checkout of one's own (`local_path`) is outside the workspace, never touched; a
    workspace that is a link (B14) is emptied, the link kept; each folder is renamed aside (instant, so a run can
    start at once), then deleted: a locked file (Windows) leaves it whole and reported, never half deleted.
  - Deleting a step's install makes its dependents stale: the graph of S2 shows it, a run rebuilds them.

### B8. Suggested, not silent

Covered by B3: system packages and other `SYSTEM_MODIFY` / `PRIVILEGED` steps are proposed by the pre-flight, applied
only on consent locally, always in CI.

### B9. TUI and GUI

- **Textual** TUI: tree of steps (by id, the variants under it) with status, duration, log pane per step; variant picker; buttons run
  selected / run from here / retry failed / actions (configure, build, test, clean); confirmation dialogs for
  `PRIVILEGED` and `DESTRUCTIVE`. It consumes the plan, the event bus and the run record.
- The same TUI in a browser with `textual serve`: no second codebase for a "GUI".
- VS Code: no generator; four fixed tasks in the template ("Before the 1.0 release").
- A real web GUI only if there is demand beyond the own use.

### B10. Markdown report

Agreed with the user 2026-12-15, smaller than first proposed; after csImgTracker. What a run did is already in the GUI, the
TUI and `runs show`; what is missing is the text to paste somewhere, and what a GitHub run built at a glance.

- **One rendering, from the run record** (`.csorchestrator/runs/<id>`), so of a finished run too: header (project, version,
  profile, result, duration), the table of the steps (step, variant, result, duration), the failures first with their
  errors, hints and the last lines of their output.
- **GUI**: "Copy as Markdown" and "Save as Markdown", for the run shown.
- **CLI**: a run that writes its report as Markdown when it ends, and a saved run converted to it (proposed:
  `run --markdown FILE`, `runs show [ID] --markdown`; the names to agree).
- **On GitHub** there is no run record (the workflow does not run the recipe): a table in the run's summary, by
  `csorchestrator-ci` in the job that assembles the release, or promotes it, from the manifest: each package with its
  version, ref and commit, configurations and where it was built, the deployments, the providers used, the variants. Not
  the smoke tests: they run after a variant's part of the manifest is uploaded, and a release is made only once they all
  passed; one that fails says why in its own job's summary. The generated workflows do not change. The same text can go in
  the release notes (not done).
- Not now: the full logs in the report, `describe --format md`.

### B11. Other workflows (csCMake's, its own)

- **csCMake: no.** It is stdlib-only and the source of truth of the variants; its CI depending on csorchestrator
  (which reads csCMake's `variants.json`) would be a cycle. The real duplication is the variant → runner label and
  setup mapping (`ubuntu-26.04-arm`, `macos-15`, `brew install ninja`), in csCMake's `tests/smoke/ci_matrix.py` and in
  csorchestrator: move it **into data** (a `ci` section next to `variants.json`) read by both.
- **csorchestrator's own CI: no.** 86 stable lines, and it needs a generic matrix (Python versions) the C++ model does
  not have. Possible later as dogfooding of generic matrix axes (parking lot).

### B12. Checkout: fast, and under the developer's control

**Speed**

- Resolve the ref without a clone: `git ls-remote <url> <ref>` (one round trip: commit, and branch vs tag from
  `refs/heads/` / `refs/tags/`); in an existing repository, one `git fetch origin <ref>` and a comparison with
  `FETCH_HEAD`.
- Repositories in parallel (a thread pool; checkouts do not depend on each other).
- Plain `git` through `subprocess` (no GitPython startup, git's own error messages); URLs normalised before
  comparison (SSH / HTTPS, `.git` suffix).
- `--offline`: no network, the local state as it is (with the warnings below).
- `csorchestrator status`: a table of every repository (path, branch, commit, ahead / behind, dirty), from the local
  state only: instant.

**Policy per repository** (a default per environment, overridable per repository and from the CLI with
`--repos=<policy>` or `--repo csCore=keep`):

| State of the local repository | `auto` (local default) | `keep` | `update` | `strict` (CI, release) | `reset` |
|---|---|---|---|---|---|
| missing | clone | clone | clone | clone | clone |
| clean, on the ref, behind | fast-forward | as is + warning | fast-forward | fast-forward | fast-forward |
| clean, on the ref, diverged | as is + warning | as is + warning | error | error | reset (confirm) |
| on another branch | as is + warning | as is + warning | error | error | checkout ref (confirm) |
| dirty | as is + warning | as is + warning | error | error | stash + reset (confirm) |
| detached at the requested commit / tag | OK | OK | OK | OK | OK |

- Never overwrite work without consent: `reset` is `DESTRUCTIVE` (B3), stashes first, and asks.
- Every warning ends in the run record and the report: "csCore: local, branch `feature/x` @abc123, 3 modified files".
- A release (tag build) requires `strict`; the manifest records, for every repository built (provenance): URL, ref
  requested (tag or branch), commit, the tag on that commit if any, and the package version installed; the release
  notes and `ecosystem release` (R9) read them from there.

**Amendment (2026-12-02, the user): three modes, each with one meaning**, instead of five policies and an `auto` that
mixes them (fast-forward when it can, warn otherwise):

| Mode | What it does | Above |
|---|---|---|
| `clean` | wipe, clone fresh, build from scratch | `reset` (still confirmed, B3) |
| `update` | fetch and fast-forward; **fail** when dirty, not on the ref, not a fast-forward, or with local commits | `update` / `strict` |
| `keep` | the checkout as it is, a **warning** (branch or detached, commit, modified files), never a failure | `keep` |

A tag build never `keep`. The default is open: proposed `update` (nothing is built that was not asked for without
saying so; `keep` chosen while iterating on a library). Decide in S1, with the review of the git helpers
(`ls-remote`, URL normalisation). The quick fix of R0′ was dropped for this: 0.1.x keeps its checkout as it is.

**Local overrides** (`cs-workspace.local.toml`, git-ignored; like CMake user presets, `go work`, Cargo `[patch]`):

```toml
[repos.csCore]
path = "../csCore"          # use this checkout instead of workspace/csCore (nothing cloned, policy keep)
[repos.csLie]
ref = "feature/lie-update"  # another ref than the project script's
```

This is the development mode: edit a library in its own folder, build its consumer against it, without touching the
project script or the generated workflow.

**Amendment (2026-12-04, the user, S1f): `reset` instead of `clean`, and depth as a choice.** `clean` downloaded
again (wipe and clone): the tpbl preview's six checkouts took 41 s cleaned against 5 s updated, eigen3 alone 103 MB
(a plain `git clone` is as slow: the network, not our code). What one wants is "as a fresh clone", not "downloaded
again":

- Mode and extra **`reset`** (replaces `clean`): fetch the ref only when it is not there, `git checkout --force`,
  `git reset --hard`, `git clean -xdff`: the files of a fresh clone, in seconds. Destructive, confirmed. A folder that
  is not a git repository of the recipe's URL is cloned anew (complete or absent).
- Extra **`delete`**: the step's folder removed (B7, from its claims); the next run clones. The slow path, when it is
  really wanted.
- **Depth**: a pinned tag takes `depth=1` in the recipe (eigen3: a few MB instead of 103); the developer's
  `[repos.<id>] depth` (`0`: the full history) and the UI's choice are over it. Moving a shallow checkout to a branch
  fetches at that depth; when `update` cannot, `reset`.

### B13. A structured project API

Two levels. **High level** (what csfoundation, csoptimization, third_party_base_libs, the applications use): objects
that describe repositories, providers and their relations. **Low level** (Qt, OpenCV CUDA, special cases): phases and
steps as today, mixable with the high level.

```python
from csorchestrator.api import Project, BuildConfig as C, Linux

p = Project("csfoundation", version="0.1.0", cscmake="1.0.0-rc5")

tpl = p.provider("third_party_base_libs", tag="v0.1.0-rc7")       # version and libraries from its manifest
qt  = p.provider("csqt6", tag="v6.11.1-rc4", mapping="qt6_mapping")

core = p.repo("csCore", ref="dev").build(C.ALL).publish()
core.depends_on(tpl["eigen3", "fmt", "fmt-eigen", "libassert", "NamedType", "tl-expected", "tl-optional", "Catch2"])

lie = p.repo("csLie", ref="dev").build(C.ALL).depends_on(core, tpl["eigen3"]).test_depends_on(tpl["Catch2"]).publish()
cam = p.repo("csCamera", ref="dev").build(C.ALL).depends_on(core, tpl["eigen3"]).test_depends_on(tpl["Catch2"]).publish()
vis = (p.repo("csVisOpenGL", ref="dev").build(C.ALL)
       .depends_on(core, tpl["eigen3"], qt["qt6"]).test_depends_on(tpl["Catch2"])
       .system(apt=["libgl1-mesa-dev", "libopengl-dev", "mesa-common-dev"], when=Linux)
       .publish())
```

Publishing is a property of the repo, said once where it is declared (user, 2026-12-10: no project-level list that
repeats the repos): `.publish()` puts its package in the project's release (versions, archives, manifest, release on
tag), `.publish(Package.HEADERS)` a headers-only one (`Package`: `BINARIES` by default, `HEADERS`); a repo without
`.publish()` is built and used, not released (e.g. a test helper). Third-party forks:

```python
eigen = p.repo("eigen3", ref="v5.0.1-cs.2").build(C.RELEASE).publish(Package.HEADERS)
fmt = p.repo("fmt", ref="v12.2.1-cs.2").build(C.DEBUG, C.RELEASE).publish()
p.repo("fmt-eigen", ref="v1.0.1").build(C.RELEASE).depends_on(eigen, fmt).publish(Package.HEADERS)
```

An application:

```python
fnd = p.provider("csfoundation", tag="v0.1.0-rc9")
app = p.self_repo().build(C.ALL).depends_on(fnd["csCore", "csVisOpenGL"], ocv["opencv"]).publish()
app.deployment("app").gui_smoke(["{folder}/bin/csImgTracker", "--smoke"])     # D6 recipe
```

**What the high level does with the graph** (compiled into the plan at configure, B4):

- checkout of the repositories (parallel, B12), system requirements gathered and deduplicated (B3, one pre-flight),
  download of the provider libraries actually needed, transitively, for the selected repositories (today's
  `resolve_libs_deps_and_install_dependencies`, driven by the graph);
- **build in topological order** of `depends_on` (cycles → error at configure); independent repositories in parallel
  later;
- validation at configure: unknown library in a provider's manifest, dependency on a repository not declared, a
  `test_depends_on` used for the build;
- selection with the graph (B6): `run build/csLie` includes `csCore` (or uses its install if up to date); "only
  affected": the changed repositories and their dependents;
- `describe --graph`: a Mermaid diagram of repositories, providers and libraries;
- **the manifest generated from the graph**: dependencies, test dependencies, system requirements, publish mode
  (headers only). Consumers read them from the provider's manifest, so `<name>_config.py`, `LIBRARY_DEPENDENCIES` and
  the `install_<name>_build_dependencies` functions disappear (Q7 + Q11).

**Escape hatches** (in this order, the first that fits):

1. Options of the high level: `.build(C.ALL, cmake_options={...})`, `.checkout(shallow=True)`,
   `.system(script=..., when=Windows)` (e.g. the CUDA install of csopencvcuda).
2. A **builder** instead of the csCMake one: `p.repo("qt6", url="git@github.com:qt/qt5.git", ref="v6.11.1")
   .checkout(shallow=True).build_with(QtBuilder(...))`. `Builder` is a protocol (it returns the steps of configure /
   build / test / install per OS); `CsCMakeBuilder` is the default, `ScriptBuilder` takes per-OS scripts.
3. Extra steps placed relative to the generated steps: `p.add(step, after="checkout")`, `repo.before_build(step)`,
   `repo.after_install(step)` (e.g. "free disk space" on Linux runners).
4. Low level: `p.orchestrator()` gives the steps for anything else.

csqt6 and csopencvcuda keep checkout, system requirements, dependencies, publish and release from the high level and
plug in a builder plus a few steps; third_party_base_libs, csfoundation, csoptimization and the applications become
high level only (today 120–330 lines of project + config each, e.g. csfoundation 123 + 204; expected 30–60).

**Migration**: the high level compiles to the new model (B1) and uses the configure stage (B4) to read the providers'
manifests (Q12; compiling to today's recipes first is possible but means writing the compiler twice). Each consumer
moves in one commit; the golden tests (R0) show the generated workflow unchanged, except for the build order where the
graph corrects it.

---

### B14. The workspace folders: from csCMake's layout, placed by the developer

Today a recipe spells every folder (`base_target_dir`, `base_install_dir`, `base_libs_dir`, `base_build_dir`, the
deploy archives) one by one, and they must agree with csCMake's layout (standalone: `<project>/_csw`, csCMake 1.1.0;
then `<root>/install|libs|build|deploy`) by hand. The folders are used by checkouts, provider downloads, artifacts and
deployments, not only by the CMake workflow step. Nothing checks them: a check inside the CMake workflow step
(csorchestrator 0.1.1) was the wrong place (csCMake knowledge in the generic CMake step, local runs only, nothing at
workflow generation) and was removed in 0.1.2.

- **csCMake glue, consistent by construction**: `cscmake_workspace(<project dir>)` next to `cscmake_release.py` (the
  csCMake part of csorchestrator) reads the project's `csCMakeProjectSetup.json` (the layout's include, the root before
  `/csCMake/presets/layout/`) and gives `root`, `cscmake`, `libs`, `install`, `build`, `deploy`, `deploy_archives`; a
  project without C++ sources of its own (a distribution): the default `_csw`. The recipe module reads it at import, so
  local runs and `generate-github-workflow` see the same folders. The recipe helpers take this object (B13), the
  separate path arguments go. A recipe without csCMake keeps plain paths.
- **Who places it**: the developer, per machine; never the project (it declares only the default, its layout). The
  machine-local file of B12, `cs-workspace.local.toml` (git-ignored), may say `workspace = "/mnt/big/csImgTracker"`
  (code on one disk, the large builds on another). csorchestrator then makes `<project>/_csw` a link to it (symlink;
  a junction on Windows, no admin rights) and refuses a real folder there with content. The logical path never changes,
  so csCMake's presets, `open-code`, VS Code and hand configures need nothing. Rejected: the `env` layout for this
  (every hand configure and VS Code would need `CSCMAKE_WORKSPACE_ROOT`; CMake presets cannot say "the variable, else
  `${sourceDir}/_csw`").
- **CI**: always the default `<project>/_csw`.
- **Open discussion (2026-12-02, raised during S0d; nothing decided)**: points to settle with csCMake's layout
  before S2.
  - **Decided 2026-12-02 (user, S0d)**: two folders, as CMake's source and build folders. The **project folder**
    (the project script, the developer's `cs-workspace.local.toml`) is never written to; the **workspace** holds
    everything written (checkouts, downloads, builds, installs, and `.csorchestrator/`: run records, bug reports,
    the run records), by default `<project>/_csw` (`--workspace` moves it); a workspace that is or contains the
    project folder is refused.
  - A workspace that exists with content: the normal case (incremental builds), never wiped; each step owns what it
    claims (B15) and its policy decides (B12).
  - The user's questions: an environment variable read by both csCMake and csorchestrator; several workspaces per
    project (e.g. one per set of variants). The `env` layout was rejected above (hand configures, VS Code): to weigh
    again in this discussion, not reversed here.
- **Sources under `src/` (user, 2026-12-04; first item of S2)**: the checkouts in `<workspace>/src/<name>`, not
  beside `build/`, `install/`, `libs/`. csorchestrator needs nothing (a checkout's folder is the recipe's); csCMake
  does: the inner repositories and the forks use the `sibling` layout (the workspace is `${sourceParentDir}`), which
  in `src/<name>` takes `src/` as the workspace (csCMake looked for in `src/csCMake`, builds in `src/build`). The
  build, install and deploy folders are named by `${sourceDirName}` and need nothing. To do, in the release chain:
  csCMake, a generated `src` layout (the workspace is `${sourceParentDir}/..`), released; each inner repository a
  commit on `main` (the include of its `csCMakeProjectSetup.json`, one line); each fork a commit on its upstream tag
  and a new `-cs.N` tag (the user's call); the projects then check out into `src/`. Until then the tpbl preview checks
  out into `src/` (no build yet); if the layout waits, S2's checkouts go back beside `build/`.
  As built (2026-12-07): csCMake's layouts `src` / `src-short` on `feature/src-layout` (1.4.0: the workspace
  `${sourceParentDir}/..`, csCMake in `<workspace>/csCMake`). The inner repositories switch with their outer
  project's move to 1.0, not on `main` before (their 0.1.x builds check them out in `_csw/<name>`, where `src`
  finds no csCMake). Later (user): `src` the default layout and `sibling` removed, once every project is on 1.0
  (csCMake `TODO.md`, a major version).
- **Opening a project or a workspace in the UIs (user, 2026-12-04; with S2's workspace work)**: as CMake opens a
  source folder or a build folder already configured. `csorchestrator tui` / `gui` without a recipe start on a
  screen to pick a project script (the default workspace proposed, or a folder of one's own) or an existing
  workspace; the workspace records the recipe it was made from (`.csorchestrator/`), so opening it finds its recipe
  again. Errors are the screen's, never a crash: a recorded recipe moved or deleted, a workspace of another recipe, a
  folder that is no workspace. A list of recent projects and workspaces (per user, outside any project), File →
  Recent in the GUI and the start screen of the TUI, to switch projects. The workspace location and its link (above)
  are chosen there too: every option of the UIs, none only in a file (user).
- **Until then** (decided 2026-11-23): each recipe writes `_csw` itself; the workspace is always a real folder in the
  project. With the links of this proposal, the template's `.gitignore` must say `/_csw` (`_csw/` does not match a
  link: git sees it as a file).

## 3b. Amendments and new proposals (2026-12-01)

### Amendments to B1–B13

- **B1**: no adapter, no zero-diff golden YAML: the new core is written from the target; the safety net is the
  **features** (revised 2026-12-02, was the equivalence of the outputs): per consumer, everything its reference recipe
  does (`migration/reference`, §5); the outputs may differ.
- **B2**: the event bus is the sink mechanism, kept and generalised (B18). The run record is informational only (B17).
- **B4** (amended 2026-12-14: no `plan.json`, the plan is made at every run; the rest holds): the configure stage writes `plan.json`, a **cache** derived from the recipe, the providers' manifests and the
  host (regenerated when an input changes, deletable). **No lock file**: the recipe pins exact provider tags (final
  tags are immutable); integrity comes from the sha256 of every archive listed in its provider's manifest, checked on
  download; provenance (provider, tag, sha256 of what was used, every repository's ref and commit) goes into the
  consumer's release manifest (§7b). The plan also records, per variant and per step, **runnable here or not, and
  why** (other OS, compiler or tool missing): the developer selects among the runnable ones; the GUI shows the rest
  greyed with the reason.
- **B4, the manifest's system requirements** (Q7; 1.0's schema, the only one read): data, with an escape hatch that is a script, never Python
  bound to csorchestrator:

  | Kind | Content |
  |---|---|
  | packages | `apt`, `brew`, `winget` / `choco` lists, per OS |
  | software | a name, an exact version and per OS two scripts (bash / PowerShell text): a **check** (already there? then skip; run again after the install, it is the verification) and an **install** |
  | scope | `build` / `runtime` / `test` |

  Placeholders (versions, the Ubuntu release) are resolved when the provider publishes: each per-variant manifest
  carries the final script. Reference case: csopencvcuda's CUDA and cuDNN install (as built: "Software with its own
  scripts", under S5).
- **B5**: generated workflows stay a translation: native backend steps per csorchestrator step, named after it, with the
  backend's own conditions, jobs, matrix, artifacts, caches and release. **Native first** (amended 2026-12-09): the
  body is the tool's own command (`actions/checkout`, `cmake --preset …`); `csorchestrator-ci <command> <values>`
  only for a step whose body is our own logic, which its handler declares. Never one opaque call running everything.
  Not `csorchestrator exec --step <id>` (amended 2026-12-13, user): the workflow is the recipe fully translated,
  independent of it on the runner, and only a minimal isolated part of csorchestrator (the layer `ci`) runs there. Other backends: a
  written feasibility assessment only (GitLab, Jenkins); local containers parked.
- **B6, B7**: become B15 (selection = profiles; actions and extras declared by the steps).
- **B9**: Textual TUI (terminals, machines without a display) and a PySide6 desktop GUI, both front ends of the same
  engine (B18).
- **B12**: three modes (`clean`, `update`, `keep`), its amendment of 2026-12-02; no quick fix on 0.1.x (dropped from R0′).
- **B13**: compiles to the new core only.

### B15. Steps, actions, extras, profiles

- **Every step declares its actions**: a default one (what the standard workflow does) and **extras**. Examples:

  | Step | Default | Extras |
  |---|---|---|
  | CMake project | the workflow preset (configure, build, test, install, every configuration of the profile) | `configure`, `build`, `test`, `install`, `fresh`, `clean` (build folder), each per configuration and composable: "build Debug + install Debug", "build Debug + test Debug" |
  | Provider library | download (verify sha256) | `re-download`, `delete` (its folder) |
  | Libraries folder | — | `delete all` |
  | Repository | checkout (B12 policy) | `status`, `sync`, `reset` (confirm) |
  | Archives / deployments | create, run | `clean` |

  Destructive extras (`DESTRUCTIVE`, B3) ask for confirmation, refuse paths outside the workspace and repositories
  with local changes. In the GUI an extra is a button on its step.
- **A profile is a named selection**: which steps run or are skipped (by id, tag, or the dependency graph: "csLie and
  what it needs"), the action of each, filters (variants: "only gcc"; configurations: "only Debug"), policies
  (`repos=keep`, `downloads=skip`, `offline`).
- **Default profiles** offered by csorchestrator: `all` (the standard workflow), `ci` (what CI runs: fixed, `strict`),
  `build-all-debug` (does everything compile), `build-only` (no repository update, no download), `test-only`,
  `update-libs`, `clean`. **The developer's own** in `cs-workspace.local.toml` (git-ignored), e.g. working on two
  libraries:

  ```toml
  [profiles.dev-libs]
  repos = "keep"
  downloads = "skip"
  select = [
    { step = "build/csCore", actions = ["build", "install"], compilers = ["gcc"], configurations = ["Debug"] },
    { step = "build/csLie", actions = ["build", "test"], compilers = ["gcc"] },
  ]
  ```

  (Amended 2026-12-02, S0d: no mini-language. The first form, `steps = ["build/csCore:build+install"]`, parsed a
  string and could not grow (variants, compilers, configurations); the structure is TOML's own now, inline tables,
  each value one identifier, see B21; easy for a GUI to write back too. The matrix is filtered **per selection**, like
  the actions: no filter, every variant; a common step (a checkout) is in every variant. S0 has `variants = [...]` by
  name; S2 gives the variants typed parts, filtered as `compilers` / `configurations`.)

  Run with `csorchestrator run -p dev-libs`, or one click in the TUI / GUI. The generated CI workflow is the
  translation of the `ci` profile: one model for local runs and CI.
- **The graph keeps a profile safe**: a skipped step whose outputs are missing is reported before the run ("csLie
  needs eigen3, not downloaded: add `update-libs`?"), not as a failure halfway.

### B16. The toolbox: solved CI and system problems, collected

Named, tested building blocks offered by csorchestrator (a layer above the domain, below the project API), each with
its translation per backend and its local behaviour, and documented with **why** it exists (the runner issue it
solves): e.g. `msvc_dev_env()`, `free_disk_space(linux)`, `software_opengl(windows)` (Mesa), `ninja(macos)`,
`cuda_toolkit("13.3")`, `apt_packages([...])`, `python_venv()`. Projects use them by name; a new lesson from a runner
goes into the toolbox, not into one recipe. Collected from today's recipes and csorchestrator's GitHub code at S5 (read from `migration/reference/` on `next`).

### B17. No hidden state

csorchestrator stays stateless in what matters: delete everything it wrote (except the developer's
`cs-workspace.local.toml`) and it behaves the same, only slower the first time.

| It writes | What it is | Rule |
|---|---|---|
| download cache | provider manifests and archives | verified by sha256, deletable |
| run record | a folder per past run: `record.json` (status, duration, diagnostics per step) and the steps' logs; the last 50 kept | informational only (the "last status" in the TUI / GUI, reports, `runs show`); never read to decide what runs |
| `cs-workspace.local.toml` | the developer's settings and profiles | written by the developer, explicit |

What runs is decided by the profile and what is on disk (are the inputs there?); "up to date" is CMake / Ninja's job
(already incremental) and the sha256 of downloads.

### B18. Events, sinks, threads, interruption

- The event bus (B2) is the sink mechanism: console, Markdown, JSON log, `$GITHUB_STEP_SUMMARY`, TUI, GUI subscribe.
- The engine is plain Python, independent of Qt, **thread-safe and cancellable** from the start: a cancellation token
  checked between steps; a running command is stopped by terminating its process group (a job object on Windows);
  the step ends `interrupted`, the run ends cleanly.
- GUI (PySide6): the engine runs in a `QThread`; events reach the UI thread through queued signals; output is shown
  live, line by line, per step; buttons run / stop / retry / extras. TUI (Textual): the same engine in a worker.
- **A view-model between the events and the UIs** (2026-12-01): plain Python, no Qt, no Textual; it folds the events
  into the run state (step tree, status, per-step log, available extras, runnable-here reasons) and exposes the
  commands (run, stop, retry, extra). The TUI and the GUI only draw it and forward clicks: a change of the domain is
  made once, not twice, and the view-model is tested without a display.

### B19. Errors: always reported, never a crash

- **Expected failures are results**, not exceptions: a command failing, a download missing, a tool absent, a dirty
  repository under `strict`: `Diagnostic(level, code, message, step_id, hint)` in `Result[T]` (B2).
- **A guard at every boundary**: each step handler, each sink, each CLI command, each TUI / GUI action. An unexpected
  exception becomes "internal error in `<step>`: this looks like a csorchestrator bug", with a **bug report** written
  to the workspace (traceback, csorchestrator version, step, plan excerpt, host, Python, the last events) and its path
  shown; the run ends cleanly or goes on if the profile allows it. A failing sink never stops the run; a GUI error
  never kills the engine.
- **Tests inject faults** at every boundary (a handler, a sink, a UI action raising) and check the guard: no crash,
  a report.

### B20. Local releases (2026-12-01)

A local run and a GitHub run already do the same checkout, download and build; only the release is GitHub's. Make it
a step like the others, with a **ReleaseStore** as its target (B5):

- **Publish locally**: the `release` step writes into the workspace, `<workspace>/release/<project>-<version>/`
  (user, 2026-12-11: no hidden folder, no store outside the workspace): the manifest and the archives, flat, **the
  same files as a GitHub release's assets** (S3f's workflow makes the same folder, S7 uploads it as it is). Copying
  it elsewhere is the developer's. Version: the recipe's (a tag's with S7); a local release is made again whole.
- **Provenance**: the manifest records `store = local`, and for every repository built its ref, commit and whether
  it had local changes (allowed locally, recorded).
- **Consume locally**: a provider takes a release folder from `cs-workspace.local.toml`
  (`[providers.third_party_base_libs] folder = "../third_party_base_libs/_csw/release/tpbl-1.0.0"`, as a checkout's
  `path`); read as a downloaded release is (sha256 checked the same way). Every run shows the warning; the `ci` profile and a tag
  build refuse a local store.
- **Consistency at configure**: a chain of local releases must agree: if csfoundation was released locally against a
  local third_party_base_libs, its consumer uses that one too (from the manifests' provenance), else configure stops
  with both versions named.
- **Use**: rehearse the release train locally (third_party_base_libs → csqt6 / csopencvcpu → csfoundation →
  csoptimization → applications) before pushing tags; later `ecosystem release --local` (S8). Per-library
  selection and multi-project runs stay in the parking lot (§8).

### B21. Types, not strings (2026-12-02, S0c / S0d)

Decisions are made on types, never on strings: a closed set is an enum or a union matched exhaustively; an open one
is an interface with methods a kind of step can implement (targets, action choices, scopes, resources). `None` means
"no such data", never a category. Strings are user identifiers (step ids, tags, action names), validated, and prose.
**No mini-languages**: no compound string parsed later (`"id:action+action"`, `"id@variant"`): in code the types are
built directly, in a text format the structure is the format's own (TOML tables and lists, CLI options), each value
one identifier, an unknown key an error. A step's identity is fields (`StepKey(id, scope)`); diagnostic codes are an
enum per module.

### B22. The repositories and the releases, from csorchestrator (idea of the user, 2026-12-15; proposed, to agree)

The daily git work by our rules, from the GUI, the TUI and the CLI: are all the sub-projects on a tag, tag them, make a
candidate, promote it. **Feasible**, and most of the parts are there: `foundation.git` (status, remote refs and tags,
ancestors), the checkouts' state, the manifest with the commit of every source, and a promotion that is only a tag pushed
(the generated workflow does the rest). What is new is writing to the remotes, and reading GitHub's runs and releases.

**Principles**

- **A check, then the plan, then a confirmation.** Each action first says what is wrong and the exact git commands it will
  run; nothing is pushed before a yes. No "ignore" button: what a rule refuses is done by hand.
- **Never**: a force push, a branch or a final tag moved or deleted.
- **The workflow stays the only one that publishes.** csorchestrator pushes tags and branches, never a release.
- **The commits come from the manifest, not from the disk**: the libraries of a release are tagged on the commits its
  candidate was built from, whatever is checked out now. It is the manifest of the GitHub release, downloaded: no local
  build is needed.
- **Several repositories are not one transaction**: a push may fail halfway. Each repository shows done or not; the same
  command again does what is left (a tag already on the right commit is done; on another commit, an error).
- **The rules are data of the recipe, not cscosine's names in csorchestrator**: the trunk, the branch of the last final, the
  form of a topic branch; per repository, how it is tagged (its own version, a fork's `-cs.N`, not ours: never). Defaults
  for a project that says nothing: view only.
- **The CLI first** (`csorchestrator repos`, `csorchestrator release`), the windows over the same view-model, so the release
  train's script and the agents use the same checks.

**The window "Repositories"**: a row per repository (the project, then those the recipe checks out) with its branch, local
changes, ahead / behind, the recipe's ref (branch, candidate or final), the tags on its commit, its version and the next
tag; at the top, what stops a release ("csLie: at `main`, 2 commits after `v0.3.1`").

**The actions**

| Action | Checks first | Then |
|---|---|---|
| Release candidate | `main`, clean, pushed, its CI green; the version not released yet; the providers published | tag `v<version>-rc<next>`, pushed |
| Promote | the last rc published, on the same commit; its providers' finals published | tag `v<version>`, pushed; the run followed; then `stable` fast-forwarded |
| Tag the libraries | the release's manifest; each library's version against its last tag; its commit on `main` | a table to confirm; a tag on each commit, pushed; one already tagged is left |
| Topic branch | every repository chosen clean | the same `feature/<topic>` in each; the recipe's refs stay an edit of the developer |
| Push | not behind, not forced | `git push` of the repositories chosen |

**A commit** comes last, if at all: the diff, the hooks' output and a good message are the editor's work, and a worse copy
of it adds little; meanwhile a button opens the repository in VS Code (S2i has the opener).

**Slices**, each with the CLI, the GUI and the TUI, tested on local bare remotes: **G1** the view and its checks, read only
(useful at once, no risk); **G2** candidate and promote; **G3** tag the libraries; **G4** branch and push. A train over
several projects is S8's `ecosystem release`, on the same functions.

**When**: after the first final is promoted by hand on GitHub (the steps must be known before a button does them), G1-G3
before the release-train script for 1.0, which then uses them. Not a condition for 1.0.

**Open, to decide later** (user, 2026-12-15: the plan recorded, nothing agreed yet): where the rules are written (proposed: the recipe); how GitHub is read (proposed: `gh`,
already signed in on the developer's machine, no token of ours); whether a candidate may skip a green CI (the rules allow
it in a hurry; proposed: a warning to confirm); whether the libraries are tagged at each candidate or only at the final
(proposed: the final, as today).

### B23. What a build takes from the machine is declared (2026-12-17, with the user; redesigned 2026-12-18)

**The problem**, found by following `GETTING-STARTED.md` in bare containers: csImgTracker did not build on a clean Ubuntu
(22.04, 24.04, 26.04), since its providers did not declare all they need. GitHub's images have those packages, and the
smoke tests run on the runner that built, so CI was green: a missing declaration is found late, by a consumer, and a final
cannot be changed.

| Where | Not declared | How it showed |
|---|---|---|
| third_party_base_libs, cpptrace | `zlib1g-dev`: its libdwarf turns zlib and zstd on only when it finds both at its build, then its package looks for zlib in the consumers. Without zlib, the same recipe silently makes another package | The consumer does not configure |
| csqt6 | `libpcre2-16-0`, ICU and others: what Qt's own programs and base libraries link. Its check looked at the xcb plugin only | `moc` and `uic` do not start |
| csqt6, Windows | OpenSSL (`libcrypto-3-x64.dll`), of the runner: the OPC UA plugin (`plugins/opcua/open62541_backend.dll`) links it | Nothing yet: nobody uses that plugin |

The first two are declared on `main` (third_party_base_libs `1ed3a48`; csqt6 `6.12.0-cs.2`, not tagged).

**Dropped** (2026-12-18, user): the two checks first agreed (what the build found in `CMakeCache.txt`, what the binaries of
the package need), tried on this PC on 2026-12-17. Heuristics for every system, false alarms (`tbb.h` read by Clang's
libstdc++, OpenGL's and GTK's found and not used) and a list of exceptions (Qt's plugins nobody uses): they check the
declarations, not the result. Dropped with them: the exceptions in the recipe, comparing csCMake's list of what a deployment
needs with the declarations, hiding the runner's extras from every configure, csqt6's `check_packages.py` (once its sample is
there).

**Instead: the smoke tests run on a clean machine**, as the user's machine would be: only what the recipes declare, the
failure's own message says what is missing (`libtiff.so.5: cannot open shared object file`, `Could NOT find ZLIB`). What a
project wants promised, it tests; what no test uses is not promised (Qt's JPEG plugin: csqt6's sample loads a JPEG).

| | What it covers |
|---|---|
| A | A library the package loads is missing (Qt's `libpcre2-16`, OpenSSL on Windows, the C++ runtime of MSVC) |
| B | A plugin loaded at run time needs a missing library (Qt's image formats): if the test uses it |
| C | A development package a consumer needs to configure or build (`zlib1g-dev`) |
| D | A tool of a provider does not start in the consumer's build (`moc`) |
| E | The install rules of a package are wrong (a header not installed, a wrong `find_dependency`, a target not exported) |

**The recipe API** (additive; agreed with the user 2026-12-18, everything named in the recipe):

```python
cs_cmake = p.repo("csCMake", ref=CSCMAKE_REF)
vis = p.repo("csVisOpenGL", ref="main").build(...).publish()

# built by the repository's own build, published: the archive just made, run on the runner and on a clean machine
vis.deployment("sample").smoke("bin/csVisOpenGLSample", "--smoke", requires=smoke.qt_gui())

# the same folder as a project of its own, built alone against the package just made, never published
sample = p.consumer("csVisOpenGLSample", folder=vis.folder("sample"), checkouts=[cs_cmake])
sample.build(CsCMake(RELEASE)).depends_on(vis, qt["qt6"])
sample.deployment("sample").smoke("bin/csVisOpenGLSample", "--smoke", requires=smoke.qt_gui())

# csqt6: the sample is a folder of the project, Qt's repository is upstream's
sample = p.consumer("qtSample", folder=p.folder("sample"), checkouts=[cs_cmake])
```

- Each declaration has one job and runs the fewest tests for it (the table below; user, 2026-12-18). No choice of machines: one
  parameter reduces it, `smoke(..., clean=False)`, the runner only, for a test that cannot work on a clean machine. `describe` and the
  names of the workflow's steps say each test and where it runs.
- `p.consumer(name, folder=, checkouts=)`: a folder taken as a CMake project of its own. `folder=`: a repository's
  (`repo.folder("sample")`) or the project's (`p.folder("samples/fmt")`). `checkouts=`: the repositories put in its workspace's
  `src/`, the objects `p.repo` returns, so a ref is said once; `CsCMake` without csCMake there is an error. Several consumers per
  project, beside the deployments of its applications.
- A consumer has the calls of a repository but `publish`: `build` (no default), `depends_on` (packages of this recipe, an error
  when not published, or of any provider; theirs follow by the manifests), `system`, `deployment`.
- A repository's deployment is published, a consumer's never. A deployment's name is unique in its repository or consumer, no longer in
  the project (the two above are the same `cs_deployment(sample ...)`).
- A provider only consumers use is not in the release's manifest: the project's users would inherit its version.

| Declaration | Its question | Smoke tests |
|---|---|---|
| `repo.deployment(...)` | Does the archive we publish run? | 2: the archive just made, on the runner, then on a clean machine |
| `p.consumer(...)` | Can a user build with our package, and run the result? | 1: built on a clean machine with the tools, run on another clean machine |

So an application has 2, a sample that is not published 1, csVisOpenGL's sample 3 (published too: who downloads it sees what the library
does, user). The run on the runner takes seconds and says whether the deployment is broken or something is not declared; both run, also
after a failure. A consumer is not built on the runner too: the clean build finds the same and more.

**No recipe in the sample**: it would say csCMake's version again, name a release of the library that does not exist yet, and
bring Python and git to the clean machine. The sample is a csCMake project on the `standalone` layout (checked), as the
applications; csorchestrator copies it out of its repository and fills its workspace from what is on the disk:

```text
<copy>/sample/                  CMakeLists.txt, CMakePresets.json, csCMakeProjectSetup.json, sources
  _csw/src/csCMake/             the checkouts, copied from the workspace (the commits used: not cloned again)
  _csw/libs/<variant>/csLie/    the package, unpacked from the archive just made
  _csw/libs/<variant>/...       the providers' packages, as the manifests say
```

Its `CMakeLists.txt` works alone and added by the library (`PROJECT_IS_TOP_LEVEL`: CMake's, set by `project()`):

```cmake
cmake_minimum_required(VERSION 3.31)
include(csCMakeSetup)
cs_macos_deployment_target(13.3)
project(csLieSample VERSION 1.0.0 LANGUAGES CXX)
if(PROJECT_IS_TOP_LEVEL)  # in the library: the library's project, else a csLieSample package is installed with it
  include(csCMake)
  cs_initialize_project(NAMESPACE csLieSample CXX_STANDARD 17 DEFAULT_CONFIG Release)
endif()
cs_add_executable(csLieSample)
if(NOT TARGET csLie::csLie)
  cs_find_package(csLieSample PRIVATE csLie REQUIRED CONFIG)
endif()
# sources, links, cs_deployment
```

A sample that needs more than its library (Qt for csLie's) is not added by the library: only built alone. Tried on 2026-12-18 with a toy library
(Ubuntu 22.04, GCC, Release): in the library, alone, alone in a bare container without git or Python. Not tried: Windows, macOS,
multi-config generators.

The samples are the user's: written by hand, optional for each library; also the reference of the library for who learns it.

**What runs**:

| | Built | Run |
|---|---|---|
| A repository's deployment | On the runner, as today | On the runner, as today, then its deployment archive as it is, unpacked on a clean machine: `install-system-packages.sh`, then the test |
| A consumer | On a clean machine with the tools only (the compiler of the variant; CMake and Ninja as Kitware's own binaries, which bring no package) and the declared packages | Its deployment archive, the only thing that passes, on **another** clean machine (Linux: a second `docker run --rm` of the bare image): its `install-system-packages.sh` and what the test requires, then the test (what the tools brought, `libssl3`, `libxml2`, ... cannot hide a need) |

| System | The clean machine |
|---|---|
| Ubuntu | Bare `ubuntu:<release>` containers, `docker run` in the same job, the folder mounted at the same path |
| Windows | Built on the runner with a minimal `PATH` (Visual Studio, CMake, Ninja, `System32`); run in a `servercore` container of the runner's release, with the runner's `opengl32.dll` and `glu32.dll`, which it lacks (tried 2026-12-18: a missing DLL ends the program at once; Qt not yet, with D4 and D5). In a workflow only the variants on `windows-2022`, when there are any: the image of `windows-2025-vs2026` has no container, 5 minutes of download each time. Not caught: C and D when the runner gives what is missing at the build |
| macOS | The runner with Homebrew, `/usr/local` and `/opt` hidden: the system itself is sealed and the same on every Mac |

The same job for all: another job has the same image, with the same extras. On Windows and macOS the workspace is renamed while a
clean test runs (a path to the build folder left in a package would work otherwise), and before the run the consumer's own folder too.

On a developer's machine, `run -p smoke`: the clean machines on Linux with Docker. Elsewhere a deployment has its first test, the clean one
skipped with a warning; a consumer is built and run on the machine as it is, with a warning that it was not clean (csorchestrator never
installs or hides anything on a developer's machine). On GitHub nothing is skipped: a clean machine that cannot start is a failure.

**The deployment says what to install** (csCMake): on Linux `install-system-packages.sh` (the packages only: none that
another of the list brings; `apt-get install --no-install-recommends`, `sudo` when not root, a warning on another Ubuntu
release) and `README.md` (the deployment, its Ubuntu release, the script or its command by hand) **instead of**
`system-requirements.txt` (user, 2026-12-18: compatibility not kept, nothing really deployed yet): csCMake 2.0.0. Windows and
macOS: the `README.md` only, nothing to install (the C++ runtime of MSVC is in the deployment; with `MSVC_RUNTIME OFF` the
README says the Visual C++ Redistributable). The clean run uses the script: every build tests what the user will do.

| # | Step | Status |
|---|---|---|
| D1 | csCMake 2.0.0: `install-system-packages.sh` and `README.md` in the deployment, `system-requirements.txt` gone; the page of a library's sample (its `CMakeLists.txt` above) | done (2026-12-18): csCMake `1382403`, no tag |
| D2 | csorchestrator: the second run of a deployment, `clean=False`, the clean machine of each system, locally and in the generated workflow; the run by the script; the Windows container tried on GitHub first | done (2026-12-18): csorchestrator `5d14b6d` and `df9eefd`, version 1.1.0, no tag; passed on GitHub by its own smoke (a plain OpenGL program, five variants), its CI green on every system |
| D3 (under way) | csorchestrator: `p.consumer`, `folder()`, its workspace prepared, built alone on the clean machine; the names of deployments, the providers of consumers out of the manifest; `v1.1.0` (on csCMake 2.0; a candidate first, the final once csqt6's sample and csImgTracker passed with it), the documentation and the usage skill with it | on `feature/consumer` (2026-12-18): csorchestrator `3838dda`, with the documentation and the skill; green on Linux; Windows and macOS being tried by `smoke-github`, run 50333871725; then `main`, and the candidate |
| D4 | The samples: csqt6 (a small GUI program: JPEG, TIFF and the modules promised; `check_packages.py` deleted; the OPC UA plugin without the runner's OpenSSL), third_party_base_libs (one for each library), csfoundation and csoptimization (one in each library's repository; csVisOpenGL's, there already, on this form and still published) | todo |
| D5 | csqt6 `v6.12.0-cs.2-rc1` (about 5 hours on GitHub) | todo |
| D6 | The train of the candidates again, on csCMake 2.0 and csorchestrator 1.1 (about 8 hours): csImgTracker's smoke test on the clean machines replaces the run in bare containers by hand | todo |

## 4. Target architecture

```
application   CLI · TUI (Textual) · GUI (PySide6) · view-model (B18) · generators (github; others assessed)
api           Project · Repo · Provider · Builder (CsCMake, Script, custom) → compiles to steps     (B13)
toolbox       solved CI / system problems: msvc_dev_env, free_disk_space, software_opengl, cuda_toolkit… (B16)
engine        Planner (the plan of a run: graph, topological order, runnable-here)
              Profiles (default + local) · Selector · Workspace (B12, cs-workspace.local.toml)
              Executor (thread-safe, cancellable) · Policy (effects) · EventBus / sinks · RunRecord · guards (B19)
backends      local · github                                         ← handlers per step type
stores        GitHubReleases · LocalFolder                           ← ReleaseStore
domain        Project · Step (id, tags, inputs, outputs, effects, when, actions, extras) · Variant / Matrix
              Plan · Profile · Event · Diagnostic · Result · Secret / Param / MatrixVar
foundation    file system, git (plain subprocess), hashing, HTTP cache, process groups
```

The import-linter contracts follow the layers; `domain` stays free of I/O; the engine never imports Qt.

---

## 5. Roadmap (2026-12-01, revised: vertical slices)

R0′ on the current code, then the new core **in slices**. Each slice adds one kind of step **end to end**: domain,
local handler, GitHub translation (a snapshot of the generated YAML; run on GitHub from S7), the view-model, the TUI
and the GUI, and it runs on the **smoke project**. Real projects move only after S6 (S7). The current csorchestrator
(0.1.x) stays as it is for the projects until each migrates.

**Where** (2026-12-01): the new core on a `next` branch of csorchestrator, package version 1.0.0-dev; `main` keeps
0.1.x for the pinned projects, until `next` is merged at the first migration.

**Reference** (done 2026-12-02): `migration/reference/<project>/` on `next`, read-only, out of lint (its own
`ruff.toml`): each consumer's `<name>_project.py`, `<name>_config.py` and generated workflow (and the local `utils/`
of csqt6, csopencvcuda), with the commit they come from (`migration/README.md`); `migration/` goes when every project
is on 1.0. No output snapshots (decided 2026-12-02): 1.0 may change the outputs, it must offer every feature these
files use, and more. The special cases (Qt, CUDA, Mesa, MSVC,
disk space) are read from there into the toolbox (B16).

**Smoke project** (grows with the slices, under `tests/smoke/`, offline): local bare repositories as `file://`
remotes; three tiny csCMake projects (`smokeA` ← `smokeB` ← `smokeApp`); a smoke provider that releases to a
`LocalFolder` store and a smoke consumer that downloads from it (B20); fake steps for the engine and the UIs.

| # | Slice | Content | Smoke project | TUI / GUI | Estimate |
|---|---|---|---|---|---|
| R0′ | On the current code | **Done 2026-12-02**: a CHANGELOG; csorchestrator **v0.1.4**, the release archives without duplicates (each path once, symlinks kept; ~60% smaller), every project's `main` on it; the reference recipes on `next`. Dropped: the checkout quick fix (to S1, B12 amendment), the output snapshots (features, not outputs). The §7 tracker fix rides with the next release train (`TODO-org.md`) | — | — | done |
| S0 | Skeleton | **Done 2026-12-03** (S0a-S0f, below): `next` branch, reference folder; domain (Step with actions, extras, effects; Plan, Profile, Event, Diagnostic, Result); executor thread-safe and cancellable (process groups); event bus, console sink, run record; guards and bug reports (B19); minimal profiles (`all`, one local); the view-model | fake steps: `Sleep`, `Shell`, `Fail`, `Raise`, `LongOutput`, one with an extra | thin shells: step tree, log pane, run / stop, extras as buttons | done |
| S1 | Git | **Done 2026-12-04** (S1a-S1i, below): checkout with the B12 policies (`ls-remote`, parallel, plain git), extras `status` / `sync` / `reset`; `cs-workspace.local.toml` (`path`, `ref`); GitHub: the checkout step | bare repositories, a dirty one, one on a feature branch | repository state per step, `reset` confirmation | done |
| S2 | CMake, csCMake | **Done 2026-12-10** (S2a-S2i, below): first the sources under `src/` (B14: csCMake's `src` layout, the inner repositories and forks moved to it); the CMake step with actions per configuration (configure, build, test, install, fresh, clean); csCMake workspace folders (B14); the graph, topological order, `describe --graph` | `smokeA` ← `smokeB` ← `smokeApp` | per-configuration buttons, profile `build-all-debug` | done |
| S3 | Releases, local and GitHub | **Done 2026-12-13** (S3a-S3g, below): archives, the manifest (one format, 1.0's: dependencies, test dependencies, provenance; no reader of 0.1.x's, user 2026-12-10: every library is released anew on 1.0), sha256; ReleaseStore `LocalFolder` and `GitHubReleases`; the provider download from either; **local releases** (B20) | smoke provider releases locally → smoke consumer downloads it | store shown per provider, local-store warning | done |
| S4 | Configure | **The variant part done 2026-12-11** (below); `plan.json` dropped (user, 2026-12-14: the plan is made at every run, the workflows are generated offline; a saved copy could only be stale). Runnable-here per variant and step, `describe` / `generate` offline; choosing variants: `--variant` in the CLI (by name or compiler), variant toggles in the GUI / TUI like the configurations' (S2e-1: off for the session, retry and the selection's actions run on the variants on); the smoke recipe lists every variant of the host's OS (gcc and clang on Linux) instead of guessing one | a variant not runnable here; two compilers on one host | not-runnable steps greyed with the reason; variant toggles | 1–2 weeks |
| S5 | System | **In part 2026-12-14** (system packages, the quality checks, disk space, Mesa; below); left: scripts with check and verify (CUDA); `doctor` after 1.0. Effects and policy, the pre-flight; system requirements in the manifest (packages, scripts with check and verify); `doctor`; the toolbox ported from 0.1.x (B16) | an apt / brew requirement, a script requirement | pre-flight dialog | 2 weeks |
| S6 | Project API, reports | **The project API and `standard_profiles()` done**, built with S2-S5; left: the Markdown report; `generate vscode-tasks` dropped (four fixed tasks in the template instead). B13 (`Project`, `Repo`, `Provider`, `Builder`) compiling to the slices' steps; the default profiles complete; Markdown report (B10) | the smoke recipes rewritten with the API | profile picker | 2–3 weeks |
| S7 | GitHub, migration | **In progress** (the projects moved: below and "Before the 1.0 release"): the `ci` profile's workflow run on GitHub (caches, quality job, release job); the consumers one at a time (csfoundation first, then csoptimization, third_party_base_libs, the applications, csqt6 / csopencvcpu / csopencvcuda with builders), each checked against its reference recipe (every feature it uses); the release train rehearsed locally (B20) before its tags; `*_config.py` dropped with each project's move (its providers released anew on 1.0) | — | used on the real projects | 4–6 weeks |
| S8 | Beyond | the GitLab / Jenkins feasibility assessment (written), `deps outdated / bump`, `ecosystem release` (also `--local`), SBOM; before it, the repositories and the releases from the GUI (B22) | — | — | as needed |

### S0, as built (2026-12-03)

`next`, commits S0a-S0f; tests green on Linux, Windows, macOS, Python 3.11-3.15. The layers of §4 with
import-linter contracts (each toolkit only in its shell: Textual in `application.tui`, Qt in `application.gui`).

- Domain: `Step` (id, scope `Common` / `PerVariant`, tags, `needs`, default action and extras with effects,
  `validate()`, `claims()`), `StepKey(id, scope)` as fields, `make_plan` validating the whole recipe at once (claims
  across steps, `Reused` for the same work, plan rules), typed profiles (`Selection`: target, actions, variants).
  **Phases dropped**: order by `needs`, grouping by tags, conditions per step.
- Engine: `Executor` on a worker, the backend's preflight first, every call guarded (bug reports), commands in their
  own process group killed with their tree on a stop (the step `interrupted`); `EventBus` (a failing sink dropped and
  told at once); the run folder per run (`record.json`, a log per action), `RunHistory` (the last 50 kept).
- Application: `Session` (plan a profile, start a run: the CLI and the view-model alike; the run record subscribes
  first); CLI `run`, `describe`, `runs`, `tui`, `gui`; `RunViewModel`: a snapshot the shells draw, commands returning
  `Started` / `Done` / `Refused` / `Confirm` (the UI asks, `go()` on a yes), **wake-then-pull** (the UI is woken once,
  then takes the coalesced changes on its own thread); `presentation` (the words and marks of both shells). The
  extras `[tui]` and `[gui]` are also in `[dev]`: setup and CI have them, the GUI tests run offscreen (on Linux
  runners skipped until the template installs `libegl1`, which Qt loads even offscreen).
- Agreed for later:
  - `Recipe.backend` is an S0 shortcut: from S1 the backends are csorchestrator's (`local`, `github`; the command
    picks one), a project's own step kinds come as `Recipe.extensions` registering their handlers per backend (a
    missing GitHub handler fails the preflight).
  - Interactive steps (S5, `PRIVILEGED` / `INTERACTIVE`): under a pseudo-terminal (POSIX `pty`, Windows ConPTY),
    output in the log pane, an input line writing to it; never in CI. Today stdin is closed.
  - The GitHub translation (S7) goes through the executor: the GitHub backend's handlers write workflow fragments
    into its `BackendRun`; same guards and diagnostics as a run, failing first and loud.
  - S2: a test that every known step type has a handler in each backend supporting it; the build configuration in
    the scope; claims and reuse per action (Ninja configures per configuration, Multi-Config once; build / test /
    install always per configuration).

### S1, as built (2026-12-04)

`next`, commits S1a-S1i (last `845e9d5`); took one day against 1–2 weeks. The GUI and TUI tests mandatory (Linux CI installs Qt's libraries, template v1.5.0).

- Foundation: plain `git` through `foundation.process` (`ls-remote`, fetch, checkout, status; URLs normalised, SSH /
  HTTPS / `file://` of Windows paths; an HTTPS token as a header from the environment, never in the URL or on disk).
- Backends are csorchestrator's, `local` and `github` (the command picks one); a project's own step kinds come as
  `Recipe.extensions` (handlers per backend). **Backends stay closed** (user, 2026-12-04): no plugin backends until
  the step kinds are stable, S8 with GitLab / Jenkins; extensions can already come from any package.
- `Checkout`: modes `update` (default; fails on dirty, other branch, local commits, no fast-forward), `keep` (as it
  is, no network, a warning), `clean` (wipe and clone, confirmed); clones complete or absent; `depth`, `secret`;
  extras `status`, `diff`, `clean`. GitHub: an `actions/checkout@v6` fragment, a snapshot test; the output command
  waits for S7 (user).
- The developer's choices replace step fields before the plan: run-wide `--mode`, then per checkout (by step id) a
  profile's `repos` modes, `[repos.<id>]` of `cs-workspace.local.toml` (`mode`, `ref`, `path`: one's own checkout,
  `keep`, never cloned or cleaned), the UI's session choices. `csorchestrator status`.
- Concurrent kinds (`Step.concurrent`): consecutive ones without `needs` between them run in a pool of 6.
- **Groups** (user, 2026-12-04): `Step.group` is a view and a selection, not an order (phases stay dropped):
  consecutive steps of one group, more than one, under the group in the tree; Retry and shared extras on the group;
  a profile selects `{ group = ... }`.
- `samples/tpbl_preview/`: six third_party_base_libs checkouts, to try the slices on real repositories; it goes at S7.
- **S1f** (user, 2026-12-04, B12 and B7 amendments): checkout `reset` instead of `clean` (no new download), `delete`
  of a step's own folders from its claims, `clean` by area of the workspace (`src`, `all`; `build`, `install`,
  `libs`, `deploy` come with their steps in S2 / S3), a dry run first; `depth` a developer choice, `depth=1` on the
  tpbl preview's tags; a checkout's preview (each value with the recipe's when a choice changed it, the state on
  disk, what the next run does; no network), in the details and `describe`. No run-wide mode in the shells (user): the bar holds the run's controls, a step kind's options
  are in the details of the selection; `--mode` stays on the CLI.
- **S1g** (user, 2026-12-04: every option in the UIs, none only in a file): depth, ref and one's own path in the
  details beside the mode (depth also for a group); a profile holds every `[repos]` choice; Save… and a question on
  close save the session as a new profile, appended to `cs-workspace.local.toml` (`engine.save_profile`: any
  profile, read back before writing).
- **S1h, the UI says what it does and what is wrong** (done 2026-12-04, `d5fa50c`, `232166c`; before S2 adds the
  builds' details and problems to the same frame):
  1. Origins: each checkout value says where it comes from (recipe, profile, the developer's file, chosen here);
     a changed value highlighted in the details, a marker on its step in the tree, a count on the group.
  2. The details as sections of fields (step, plan, checkout, on disk, next run, last runs, writes), not plain
     text: the view-model gives sections and fields with a tone, each shell draws them (a form in the GUI, Rich
     tables in the TUI).
  3. A problems panel: every error, warning and notice (the plan; before the run, what the preview predicts, e.g.
     `update` failing on a modified checkout; the run; changes on disk), grouped by group and step, a level filter,
     counts in the status bar; selecting one selects its step.
  4. The checkouts read again when the window gets the focus, and what changed since the last run.
  5. Clean with local work: after the usual confirmation, a second and louder question for the checkouts kept, one
     checkbox each (unchecked; "Keep them" the default), counts per checkout (modified, untracked, commits not
     pushed), the lists in a details window (scrolling, capped, open the folder, the `diff` extra), never inline.
  Also (user): the mode and depth boxes say what their default gives and from where, and offer the recipe's value;
  Undo here and Recipe values for the selection and for every checkout.
  As built: the problems come from `presentation.problems` (plan, next run, run, on disk); the second clean
  question offers Details and Open folder, not the `diff` extra (a modal dialog hides the log).
- **S1i, choices belong to a profile** (user, 2026-12-04; done): leaving a profile (another one picked, the window
  closed) with choices not saved asks: Save (overwrite; one's own profiles only), Save as… (a new name), Discard
  (back to the profile as saved), Cancel. A Profile menu beside the picker: Save, Save as…, Duplicate…, Rename…,
  Delete (confirmed; own profiles only; a recipe's profile can be duplicated). A saved profile stands alone: no
  description or comment naming the profile it came from. Overwrite, rename and delete edit the developer's file
  by its tables (`[profiles.<name>]`, `[profiles.<name>.…]`, the comment above), the rest kept as it is, read back
  before writing; a profile written another way is refused ("edit it in the file"). No new dependency.
  Also (user, 2026-12-04, from a test of S1h where a typed ref was never applied): the ref and path fields apply
  when left, not only on Enter; a value typed and not applied is marked so, and Run with one asks first. Each run
  records the checkout values it used (ref, mode, depth, folder, and where each comes from) in its `record.json`,
  shown for a past run: what a run actually used is read, not guessed.
  As built: the Profile menu also has Discard choices; Run with a typed value does not ask, because leaving the field
  to click Run applies it.
- Agreed for S2: the `src` layout of csCMake first (B14); the workspace and a start screen (recent workspaces);
  composing a selection of steps in the UIs, saved with the profile; the shells' deletes off the UI thread when the
  build areas come (`build`, `install`).
- **Open after S1, fixed in the next iteration** (user, 2026-12-04; F1, F2 and V1 done 2026-12-07):
  - **F1, model, control, view** (done 2026-12-07, csorchestrator `6c9f8e3`..`2e480d4`): the view-model holds the
    state and the commands, `presentation` every word and mark, the shells only draw. F1a: the choices form
    (`choices_form`: editors, place, values, pending; `pick_choice`, `type_choice`). F1b: the selection and Follow
    (`select`, `set_follow`; a run follows again). F1c: every word in `presentation`, the profile actions a
    `ProfileAction`, the resets a `Reset` (`reset_choices`); `tests/application/test_shells_draw_only.py` fails on a
    sentence in `gui/` or `tui/`. F1d: the TUI's choices on the rows of their values, as the GUI's; the options no
    longer repeat the row's name. Left in the shells as forwarding: which call a Clean or Profile menu entry makes.
  - **F2, Defaults** (done 2026-12-07, `21b012b`; user): Recipe values is gone (a saved profile pinned copies of the
    recipe's values). Defaults takes the selected checkouts' choices made here back and takes them out of the
    profile being edited (saved with it): the recipe, then `[repos.<id>]`, which still applies. Undo here puts
    them back in the profile. The folder row's "workspace folder" chooses the workspace's folder over one's own
    checkout of `[repos.<id>]`: the session's only, because `[repos]` is over every profile (not unsaved; kept
    across a Save). The mode and depth pickers keep the recipe's value, field by field.
  - **V1, submodules** (user, 2026-12-04; done 2026-12-07, csorchestrator `1db2433` V1a, `e172a85` V1b): the
    checkout step cloned without submodules; the nanobind fork (`cscosine/nanobind`, `v3.1.0-cs.1`,
    third_party_base_libs) works around it with commit `86c5ce8`, `ext/robin_map` vendored as plain files and
    `.gitmodules` dropped, so each upstream sync copies the newly pinned files by hand. Now `Checkout.submodules`:
    `Submodules.NONE` (default), `Submodules.ALL` or paths, each recursive, at the pinned commits and the checkout's
    depth, the secret applied. Locally: a clone brings them before it is put in place; `update` moves them to the
    new pins; `reset` also drops their local work; `keep` leaves them; a dirty submodule is local work. On GitHub:
    all by `actions/checkout`'s `submodules: recursive`; paths by a plain `git submodule update` step after it
    (the action takes no paths), the secret as an extra header for that command; a private submodule there is
    verified with S7's first real workflow. In `describe`, the details, the claims and the run record. Checked by
    hand on the fork's upstream tag `v3.1.0` (robin_map at `4ec1bf19`, depth 1). Next for the fork (user's call,
    suggested with third_party_base_libs' move to 1.0, S7): `86c5ce8` dropped, `v3.1.0-cs.2`, `submodules=` in the
    recipe. csqt6 stays on `init-repository` (Qt's own selection of modules), to be weighed at S7.
- Open: the template's mypy exclude misses a nested `_csw` (`(^|/)_csw/`): `cs-project-template/TODO.md`
  (2026-12-09; csorchestrator ignores `tests.smoke._csw.*` meanwhile).

### S2, as built (2026-12-10)

- **S2a, the `src` layout** (2026-12-07, csCMake `feature/src-layout` at `5d89bf3`, CI green): layouts `src` /
  `src-short` (B14, "As built"), csCMake 1.4.0, on its `main` and released as
  `v1.4.0-rc3`; its final is still to make.
- **S2b, the graph** (2026-12-07, csorchestrator `fcacb37`, CI green): `needs` may name any step of the recipe;
  `make_plan` orders the steps so each runs after the steps it needs, keeping the recipe's order wherever the needs
  allow (a recipe already in order runs as before); a cycle is an error before the run, naming its steps
  (`plan.needs.cycle`). Runs, `describe` and the UIs' tree follow that order. One layout
  (`application.graph.layout`, `ViewState.graph`) drawn everywhere: `describe --graph` prints its layers,
  `--graph mermaid` a Mermaid diagram (with `-p`, what the profile runs); the GUI's Graph tab a box per step coloured
  by status and an arrow per need; the TUI the layers instead of the tree (`v`). A click on a step selects it.
- **S2c, the CMake step: the design** (agreed with the user, 2026-12-09):
  - csCMake's facts (`feature/src-layout`): a variant is one csv1 id (`presets/csv1/variants.json`: host, OS
    version, architecture, compiler, generator, single or multi-config, its configurations); presets per
    configuration `<v>-<config>` (configure; Multi-Config one `<v>` for all), `build-`, `install-`, `test-<v>-<config>`;
    folders `build/<v>/<project>/<config>` (Ninja) or `build/<v>/<project>` (Multi-Config, shared), and
    `install/<v>/<project>`, `deploy/<v>/<project>` shared by every configuration. **Correction to B7**: there is
    no `install/<config>`; an install is deleted per variant only.
  - **The configuration is an axis of the actions, not of the scope**: one `CsCMakeBuild` step per project and
    variant (the shared folders would make steps per configuration conflict, Multi-Config configures once).
    `Variant` gets typed parts (enums, spelled as csCMake: host, OS version, architecture, compiler, generator,
    multi-config from the generator; its name the csv1 id), filtered by name or by `compilers`; `Configuration` an open set (a name); `Step.configurations()`
    (none by default); `Selection.configurations` a filter (a step without configurations ignores it, a
    configuration no selected step has is an error); the plan entry holds the chosen configurations, the handler
    reads them in its context.
  - The step: csCMake's build in the domain (`CsCMakeBuild`: its checkout by step id, the variant, the
    configurations, the presets per configuration, the folders); csCMake's naming in `toolbox.cscmake`
    (`cscmake.build(id, source, cscmake, variant, configurations, needs)`, the seed of S6's `CsCMakeBuilder`).
    Its source is the chosen checkout's folder (resolved with the developer's choices); the checkout and csCMake's
    checkout are needs. Ids: checkouts keep their names, builds `build/<name>`.
  - Actions: `run` (default: configure, build, install, test, for each configuration selected; always configures),
    `configure`, `fresh` (`--fresh`), `build` (configures first only without a cache), `install`, `test` (never
    builds first), `clean` (`--target clean`, the cache kept), `delete-build`, `delete-install`, `delete` (claims,
    destructive, a dry run). Whatever their order in a selection, they run fresh / configure, clean, build,
    install, test (csCMake's order).
  - Claims: the build folder per configuration (Ninja) or one (Multi-Config), the install and deploy folders; the
    content `cmake <source> <configure preset>` (the same build twice is done once). Multi-Config configures once
    per run. The run record keeps the source, presets, configurations and folders.
  - csCMake in `<workspace>/csCMake`: until 1.4.0 a `Checkout` of `feature/src-layout` there; a release download
    with S3. `check()` (selected steps only): csCMake there, `cmake` found, the presets in the project
    (`cmake --list-presets=all`), the variant this host's (until S4's runnable-here; several matching variants all
    run unless a profile narrows them).
  - **A built checkout is in `<workspace>/src/<name>`**: the `src` layout finds csCMake, the workspace, `libs/`,
    `build/` and `install/` from the project's position (`${sourceParentDir}/..`, already in the include of its
    `csCMakeProjectSetup.json`); a preset's environment cannot be overridden. A path of one's own on a built
    checkout is an error before the run (hint: mode `keep` in the workspace's checkout); on a checkout not built it
    stays. A link `src/<name>` -> one's own folder was tried and rejected: `cmake --build --preset` run from Python
    sees the real folder (it worked only with `PWD` set; Windows junctions untested). The workspace link of B14
    is not affected (everything moves together).
  - **A build's source, two kinds** (user, 2026-12-09): a checkout (`FromCheckout("<id>")`, the `src` layout, in
    `<workspace>/src/<name>`: the libraries, the forks) or the project itself (`THE_PROJECT`, the `standalone`
    layout, the workspace `<project>/_csw`: the applications, csImgTracker and csSkiTracker; S6's `self_repo()`). A
    project build with `--workspace` elsewhere is an error (hint: the `workspace` setting of B14, which makes `_csw`
    a link: the project folder is not behind it, so csCMake finds everything). `check()` reads the include of the
    project's `csCMakeProjectSetup.json`: the layout must match the source (`src` for a checkout, `standalone` for
    the project), else an error naming both (e.g. a fork still on `sibling`). The project folder is never written
    (B14): a project build writes only under `_csw`.
  - GitHub: a workflow step per action and configuration, a snapshot test; the matrix job per variant with S7.
  - **No workflow presets** (user, 2026-12-09): 1.0 runs the configure / build / install / test presets one command
    each (actions alone, Multi-Config configured once, each command seen and checked). csCMake's workflow presets
    (`workflow-<variant>-<configs>`, the `-ALL` files, the quality checks' `workflow-<variant>-<check>`) are used by
    0.1.x only: removed from csCMake with `sibling`, in the major version once every project is on 1.0 (S7); the
    quality checks move to their own configure / build / test presets with S7's quality job. Only the layouts `src`
    and `standalone` are supported by the build (`Layout`); another one included is an error naming it.
  - Commits: S2c-1 the domain (typed `Variant`, `Configuration`, the configuration filter, plan entries); S2c-2
    the step, its claims, the local handler, `toolbox.cscmake`; S2c-3 GitHub, `describe`, the run record, the source
    from the chosen checkout.
  - The tpbl preview builds once its forks have a `src` layout commit and a `-cs.N` tag (the user's call); the
    smoke projects (S2d) check the builds end to end. The recipes list their variants by hand until S6's `Project`
    holds the matrix.
- **S2c-1** (2026-12-09, csorchestrator): configurations (`Step.configurations()`, `Selection.configurations`,
  `ActionRun` in the plan, `context.configurations`), `Variant.platform` of enums (`domain.platform`), variant filters
  by name and by compiler, the developer's file (`compilers`, `configurations`; its keys enums). General rule
  (user): enums wherever a set is known, no string literal repeated.
- **S2c-2** (2026-12-09, csorchestrator, `cfb0b0c`): `CsCMakeBuild` (`domain.cscmake_build`; user: the name says
  csCMake, its folders, presets and layouts are csCMake's; a plain CMake build or Qt's configure script would be
  other kinds, `CMakeBuild` kept for the plain one, not needed now), its two sources, folders and claims, actions in their order, commands built once for both backends; the local handler with its check before
  the run (`Handlers.checks`, `Places`) and its checks when it runs; the GitHub fragment (moved here from S2c-3: the
  test that every built-in kind has a handler in each backend needs it); `toolbox.cscmake`. Also `Step`
  `validate_against`, `deleted_by`, `actions_in_order`; `domain.workspace` for the workspace's folder names. Tested
  with a fake `cmake` / `ctest`; a real build waits for S2d's smoke projects.
- **S2c-3** (2026-12-09, csorchestrator, `c261d15`): `describe` of a build (its settings, `BuildSetting`, and its
  state on disk: configured per configuration, installed; `application.builds`); an action's configurations in
  `StepStarted`, on the console and in the run record; the record's keys one enum (`RecordKey`, read back by
  `engine.history`); a checkout's settings `CheckoutSetting`, shared by the record, the developer's file and the
  choices.
- **S2d** (2026-12-09, csorchestrator, `f0ca4cd`): the smoke projects `smokeA` <- `smokeB` <- `smokeApp` (flat csCMake
  projects in `tests/smoke/projects`, layout `src`), published to bare repositories by a smoke step (a changed file
  is a commit on top: the checkouts update), checked out with csCMake (GitHub, `feature/src-layout` until 1.4.0) and
  built in the host's variant (guessed by the smoke recipe until S4); profiles `builds` and `build-all-debug`. Checked
  by hand: the order of the needs, the debug filter (no release folder), a changed source rebuilt and its failing
  test skipping the dependants; by a test (`slow`, `git`, Linux: the installed `smokeApp` prints `app(b(a))`). The
  whole chain builds in about 8 s. The standalone source (`THE_PROJECT`) is still tested with a fake `cmake` only.
- **S2e design** (agreed 2026-12-09):
  - Configurations: when the selection has builds, the view-model offers a toggle per configuration they have (all
    on by default, for the session, never changing a profile); retry and the extras run on the toggled ones
    (`Selection.configurations`). A build's details show its state on disk (configured per configuration,
    installed).
  - Composing: "save as profile" from the selected rows (each its default action, the toggled configurations, the
    checkout choices); add / remove on the developer's own profiles (the recipe's are read only: duplicate first);
    removing a step selected by a tag is refused with a hint (never expanded to a list). Unsaved like a choice.
  - Deletes: the step deletes already run in the executor; the workspace clean gets the areas `build`, `install`,
    `deploy` (CLI too; `libs` with S3), moved aside at once, deleted in the background, a failure a notice.
  - The tree stays in run order and shows a break where the run order has one (user): a recipe that wants its
    checkouts together lists them first (the smoke recipe: checkouts, then builds).
  - Commits: S2e-1 configurations and build details; S2e-2 composing; S2e-3 the clean areas off the UI thread;
    S2e-4 the tree's visibility and the profile editor.
- **S2e-4, what runs and the profile editor** (user, 2026-12-09, after S2e-2: the menu's Add / Remove work but edit
  a profile without showing it, and `+` / `-` in the tree is too faint):
  - The tree: a row that runs drawn plainly with what it runs (`build, install · debug, release`); one that does not,
    dimmed with its reason; a group line counts (`checkout  11 steps · 4 run`); a filter "only what runs".
  - A profile editor window (Profile ▸ Edit… / New…; the TUI a modal screen, two panes, `a` / `r`): left the recipe
    (grouped, a text filter, a mark on each step the profile runs, "(tag)" when a tag picks it); right the profile's
    selections as the file has them (a tag selection one entry, removed whole, never expanded; picking one
    highlights its steps on the left); Add / Remove between them (a tag picked on the left adds `tag …`); the picked
    selection's actions, configurations and variants as checkboxes. Save or Cancel: nothing half-saved, so the step
    edits leave the main window's unsaved state (the checkout choices stay there). A recipe's profile opens read
    only, with Save as…. New… starts from the tree's selection.
  - It replaces the menu's Add / Remove / Save the selection as… (S2e-2); their view-model rules (a tag refused,
    the variants narrowed) move to the editor's right pane.
- **S2g, the tpbl preview on GitHub** (user, 2026-12-09; after S2f, about 3–4 days): the pipeline checked on real
  runners, no release:
  - the forks on the `src` layout: a commit each on `feature/csorchestrator-1.0` (no `-cs.N` tag), first `fmt`,
    `eigen3`, `fmt-eigen`, then `zstd` <- `cpptrace` <- `libassert`;
  - `generate` writes a whole workflow: a job per variant (Linux first, then macOS, Windows; a variant -> runner
    table), toolchain setup, csCMake's checkout; native steps only (B5), nothing needs `exec` (no downloads);
  - run on demand from `feature/csorchestrator-1.0` of third_party_base_libs, `main` untouched.
  - Split (2026-12-10): S2g-1 the forks on `src` built locally by the 1.0 engine; S2g-2 `generate github` (the
    whole workflow from the backend's fragments); S2g-3 the first part of the project API (B13); S2g-4
    third_party_base_libs' `feature/csorchestrator-1.0` (a 1.0 recipe written with it, its generated workflow) run
    on GitHub.
  - S2g-3, the project API's first part (user, 2026-12-10; about 1 day; before S2g-4, so tpbl's 1.0 recipe is written
    once in the form it keeps): `Project` (the recipe: name, csCMake ref, variants), `p.repo(name, ref=, url=)`
    (a checkout in `src/<name>`), `.build(*configurations)` (a `CsCMakeBuild` per variant), `.depends_on(*repos)` (the
    builds' needs), compiled to the steps there are (`Checkout`, `CsCMakeBuild`) and mixable with them; a cycle or a
    dependency on a repo of another project an error before the run. `.publish()` / `.publish(Package.HEADERS)`
    recorded and checked, its effect (the release store) with S6; providers, `system`, `test_depends_on` with S6.
    The tpbl preview rewritten with it.
  - S2g-2 as built (2026-12-10): `generate github [-p] [-o]` (`application.generate`): the profile's plan through the
    GitHub backend (the recipe's steps, not the developer's file; one of their profiles refused), the fragments
    assembled by `backends.github_workflow`, YAML by `foundation.yaml_text` (no dependency). The variants are a matrix
    (user, 2026-12-10: no job per variant, the YAML grows with the steps, not with the variants): one job, an entry
    per variant (its id, its runner, `multi_config`, its setups as booleans), Linux / macOS / Windows. Each variant's
    steps generated, its id written `${{ matrix.variant }}`, the variants with the same steps a group; the groups'
    step lists merged (aligned on what they share, difflib), a step not in every group under an `if`: the generator's
    kind when it names exactly those variants (`${{ !matrix.multi_config }}`), else the variants by name. Chosen with
    the user over 0.1.x's one step per library with bash branches on `generator_type` (more compact, about 12 lines
    a library against 25-30; but shell logic in the YAML, no phase in GitHub's view, and it leaned on
    `cmake --workflow`, which csCMake drops) and over a job per group (every shared step twice). The build steps: each
    configure a step (`configure debug`, a multi-config's `configure`), then a step per configuration with its build,
    install, test (one `run`, `bash -e`; `build/fmt: debug (build, install, test)`, from `Command.phase`): csCMake
    names those presets alike for both kinds, so they are shared. The runner table as csCMake's smoke matrix
    (`ubuntu-<v>[-arm]`, `macos-<v>` arm64, `windows-2022` / `windows-2025-vs2026` by Visual Studio, `setup-msvc-dev`
    for Ninja on Windows, `if:` its matrix field). The fragments in plan order (the
    executor runs independent steps at once: found by a flaky snapshot). The recipe's `Triggers` (push branches,
    paths, schedule; always `workflow_dispatch`). `--check` exits 3 when the file was out of date. Not yet: caches,
    a `ci-ok` job, pull-request triggers (S7).
  - S2g-4 as built (2026-12-10; with the user: every library and every variant). S2g-4a: the src-layout commit
    (S2g-1's) on the 17 other libraries, on `feature/csorchestrator-1.0` from the tag tpbl used; 15 pushed, tclap and
    tl-optional dropped from tpbl with 0.2.0 (user: the major move is the moment; `TODO-org.md`), their commits kept
    local. The 23 built locally first, in the host's two variants, from the local clones (a wrapper recipe: S4's
    reason): 70 steps, 663 s, green. S2g-4b: third_party_base_libs `feature/csorchestrator-1.0` (`9f77d1f`): the 1.0
    recipe (21 libraries, the 20 variants of 0.1.x), its generated workflow (one matrix job, 828 lines), a pre-commit
    hook regenerating it, csorchestrator `next` by the template answer, the 0.1.x files out (`*_config.py`,
    `csorchestratorsdk/`), version 0.2.0. Its first run on GitHub: the 20 jobs green, 38 min (the longest: Windows
    Visual Studio 2026, 38 min; Xcode 31); 0.1.x's weekly run: 44 min. tl-expected declares Catch2 (its tests find
    it; the commit message's reason, concurrent builds, is wrong: builds run one at a time). Found: `describe | head`
    an internal error (fixed, exit 141, `eba1c76`). Left for S7: the template's blocks still show 0.1.x's commands
    for a project on csorchestrator `next` (README, AGENTS.md, `setup.sh`'s closing message).
  - S2g-3 as built (2026-12-10): `api.project`: `Project(name, variants=, git=, depth=)`, `p.repo(name, ref=, url=,
    folder=, depth=)`, `p.self_repo()`, `Repo.build(builder)`, `.depends_on(*repos)`, `.publish(Package)`;
    `p.recipe(steps=, profiles=, ...)`. Changed with the user while built: the builder is named, not implied
    (`.build(CsCMake(DEBUG, RELEASE, order=))`; `Builder` a protocol: its `name`, the workspace folders it `requires`,
    its `step`), so other build kinds come in without touching the project; csCMake is not a parameter of the project
    but a repository like any other, checked out in `csCMake/` (`folder=cscmake.FOLDER`), a need of each build because
    `CsCMake` requires that folder (later a release download writing it serves alike). `ProjectError` when a mistake
    is made or at compile (a dependency not built, a cycle, a required folder no repository is in). `Package`
    (`BINARIES`, `HEADERS`) and `Published` in `domain.package`, recorded as `Recipe.published` (the release store,
    S6). The steps tagged `checkout` / `build` (`ProjectTag`). The tpbl preview and the GitHub smoke written with it:
    the smoke's workflow unchanged but the checkouts' names (with their ref); the preview builds green locally.
  - S2g-2c, a step per command and the build's order (user, 2026-12-10; after S2g-2): the build, install and test of a
    configuration are no longer one workflow step: a step per command (`build/fmt: build debug`, `install debug`,
    `test debug`), so GitHub's view says which failed and how long each took (the YAML longer, the smoke's 136 -> 156
    lines: the matrix keeps it from growing with the variants). The order of a build's `run` on several
    configurations is the build's (`CsCMakeBuild.order`, `BuildOrder`), in `domain.cscmake_build.commands`, so the
    local run and the workflow follow it alike: `BY_PHASE` by default (every configuration configured, built,
    installed, then tested: every compile error before the time of the tests, OpenCV's case), `BY_CONFIGURATION` (one
    finished before the next) chosen per build (`cscmake.build(order=)`; the project API's `.build(..., order=)` with
    S2g-3). Shown among the build's settings. Kept as an option, not done: the test steps under
    `if: ${{ !cancelled() }}`, so a failing test of one configuration does not hide the others' (the job still red);
    to decide when a real project's workflow shows the need (S2g-4 or S7).
  - S2g-2b, the GitHub smoke (user, 2026-12-10; with S2g-2): `tests/github_smoke/github_smoke.py` (csCMake
    `v1.4.0-rc1`, eigen3, fmt, fmt-eigen on the forks' `src` branch; Linux Ninja, macOS Ninja Multi-Config, Windows
    Visual Studio 2022, Windows Ninja MSVC 2026: one job, 136 lines) generates `.github/workflows/smoke-github.yml`,
    regenerated by a pre-commit hook (`generate github --check`, the venv's csorchestrator), linted by actionlint; it
    runs on a push to `main` / `next` that changes it, weekly (Sunday 20:35 CET, after csorchestrator's CI), and on
    demand. The tpbl preview's workflow is not kept (the sample goes at S7). At S7 its refs move to the forks' tags.
  - S2g-1 as built (2026-12-10): csCMake `feature/src-layout` merged into `main` (fast-forward), `v1.4.0-rc1`. The
    six forks (zstd, cpptrace, libassert, eigen3, fmt, fmt-eigen) a commit each on `feature/csorchestrator-1.0`:
    csCMake's includes and `CSCMAKE_WORKSPACE_ROOT` one folder up (`${sourceParentDir}/..`); the forks define
    `cscmake-project-setup` themselves (their options), so the engine reads a layout defined in place by its
    workspace root (`read_layout`), as well as an included one. `samples/tpbl_preview` checks them out with
    csCMake and builds both chains in the host's variant: on Linux (gcc, Ninja) about 100 s, every build green.
- **S2e-1** (2026-12-09, csorchestrator, `991a3d2`): the configuration toggles (`configurations_form`,
  `set_configuration`) on their own line above the actions in both shells; a build's settings and state on disk in
  its details; the TUI's actions in a grid (a build's ten no longer overflow); `StepRow.fresh()` (a plan or a past run
  had dropped the new row fields); the smoke recipe's checkouts before its builds. Also (user, 2026-12-09): a
  multi-config build's `delete-build` on some configurations is refused by the plan (`Step.validate_run`; one folder
  holds them all; `clean` is per configuration); the confirmation names the configurations and the folders deleted.
- **S2e-2** (2026-12-09, csorchestrator): the Profile menu's Save the selection as…, Add the selection,
  Remove the selection (one's own profile; the entries follow the selection). Added or removed steps are unsaved
  like a choice. A step selected by tag, group or `all` is refused, never expanded; one selected by its id in more
  variants is narrowed to the others (`variants = [...]`); a profile of nothing is refused.
- **S2e-3** (2026-12-09, csorchestrator): `clean build | install | deploy` (CLI, the UIs' Clean menu);
  checkouts looked for in `src` and `all` only; the UIs move the places aside at once and delete them on a thread
  (`move_aside_plan`, `delete_aside`), a failure a notice, the leftover deleted by the next clean of the area.
- **S2e-4a** (2026-12-09, csorchestrator `9d9f3ec`): the tree's runs column (`plan_text`), dimmed rows not run,
  group counts, "Only what runs" (GUI button, TUI box and `o`; a hidden selection moves to the first step shown).
  Seen: the TUI's line of a build is cut by its long variant id (`csv1-linux-ubuntu22.04-...`): a shorter name of
  a variant in the tree (the parts that differ between the recipe's variants) is a follow-up.
- **S2e-4b** (2026-12-09, csorchestrator `9e1c80b`): the profile editor (`application.profile_editor`, the GUI
  dialog, the TUI screen); Profile ▸ Edit… / New… replace S2e-2's entries (its `_edits` gone). Changed with the
  user: Edit… for one's own profile only (greyed out otherwise), New… a copy of the current profile (not the tree's
  selection); the right pane draws each selection over the recipe's lines it runs, as the left; more lines picked
  at once on the left. A tag, group or `all` selection is one entry, removed whole; narrowing a step selected in
  more variants is the variants' checkboxes of its selection.
- **S2h, a usability pass of the UIs** (user, 2026-12-09; after S2f, before S2g; about 2 days): the GUI and the TUI
  used as a developer would, by scripts, to find what tests of the view-model miss (S2e-4b's jumping list and the
  window widened by a long status were found by hand).
  - Scenarios, each a developer's task from the start: open a project (S2f's start screen), pick a profile, run it,
    follow a failure to its log and the problems, retry, change a checkout's mode and folder, compose a profile in
    the editor (a tag, more lines at once, the filter), clean an area, view a past run.
  - Driven as a person does: the GUI by mouse and keyboard events on the widgets' positions (`QTest`), not by calling
    methods; the TUI by keys alone (`pilot.press`), every action reachable without a mouse.
  - At sizes of real use: the GUI at 1280×720 and 1920×1080, the TUI at 100×30 and 200×60; the smoke recipe and a
    recipe as large as tpbl's (many steps, long variant ids).
  - Checked at each step, with a screenshot: nothing cut off or overflowing (labels, buttons, long ids), no window
    grown by its content, the scroll and the selection kept, the focus where the next key expects it, each
    interaction drawn within 100 ms.
  - Output: opt-in tests (`--run=usability`) that save the screenshots to a folder, and a findings list reviewed with
    the user; the fixes are commits of their own (S2h-1, …).
- **S2i, open a place, open in an IDE** (user, 2026-12-10; GUI first; after S2h, before S2g, about 2–3 days; may move
  after S2g): a quick way from the UI to the folders and to the developer's tools.
  - S2i-1, the places (about 1 day): the view-model's `places(key)` (and of the project): `PlaceKind` (project,
    workspace, a checkout's sources, a build's source, build folder per configuration, install, deploy), from the
    step's own claims and `CsCMakeBuild`'s folders (`application.builds`), each with its path and whether it is
    there. GUI: a Places row in the details (Open = the file manager, `QDesktopServices.openUrl`, as the discard
    dialog does; Copy path) and File ▸ Open the project folder / the workspace folder. TUI: the paths shown, `c` to
    copy one (a terminal may be remote: no file manager).
  - S2i-2, open in a tool (about 1–2 days): `application.tools` (`Tool` enum, each `available()` and how it opens a
    place); the view-model's `open_with(tool, place) -> Request` (refused: tool missing, place not there), started
    detached, never part of a run.
    - VS Code: the project's own `open-code.sh` / `open-code.ps1` (template-owned; it already writes the build's
      `.code-workspace`, the venv, the debugger) with the build's variant as its filter: no second mechanism. A
      checkout without the script: `code <folder>`.
    - The generator's IDE file, from `Generator` (csCMake's preset): Visual Studio's `.sln` / `.slnx` in the build
      folder (`msvc2022` / `msvc2026`), Xcode's `.xcodeproj` (`xcode`), opened with the system's default
      (`os.startfile`, `open`); a Ninja build offers VS Code only. Found on disk after the configure, else greyed.
    - A terminal in the place (user, 2026-12-10): Linux `$TERMINAL`, else `x-terminal-emulator`, `gnome-terminal`,
      `konsole` (each its own working-directory option); macOS `open -a Terminal`; Windows `wt -d`, else `cmd`. In
      the project folder with its `.venv` active when there is one. Later: a build's environment (MSVC's `vcvars`
      on Windows, as the run uses), so `cmake --build` works in it as typed.
    - Later, on demand: CLion / Qt Creator (the folder with its presets), Visual Studio in folder mode for Ninja.
  - Tests: the places per step kind (fake builds); the openers with the launch faked (nothing started in CI); the
    Windows / macOS defaults checked by hand once.
  - The tasks of a build run from VS Code: four fixed ones of the template ("Before the 1.0 release").
  - As built (2026-12-10, S2i-1 and S2i-2 together): `toolbox.opener` (`Tool`: folder, terminal, vscode, ide;
    `launch_for(tool, folder, project=, source=, variant=) -> Launch | None`, `ide_file`), started by
    `foundation.process.start_detached`; the view-model's `project_places()`, `places(key)` (`Place`: kind, path,
    there, the tools found, configuration, source, variant) and `open_place(tool, place) -> Request` (refused:
    `PLACE_MISSING`, `TOOL_MISSING`). GUI: File ▸ Open a folder, a step's Open ▾ (a submenu per place: its tools,
    Copy the path). TUI: `y` (yank), a list of the places, the one picked copied.
    A folder not there yet offers only its path. Not done: a build's environment in the terminal (`vcvars`).
- **S2f, split** (2026-12-09): S2f-1 the workspace link (B14, "Who places it"); S2f-2 the workspace records its
  recipe, and the start screen (a project or a workspace opened, recent ones; B14, "Opening a project or a
  workspace"); S2f-3 the workspace's place chosen in the UIs (written to the developer's file, the link moved).
- **S2f-1** (2026-12-09, csorchestrator `9feb221`): `workspace = "<folder>"` in `cs-workspace.local.toml`
  (`LocalKey.WORKSPACE`; relative to the project folder, `~` expanded) -> `<project>/_csw` a link to it
  (`engine.workspace_link`: a symlink; on Windows a junction by `_winapi.CreateJunction`, no admin rights, local
  volumes only), made by the CLI before any command (also for `tui` / `gui`; set in the file only until S2f-3);
  the logical path is the workspace everywhere (never resolved). A link elsewhere is moved (an info, the old folder
  kept), an empty folder replaced, a folder with content refused; a target in or around the project refused.
  `clean all` empties the target, the link stays. The template's `.gitignore`: `/_csw` (committed there; its tag and
  the projects' `copier update` are the user's call).
- **S2f-2a** (2026-12-09, csorchestrator `54ca07e`): `application.opening` (the CLI's and the start screens' one
  way to open a project: the script or a workspace's record, the workspace placed and linked, created, its recipe
  recorded, the session); `engine.workspace_record` (`.csorchestrator/recipe.json`: a workspace of another project
  refused while that script exists, taken over when it is gone); `engine.recent` (per user, the last 10, in
  `config_dir()`; `$CSORCHESTRATOR_CONFIG_DIR`, the tests' own); `domain.workspace.STATE_FOLDER`. Next S2f-2b: the
  start screens (GUI, TUI) and File ▸ Recent.
- **S2f-2b** (2026-12-09, csorchestrator `b5aad20`): `application.start.StartModel` (the recent projects and their
  state, open a recent one / a script in an optional workspace / a workspace alone, forget; problems on the screen);
  the GUI's start dialog and File ▸ Open… / Open recent (a new window replaces the old), the TUI's start app and
  `ctrl+o` (`run_tui` loops); `RunViewModel.may_leave` (refused while running). The CLI starts the shells without a
  session when no project is given. The CI of `9feb221`: the link passed on Windows (3.14: `os.path.isjunction`;
  the 3.11 fallback runs on Ubuntu only) and macOS.
- **S2f-3** (2026-12-10, csorchestrator `caf12a2`): `engine.move_workspace` (`plan_move` / `apply_move`, `Place`,
  `place_of`): the workspace to another folder (empty, or new) or back in the project folder. Destructive by design
  (user, 2026-12-10: builds hold absolute paths, nothing carried): what it holds is deleted first (`plan_clean` all
  with the history; a checkout with local work stops it unless named), then `_csw` linked (or a folder again) and
  the `workspace` key written or taken out of `cs-workspace.local.toml` (the rest kept, read back before writing).
  CLI `workspace [--to <folder> | --home] [--discard PATH] [--yes]`; the view-model's `workspace_place` /
  `move_workspace` (the plan in a `Confirm`, the kept checkouts a `Discard`: all ticked or nothing moved; done on a
  thread, `ViewCode.MOVING` refusing every command meanwhile); the GUI's File ▸ Workspace, the TUI's `w`
  (`tui.dialogs.WorkspaceScreen`). A `--workspace` given apart is not moved (`NOT_MOVABLE`).
- **S2h** (2026-12-10, csorchestrator, local): `tests/usability` (marker `usability`, manual: `--run=usability`, not
  `--run-all`; screenshots to `$CSORCHESTRATOR_SHOTS`), a tpbl-sized recipe (`large_recipe`: csCMake, 16 libraries,
  3 variants, 65 steps), the GUI by `QTest` clicks and keys at 1280×720 / 1920×1080, the TUI by keys at 100×30 /
  200×60. Findings, fixed in the same commit:
  1. the variants' csv1 ids filled the trees and the editor (all alike when cut): `application.variant_names`
     (the parts that differ, defaults out), `StepRow.name` / `variant` (`label` kept: the history's key),
     `EditorState.variant_names`; the full id stays in the details;
  2. GUI: a build's ten actions overflowed the side (`gui.flow.FlowLayout`: they wrap); the editor opened wider than
     1280 (its checkboxes wrap too); the steps column cut while the next ones had room (resized to its content);
  3. TUI: the focus started on the profile picker (the first ↓ opened it): now on the steps; at 100×30 the bar was
     cut and the problems took 40% (a compact bar, 20% problems, compact buttons in as many columns as fit); the
     footer hid `w` / `ctrl+o` (shorter words; `o`, `g` only in the palette); after a run the focus was lost (a
     disabled picker gives it away: given back); `p` hid the problems at its first press (now: into them, again:
     hidden);
  4. an untouched New… editor asked "drop the new profile?" on closing;
  5. the plan of a large recipe took 0.48 s in the claims check (`Folder.covers` by `path.parents`): by parts, the
     window opens in 0.33 s instead of 0.75 s.
  Left: at 100 columns a long variant name still ends in "…" (the TUI tree, the editor); a smoke recipe mixing
  `debug` / `release` with a csv1 variant keeps the csv1 id whole.
- S2 done with S2g-4. Next: S4's variant part (S4a-S4d, below).

### S4, the variant part (planned 2026-12-10, with the user; done 2026-12-11)

First S4 (no 0.1.x manifest reader: every library is released anew on 1.0, user 2026-12-10): which variants of a recipe run on this host,
chosen by the developer; found with third_party_base_libs (20 variants, 2 runnable here: a wrapper recipe with a
profile by name was the only way).

**One rule, the most specific match, the generic as fallback.** Two variants that differ only in their architecture
variant are one family (OS, version, architecture, compiler, compiler version, generator). For a target: the variant
of its architecture variant (exact), else the `generic` one (fallback: baseline code runs on every machine of the
architecture), else none. Per family: a recipe with `generic-gcc` and `orin-clang` runs both on an Orin. Used twice:

- A. the host is the target: the recipe's variants that run here (on the user's Jetson Orin Nano Super, JetPack 6,
  Ubuntu 22.04: the `orin` ones when the recipe has them, else the `generic` arm64 ones);
- B. a consumer's variant is the target (S3, the provider download): an `orin` build of an application takes
  third_party_base_libs' `orin` package when there is one, else its `generic` one of the same family; a provider's
  own mapping only for real exceptions (B13's escape hatch), not as 0.1.x's `opencv_mapping` per provider.

The Jetson variant is `orin` (csCMake's name; the whole Orin family has one CPU, Cortex-A78AE, and one GPU, `sm_87`),
not `nano` (the original Nano: JetPack 4, Ubuntu 18.04, out of reach).

- **S4a** domain: `ArchitectureVariant.ORIN`; `Platform.family`; the match (exact, fallback); `domain.host`: a host's
  platform (OS, version, architecture, architecture variant, compilers, compiler versions, generators), each
  variant runnable here or why not (`Unrunnable`: another host, OS version, architecture, architecture variant, no
  compiler, no generator, a more specific variant of its family runs here); tests with fake hosts (an Orin, a
  Raspberry Pi, x64 with gcc only, macOS without Xcode).
- **S4b** the probe of this host (toolbox): `/etc/os-release`, the machine, the Jetson model
  (`/proc/device-tree/model`, `/etc/nv_tegra_release`), compilers and Ninja on PATH; macOS `xcode-select`; Windows
  `vswhere`.
- **S4c** the run: a local run keeps the variants that run here (the others shown, greyed, with the reason, in
  `describe` and the UIs; never an error); `--variant <name or compiler>`; variant toggles in the GUI / TUI as the
  configurations'. `generate github` does not look at the host.
  As built (2026-12-11): S4a, S4b `ffab31a`; S4c-1 `954c26d` (the probe in the CLI, `SkipReason.NOT_HERE` /
  `NOT_CHOSEN`, `--variant`, describe's lines); S4c-2 `f7ee069` (a toggle row in the GUI / TUI; the tree draws only
  the variants that are on, a step id over its variants collapsed under a summing line). A recipe of tpbl's size
  showed quadratic paths (claim check, need lookup, the shells' group lines): fixed, a 3150-step test guards them.
  S4c-3: a Variants tab (next to Steps and Graph; the TUI's panel on `a`) instead of the toolbar row: every variant,
  on / off, why not here, its steps and its run's progress. (A click on a variant's row filtering the Steps tree:
  dropped, user 2026-12-11, not a real use case.)
  S4c-3 `b90bb50`. S4c-4 `9f97026`: the Graph tab is a dependency graph of repositories (a build and its checkout
  one node, the needs as arrows, transitively reduced; what every other node depends on, csCMake, one `*` note; the
  standalone nodes apart, hidden by "Only dependencies" / `describe --dependencies-only`); Mermaid the same graph.
- **S4d** the recipes: the smoke recipe lists every variant of the host's OS; third_party_base_libs runs locally
  without a wrapper; `host_variant()` of the tpbl preview goes.
  As built (2026-12-11) `3aeb6d3`: `cscmake.default_variants(host=None)` (the 20; those of one OS); the smoke recipe
  builds in the default variants of its OS, in every configuration of its projects (a multi-config build configures
  every configuration of the project: its needs installed in each; to check on a real tpbl build, whose libraries are
  built in debug and release only). Later: tpbl's `_variants()` becomes `cscmake.default_variants()`.
- **S4e** Orin (user, 2026-12-11):
  1. csCMake: the `orin` variants (Ubuntu 22.04 arm64, gcc and clang, Ninja; `-mcpu=cortex-a78ae`, CUDA `sm_87`) in
     `variants.json`, the presets regenerated, an rc; its CI builds and tests them on `ubuntu-22.04-arm` (the flags,
     the presets, the binaries run on a Neoverse runner).
  2. csorchestrator: `cscmake.orin_variants()` (AGX, NX, Nano alike: one CPU, one GPU); a generic variant whose
     family has one made for this machine runs here, off by default (a toggle / `--variant` turns it on: generic and
     orin side by side, e.g. to compare performance), instead of not running.
  3. `generate github`: an `orin` variant on `ubuntu-22.04-arm`; CUDA in the `l4t-jetpack` r36 container, built
     without its GPU tests (a switch per variant: build only). Covered by csorchestrator's GitHub smoke workflow
     (the generator's runner, container and switch), no outside project.
  As built (2026-12-11): csCMake `85762fd` (`feature/orin`, then `main`), `v1.4.0-rc2` (its smoke: the 8 `orin`
  variants, Ubuntu 22.04 / 24.04, built and tested on the arm64 runners; `-mcpu=cortex-a78`: clang 14 / 18 do not
  know `cortex-a78ae`); csorchestrator `b650a6a` (`orin_variants()`; `OffByDefault.MORE_SPECIFIC`, a generic twin
  runs when chosen, `SkipReason.OFF_BY_DEFAULT`) and `20b4927` (the generator already sends an arm64 variant to the
  arm64 image: no build-only switch needed; the GitHub smoke builds an `orin` variant). The CUDA container (the
  `l4t-jetpack` images) comes with csopencvcuda (S7).
- Later, another board (user, 2026-12-11): one `ArchitectureVariant`, one probe line, a `cscmake.<board>_variants()`
  and csCMake's preset; a Raspberry Pi on Ubuntu is that; on Raspberry Pi OS (Debian) it needs a Debian OS version
  (csCMake, csorchestrator, the probe) and a Debian container on GitHub. A board GitHub cannot build: a "local only"
  mark that leaves it out of the workflow.

### S3 and the first moves of S7 (planned 2026-12-11, with the user; S3 done 2026-12-13)

The release format: **one manifest per release** (`<project>-<version>.csOrchestratorManifest`, JSON,
`csorchestrator-release/1`): what the recipe expects (`packages`: kind, depends, test_depends; `expected_variants`),
and `variants`: each variant's **record**, as written by its build (`csorchestrator-record/1`: built where / when /
with which csorchestrator and csCMake; `sources`: ref, commit, local changes per repository; `packages`: version
from the installed CMake version file, configurations, archive, sha256). The records are intermediate (workspace
files locally, artifacts in CI); the release step merges them into the manifest only when every check passes (same
project and version; every expected variant present, else the missing named; every package in every variant; one
version per package across variants; archives present and matching). A variant added later (a board built locally):
the manifest and its record merged again. A consumer reads the manifest, takes its variant's section (best match:
`orin`, else its generic twin), checks the configurations its multi-config build declares. No 0.1.x reader.

- **S3a** the data (domain): expected contents from the recipe, the record, the manifest, the merge and its checks.
  As built (2026-12-11) `a4bc46c`: `domain.release` (`Expected`, `Record`, `Manifest`, `merge` and its checks, the
  JSON data both ways); `Repo.depends_on(..., use=Use.TEST)` (user: one call per use; `Published.test_depends`).
  Kinds of dependency for later, each a value of `Use` when a project needs it: `PRIVATE` (a static library inside
  another: its consumers need nothing; shared, still at run time), `TOOL` (run by the build: the build machine's
  variant, cross-compiling only), `RUNTIME` (plugins: with deployment). A dependency in some variants only (0.1.x's
  mapping functions, csqt6) is a condition, not a use: with S3d / S7, when csqt6 moves. The graph does not yet draw a
  test-only dependency apart (the steps' needs do not say it).
- **S3b** the archives and the record of a variant (a packaging step per published repository).
  As built (2026-12-11) `08eb75f`, in `<workspace>/release/<variant>`, steps tagged `release`: `package/<repo>` per
  published repository (group `package`), after its build: its install folder as a deterministic tar.gz, its version
  from the installed CMake version file or the recipe's (`publish(version=)`, user: 0.1.x's `repos_version_list` of
  csopencv* and csqt6; its `repos_config_file_list` unused, not carried), every declared configuration installed, and
  `<archive>.csOrchestratorPackage` (`csorchestrator-package/1`) beside it; a headers package once per system, by its
  first variant (`Expected.headers_from`). `release-manifest` (user's name; bold in the tree, not in the graph): the
  variant's record, `<project>-<version>-<variant>.csOrchestratorManifestPart`. `Project(version=)` needed to
  publish. The GitHub handlers write nothing until S3f. Tried locally on the tpbl preview (user).
- **S3c** the release step (user, 2026-12-11: in the workspace, no store outside it): `release`, common, after
  every variant's `release-manifest`, merges the parts in the workspace into
  `<workspace>/release/<project>-<version>/` (manifest and archives, flat, as a GitHub release's assets); locally the
  variants not built a warning (a partial release), on GitHub (S3f) an error. No `--version` (the recipe's; a tag's
  with S7); no merge into an existing release yet (a board's variant added later: an extra when needed). Tried
  locally on tpbl.
  As built (2026-12-11) `17e22b8`: `ReleaseStep` (`release`, common, `in_graph = False`), its local handler; a common
  step needing an id of the variants' steps runs after every one of them (`plan.resolve_needs`); a project whose
  `<project>-<version>` is a variant's name refused (user). The tpbl preview's profiles `checkout`, `checkout-build`,
  `build`, `release` (user: a run split in parts, as a sample). On tpbl: 2 of 20 variants, 10 archives, 14 s.
- **S3d** providers in the recipe (`p.provider(name, version=)`, `depends_on(provider.package(...))`) and their
  download (best match, sha256, unpacked into `<workspace>/install/<variant>/<repo>`; the configuration check).
  As built (2026-12-11) `27dcf00`, with S3e's folder (user): `p.provider(name, version=)`, its packages
  `tpl["fmt", "eigen3"]` or `tpl.package(...)` (user: both) in `depends_on`; per variant `provide/<provider>` (user: one
  step, its inner work visible: a line per package, every problem at once naming its package), the packages named and
  theirs into `<workspace>/libs/<variant>/<package>` (csCMake's `CMAKE_PREFIX_PATH`), the variant exact else its
  generic twin, headers of its system, the multi-config configurations checked, sha256; `[providers.<name>] folder`
  in `cs-workspace.local.toml` (a warning in every run, never in a generated workflow). Direct providers only: the
  chain (a provider's providers), version clashes, one download per package and the variant mapping beyond the
  generic twin: the user's question of 2026-12-11, next.
- **S3e** provider chains (user, 2026-12-11; replaces "local releases in use": the folder came with S3d). 0.1.x's
  features, kept: a provider's own providers reached recursively; two versions of one provider refused; a package
  reached by several paths unpacked once; the variant mapping (csqt6's `qt6_mapping`) at every level.
  - A manifest records its providers (name, version) and per package the provider packages it is built against
    (`Use.BUILD`), and each variant's platform (the variants are data, not names to parse).
  - One `provide` step per variant (instead of one per provider: the graph is resolved whole): every provider of the
    chain, its version checked against every path to it and against the recipe's, each package once, a package name
    of two providers refused; everything checked before anything is unpacked, every problem at once.
  - The variant, one rule instead of mapping functions: the consumer's exact variant, else the most compatible one:
    same OS, version, architecture; its architecture variant else generic; any generator (the configuration check
    stays); a compatible compiler (gcc / clang on Linux: libstdc++; MSVC / clang-cl, an older MSVC for a newer one).
    Escape hatch in the consumer's recipe: `p.provider(..., variant=function)`, the provider's variants for a
    consumer's, best first; declaring a provider reached only through the chain sets its version and mapping there.
  - Visibility (user): per provider the variant picked and why (exact; automatic, with each difference; the recipe's
    function) and the trail that brought it (the recipe → csfoundation 0.1.0 (csVisOpenGL) → csqt6 6.11.1 (qt6)).
  - Each provider of the chain needs its `[providers.X] folder` until S3g (a missing one named, with its trail).

  As built (2026-12-11) `2ece2a1`: `domain.providing.resolve` (breadth first, the shortest trail; manifests and
  archive checks through the store's functions), `platform.compatible` / `most_compatible`, `Picked.describe` (`csqt6
  6.11.1: <variant> (the most compatible: another compiler), from the recipe -> csfoundation 0.1.0 (csVisOpenGL)`);
  a declared provider nothing reaches and a folder no provider reaches: warnings. Follow-ups (user, 2026-12-11):
  - The weight of the differences personalisable by the user: by default the architecture variant before the
    compiler (an `orin` clang consumer takes the `orin` gcc package before the generic clang one, both libstdc++);
    the user may want the compiler first (a recipe or developer setting, the order of `Difference`).
  - A summary in the GUI / TUI of what was picked when not the exact variant (per variant: the provider, the variant
    taken, its differences or the recipe's choice, the trail), not only in the step's log: the view-model decides it
    from the provide step's result (data, not parsed text), the shells draw it. Done (`bc7db05`): the GUI's
    Providers tab (`Providers [N]`: variant, why, taken, from), the TUI's panel (`n`); the parts read back from the
    `provide.picked` note by `providing.read_picked`, beside `Picked.describe` (a recorded run keeps text only).
- csCMake in `<workspace>/src/csCMake` (user, 2026-12-11), done: csCMake v1.4.0-rc3 (`3c444b9`; the `src` layout finds
  csCMake beside the project, `standalone` in `<project>/_csw/src/csCMake`, `sibling` removed, kept 1.4.0 by the user),
  csorchestrator `d0adb2c` (csCMake a checkout as any other, no `folder=`), the 21 forks' `feature/csorchestrator-1.0`
  and third_party_base_libs `7c92dce` (also its release version). Follow-up: the template's `open-code.sh` /
  `open-code.ps1` find the workspace from csCMake's place, now wrong for `src` and `standalone` (csCMake in
  `<workspace>/src`): fixed in cs-project-template, then `copier update`.
- **S3f** GitHub before S7 (user, 2026-12-11: not waiting for S7): the generated workflow uploads each variant's
  archives and record as artifacts, a last job merges the manifest (an artifact too); the GitHub smoke runs it, tpbl
  as a dry run on demand. S7 adds only the release created on a tag (rehearsed with a `-test` pre-release).
  As built (2026-12-13, csorchestrator `5c5b89f`): `csorchestrator-ci package | record | release` (the layer
  `csorchestrator.ci`, the local steps run it too); one matrix job, then the `release` job (strict: every variant, no
  local changes), `<project>-<version>` an artifact; `p.recipe(csorchestrator=FromGit(...))` while csorchestrator is
  not released; the workspace `_csw` on the runner; a headers package one step (`matrix.headers`, a field its
  fragment brings).
- **S3g** the download from GitHub Releases, by `csorchestrator-ci` too; the matrix fields the providers need (the
  system, for a headers archive).
- **Before csfoundation moves** (S7): builds of projects on csCMake's `-short` layouts (csCore: the Windows path
  limit), refused today: the build folder is csCMake's short variant id (`CSCMAKE_CSV1_SUB_DIR_SHORT`), no matrix
  field needed. csqt6's own builder: a short build folder on Windows (0.1.x: `build-<execution id>`).
  Done (2026-12-13, csorchestrator `be28946`): `CsCMake(..., folders=BuildFolders.SHORT)`.
- **S3g, as built** (2026-12-13, csorchestrator `c07940b`, `62f9c6d`): a provider's release is the GitHub release of
  its tag `v<version>`, public, in `<git>/<name>`; downloaded into `<workspace>/downloads/`, the packages needed only,
  each checked against the manifest's sha256. On a runner one step for every variant, `csorchestrator-ci provide`,
  what each takes written in the step (no matrix fields); the same code as on a developer's machine.
  - The release published by its tag comes with it (moved here from S7, user: a download needs a release something
    published): pushing `v<version>` runs the workflow, its last job `publish` makes the GitHub release (`gh`), the
    only job with write permission; `Triggers(release_tag=False)` leaves it out.
  - The version is the recipe's: an rc and its final are two commits (a version bump, a build each). To change: a
    final is its last rc, promoted ("Before the 1.0 release").
  - First use: third_party_base_libs `v0.2.0-rc1` (`6bfe614`, on `feature/csorchestrator-1.0`), then csfoundation.
- **csfoundation, first part** (2026-12-13, branch `feature/csorchestrator-1.0`, `813e974`): csCore (`std::optional`,
  `src-short`), csLie, csCamera (`src`) against third_party_base_libs 0.2.0 from its GitHub run's artifact; built and
  tested locally, gcc and clang on Ubuntu 22.04. Left: its workflow (S3g), clang's `libomp-dev` on the runners (S5),
  csVisOpenGL (csqt6 on 1.0, the deployments below). The provide step no longer checks configurations (`d82a4f8`,
  user): the fallback is each csCMake project's (`MAPPED_TO`, `BASED_ON`).
  On GitHub with `v0.2.0-rc1` (`289686f`): green on the 20 variants, its release complete, not published (its tag).
- **S5, first part: system packages** (2026-12-13, csorchestrator `019c2eb`; pulled forward, before a second project
  moves): `repo.system(apt=[...], when=On(...), use=...)`, in the release manifest, followed through the chain of
  providers for the packages taken.
  - `On`: compiler, Ubuntu version, architecture and its variant; every field said, each one value or several; either of
    two conditions: two calls. Matched against the consumer's variant, not the package's.
  - Passed on to the consumers by default; `Use.BUILD_ONLY` (also in `depends_on`) and `Use.TEST` are not (user).
  - On a developer's machine: looked for, never installed, one command to copy (user; instead of B3's dialog). The
    first step of the run, before any checkout (user): the providers' manifests are enough.
  - In a generated workflow: installed after the providers' download, before the builds.
  - Left of S5: `doctor` (after 1.0), brew / winget (no recipe has such a list today).
- **S5, second part: software with its own scripts** (2026-12-15), for what apt cannot give at an exact version (CUDA,
  cuDNN): `repo.system(software=[SystemSoftware(name, version, linux=Scripts(check, install), windows=...)], when=, use=)`,
  in the release manifest (optional: the releases already published are still read), followed through the chain as the
  apt packages are.
  - Two scripts and not three: the check, run again after the install, is the verification.
  - On a runner: check, install, check; three tries, 10 and 60 seconds apart (downloads fail). The software of the
    providers first, then the project's.
  - On a developer's machine: only checked, never installed: the install script is written in the workspace and its
    command printed, as for apt.
  - The same software asked at two versions is an error that names who asks.
  - The generated step "Install what the builds need of the system" is in every variant of a project with providers,
    Windows and macOS too: every 1.0 project's workflow is regenerated with the next push of `next`.
- **csfoundation `v0.5.0-rc1`** (2026-12-13, `e4ea0d2`): published by its tag, 20 variants, 60 archives; built without
  the quality checks (below), added after it (`c947c50`), with the coverage minimums of its libraries: green
  (run 49246391951).
- **csoptimization** (2026-12-13, branch `feature/csorchestrator-1.0`, `b5016a8`): csBlockMatrix, csNelson, version
  0.3.0-rc1, against third_party_base_libs 0.2.0-rc1 and csfoundation 0.5.0-rc1; built and tested locally, gcc and
  clang on Ubuntu 22.04. Green on GitHub with the quality checks (`8e6a721`); `v0.3.0-rc1` published
  (2026-12-14, 41 files).
- **The quality checks** (2026-12-14, csorchestrator `be7994b`): `CsCMake(..., checks=(Check.TIDY, Check.COVERAGE,
  Check.SANITIZE))`, on Linux, Clang, Ninja Multi-Config.
  - A check named must run: one the project's build does not have is an error (0.1.x: "not enabled", green); one it has
    and the recipe does not name is a warning (user).
  - On GitHub in one job (Ubuntu 24.04 x64), last; a failed check fails the job, so the release. Locally only with
    `run -p quality` (user: out of the normal runs).
  - csCMake's build and test presets of the checks, not its workflow presets; no change of csCMake.
  - Ubuntu 22.04's Clang 14: its AddressSanitizer crashes at random at the start (address randomisation; not under
    `setarch -R`), and it counts fewer lines covered than 24.04's: csBlockMatrix is below its minimum there only.
- **Deployments and their smoke tests** (user, 2026-12-13: every case 0.1.x supports), before csVisOpenGL, csImgTracker
  and csSkiTracker move: the deployments of `cs-deployments.json` archived, uploaded and released; a run of one,
  extracted from its archive in a temporary folder with a clean environment, in every configuration it lists; the
  check an exit code (or any) and / or an assessor function of the project on the output; arguments with `{folder}`
  (csSkiTracker's data file), a command per system, extra environment, a timeout; on a failure the output and the
  files shipped, no error dialog on Windows. GUI ones on runners: `xvfb-run` on Linux, Mesa's llvmpipe on Windows
  (pinned, sha256), the session on macOS; the deployment's `system-requirements.txt` installed first; nothing
  installed on a developer's machine. Agreed (user, 2026-12-14), in three steps:
  - **D1, as built** (2026-12-14): `repo.deployment("app")`; step `deployment/<name>` in every variant, its archives
    (a zip on Windows) read from `cs-deployments.json`, in the manifest and the release; named and not there: an error;
    made and not named: a warning. A project releases deployments with or without packages.
  - **D2, as built** (2026-12-14), the smoke test: one `smoke("bin/app",
    "--smoke", requires=..., assessor=..., exit_code=0, timeout=..., on={Host.WINDOWS: ...})`, several of a deployment by
    `name=`; no `gui_smoke` (user: a GUI may be another framework than Qt): what a run needs is said by requirements
    that combine (`toolbox.smoke`), `env(...)`, `files(...)` (the project's, in `{files}`), `apt(...)`, `display()`; a
    helper per framework made of them, `qt_gui()`, or the project's own. `{folder}`: the deployment, `{out}`: an empty
    folder, the one it is started in. The program is one of the deployment (0.1.x: any command).
    The assessor: a function of a file of its own, `Assessor("tests/assess.py", "function")` (the recipe is never read
    on a runner; the project is checked out there only when a file of it is needed), given the run, its errors
    returned. On a developer's machine on request only (`run -p smoke`), always in a workflow, after the variant's
    archives are uploaded and before the release; the system packages missing: the command to copy.
  - **D3, as built** (2026-12-14), a GUI on a runner and the common assessors, all in `toolbox.smoke`:
    - `display()`: the session's screen, `xvfb-run -a` on a Linux runner (installed there) or without a session;
      `software_opengl(library)`: on a Windows runner Mesa's (mesa-dist-win, one version, its sha256 checked),
      downloaded by `csorchestrator-ci` and put next to the program in the extracted copy (0.1.x: in `System32`);
      `runner_env(...)`: variables on GitHub only. `qt_gui()` is a tuple of these: the software OpenGL on a runner, one's
      own GPU locally.
    - Common assessors, optional (user): `output_has(text)`, `file_written(name)`, `opengl(3, 3)`. `assessor=` takes one
      or several, all asked. The same checks are functions of `csorchestrator.ci.smoke` (`exit_code` too), each
      returning its problems: an assessor of the project calls the ones it wants and adds its own. The exit code 0 stays
      the default of `smoke()`.
    - Still to see on GitHub: a real Qt deployment, with the first application on 1.0.
- Later, from the user (2026-12-11), small: a repository's own `git=` (a base URL, the name appended as the project's:
  several repositories of another organisation; `url=` stays for one), the same for a provider's GitHub release (its
  organisation, S3g). `api.project.standard_profiles()` done (`95f064c`): checkout, checkout-build, build, release
  (`StandardProfile`), by the project API's tags; checkout-build and build take the providers too; the tpbl preview
  uses it.

Elsewhere: csCMake's presets for `orin` (its registry names it; the presets and their flags, e.g.
`-mcpu=cortex-a78ae`, a csCMake release); GitHub has no Jetson runner: the workflow's profile leaves `orin` out by its
variant filter, later the board as a self-hosted runner, or JetPack containers on arm64 runners (csopencvcuda C4);
rule B with S3; the variant in the manifest (S3). JetPack fixes Orin's Ubuntu at 22.04: third_party_base_libs keeps
22.04 arm64 while an Orin application needs it (`TODO-org.md`, Ubuntu 22.04).

### Before the 1.0 release

- **Tests against a real repository** (user, 2026-12-04; with S7, when the workflows run on GitHub): the git tests
  use local bare remotes only (`tests/smoke/remotes.py`, the layout of `cscosine/csOrchestratorTestRepo`), which
  cover the modes and refs but not the transports. A few tests (3-5) against `cscosine/csOrchestratorTestRepo`,
  marker `network`, skipped by default, run in one Linux CI job: SSH URL and its access error; HTTPS with the token
  as `http.extraHeader` (`ACTIONS_ORG_ACCESS`) accepted, and a private repository refused without it; `ls-remote`,
  a shallow tag fetch and `--unshallow` over the network. Regenerating that repository from `make_test_repo`
  (decision 8 of the S1 handoff) goes with them.
- **Tests out of pre-commit**: done (2026-12-04, `ad4737a`): the VS Code launch generator is dropped (VS Code finds
  the tests itself); pre-commit checks and formats, the tests are their own step.

- **csqt6 on 1.0** (started 2026-12-14, branch `feature/csorchestrator-1.0`): `toolbox.commands` (B13's `ScriptBuilder`, as
  commands and not scripts), `free_disk_space` (B16), csorchestrator `a5c408f`; csqt6 `87fe88b`. Its branch run 49270875748 green:
  nine variants, the release assembled. Its candidate `v6.12.0-cs.1-rc1` published (2026-12-15, run 49372590284): a
  pre-release, nine archives and the manifest, their sha256 the manifest's. Next: csVisOpenGL in csfoundation, then
  csImgTracker (the first real `qt_gui()` deployment on GitHub).
- **What 0.1.x has and 1.0 does not yet** (2026-12-14):
  - a provider's install scripts for system software (CUDA, cuDNN): written 2026-12-15 (S5, second part); csopencvcuda
    needs no GitHub step of its own;
  - the Markdown report of a run (B10): done: its local part (csorchestrator `2ebb168`), the table in the GitHub run's
    summary (`a8211c1`, 2026-12-16);
  - for 1.0 recipes: the release train and ecosystem scripts, the project template, the usage plugin;
  - for csopencvcpu, nothing more (below).
- **VS Code, the minimum** (user, 2026-12-14): four fixed tasks in the project template, the same in every project, that
  run csorchestrator with the standard profiles: check out everything, check out and build (with the prebuilt
  libraries), build, open the GUI. With the template's move to 1.0.
- **The workflow's hook in the template** (user, 2026-12-14): the pre-commit hook that regenerates the workflow, for every
  csorchestrator project, run at every commit (no list of files: third_party_base_libs's missed `pyproject.toml`, where its
  version is). With the template's move to 1.0. Where a project writes its version stays its own choice.
- **Visual identity** (user, 2026-12-14): an icon in black and white, a conductor with the baton and a score, with the
  `cs` and the curve of the cscosine logo; a palette from it, defined once for the GUI and the TUI. Used by the GUI's
  windows, the README, the documentation and GitHub's social preview. Its csCMake counterpart: `PLAN-cscmake-adoption.md`,
  AD8. Done: the icon (csorchestrator `45276da`), the palette (`eedc0af`), the social preview.
- **A final is its last rc, promoted** (designed with the user, 2026-12-14). Built: csorchestrator `bfce9d6`; on GitHub, the
  first final promoted is csqt6's `v6.12.0-cs.1` (2026-12-15, run 49515415919), from its rc1 with no build: the nine
  archives are the candidate's (same sha256). A
  final never builds: it publishes the files of an rc, already published and tried. Before, `publish` ran only for the tag
  of the recipe's version, so a final was another commit and another build (Qt: more than two hours).
  - The recipe says the final version only (`0.5.0`); the tag says which rc it is. The generated workflow runs for
    every `v*` tag: one that is not of the recipe's version fails in seconds, saying both (user: not silently nothing).

    | Tag | What it does |
    |---|---|
    | `v0.5.0-rcN` | builds, tests and publishes a pre-release; the version of its files is the tag's |
    | `v0.5.0` | promotes the latest published rc of that version on the same commit; none: stops, and says what to do |
    | another `v*` | fails at once: "tag v0.6.0, the project's version is 0.5.0"; nothing is built or published |

  - `csorchestrator-ci promote`, the only job of a final's run, internal to the workflow: the rc's files downloaded and
    checked against its manifest (sha256), the archives renamed, the manifest of the final written with the rc it comes
    from, published. The archives do not change: in five packages of csfoundation `0.5.0-rc1` and csoptimization
    `0.3.0-rc1` the rc is in no file. To check with the first deployment on 1.0: an application may show its version.
  - Providers follow their own promotion (user): csfoundation `0.5.0-rc1`, built with third_party_base_libs `0.2.0-rc1`,
    names `0.2.0` in its final's manifest when that final was promoted from that rc (the same files). Not published, or
    from another rc: the promotion stops and names it.
  - Final tags are never moved or deleted, and no mistake wastes one: the rc missing on the commit is tagged there, built,
    then the final's job is run again. A quick fix too goes through an rc: still one build.
  - A release train is then two rounds in the chain's order: the rcs (edit the version of the providers, regenerate, tag;
    each builds), then the finals (tags only, minutes each). The script of the train for 1.0 does both, and places the
    final's tag on its rc.
  - With it: each recipe's version without `-rcN`; the organisation's rules (`cs-project-template`: "Releases and tags", a
    release "in one build" without an rc) and CONTRIBUTING.md when the projects are on 1.0. Tried first on a small test
    release.
- **csopencvcpu on 1.0** (agreed with the user 2026-12-15; branches `feature/csorchestrator-1.0` of csopencvcpu and of the
  opencv fork). The project API covers it: the 20 default variants, debug and release, eigen3 of third_party_base_libs, the
  packages of Ubuntu, the release. A build is at most about two hours of the six a job lasts. Configured on Ubuntu 22.04
  with gcc. Built on GitHub: its 20 variants green (run 49524912794, 2026-12-15).
  - **In csorchestrator**: `depends_on(contrib, use=Use.SOURCE)`, a repository whose sources another's build reads, without
    a build of its own (opencv_contrib): its checkout comes first and the graph shows it.
  - **In the fork of opencv** (from `cpu`; opencv_contrib needs no change, its `cpu` is used): csCMake's `src` layout, and
    the Windows preset ignores the packages of MinGW, MSYS2, Strawberry and Git (`CMAKE_IGNORE_PREFIX_PATH`) instead of a
    PATH rewritten in the recipe. 1.0 runs the builds by Git's bash, which puts its own MinGW on the PATH: to prove on the
    runners.
  - **System packages, two lists** (0.1.x: one, the `-dev` ones, for the consumers too). To build: the `-dev` ones,
    `Use.BUILD_ONLY`. For the consumers: what the libraries load (the NEEDED of the archives of `v5.1.0-cpu.6`), with the
    names of each Ubuntu (`On(os_version=...)`).
  - **Ubuntu 22.04's libunwind**: the runner's `libunwind-14-dev` breaks `libunwind-dev`, which GStreamer's `-dev` needs:
    `libunwind-dev` is named among the packages to build, so that apt replaces the other; to prove on a runner. The
    consumers no longer meet it: no `-dev` for them.
  - **Dropped**: numpy, Python's packages (`BUILD_opencv_python3` is off), the Microsoft fonts (no package of the list asks
    for them).
  - The version: `5.1.0-cpu.<n>`, the form of its forks' tags; a final for csorchestrator already. `publish(version="5.1.0")`:
    the name of OpenCV's version file is not one that is looked for.
- **csopencvcpu and csopencvcuda stay two projects** (agreed with the user 2026-12-15; before, one project with two
  packages was the proposal). One project needs four things of csorchestrator that nothing else asks for (a repository in
  some variants only, one repository at two refs, a job of its own for the long build, packages that exclude each other
  along the chain), and ties them together: a CUDA build that fails, up to four hours, stops the release of the CPU one,
  the only one used today. Two need none of it.
- **csopencvcuda on 1.0** (user, 2026-12-15: before csorchestrator 1.0, since its CUDA install touches the recipe API and the
  manifest; the worktree `csopencvcuda-1.0`, the opencv fork's `feature/csorchestrator-1.0-cuda`): written, configured on
  Ubuntu 22.04; its first build on GitHub green (2026-12-16, run 49757662297), its
  candidate `v5.1.0-cuda.4-rc1` tagged the same day. What it installs, and why no container:
  `PLAN-csopencvcuda.md`, C2.
- **The order up to 1.0** (user, 2026-12-15: csorchestrator 1.0 first, then the full release):
  1. the install scripts, csopencvcuda built on GitHub with them;
  2. the candidates up to the two applications green;
  3. the results table in the GitHub run's summary (B10): done, csorchestrator `a8211c1` (2026-12-16);
  4. the tests against a real repository (above);
  5. what 1.0 freezes, looked at once as a whole (user, 2026-12-16): the recipe API, the command line, the manifest's
     format, the real recipes beside them. A breaking change after 1.0.0 is a 2.0; now it is an edit of the recipes. The
     manifest with the most care: a published release keeps its format. Reviewed and agreed 2026-12-16: "What 1.0 freezes"
     below;
  6. csorchestrator `v1.0.0-rc1` (user, 2026-12-16), and the recipes on it instead of `next`: a build is the same when it
     runs again, and `next` is free to move while the projects build;
  7. the usage plugin, the release train and ecosystem scripts, CONTRIBUTING on the promotion, a basic user guide (what is
     awkward to explain is still cheap to change: a next rc);
  8. skipped (user, 2026-12-16): a whole promotion tried on GitHub by two small throwaway projects, of no use afterwards.
     What it would prove, a final whose provider was promoted too, is proven on local folders, and on GitHub by the
     second project of the full release, csfoundation after third_party_base_libs, followed closely: a bug there is a
     1.0.1 and a new candidate of csfoundation, before the rest of the chain;
  9. csCMake 1.4.0, final;
  10. `next` merged into `main`, csorchestrator 1.0.0.

  Then, in this order:

  11. the full release (below): the projects move to the 1.0.0, one new candidate each, promoted to finals;
     their `feature/csorchestrator-1.0` merged into `main`; cs-project-template v2.0.0;
  12. a clean workspace (user, 2026-12-15), the last check of 1.0: what is only local looked for (commits, edits, the files
     git ignores), the workspace folder renamed, not deleted; the repositories cloned anew in a folder of the same name,
     set up and built by the user guide, as a new user would. The old folder is deleted some weeks later. `previous_works`
     (old repositories with edits that may exist nowhere else) goes out of the workspace first, with a backup. Not kept:
     the `cs-workspace.local.toml` files and csCMake's two stashes (the user's word).

  After 1.0: first the guide for a new machine (`PLAN-getting-started.md`, user, 2026-12-16), then `doctor`, which checks what the
  guide installs. No order for the rest: the releases from the GUI (B22), a run of its own for each long Mac build, the named
  options of the packages, the sample "Behind the scenes".
- **Where the order stands** (2026-12-16). Steps 1 to 10 are done: csCMake `v1.4.0`, csorchestrator `v1.0.0` and its site,
  cs-project-template `v2.0.0`, and `copier update` to it in every repository before the release train (user, 2026-12-16).
  Next is step 11:

  | When | Do | From |
  |---|---|---|
  | Step 11, done (2026-12-17) | The release train, the candidates: every project on its `main`, all seven released | |
  | Step 11, next | B23, D1 to D6: packages of the system not declared, found on a clean Ubuntu; the smoke tests on a clean machine (csCMake 2.0, csorchestrator 1.1, the samples), then Qt and the candidates again, **before the finals** (a final cannot be changed) | B23 |
  | Step 11, then | The candidates tried; the finals by a second plan, its dry run shown to the user first; csfoundation's followed closely | |

  **The documentation** (user, 2026-12-16): csorchestrator has a site, Sphinx on the Markdown pages of `docs/` as csCMake's,
  published from `stable`, so from 1.0.0 on; before its tag, in the GitHub settings: Pages from GitHub Actions, and `stable`
  allowed in the environment `github-pages`. The template says only the first commands and links the rest (the site, the
  README, its own `docs/vscode.md`): a change of csorchestrator needs no new template. The template is merged and its
  v2.0.0 tagged after 1.0.0, so the links work when the projects take it.

  A branch `review/1.0` is deleted once all of it is merged. `next` does not move while a project that installs it builds.
- **What 1.0 freezes** (reviewed on the eight real recipes, agreed with the user 2026-12-16). In three groups, a commit
  and a review each: the manifest, the recipe API, the command line. The recipes change once, with the move to
  `v1.0.0-rc1`.

  | | Today | Agreed |
  |---|---|---|
  | M1 | A manifest with one variant, or one value of a condition (`when`), that this csorchestrator does not know (a new Ubuntu) is refused whole | That variant is left out; a condition on that value does not match. Before 1.0: the versions in use would refuse the new releases |
  | M2 | A kind of system need it does not know, beside `apt`, is dropped in silence | An error that names it and says to update csorchestrator |
  | M3 | The sources have a ref and a commit, no address (`qt6` is `qt5.git`) | The url, written always, optional when read (csqt6's final is published without it) |
  | A1 | A recipe imports from 12 internal modules | One public module; the rest internal |
  | A2 | Every recipe passes `profiles=standard_profiles()` | The default |
  | A3 | `csorchestrator-ci`, and the steps, extensions and rules written by hand, look public | The documentation says they may change in any version |
  | C1 | `--recipe` on every command | Found, when the folder has exactly one `*_project.py` |
  | C2 | `--variant` takes a variant or a compiler | `--variant` and `--compiler` |
- **The workflow of a project built in place** (found 2026-12-16, csImgTracker's `v0.2.7-rc1`, run 49807566454: every variant
  failed at its package): generated in a worktree, it looked for the install in a folder named as that one
  (`csImgTracker-1.0`), not as the repository. Fixed in csorchestrator; the two applications' workflows regenerated;
  csImgTracker's candidate is a `v0.2.7-rc2`.
- **The full release on 1.0, up to the applications: pending** (user, 2026-12-15), after csorchestrator 1.0.0 (step 11
  above). One train, when every project is on 1.0, instead of new candidates of part of the chain now: the builds,
  the download of providers and the publication of a candidate are proven on GitHub, so those would test nothing new.
  - What it waits for: csopencvcpu's first green run, then csImgTracker. On their branches: csVisOpenGL in csfoundation
    (with its sample as a deployment), csSkiTracker (without OpenCV, which it never used) and csImgTracker's recipe
    (2026-12-15). csSkiTracker is built here on the chain rehearsed with local releases named as the next candidates
    (`csorchestrator-ci stamp`): csfoundation `0.5.0-rc2`, csoptimization `0.3.0-rc2`.
  - The train: third_party_base_libs, csfoundation, csoptimization and csopencvcpu each need a candidate made with today's
    workflow (the first three have an rc1 of before promotion: no final can come from it). csqt6 does not:
    its final `v6.12.0-cs.1` is published.
  - Not proven yet, and what the train will test: a promotion whose providers are promoted too; a real Qt deployment with
    its smoke test.
- **A job GitHub gives no runner** (user, 2026-12-14 and 15). macOS jobs are lost for lack of runners: conclusion
  `cancelled`, no runner, no steps, the annotation "The job was not acquired by Runner of type hosted", after about 17
  minutes. GitHub runs a job again only once its whole run has ended.
  - **A retry workflow, generated: as built** (2026-12-15, `backends/github_retry.py`), after csCMake's
    `.github/workflows/retry.yml`, written by hand there (csCMake does not generate its CI). Agreed with the user:
    - It looks at the failed runs of the last two days, when a run ends (`workflow_run`) and by a timer.
    - It starts a run again (`rerun-failed-jobs`: what passed is kept) only when jobs were lost that way **and nothing else
      failed**: with a real failure, no retry at all.
    - Never one already started again: one retry workflow at a time (`concurrency`), only runs that have ended, the run's
      state and attempt read again just before. Nor one cancelled by someone, nor one with a newer run of the same
      workflow, event and branch.
    - After the last retry: a warning, the run stays red.
    - `actions: write`, `checks: read`; no secret, no csorchestrator on the runner, no checkout.
  - Seen on GitHub with csCMake's (night of 2026-12-14): `smoke` 49415289016 lost a macOS 26 job; its end started Retry,
    which started it again (49419333081); green at attempt 2; the end of that run woke Retry up too, so a second loss does
    not wait for the timer. The timer (`*/30`) never ran in nine hours, the cause not known: moved to minute 7, away
    from the busy ones. To see: whether it runs now.
  - In the recipe: `retry=Retry(times=3, every=Every.HOUR)`, on by default (every hour: user, 2026-12-15, the end of a
    run does the work, the timer is a safety net); `every` is an enum (5, 10, 15, 20, 30, 60, 120
    minutes: what a cron can say evenly), `times` from 1 to 50 (GitHub's limit); `retry=None` turns it off.
  - `generate github` writes it beside the workflow, `<name>-retry.yml`, and `--check` checks both, so the workflow's
    pre-commit hook covers it: no hook more. Turned off: a file left there is reported, not deleted. `-o FILE` writes
    `FILE` and `FILE-retry`; `-o -` the workflow alone.
  - csorchestrator's own: `smoke-github-retry.yml`, from the GitHub smoke's recipe by its hook; it covers `ci.yml` too, with
    `ci-ok` not a failure of its own (`Retry(also=(WatchedWorkflow(...),))`: for any project's workflow written by hand).
  - It works from the default branch only: for a project, and for csorchestrator, once 1.0 is on its `main`.
  - To do: csqt6, third_party_base_libs, csfoundation and csoptimization regenerated, once this is on `next`.
  - Long builds (Qt), proposed, to decide: each macOS variant a run of its own, of the same generated workflow, started by
    the main run; a job there waits for them, runs a lost one again at once and takes their parts, then the release as
    today. To check: the 6 hours a job lasts, `workflow_dispatch` needing the file on `main`, finding the run started.
    The alternative: a second macOS job in the same run, of the variants lost in the first.
- **Named options of a package** (user, 2026-12-14; when a second project needs one): a provider's system packages for an
  optional part, e.g. Qt's ODBC driver, named by the provider and chosen by the consumer (`qt["qt6"].using("odbc")`). Until
  then the application that ships the plugin says its packages; csqt6 says the xcb plugin's, checked in its CI.
- **Working on one library, for the documentation** (user, 2026-12-15): csorchestrator supports the cases as it is, no code
  to write; the documentation says how we suggest to work. The example: csVisOpenGL, built by csfoundation from csCore
  (its own), Qt and the base libraries (providers, prebuilt). Tried on 2026-12-15, gcc, four configurations, tests included.

  | Who | Suggested | Cost |
  |---|---|---|
  | Works on the library, maybe on csCore too: the default | The parent project (csfoundation) with a personal profile: the library and the ones it needs from the same project | 167 s the first time (csCore 48 s), 2.1 GB |
  | Works for long on that library only | A small recipe of one's own, in a folder outside the library: it checks the library out, everything else is a provider (csCore from csfoundation's release) | 116 s the first time, 1.5 GB; 17 lines |
  | Does not want our binaries or csorchestrator | The library is plain CMake (`find_package`): one's own Qt, Eigen, csCore in `CMAKE_PREFIX_PATH`, csCMake beside it (to try before documenting it) | theirs |

  - The profile goes in the project's `cs-workspace.local.toml`, not committed; `keep` leaves the checkout worked on as it is:

    ```toml
    [repos.csVisOpenGL]
    mode = "keep"

    [profiles.vis]
    description = "csVisOpenGL and what it needs"
    select = [{ tag = "checkout" }, { step = "provide" }, { step = "build/csCore" }, { step = "build/csVisOpenGL" }]
    ```
  - The small recipe is temporary. It does not change the library and has no CI (no workflow unless generated, and then
    on demand), so nothing is built twice on GitHub. Kept for long it ages: the library is tried against the csCore of an old
    release. A change is validated by the parent project's CI in every case.
  - Not in the library's CMake: a getter of the prebuilt libraries there would be a second csorchestrator (variants,
    manifests, providers of providers), with the versions in two places, to switch off when the parent project builds it.
- **A sample of everything, and "Behind the scenes"** (user, 2026-12-14): one small sample that covers every kind of
  step (checkout, a provider's precompiled packages, system packages, build, install, quality, package, deployment,
  smoke test, record, release), shown twice: in the project API, and as the steps that API makes. It is a section of the
  documentation, "Behind the scenes". Proposed shape, to agree when it starts:
  - a sample of its own, made of the smoke projects (`tests/smoke/projects`: small, they build in a minute), not tpbl:
    tpbl is large, covers neither deployments nor smoke tests, and its preview goes at S7;
  - `sample_project.py` (the API) and `sample_steps.py` (the same steps written by hand, commented); a test says that
    the two give equal steps, so the explanation cannot drift from the code, and the sample is built in CI;
  - the section follows one repository through both: the line of the recipe, its steps, what each does locally and the
    command it becomes in the generated workflow.

### Checks per slice

Every slice: its steps run on the smoke project from the CLI, the TUI and the GUI; the generated YAML snapshot is
reviewed; a fault injected in its handler gives a report, never a crash; coverage gate 80% (from S0).

- R0′ (done): v0.1.4 released and pinned by every project; `migration/reference` on `next`.
- S0 (done 2026-12-03, by hand and in tests): the GUI and the TUI run the fake steps in a worker, show live output, stop on request (no process left behind),
  survive `Fail` and `Raise`; the view-model tested without a display.
- S1: a dirty repository and a feature branch warn under `keep`, fail under `update`; `clean` asks first; a `path` / `ref` override
  builds without touching the recipe.
- S2: `smokeApp` builds after `smokeB` and `smokeA` from the graph; a cycle fails before the run; Debug-only profile
  builds one configuration.
- S3: a smoke release in the local store has the same layout and manifest as a GitHub one; the consumer downloads it;
  a corrupted archive is refused; the `ci` profile refuses a local store; inconsistent local chains stop at configure.
- S4: `describe` / `generate` offline after one `configure`; not-runnable variants listed with the reason; a host with
  gcc and clang builds the smoke projects in both, side by side, or in one when the other is toggled off.
- S5: the pre-flight asks once and nothing privileged runs without consent; the CUDA requirement of csopencvcuda
  expressible as manifest data.
- S6: the smoke project in the API gives the same plan as its low-level form; the Markdown report from the run record.
- S7: every consumer does everything its reference recipe does (outputs may differ); the generated workflow of the
  first migrated project green on every variant, a release made with it; one train rehearsed locally end to end.

### Risks

- A new core while the projects depend on 0.1.x: they stay pinned; the release train keeps working on 0.1.x until a
  project migrates; fixes in 0.1.x only when blocking.
- Two code bases for a while: R0′ freezes 0.1.x features (the quality job of csCMake 1.3.0 is the last one).
- UIs early, domain still moving: the view-model takes the churn; the UIs stay thin until S6.
- The smoke project too simple to reveal real problems: the reference recipes are read at each slice for the cases
  the slice must cover; S7 is where the real projects decide.
- Generality creeping in: no backend but GitHub built, no web GUI, no generic matrix until a real need.

---

## 6. Decisions (taken 2026-12-01, with the user)

| # | Question | Decided |
|---|---|---|
| Q1 | Explicit configure stage? | Yes: the project script pure; ~~`plan.json` a cache~~ dropped 2026-12-14, the plan made at every run, with runnable-here per variant and step; **no lock file** (exact tags, sha256 from the providers' manifests, provenance in the release manifest) |
| Q2 | Runner exec mode? | As a translation, native first (2026-12-09): native steps per csorchestrator step; `csorchestrator-ci` only for our own logic (release download, manifests, packaging), without the recipe (2026-12-13) |
| Q3 | Distribution | Git tags (pip from the tag); a wheel per release only if CI install time matters; no PyPI |
| Q4 | TUI / GUI | Textual TUI and PySide6 GUI on the same engine |
| Q5 | Backends after GitHub | None built; a GitLab / Jenkins feasibility assessment; local containers parked (native development and builds) |
| Q6 | Variant → runner mapping as data in csCMake | Yes (proposal kept; to confirm at S7) |
| Q7 | Manifests declarative (1.0's schema) | Yes, system requirements as packages or scripts (install, check, verify), with scope and effects; no reader of 0.1.x's manifests (2026-12-10: every library released anew on 1.0) |
| Q8 | Default local checkout policy | ~~`auto`~~ revised 2026-12-02: three modes `clean` / `update` / `keep` (B12 amendment), the default decided in S1 (proposed `update`) |
| Q9 | `cs-workspace.local.toml` | Yes: `path`, `ref`, `workspace`, and the developer's profiles |
| Q10 | Names of the project API | As proposed (B13) |
| Q11 | Drop `<name>_config.py` | Yes, with each project's move to 1.0 (2026-12-10: no backward compatibility, every provider released anew) |
| Q12 | Project API before the core | No: on the new core (S6) |
| Q13 | Refactor in place or a new core? | A new core (1.0); knowledge ported; 0.1.x frozen after the quality job |
| Q14 | Organising concept | Steps with actions and extras, profiles (default and local), the plan decided before the run (B15) |
| Q15 | State | No hidden state (B17) |
| Q16 | Robustness | Results for expected failures, guards and bug reports at every boundary, fault-injection tests (B19) |
| Q17 | Order of work | Vertical slices on an offline smoke project, the TUI and GUI from S0, real projects after S6 (§5) |
| Q18 | Two UIs at once | Yes, thin, over a shared view-model (B18) |
| Q19 | Local releases | Yes, in S3 (B20): same layout and manifest as GitHub, store chosen per provider locally, refused by `ci`; per-library selection stays parked |
| Q20 | Where the new core lives | A `next` branch (1.0.0-dev); `main` keeps 0.1.x until the first migration; the 0.1.x recipes in `migration/reference/` on `next` (2026-12-02) |

---

## 7. Quick fixes (independent of the plan)

- `csImgTracker_project.py` and `csSkiTracker_project.py`: the orchestrator is created with
  `create_orchestrator_factory_all_supported_cases`, then overwritten by `create_default_orchestrator`: drop the
  first. With the next release train (`TODO-org.md`).
- ~~csopencvcpu provider `project_version`~~, ~~README stale names~~: fixed (checked 2026-12-02).

## 7b. Requirements from the organisation plan (2026-11-20)

- **The release records ref, tag and commit of every repository built** (§4.3.6): in the manifest (R1), and a rebuild
  of an old release from its manifest (the provenance it records, §3b).
- **Release of an outer project with its inner repositories**: tag the inner repositories on the commits built (own
  semver for libraries, `-cs.N` for forks), move their `main`, then the outer release (R9 `ecosystem release`; a skill
  until then).

### 7c. Builds and releases (2026-11-20)

- Release candidates as pre-releases: the release job sets `prerelease` when the tag has `-rc` (done 2026-11-20).
- Builds on `main` (the trunk) and tags; none for `stable` or pull requests; a feature branch on demand (dispatch); the
  weekly schedule on `main` (done 2026-11-20).
- Later, an optimisation: a tag republishes the build of its commit (the `dev` run, its artifacts and the inner
  commits it recorded) instead of rebuilding; the final tag republishes the rc. Not a rule: a tag may always build.
- Schedule per project: done 2026-11-22 (`schedule=` in each recipe, the weekly queue of `PLAN-cscosine-org.md` §8;
  csqt6 stays weekly, Sunday evening). Later, if fixed times prove fragile: chain the queue with `workflow_run`.
- **Backlog from the organisation plan's minimal R0** (2026-11-21; `PLAN-cscosine-org.md` §7.3, §8 S2): a
  `pull_request` trigger for `main` in the generated workflows; a final `ci-ok` job (`needs:` all, `if: always()`)
  as the one stable check a ruleset can require; build once per commit (the republish above). Until then `main`
  builds after the merge.
- **Build after the checks** (2026-11-22, from `PLAN-cscosine-org.md` S8): the template's `.github/workflows/checks.yml`
  (full pre-commit in the project venv) runs beside the generated build workflow, not before it: a failed check does
  not stop the build. Later (R6, with the smaller generated YAML): `checks.yml` callable (`workflow_call`), the
  generated workflow calls it as its first job and the matrix `needs:` it, so a failed check skips the build (fewer
  builds). Then the template's tool `ci.yml` drops its own pre-commit step (it runs in every matrix job today) and
  calls `checks.yml` the same way. A ruleset requiring the checks on `main` is not the way: it ends direct commits.

## 8. Parking lot

**Local providers and multi-project runs** (added 2026-11-20; future, not scheduled). A local run already produces
what a release contains (archives, manifest, deploy folder). Use it as a provider:

- A **local release store**: scheduled since 2026-12-01 as B20 (S3), per provider. What stays here is the finer
  grain below.
- **Per-library provider selection in the consumer**: csImgTracker takes csVisOpenGL from that local store and
  everything else from the GitHub release. It is an explicit, manual choice (`cs-workspace.local.toml`, git-ignored:
  `[provider.csfoundation.libs.csVisOpenGL] store = "local"`), shown as a warning in every run and never allowed in
  CI or a release (`strict`). Consistency check: the local build must use the same versions of its own dependencies
  (csCore, third_party_base_libs, …) as the release it partially replaces, from the manifests; a mismatch stops the run.
- **Multi-project temporary workflows (GUI / TUI, B9)**: open several projects, compose a one-off run ("csfoundation:
  build + deploy csVisOpenGL locally → csImgTracker: build `main` variant with it"), run it, throw it away. Builds on B6
  (selection), B12 (workspace), the local store and the graph of B13.

Why this rather than building a provider library from source inside the consumer: it reuses the provider's own recipe
(build configuration, options, variants) unchanged, and it is the same mechanism as a real release, only stored
locally. It also gives the shortest loop for a project + library change (`PLAN-cscosine-org.md` §4.7). Until then that
loop is the release chain (rc of the provider), or a manual `CMAKE_PREFIX_PATH` to a local install.

**Independent builds at the same time** (added 2026-12-10, user: low priority, not really important). Builds run one
after the other (only checkouts are concurrent, `Step.concurrent`); each build is already parallel inside (Ninja on
every core), so what is serial is configure, install and tests, noticeable on many small libraries (third_party_base_libs
locally: 70 steps, 663 s). If done: builds without a need between them at once, with a job budget shared by them (two
Ninjas must not each take every core: `CMAKE_BUILD_PARALLEL_LEVEL` / `-j` split), output kept per step as today.

**A `main` channel of providers** (added 2026-12-02; an idea, undecided: it may add more noise than value). Today a
consumer's `main` pins a release of each provider, so a change of csCore reaches csImgTracker's `main` only through an
rc of every project in between. The idea:

- every green `main` build publishes a pre-release `vX.Y.Z-dev.N` (the version `main` already has, by the bump rule;
  `N` the run number; immutable, as every tag);
- a provider in the recipe is a pin (`release="v0.1.4"`) or a channel (`channel="main"`: the newest `-dev` release,
  resolved at run time); a consumer's `main` may follow the channel;
- every build records in its manifest the exact release it resolved (the provenance of B12), else a red consumer
  cannot tell its own change from its provider's;
- a tag build refuses a channel: a release pins finals or rcs only (the release train pins what the channel
  resolved, then tags);
- retention: the last few `-dev` releases per repository (a tpbl build is ~350 MB of assets even after v0.1.4);
- no chained triggers at first: the weekly queue already runs in dependency order, so each Monday build takes the
  `-dev` releases its providers made hours before.

Doubts (the user, 2026-12-02): libraries should evolve slowly, with few releases; applications and final projects
faster. The benefit shows now, in a phase of fast change across the chain (rules, templates, csCMake, csorchestrator
itself); in a stable phase a consumer's `main` moving under it by itself may be counterproductive: red builds caused
upstream, results that depend on when the build ran, a pre-release per `main` build to store and prune. Decide when
the ecosystem is stable, with the cost of a release train then as the measure; an alternative with less noise is
the train itself made cheaper (`ecosystem release`, S8; B20's local rehearsal).

Generic matrix axes (would allow csorchestrator's own CI); Azure Pipelines; web GUI; interoperability with vcpkg /
Conan registries (export, not compete).
