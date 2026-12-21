<p align="center">
  <img src="https://raw.githubusercontent.com/cscosine/.github/main/assets/cscosine-logo.svg" alt="cscosine" width="240">
</p>

<h3 align="center">COmputer Science engINEering, from the first prototype to the product that ships.</h3>

<p align="center">
  Computer vision · geometry · non-linear optimisation · modern C++ and Python
</p>

<p align="center">
  <a href="https://github.com/cscosine/.github/blob/main/ECOSYSTEM.md">📊 Status</a> ·
  <a href="https://cscosine.github.io/csWiki/">📚 Docs</a> ·
  <a href="https://github.com/cscosine/.github/blob/main/CONTRIBUTING.md">🤝 Contributing</a> ·
  <a href="https://github.com/cscosine/.github/blob/main/LICENSING.md">⚖️ Licensing</a>
</p>

---

Most ideas die between the notebook and the release. **cscosine** is built for that gap: the science is done in
quick prototypes, then engineered into libraries and applications that build, test and release the same way on
Linux, Windows and macOS.

> The curve in the logo is an exact −cos *t* over one period: it starts on the ground, rises to the idea, and comes
> back down to earth as a product.

### How we work

| | |
|---|---|
| 🧪 **Prototype** | Try the idea fast, measure it, keep what works. |
| 🛠️ **Engineer** | One build system for every project, dependencies pinned to their releases, CI on the whole platform matrix: Ubuntu 22.04 / 24.04 / 26.04 (x64, arm64), Windows, macOS. |
| 📦 **Ship** | Tagged releases with ready-to-run archives; the licenses of what is inside respected and documented. |

### What lives here

<!-- ecosystem:start -->

<!-- ecosystem:end -->

### Get started

| To | Do |
|---|---|
| Work on a project | `git clone` it, `./setup.sh` (Windows: `.\setup.ps1`), `source .venv/bin/activate`; its README says the rest |
| Start a new project | `copier copy gh:cscosine/cs-project-template <name>`: every repository is created and kept up to date from [cs-project-template](https://github.com/cscosine/cs-project-template) |
| Work with an AI agent | Claude Code reads each repository's rules (`CLAUDE.md`, `AGENTS.md`); the skills of the organisation: `/plugin marketplace add cscosine/.github`, then `/plugin install cs-org@cscosine` |
| Follow the work | [Status](https://github.com/cscosine/.github/blob/main/ECOSYSTEM.md) (nightly: versions, dependencies, what needs attention) |
| Contribute | [How changes move](https://github.com/cscosine/.github/blob/main/CONTRIBUTING.md) (branches, PRs, releases) · [Rules](https://github.com/cscosine/cs-project-template/blob/main/template/.claude/cscosine-rules.md) |

Documentation: [csWiki](https://cscosine.github.io/csWiki/) · [csCMake](https://cscosine.github.io/csCMake/)

### Principles

- **One way to do each thing**, written once and reused by every project.
- **Traceable**: every release is tagged and names the releases it was built from.
- **Open**: our code is MIT; third-party code keeps its license, and we say which.
