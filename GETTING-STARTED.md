# From a new machine to the first build

What to install on a machine with nothing on it, on every system cscosine builds for, up to an application built here and open
in VS Code. Each step ends with a command that shows it worked. Already set up? Start from [step 4](#4-the-first-build).

How a change moves from there (branches, releases): [CONTRIBUTING.md](CONTRIBUTING.md).

| System | Versions | Followed from a machine with nothing installed |
|---|---|---|
| [Ubuntu](#ubuntu), x64 and arm64 | 22.04, 24.04, 26.04 | Steps 2, 3 and 4, x64, GCC and Clang, in containers, 2026-12-17 |
| [Windows](#windows), x64 | 10, 11 | Not yet |
| [macOS](#macos), Apple Silicon | 15, 26 | Not yet |

A command that does not work as written is a mistake of this page: correct it here.

## 1. GitHub

The repositories are public: to build them, nothing is needed. To push changes:

1. An account in the organisation [cscosine](https://github.com/cscosine).
2. An SSH key, once Git is installed (step 2): [how to make one and add it to GitHub](https://cscosine.github.io/csWiki/gitHub/20-SSH-Keys.html).
3. Your name and e-mail in Git: `git config --global user.name "..."`, `git config --global user.email "..."`.

Check: `ssh -T git@github.com` answers "Hi \<your account\>!".

## 2. The tools

What every system needs, and from which version:

| Tool | Version | For |
|---|---|---|
| Git | any | |
| A C++ compiler | the one of the system | GCC and Clang, MSVC and clang-cl, Apple Clang: one is enough to start |
| [CMake](https://cmake.org) | 3.31; with Visual Studio 2026, 4.2 | |
| Ninja | 1.10 | Ubuntu, macOS |
| Python | 3.11 | csorchestrator, the checks |
| [uv](https://docs.astral.sh/uv/) | any | Installs the Python packages of each project |

### Ubuntu

The same for every version:

```bash
sudo apt update
sudo apt install git curl build-essential clang ninja-build gdb python3-venv
curl -LsSf https://astral.sh/uv/install.sh | sh       # in ~/.local/bin: no sudo
```

**Open a new terminal**, so that `uv` is found. Then what this version of Ubuntu is missing:

| Ubuntu | Its CMake | Its Python | Then |
|---|---|---|---|
| 22.04 | 3.22, too old | 3.10, too old | `uv tool install cmake` and `uv python install 3.13` |
| 24.04 | 3.28, too old | 3.12 | `uv tool install cmake` |
| 26.04 | 4.2 | 3.14 | `sudo apt install cmake` |

On 22.04 `python3` stays the system's, 3.10: `setup.sh` finds the newer one by itself.

Check:

```bash
gcc --version; clang --version; cmake --version; ninja --version; uv --version
```

### Windows

In PowerShell, with [winget](https://learn.microsoft.com/windows/package-manager/winget/), which is part of Windows:

```powershell
winget install -e --id Git.Git
winget install -e --id Kitware.CMake
winget install -e --id Python.Python.3.13
winget install -e --id astral-sh.uv
```

**Visual Studio**, the Community edition, with C++ and clang-cl. Either version is enough to work; 2026 for a new machine:

| Visual Studio | winget's name | Builds the variants |
|---|---|---|
| 2026 | `Microsoft.VisualStudio.Community` | `msvc2026` |
| 2022 | `Microsoft.VisualStudio.2022.Community` | `msvc2022` |

```powershell
winget install -e --id Microsoft.VisualStudio.Community --override "--passive --wait --add Microsoft.VisualStudio.Workload.NativeDesktop --includeRecommended --add Microsoft.VisualStudio.ComponentGroup.NativeDesktop.Llvm.Clang"
```

By hand, in the Visual Studio Installer: the workload "Desktop development with C++" and, in its optional components, "C++ Clang
tools for Windows". Already installed without Clang: "Modify" there.

Once, for the scripts of the repositories (`setup.ps1`) and for the long paths of the builds:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
git config --global core.longpaths true
```

**Open a new terminal**, then check:

```powershell
git --version; cmake --version; python --version; uv --version
```

### macOS

With [Homebrew](https://brew.sh):

```bash
xcode-select --install        # Apple Clang and Git: enough for the Ninja variants
brew install cmake ninja python uv
```

The `xcode` variants need Xcode itself, from the App Store, then `sudo xcode-select -s /Applications/Xcode.app`.

Check: `clang --version; cmake --version; ninja --version; python3 --version; uv --version`.

## 3. What this machine can build

A folder for all the repositories, and the first one, [third_party_base_libs](https://github.com/cscosine/third_party_base_libs):
small libraries, no other project needed.

```bash
mkdir cscosine && cd cscosine
git clone https://github.com/cscosine/third_party_base_libs.git
cd third_party_base_libs
./setup.sh                      # Windows: .\setup.ps1
source .venv/bin/activate       # Windows: .\.venv\Scripts\Activate.ps1
csorchestrator describe
```

Check: among its first lines, `variants: 2 of 20 run on this host`, with their names: on Ubuntu x64 one for GCC and one for Clang.
Each of the others says why not ("another operating system"). A compiler you installed is not there? Step 2 has the one
that is missing.

To push from a clone, use its SSH address: `git clone git@github.com:cscosine/<repository>.git`.

## 4. The first build

Still in third_party_base_libs, with one compiler:

```bash
csorchestrator run --compiler gcc       # Windows: msvc; macOS: appleclang
```

It checks out the libraries, builds them and runs their tests, all in the folder `_csw`. Check: its last line
ends with `success` (the warning "a partial release" is right: one machine builds only its own variants); `csorchestrator runs show --log` has the output of everything.

## 5. VS Code

[VS Code](https://code.visualstudio.com/download) (Windows: `winget install -e --id Microsoft.VisualStudioCode`; macOS:
`brew install --cask visual-studio-code`). Check: `code --version`.

Optional, [Claude Code](https://claude.com/claude-code): the repositories name the skills of the organisation, and it offers to
install them the first time a repository is opened.

## 6. The first application

[csImgTracker](https://github.com/cscosine/csImgTracker), the image tracking application, with a window. OpenCV, Qt and our
libraries are downloaded, already built.

```bash
cd ..
git clone https://github.com/cscosine/csImgTracker.git
cd csImgTracker
./setup.sh                              # Windows: .\setup.ps1
source .venv/bin/activate               # Windows: .\.venv\Scripts\Activate.ps1
csorchestrator run --compiler gcc       # Windows: msvc; macOS: appleclang
```

On Ubuntu it stops at once the first time: packages of the system are missing. It prints the `apt` command that installs them
(csorchestrator never installs anything by itself): run that, then the last line again.

```bash
./open-code.sh                          # Windows: .\open-code.ps1
```

VS Code opens on this build. The first time it asks for a "kit": choose `[Unspecified]`. Then F5 builds and starts the application;
a video to open is in `datasets/`. The tests, the debugger, everyday use:
[Working in VS Code](https://github.com/cscosine/cs-project-template/blob/main/docs/vscode.md).

## 7. Then

| To | Refer to |
|---|---|
| Build only a part, work on a library, change a recipe, make a release | [csorchestrator's user guide](https://cscosine.github.io/csorchestrator/user-guide.html) |
| Commit, branch, release | [CONTRIBUTING.md](CONTRIBUTING.md) |
| Know what each repository is | [The organisation's page](https://github.com/cscosine), [ECOSYSTEM.md](ECOSYSTEM.md) |
| Build Qt or OpenCV, also with CUDA | The README of csqt6, csopencvcpu, csopencvcuda: hours, and rarely needed: their releases are downloaded |
