# Plan: from a new machine to the first build

Date: 2026-12-16 · Status: **approved** (2026-12-17, with the user), G2 in progress

Goal: one guide that takes a machine with a system just installed, any system and version we build for (user, 2026-12-17), to a
cscosine project built, tested and open in VS Code. Written once, linked by every repository.

## 0. Why

Every page we have starts after the machine is ready:

| Page | Starts from |
|---|---|
| README of a repository (from the template) | Python, Git and uv installed; nothing on compilers, CMake, Ninja |
| csorchestrator's user guide | `./setup.sh` |
| csCMake's "Requirements" | The names of the compilers, not how to install them |
| The template's `docs/vscode.md` | VS Code installed, a build there |
| csWiki | Single notes: SSH keys, the identity of Git, several accounts |

The order of the steps, the Visual Studio components (clang-cl is one of them) and the packages of Ubuntu are written nowhere.
The occasion: the user soon has a new machine, with Windows and Ubuntu 26.04 both just installed. The only way to know that
such a guide is complete is to follow it on a machine where nothing is installed yet.

## 1. Where

**`GETTING-STARTED.md` in `cscosine/.github`**, beside `CONTRIBUTING.md`: that one says how changes move, this one how to get
to the first build.

| Place | For | Against |
|---|---|---|
| **`cscosine/.github`** (chosen) | What it says is of the whole organisation; the organisation's page has a "Get started" already, to link it from; public, readable on GitHub with nothing to build | Not a site |
| A copy in each repository, by the template | Read without leaving the repository | The same text in 20 repositories; a correction needs a template release and 20 updates |
| csorchestrator's site | The next page is there | Generic: it does not name cscosine's projects, accounts or repositories |
| csWiki | Made for tutorials | To tidy up first (G5); notes, not kept current with the releases |

The template gets one line in the README of every repository, instead of a copy: "A new machine: <link>".

Each thing stays where it is explained today and is linked: uv's installers (its site), `run` and the profiles (csorchestrator's
user guide), VS Code (the template's page), SSH keys (csWiki). The guide has the order, the commands and how to check them.

## 2. What it says

**For every system and version we support**, those of the variants (csCMake's `default_variants`): a new one in the matrix is a
new one in the guide.

| System | Versions | What differs, as known today |
|---|---|---|
| Ubuntu, x64 and arm64 | 22.04 | Its own CMake (3.22) and Python (3.10) are too old: both from elsewhere (seen on the user's machine) |
| | 24.04 | CMake to check: 3.31 is needed |
| | 26.04 | To check: perhaps all from its own packages |
| Windows x64 | 10, 11 | Visual Studio 2022 and 2026, each with clang-cl: which one to install, and when both |
| macOS, Apple Silicon | 15, 26 | Xcode, or its command line tools for Ninja only |

The steps are the same for all, in the same order. **Only step 2, the tools, has a section for each system**, with a table of what
changes by version: one text to keep current, not eight guides. Every step ends with **a command that shows it worked**, and what
it prints.

1. **Git and GitHub**: Git, the identity, an SSH key, access to `cscosine`.
2. **The tools, by system and version**: the compilers, CMake 3.31 or newer, Ninja, Python 3.11 or newer, uv, a debugger.
   Windows: Visual Studio with the C++ workload and the clang-cl component; long paths.
3. **What this machine can build**: `csorchestrator describe` says which variants, and why not the others: the check of step 2.
4. **VS Code** with its `code` command, and Claude Code with the `cscosine` marketplace (optional).
5. **The first build, a small one**: third_party_base_libs, one compiler (`csorchestrator run --compiler gcc`,
   `msvc` or `appleclang`).
6. **The first application**: csImgTracker (user, 2026-12-17), with a window to look at and a video in its repository to try it on.
   Its providers, OpenCV and Qt among them, are downloaded, and it needs packages of the system: csorchestrator prints the
   command, so the guide shows that too. Then `open-code`.
7. **Only for some projects**: building Qt or OpenCV, CUDA.
8. **Then refer to**: csorchestrator's user guide, `CONTRIBUTING.md`.

Not in it: a script that installs everything. The commands are to copy; a script comes only if they prove too many.

**To find out, not to assume**: the versions each Ubuntu has of CMake, Ninja, Clang and Python, and the one source to use where they
are too old (the same for 22.04 and 24.04, better without a list of packages of others); whether Visual Studio 2026 alone is enough,
or 2022 too for its variants; what Windows asks for scripts (`setup.ps1`) and for long paths; line endings.

**How each one is tried.** The guide says for every version whether it was followed from nothing, and when:

| System | Tried on |
|---|---|
| Ubuntu 26.04 | The user's new machine, VS Code included |
| Ubuntu 22.04, 24.04 (and 26.04 before the machine comes) | A container of the bare image (Docker is on the user's PC): all but VS Code and the GUI |
| Windows | The user's new machine, with its version; the other by its differences only, until there is a machine |
| macOS 15, 26 | No machine of ours: GitHub's runners have the tools installed already, so they prove the build and not the installation. Written from Apple's pages, and said so |

## 3. Steps

| # | Step | Content | Status |
|---|---|---|---|
| G1 | Draft | The guide for every system and version, written from what the workflows, `host_probe` and the READMEs say; what is not certain marked. Drafted (2026-12-17); Windows and macOS not tried | done |
| G2 | Ubuntu 22.04, 24.04, 26.04 | Each from its bare image in a container, to third_party_base_libs built with GCC and Clang; then 26.04 on the new machine, up to csImgTracker and VS Code. Followed to the letter: every surprise corrected in the guide at once. In containers (2026-12-17): the tools, `describe` and third_party_base_libs, GCC and Clang, on the three; csImgTracker stopped on packages its providers did not declare: B23 of csorchestrator's plan, not a matter of the guide; after its D6 the smoke tests on clean machines cover it | doing |
| G3 | Windows, just installed | The same on the new machine; also V3 of `PLAN-vscode.md` (VS Code on Windows) | todo |
| G4 | Links | The organisation's page ("Get started"), a line in the template's README (with its next release), csorchestrator's and csCMake's docs where they ask for the tools | todo |
| G5 | csWiki, tidied up (separate, not urgent) | What is a guide goes where its subject is, the notes stay; one look and one index. What the guide links (SSH keys, the identity of Git) first | todo |
| G6 | `csorchestrator doctor` (after G2, G3) | Checks what the guide installs: the list is then known by experience. Until then `describe` does most of it. From csorchestrator's plan (S5), after the guide and not instead of it | todo |

**With the clean workspace** (step 12 of csorchestrator's order): G2 is the better form of its last check, "as a new user would",
since here the tools are installed already. The check is done on the new machine; on this one step 12 keeps the
search for what is only local and the workspace renamed and cloned anew.

## 4. Decided, and open

- Decided (user, 2026-12-17): the place, `cscosine/.github`; every system and version we build for; csImgTracker as the first
  application; step 12's check "as a new user" on the new machine.
- Open: Windows and Ubuntu on the new machine as two systems, or Ubuntu in WSL: the guide follows what the user has.
