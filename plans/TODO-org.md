# TODO: organisation-level content

Status 2026-11-29. Larger work is in the plans (`PLAN-cscosine-org.md`); this is the list of small items.

- [x] Public `cscosine/.github`: org page, logo and mark, avatars, `CONTRIBUTING.md`, plugin marketplace, plans, rules,
      licensing, the generated overview (`.github-private` retired).
- [x] `LICENSING.md`: the policy (open points: `PLAN-licensing.md`).
- [ ] Templates: `CITATION.cff`, `THIRD_PARTY_NOTICES` for deliveries, the "how to replace Qt" text for applications.
- [ ] Community files: `SECURITY.md`, issue and PR templates (when outside contributions come).
- [ ] Reusable workflows (optional): e.g. the CI of the Python tools, csCMake smoke.
- [ ] `ECOSYSTEM.md` grouped by project along the release chain: each outer project with its inner repositories, forks
      and attention items together (third_party_base_libs and its forks, then csqt6 / csopencvcpu, csfoundation and its
      libraries, ...), instead of one table per topic.
- [ ] **csWiki**: how-to pages (Qt LGPL compliance step by step, making a release), linking to `LICENSING.md`.
- [ ] **csorchestrator** (`PLAN-csorchestrator-architecture.md`): a license field per library in the manifest;
      `THIRD_PARTY_NOTICES` generated into every deployment; a check that fails when a GPL-only Qt module is installed;
      later an SBOM per release.
- [ ] **Every repository**: `CITATION.cff`; the copyright line (`PLAN-licensing.md`, L1).
- [ ] **csorchestrator: the "Download" section of the applications' README, generated** (csImgTracker, csSkiTracker;
      today by hand, the links broke once: `releases/latest/download/` with an old version in the file names, fixed
      2026-12-02 by pinning the tag). How:
      - `generate-github-workflow` (run by every release commit already) also writes the section into `README.md`
        between markers (`<!-- csorchestrator:downloads:begin -->` / `end`), as the template block: the rest of the
        README stays the project's. Generic: no project names in csorchestrator.
      - The content comes from the recipe: the version (the tag `v<version>`), the matrix (one row per OS and
        architecture) and the deployments (`<name>-<version>-<variant>-<deployment>-Release.<zip|tar.gz>`, the names
        the release job uploads, from the same code). The recipe chooses the default variant per OS (today MSVC 2022,
        gcc, Apple Clang Ninja Multi-Config) and the platform labels; a table of every variant below it.
      - Links pinned to the tag (`releases/download/v<version>/...`): the release commit carries the links of its own
        assets; a link is never broken, at worst it is older than the latest (the Releases page next to it).
      - Checks: the block needs no tag (the tag is `v<version>`, the version is the recipe's), but building it
        evaluates the recipe, which today downloads the providers' manifests: too slow and online for a commit hook.
        So the comparison with the README runs in CI only (a pre-commit hook in the `manual` stage, run by
        `checks.yml`, or a step of the generated workflow); local commits skip it. Once `create_orchestrator()` is
        pure (`PLAN-csorchestrator-architecture.md`, B4), the hook can run locally too. After the release is
        published, the release job HEADs every link of the block and fails on one not 200 (needs the release: CI
        only).
      - Where: a small step on the current code (generation already knows the matrix and the deployments), or slice of
        the new core (`PLAN-csorchestrator-architecture.md`, generators) if it comes first.
- [x] csopencvcuda: back into the chain, then its final: `v5.1.0-cuda.1` (2026-11-27, the 0.1.1 train); its next
      steps: `PLAN-csopencvcuda.md` (C1–C6, low priority).
- [ ] **VS Code as an IDE** on the build folders of the workspace, for every C++ repository (template `.vscode/`, the
      workspace file written by csCMake or csorchestrator, `open-code.sh` / `.ps1`): now a plan, `PLAN-vscode.md`
      (rolled out 2026-11-24: template v1.2.3 on every repository; left: V3 Windows, V6, V9).
- [ ] Commit email of `cscosine-dev`: `cscosine@gmail.com` is public. Optional, for future commits only: "Keep my email
      addresses private" and the `…@users.noreply.github.com` address (local `user.email` of every clone); past
      commits keep the old address.
- [x] Stale docs found during S4 (documentation only, `[skip ci]`): csfoundation `README.md` still names
      `csfoundation/csorchestrator_config.py` and constants that no longer exist (`CSFOUNDATION_PROJECT_VERSION`,
      `THIRD_PARTY_LIBRARY_DEPENDENCIES`, ...: now `csfoundation_config.py`); csorchestrator `README.md` "Using the
      package" example is outdated (compare with a real `*_project.py`). Done 2026-11-22: csfoundation #6, csorchestrator #7 (`[skip ci]`, no version bump; pipes
      removed from the csfoundation README, dropped 2026-11-16).
- [ ] csfoundation `csfoundation_project.py`: `phase_name_suffix="csoptimization dependencies"` (copy-paste); the fix
      regenerates the workflow (a build): with the next real csfoundation change.
- [x] **Template, `.gitignore` of a csorchestrator project** (done 2026-12-03, template `f2f2cc5`, released with the
  next template tag): `cs-workspace.local.toml` (the developer's settings and profiles, csorchestrator 1.0, next to the
  project script) in the template's `.gitignore` of a `project` (the kind with the `csorchestrator_version` answer);
  earlier than planned (S7), at the user's request: harmless, the file does not exist before 1.0. csorchestrator is a
  `tool`: it keeps its own project line (its smoke project).
- [ ] **Release train for the smaller archives** (low priority, nothing breaks meanwhile): csorchestrator v0.1.4
      (2026-12-02) stores each path of a release archive once; 0.1.3 stored a file N folders deep N times (same
      content, about 60% smaller: third_party_base_libs Linux variants 60 → 25 MB, Qt Linux x64 323 → 92 MiB). Every
      project's `main` pins v0.1.4 already (versions bumped where the rules ask: csfoundation 0.4.1, csoptimization
      0.2.2, csImgTracker 0.2.7, csSkiTracker 0.1.5), so the archives shrink only with a new release of each: a train
      in chain order (`cs-release-train`), csqt6 `v6.12.0-cs.1` and csopencv* the next `-cpu.N` / `-cuda.N` included.
      With it, the small fixes waiting for a real change of these projects: csfoundation `phase_name_suffix` (below),
      csImgTracker and csSkiTracker creating the orchestrator twice (`create_orchestrator_factory_all_supported_cases`
      then `create_default_orchestrator`), and the applications' README download links moved to the new tags.
- [ ] tl-optional and tclap dropped from third_party_base_libs with 0.2.0 (its move to csorchestrator 1.0, branch
      `feature/csorchestrator-1.0`, S2g-4, user 2026-12-10): the consumers stay on 0.1.x until they move, and each
      move to 0.2.0 comes with its change below:
      - tl-optional: csCore (`language/Optional.hpp`, its tests `language/tests/optional`) moves to `std::optional`
        (check for `optional<T&>` and the monadic functions `map` / `and_then` / `or_else` in csCore and its
        consumers; with `PLAN-libraries.md` LB1), `tl-optional` out of csCore's CMake and of
        `csfoundation_config.py`, released through csfoundation.
      - tclap: csSkiTracker (`skiTrackerApp/CommandLineOptions.cpp`, its CMake, `csSkiTracker_config.py`) moves to
        CLI11 (in third_party_base_libs from 0.1.1).
- [ ] Platform matrix: when to drop Ubuntu 22.04 (not while an application targets the Jetson Orin: JetPack 6 is
      Ubuntu 22.04, its `orin` builds fall back to the 22.04 arm64 packages); macOS 15 for as long as GitHub provides the runner. CI cost of
      third_party_base_libs (20 jobs; per job, first run: Xcode ~16 min, macOS Ninja Multi-Config ~10, Ubuntu 26.04
      5-10): one generator per macOS version if needed.
- [ ] third_party_base_libs, optional: the Tracy viewer and `tracy-capture` built from the `tracy` fork. The upstream
      release has them prebuilt (Linux x64, macOS, Windows), but the Linux tools need glibc 2.38 (checked on v0.15.0;
      the viewer is an AppImage, not checked), so they do not run on Ubuntu 22.04, and there is no Linux arm64 build.
      Cost: a GUI application with system packages on the Linux runners (Wayland, xkbcommon, EGL, dbus, freetype; or
      X11 with glfw) and `CPM` downloads at configure (ImGui, capstone, …). If done: a deployment of the fork, Release
      only, one variant per system and architecture, a `--help` smoke run. Until then: the upstream viewer of the
      version of the client, where it runs (Ubuntu ≥ 24.04, macOS, Windows).
- [ ] third_party_base_libs: real recipe tests (the repository list, version alignment, build-matrix invariants;
      only placeholder tests today).
- [ ] Generated plans index (later, not S5 any more: S5 closed 2026-11-22 with the index hand-written): first one
      structure for the plans' status lines (`PLAN-libraries.md` differs), then `plans/README.md` written from them.
