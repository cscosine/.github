# Plan: csCMake for small organisations (presentation and adoption)

**Status:** proposed (2026-11-30), to approve; no step started. Steps AD0–AD9.

## 0. Why

csCMake was built for the cscosine projects, but it solves a problem every small C++ organisation has: several
libraries and applications that depend on each other, built for a few platforms and configurations, with nobody whose
job is the build system. A university lab, a research group or a small company typically has:

- every developer (every PhD student) writing CMake in their own way; old projects that nobody can build after their
  author leaves;
- installed packages (`<Ns>Config.cmake`, components, versions) done wrong or not at all, so projects are consumed by
  copying sources or with `add_subdirectory`;
- "which flags, which generator, how do I build on Windows / macOS" answered again by each newcomer;
- no shared quality bar (warnings, sanitizers, clang-tidy, coverage).

csCMake answers all four with one API, ready-made presets and per-target quality levels. What it lacks is a
**presentation layer**: today the documentation is good for someone who has already decided to use it, but it does
not convince someone who has not, and adopting it outside cscosine takes knowledge that is only in this organisation.

### Positioning

- **For:** small organisations (labs, research groups, small companies) with several related C++ projects, wanting
  one standard way to write, package and build them.
- **Not:** a package manager (it uses what `find_package` finds: works with vcpkg, Conan or system packages), not a
  replacement for CMake (the projects stay CMake projects), not worth it for a single standalone repository.
- **Neighbours** (to compare against, AD3): KDE Extra CMake Modules, LLNL BLT, YCM (robotology), gz-cmake, ament_cmake
  (families of projects with shared CMake); cpp-best-practices/cmake_template, StableCoder/cmake-scripts,
  sanitizers-cmake (warnings, sanitizers, analysis); ModernCppStarter + PackageProject.cmake, cmake-init (packaging
  boilerplate); vcpkg, Conan, CPM.cmake (package managers: complementary).
- **What is distinctive:** presets generated from a registry for every platform / compiler / generator (usable without
  csCMake); generated package configs with components and their dependencies; custom configurations (Paranoid,
  Sanitize, Coverage) installed side by side; quality levels per target; no hidden side effects.

### The adoption barriers to remove

1. **The workspace layout** (csCMake cloned next to the projects): fine inside one organisation that decides its
   layout, a barrier for a first try. A first try must be possible from one project alone (AD5).
2. **All-or-nothing perception:** the `cs_*` commands wrap CMake's own. The docs must show that a project can adopt
   csCMake gradually, mix `cs_*` and plain CMake, and leave it (AD4).
3. **Ecosystem coupling:** csorchestrator, cs-project-template, the release chain are cscosine's. csCMake must be
   presented, and work, alone; the rest is optional.
4. **No visibility:** no comparison, no talk, no picture of what it does.

## 1. Proposals

### 1.1 The homepage (docs/index.md and README.md)

The documentation site (Sphinx, Furo, `cscosine.github.io/csCMake`) is the front door. `docs/index.md` already has
the tagline, cards and "With csCMake / Plain CMake" tabs. It becomes a landing page:

- **Hero:** one sentence for whom ("one CMake standard for a team with many C++ projects"), the 3 commands of a first
  build, links: Get started, Adopt in your team, Slides.
- **The problem, in pictures:** a diagram of a family of projects (libraries → packages with components →
  applications), built for N platforms × M configurations; what each project writes without / with csCMake.
- **The examples** (the existing tabs, kept short; line counts side by side).
- **Who it is for / not for** (§0 Positioning), the comparison table (AD3) as a link.
- **Adoption path:** try (one project, 15 minutes) → standardise (the team's template) → scale (workspace, presets,
  CI).
- Visual identity: a logo and a favicon, Furo colours, a social preview image for GitHub (AD8).

README.md stays short: the tagline, a picture, the 30-second example, links to the site.

### 1.2 Guides for an organisation

- **"Adopt csCMake in your team"** (`docs/user/adopt.md`): workspace layout, a library and an application using it,
  presets, the team template; what one person (the build owner) does once, what each developer does.
- **Migration recipe** (`docs/user/migrate.md`): from a typical plain `CMakeLists.txt` (targets, install, Config.cmake
  by hand) to csCMake, step by step, one target at a time.
- **The way out** (in the same page or design decisions): what csCMake generates, and how to replace it with plain
  CMake; lowers the risk of the decision.
- **Comparison** (`docs/advanced/comparison.md`): the neighbours of §0, what each does, when to choose which; honest
  (where csCMake is not the right tool).

### 1.3 Slides

A deck of ~12–15 slides for a lab meeting, a team talk or a meetup: the problem, what csCMake is, three before/after
examples, presets and quality, the adoption path, the comparison, how to start. Kept in the repository with the docs,
so it follows the releases.

Options for the source (decision AD0): Markdown slides (Marp or reveal.js from Markdown) built by `docs.yml` to HTML
and PDF and published under the site (`/slides/`); or a deck made with the Claude Slides artifact type, exported to
PDF / .pptx and linked from the site. Recommended: Markdown in the repository (reviewed and versioned like the docs,
same diagrams).

### 1.4 Consumption without the workspace

For a first try a project must get csCMake without cloning it next to itself:

- `FetchContent` / CPM.cmake of a release (the release package already exists): the presets must then be found from
  the fetched copy, or the project uses its own presets;
- an installed csCMake (`find_package(csCMake)`), for system-wide or container installs;
- later, if asked for: a vcpkg / Conan port.

The workspace layout stays the recommended setup for an organisation; the docs say which mode is for what.

## 2. Steps

| Step | What | Where | Status |
|---|---|---|---|
| AD0 | Decisions: positioning (§0), slide toolchain (§1.3), consumption modes to support (§1.4), name of the guide pages | this plan, with the user | todo |
| AD1 | Homepage: landing page (`docs/index.md`), diagram of a project family, README rewritten short | csCMake | todo |
| AD2 | "Adopt csCMake in your team" guide, from zero to a library and an application in 15 minutes | csCMake `docs/user/` | todo |
| AD3 | Comparison page with the neighbours (§0), linked from the homepage | csCMake `docs/advanced/` | todo |
| AD4 | Migration recipe from plain CMake, and the way out | csCMake `docs/user/` | todo |
| AD5 | Consumption without the workspace: FetchContent / CPM and installed csCMake, with a smoke test each; docs | csCMake (code, tests, docs, CHANGELOG) | todo |
| AD6 | A starter template for any organisation: a slim variant of cs-project-template without the cscosine parts (csorchestrator, release chain), pinning a csCMake release (csCMake TODO "Project template") | cs-project-template | todo |
| AD7 | Slides: the deck (§1.3), built and published with the docs, linked from the homepage | csCMake `docs/slides/` | todo |
| AD8 | Visual identity, of the cscosine family (user, 2026-12-14: recalling cscosine and CMake; an own drawing, never CMake's logo or a change of it): logo, favicon, Furo colours, GitHub social preview, repository description and topics | csCMake, GitHub settings (user) | doing: the icon, in the README and the documentation, and the social preview's image (2026-12-14, csCMake `6da2a87`); left: Furo colours, description and topics |
| AD9 | Outreach after v1.0.0 (the user's decision, case by case): announcement (CMake Discourse, r/cpp), a talk | the user | todo |

Order: AD0, then AD1–AD4 (docs only, can go in a 1.0 rc or right after 1.0.0), AD5 (an API / packaging change: a
minor release), AD6–AD8 in parallel, AD9 last, after v1.0.0 and with a stable API.

## 3. Open questions

- Is the target audience also outside academia / small companies (larger teams with an existing build team)? Today:
  no, keep the message focused.
- Does the comparison page name other projects' weaknesses? Proposed: describe facts and scope only, link to them.
- The slides in English only (the docs' language)? Proposed: yes.
