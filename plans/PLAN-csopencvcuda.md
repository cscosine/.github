# PLAN: csopencvcuda, back into the chain and beyond

Date: 2026-11-22 · Status: **C0 done** (2026-11-27: `v5.1.0-cuda.1`, back in the chain); **C2 written**
with the move to csorchestrator 1.0 (2026-12-15), to build on GitHub; the rest **low priority** (csopencvcuda is unused
for now), when a consumer needs it · Org plan: `PLAN-cscosine-org.md` §8 ("Next")

csopencvcuda builds OpenCV with CUDA / cuDNN for Linux x64 (Ubuntu 22.04 / 24.04, GCC and Clang) and Windows x64
(MSVC 2022). It was set aside during stable-dev and the finals round (old csCMake / third_party_base_libs pins, no
template, OpenCV 5.0.0). C0 is the minimum to put it level with csopencvcpu; C1 onwards is the real work, in order.

## Measured (tag build `v5.0.1-rc3`, 2026-11-12, run 43262753895)

| Job | CUDA install | cuDNN install | OpenCV build (debug + release) | Total |
|---|---|---|---|---|
| Ubuntu 22.04 GCC / Clang | 7 m | 2 m | 130 / 138 m | ~2 h 30 |
| Ubuntu 24.04 GCC / Clang | 4 m | < 2 m | 99 / 138 m | ~1 h 50 / 2 h 30 |
| Windows MSVC 2022 | 8 m | 3 m | 221 m | ~4 h 10 (the critical path) |

So the toolkit download is slow but not where the time goes: **~90 % is the compile** (nvcc, 4 architectures × 2
configs). Both are worth fixing, the compile first.

October's three failures on Windows were not downloads: NVIDIA's cuDNN installer failed (exit -522190748) on the Visual
Studio 2026 runner, after a good download.

## Steps

| # | Step | Content | Status |
|---|---|---|---|
| C0 | **Level with csopencvcpu** | OpenCV 5.1.0 (the forks' `cuda` branch: upstream 5.1.0 + the common stack + the CUDA setup commit, prepared 2026-11-20), fork tags `v5.1.0-cuda.1`; cs-project-template v1.1.4 (vendored `cmake/FindCUDA*` excluded from the hooks); csCMake 1.0.0, third_party_base_libs v0.1.0 (eigen3 5.0.1), workflow regenerated with csorchestrator v0.1.0; `v5.1.0-cuda.1-rc1` (the test build), then `v5.1.0-cuda.1` + `stable`. Same matrix, same CUDA install | done (2026-11-27): `v5.1.0-cuda.1-rc1` (on third_party_base_libs v0.1.0) and `-rc2`, then the final `v5.1.0-cuda.1` on third_party_base_libs v0.1.1 in the 0.1.1 release train (run 46050567884), `stable` on it (2026-11-29). The fork tags `v5.1.0-cuda.1` (opencv, opencv_contrib) are the ones it built; the forks' CHANGELOG says so |
| C1 | **Compile time** | (a) `CUDA_ARCH_BIN`: drop `87` (Jetson Orin only, useless on x64: it belongs to C4) → 75;86;89 on both systems, add `120` (Blackwell, RTX 50) + PTX of the newest for forward compatibility; decide the supported GPUs explicitly. (b) Debug + Release both compile every kernel: build the CUDA debug config with release device code, or ship Release only for CUDA (decide). (c) Compiler cache (sccache/ccache with `actions/cache`, a csorchestrator step) for the weekly runs. Target: Windows < 2 h | todo |
| C2 | **Getting CUDA** | Only what OpenCV needs, at an exact version, by the recipe's scripts (csorchestrator's `SystemSoftware`: check, install, check, three tries). Linux: the packages of NVIDIA's network repository, with cuDNN (about 2 GB to download, before 6). Windows: NVIDIA's zips of the components, checked by sha256, and no installer (about 2.1 GB, before 4.5). **Not a container** (proposed before; NVIDIA has `nvidia/cuda:13.3.1-cudnn-devel-ubuntu22.04` and `24.04`): 4.7 GB against 2, nothing for Windows, every consumer's job would have to run in it, and installing is 6–11 minutes of 90–160. **Not a copy of ours on GitHub**: 2 GB per release file, and NVIDIA's licence on redistribution. C4 still needs a container | written (2026-12-15): installed in a clean Ubuntu 24.04, OpenCV configured there and on 22.04. The Windows scripts only tried in PowerShell on Linux. To do: the first run on GitHub |
| C3 | **Every variant CUDA can have** (user, 2026-12-16: not urgent) | Today five: what csopencvcuda built before 1.0, kept for the move. To add, each if it builds, so that the matrix comes close to csopencvcpu's: (a) **Ubuntu 26.04** x64, GCC and Clang, the first: NVIDIA's repository for it has CUDA 13.3 and cuDNN 9 for CUDA 13 (seen 2026-12-16; the scripts take the Ubuntu from the machine); in the recipe, `UBUNTUS` and its names of the run-time packages (`RUNTIME_PACKAGES_OF`, as in csopencvcpu); to check, that nvcc takes its GCC and Clang. (b) **Visual Studio 2026**: cuDNN's installer, which failed there, is no longer used; to check, that nvcc takes its MSVC. (c) **Linux arm64** servers (SBSA: Grace, DGX), on GitHub's `ubuntu-*-arm` runners: NVIDIA's arm64 packages (the scripts name `x86_64`). Never: macOS (no CUDA), clang-cl (OpenCV compiles CUDA on Windows with MSVC only). Better after C1: two jobs of 2 h and more for each Ubuntu | todo |
| C4 | **Jetson Orin** (user, 2026-12-16: not urgent) | The `orin` variants, Ubuntu 22.04 arm64 (JetPack 6: CUDA 12.x), built in NVIDIA's container with Docker (`nvcr.io/nvidia/l4t-jetpack:<r36.x>`) on GitHub's arm64 runners (free for public repositories; compiling needs no GPU). There already: csCMake's `orin` presets, csorchestrator's `cscmake.orin_variants()` and their runner; a consumer on an Orin takes the `orin` package. Missing in csorchestrator: a variant's job in a container. In the recipe: the CUDA and cuDNN versions per platform (JetPack fixes them: the container has them, nothing to install). In the fork: a preset with `CUDA_ARCH_BIN` 87 alone and JetPack's folders. Or JetPack 7 (Ubuntu 24.04, CUDA 13): to decide before starting, and which projects have `orin`, see "The Orin variants" below. If the containers on hosted runners are not enough: an Orin as a self-hosted runner, or a cross-compile on x64 (harder, last resort) | todo |
| C5 | **Tests** | A GPU-less smoke test of every archive (`find_package(OpenCV)` + link a `cv::cuda` call; csorchestrator smoke runs); a GPU run is out of reach on hosted runners (note it) | todo |
| C6 | **Local build / consumers** | Done with C2: the preset says CUDA's folder (a stale `/usr/bin/nvcc` is not taken) and always uses OpenCV's own `FindCUDA` (CMake 3.x's forgets `CUDA_CUDA_LIBRARY`, so a machine without a driver does not configure); `FindCUDA` is installed with OpenCV's CMake package, which uses it: a consumer needs no copy. Left: `CUDAToolkit` when OpenCV allows | written (2026-12-15) |

## The Orin variants: where, and on which Ubuntu (discussed with the user 2026-12-16, not urgent)

**Where** (proposed): `orin` only where CUDA is involved, generic arm64 for the rest. The reason is the GPU (`87`) and
JetPack's CUDA, not the CPU: generic arm64 has NEON and FMA already, the Cortex-A78AE adds no wider vectors (no SVE), so
a few percent are expected for the double / float code of csNelson and csLie. Expected, not measured.

| Project | `orin` |
|---|---|
| csopencvcuda | yes |
| applications that use CUDA on the Orin | yes, to take that package |
| csoptimization | only if a benchmark gains enough (about 10 %): a real bundle adjustment on the board, generic and `orin` side by side |
| third_party_base_libs, csfoundation, csqt6, the rest | no: an `orin` consumer takes the generic arm64 package |

**Compilers**: GCC alone may be enough in csopencvcuda (an `orin` clang consumer can take the `orin` gcc package): one
variant more, not two.

**Ubuntu: to decide before starting C4.** JetPack 6 is Ubuntu 22.04 with CUDA 12.x; JetPack 7 is Ubuntu 24.04 with
CUDA 13.

- To check on NVIDIA's JetPack page: whether a JetPack 7 release supports the Orin Nano Super, its CUDA and cuDNN
  versions, and a container image of it for the build.
- If it does: flash it on a new SD card or SSD (JetPack 6 kept to go back to), never `do-release-upgrade` on JetPack 6:
  the driver, the kernel and CUDA are JetPack's for its Ubuntu.
- If it runs well on the board: `orin` on 24.04 only, no 22.04 one, CUDA closer to the x64 one (13.3.1), and one reason
  less to keep Ubuntu 22.04 (`TODO-org.md`, Platform matrix).
- If not: `orin` on 22.04, in the `l4t-jetpack` r36 container, as C4 says.

csCMake has the `orin` presets for both Ubuntus.

## Order and dependencies

C0 done, C2 and C6 written. Then C1 (fork + recipe only, cuts every later build), C3 one variant at a time (Ubuntu 26.04
first), C4. Only C4 waits for csorchestrator (a job in a container). None of them is urgent, nor needed by csorchestrator
1.0. The weekly slot (Sun 14:30 CET, ~4 h) stays before the queue at 20:00: more variants make the run longer only if
runners are short (arm64 ones do not count against the macOS limit).
