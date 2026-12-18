#!/usr/bin/env python3
"""Release train: release candidates, then finals, of several cscosine projects, one at a time.

    release_train.py <plan.json> [--dry-run]

Plan (JSON):

    {
      "org": "cscosine",
      "workspace": "/path/to/the/clones",
      "branch": "main",
      "steps": [
        {"repo": "third_party_base_libs", "tag": "v0.2.0-rc2"},   # a candidate: builds, publishes a pre-release
        {"repo": "csqt6", "tag": null},                           # push only
        {"repo": "csfoundation", "tag": "v0.5.0-rc3"},
        {"repo": "third_party_base_libs", "tag": "v0.2.0",        # a final: publishes the files of its last candidate
         "stable": true,                                          # optional: `stable` moved to it
         "tag_inner": {"eigen3": "v5.0.1-cs.3", "fmt": "v12.2.1-cs.3"}},   # optional: the commits it was built from
        {"repo": "csfoundation", "tag": "v0.5.0", "stable": true}
      ]
    }

The clones are prepared before: the recipes changed, the workflows regenerated, everything committed. The script
commits nothing. First the whole plan is checked (`check`): the clones clean, on the branch, each workflow of the
version its tag says, each provider it names released or released by an earlier step.

A candidate (`vX.Y.Z-rcN`): push the branch and cancel its build runs (the tag build is the test and the release), push
the tag on it, wait for the tag's run. A final (`vX.Y.Z`): push the tag on the commit of its last candidate, wait: the
run builds nothing. For both: re-run the failed jobs while every failure is outside the build (no runner, an Ubuntu
mirror failing in apt, a network error downloading; up to 3 times), then check the release. After it, when the step says
so: `stable` fast-forwarded to the final; the inner repositories tagged on the commits the release was built from (its
manifest says them). Stops at the first failure.

Resumable: start it again with the same plan. A step whose tag already exists on GitHub waits for its run instead of
pushing again. One train per plan: a lock file next to the plan (`<plan>.lock`, the process id) makes a second start
stop; the lock of a process that no longer runs is taken over.

One build at a time on purpose: GitHub's runners are limited (macOS: 5 jobs at once on the Free plan).
"""

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

CANDIDATE = re.compile(r"-rc(\d+)$")


def log(msg: str) -> None:
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def run(cmd: list[str], cwd: Path | None = None, check: bool = True) -> str:
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)}: {(r.stderr or r.stdout).strip()[-800:]}")
    return r.stdout.strip()


def gh(path: str, method: str = "GET", attempts: int = 5) -> object:
    """A GitHub API call; a GET is retried (a minute apart) on errors such as a 502, so one error of GitHub does not
    stop a train waiting hours for a build."""
    for i in range(attempts if method == "GET" else 1):
        try:
            out = run(["gh", "api", "-X", method, path], check=method == "GET")
            return json.loads(out) if out else None
        except RuntimeError as e:
            if i == attempts - 1:
                raise
            log(f"(GitHub API error, retrying in a minute: {str(e)[-200:]})")
            time.sleep(60)
    return None


def final_of(tag: str) -> str:
    """`v1.2.0` of `v1.2.0-rc2` and of itself."""
    return CANDIDATE.sub("", tag)


def is_candidate(tag: str) -> bool:
    return CANDIDATE.search(tag) is not None


def remote_tags(repo: Path, pattern: str, remote: str = "origin") -> dict[str, str]:
    """The tags on GitHub that match, each with its commit (an annotated tag: the one it is on)."""
    found: dict[str, str] = {}
    asked = [f"refs/tags/{pattern}", f"refs/tags/{pattern}^{{}}"]
    for line in run(["git", "ls-remote", remote, *asked], cwd=repo).splitlines():
        sha, ref = line.split("\t")
        name = ref.removeprefix("refs/tags/")
        if name.endswith("^{}"):
            found[name.removesuffix("^{}")] = sha  # after its tag object: the commit stays
        else:
            found[name] = sha
    return found


def last_candidate(repo: Path, final: str) -> tuple[str, str] | None:
    """The last candidate of `final` on GitHub, and its commit."""
    tags = {t: sha for t, sha in remote_tags(repo, f"{final}-rc*").items() if final_of(t) == final}
    newest = max(tags, key=lambda t: int(CANDIDATE.search(t).group(1)), default=None)  # type: ignore[union-attr]
    return (newest, tags[newest]) if newest else None


def lock(plan_path: Path) -> Path | None:
    """Take the plan's lock (`<plan>.lock` with the process id); None if a running train holds it."""
    lock_path = plan_path.with_name(plan_path.name + ".lock")
    if lock_path.exists():
        try:
            pid = int(lock_path.read_text().strip())
            os.kill(pid, 0)
            return None
        except (ValueError, ProcessLookupError):
            pass  # unreadable, or its process is gone: take it over
        except PermissionError:
            return None  # a process of another user holds it
    lock_path.write_text(f"{os.getpid()}\n")
    return lock_path


def build_runs(org: str, repo: str, branch: str) -> list[dict]:
    """The runs of the project's build workflow (.github/workflows/<repo>.yml) on a branch or tag, newest first: not
    the Checks workflow, which a push to the branch starts too."""
    path = f"repos/{org}/{repo}/actions/workflows/{repo}.yml/runs?branch={branch}&per_page=10"
    return gh(path)["workflow_runs"]  # type: ignore[index,no-any-return]


def find_run(org: str, repo: str, branch: str, sha: str, timeout_s: int) -> dict:
    start = time.time()
    while time.time() - start < timeout_s:
        for r in build_runs(org, repo, branch):
            if r["head_sha"] == sha:
                return r
        time.sleep(20)
    raise RuntimeError(f"{repo}: no build run for {branch} {sha[:8]} after {timeout_s}s")


def cancel_branch_builds(org: str, repo: str, branch: str) -> None:
    """Cancel the build runs of the branch still queued or running (the push's, a scheduled one): the tag build is the
    test and the release, a second build only holds the runners."""
    for r in build_runs(org, repo, branch):
        if r["status"] != "completed":
            gh(f"repos/{org}/{repo}/actions/runs/{r['id']}/cancel", "POST")
            log(f"cancelled the {branch} run {r['id']} ({r['event']}; the tag build is the test)")


def wait_done(org: str, repo: str, run_id: int) -> dict:
    while True:
        r = gh(f"repos/{org}/{repo}/actions/runs/{run_id}")
        if r["status"] == "completed":  # type: ignore[index]
            return r  # type: ignore[return-value]
        time.sleep(120)


def bad_jobs(org: str, repo: str, run_id: int) -> list[dict]:
    jobs = gh(f"repos/{org}/{repo}/actions/runs/{run_id}/jobs?per_page=100")["jobs"]  # type: ignore[index]
    return [j for j in jobs if j["conclusion"] not in ("success", "skipped")]


MIRROR_ERRORS = re.compile(r"Z (E|Error): (Failed to fetch|Unable to fetch|Failed to download)|Mirror sync in progress")
# a step's error line (##[error]) of a network failure, e.g. downloading a provider's release asset
NETWORK_ERRORS = re.compile(r"##\[error\].*(socket hang up|ECONNRESET|ETIMEDOUT|EAI_AGAIN|HTTP (Error )?50[234]\b)")


def infrastructure_failure(org: str, repo: str, job: dict) -> str | None:
    """Why a job failed for a reason outside the build, or None: cancelled without a runner (GitHub capacity), apt
    failing to download from an Ubuntu mirror (503, connection failed, mirror sync), or a step failing on a network
    error (socket hang up, connection reset or timed out, a 502 / 503 / 504)."""
    if job["conclusion"] == "cancelled" and not job.get("runner_name"):
        return "no runner"
    if job["conclusion"] == "failure":
        log_text = run(["gh", "api", f"repos/{org}/{repo}/actions/jobs/{job['id']}/logs"], check=False)
        if MIRROR_ERRORS.search(log_text):
            return "Ubuntu mirror"
        if NETWORK_ERRORS.search(log_text):
            return "network"
    return None


def wait_with_reruns(org: str, repo: str, run_id: int, attempts: int = 3) -> dict:
    """Wait for a run; re-run its failed jobs (up to `attempts` times) while every failure is an infrastructure one."""
    done = wait_done(org, repo, run_id)
    for i in range(attempts):
        bad = bad_jobs(org, repo, run_id)
        if done["conclusion"] == "success" or not bad:
            return done
        reasons = [infrastructure_failure(org, repo, j) for j in bad]
        if None in reasons:
            return done
        log(
            f"{repo}: {len(bad)} job(s) failed outside the build ({', '.join(sorted(set(reasons)))}): "  # type: ignore[arg-type]
            f"re-running ({i + 1})"
        )
        gh(f"repos/{org}/{repo}/actions/runs/{run_id}/rerun-failed-jobs", "POST")
        time.sleep(60)
        done = wait_done(org, repo, run_id)
    return done


def manifest(org: str, repo: str, tag: str) -> dict:
    """The manifest of a release, by the API: it says the candidate a final was, and the commits it was built from."""
    release = gh(f"repos/{org}/{repo}/releases/tags/{tag}")
    name = f"{repo}-{tag.removeprefix('v')}.csOrchestratorManifest"
    asset = next((a for a in release["assets"] if a["name"] == name), None)  # type: ignore[index]
    if asset is None:
        raise RuntimeError(f"{repo} {tag}: the release has no {name}")
    path = f"repos/{org}/{repo}/releases/assets/{asset['id']}"
    return json.loads(run(["gh", "api", "-H", "Accept: application/octet-stream", path]))  # type: ignore[no-any-return]


def sources(of: dict) -> dict[str, str]:
    """The repositories a release was built from, each with its commit: the same in every variant, or an error (a branch
    moved while it was built)."""
    commits: dict[str, set[str]] = {}
    built = of["variants"]
    for variant in built.values() if isinstance(built, dict) else built:
        for name, source in variant["sources"].items():
            commits.setdefault(name, set()).add(source["commit"])
    moved = sorted(name for name, found in commits.items() if len(found) > 1)
    if moved:
        raise RuntimeError(
            f"{of['project']} {of['version']}: its variants are built from different commits of "
            f"{', '.join(moved)}: a new candidate"
        )
    return {name: found.pop() for name, found in commits.items()}


def tag_inner(org: str, repo: str, tag: str, tags: dict[str, str]) -> None:
    """The inner repositories tagged on the commits the release was built from, on GitHub (no clone needed)."""
    commits = sources(manifest(org, repo, tag))
    unknown = sorted(set(tags) - set(commits))
    if unknown:
        raise RuntimeError(
            f"{repo} {tag} is not built from {', '.join(unknown)}: tag_inner names its sources, "
            f"{', '.join(sorted(commits))}"
        )
    for name, inner_tag in tags.items():
        there = gh(f"repos/{org}/{name}/git/matching-refs/tags/{inner_tag}")
        if any(r["ref"] == f"refs/tags/{inner_tag}" for r in there):  # type: ignore[union-attr]
            log(f"{name} {inner_tag}: already there")
            continue
        said = run(
            [
                "gh",
                "api",
                "-X",
                "POST",
                f"repos/{org}/{name}/git/tags",
                "-f",
                f"tag={inner_tag}",
                "-f",
                f"message={name} {inner_tag}: built by {repo} {tag}",
                "-f",
                f"object={commits[name]}",
                "-f",
                "type=commit",
            ]
        )
        run(
            [
                "gh",
                "api",
                "-X",
                "POST",
                f"repos/{org}/{name}/git/refs",
                "-f",
                f"ref=refs/tags/{inner_tag}",
                "-f",
                f"sha={json.loads(said)['sha']}",
            ]
        )
        log(f"{name} {inner_tag} on {commits[name][:8]}")


def providers_of(workflow: str) -> dict[str, str]:
    """The providers a generated workflow names, with their versions (what its release is expected to be)."""
    m = re.search(r'"providers": (\{[^{}]*\})', workflow)
    return json.loads(m.group(1)) if m else {}


def older_candidates(org: str, ws: Path, name: str, planned: dict[str, set[str]]) -> list[str]:
    """The providers the final of `name` is built against in a candidate that is not the one their final was, or will
    be: the run of that final would refuse it."""
    file = ws / name / ".github" / "workflows" / f"{name}.yml"
    problems = []
    for provider, version in providers_of(file.read_text(encoding="utf-8") if file.exists() else "").items():
        used = f"v{version}"
        if not is_candidate(used):
            continue
        final = final_of(used)
        known = {t for t in planned.get(provider, set()) if is_candidate(t) and final_of(t) == final}
        url = f"https://github.com/{org}/{provider}.git"
        known |= {t for t in remote_tags(ws / name, f"{final}-rc*", url) if final_of(t) == final}
        last = max(known | {used}, key=lambda t: int(CANDIDATE.search(t).group(1)))  # type: ignore[union-attr]
        if last != used:
            problems.append(
                f"it is built against {provider} {used}, and {final} is {last}: a new candidate, against that"
            )
    return problems


def check(plan: dict, ws: Path, org: str, branch: str) -> list[str]:
    """What is wrong in the plan and the clones, all of it, before anything is pushed."""
    problems: list[str] = []
    planned: dict[str, set[str]] = {}  # repo -> the tags of the steps before
    for step in plan["steps"]:
        name, tag = step["repo"], step.get("tag")
        repo = ws / name
        where = f"{name} {tag or '(push only)'}"
        if not (repo / ".git").exists():
            problems.append(f"{where}: no clone in {repo}")
            continue
        done = bool(tag) and tag in remote_tags(repo, tag)
        if tag and not is_candidate(tag):  # a final
            rcs = {t for t in planned.get(name, set()) if final_of(t) == tag}
            if not done and not rcs and last_candidate(repo, tag) is None:
                problems.append(f"{where}: a final publishes its last candidate, and there is none, here or on GitHub")
            elif not done:
                problems += [f"{where}: {p}" for p in older_candidates(org, ws, name, planned)]
        elif not done:
            if step.get("stable"):
                problems.append(f"{where}: `stable` moves to a final only")
            if run(["git", "branch", "--show-current"], cwd=repo) != branch:
                problems.append(f"{where}: the clone is not on {branch}")
            if run(["git", "status", "--porcelain"], cwd=repo):
                problems.append(f"{where}: uncommitted changes")
            file = repo / ".github" / "workflows" / f"{name}.yml"
            workflow = file.read_text(encoding="utf-8") if file.exists() else ""
            if tag and f'"version": "{final_of(tag).removeprefix("v")}"' not in workflow:
                problems.append(
                    f"{where}: the workflow is not of this version (the recipe's version, then "
                    "`csorchestrator generate github`)"
                )
            for provider, version in providers_of(workflow).items() if tag else ():
                wanted = f"v{version}"
                if wanted not in planned.get(provider, set()) and gh_release(org, provider, wanted) is None:
                    problems.append(f"{where}: {provider} {wanted} is not released, nor by a step before")
        if tag:
            planned.setdefault(name, set()).add(tag)
    return problems


def gh_release(org: str, repo: str, tag: str) -> dict | None:
    out = run(["gh", "api", f"repos/{org}/{repo}/releases/tags/{tag}"], check=False)
    found = json.loads(out) if out.startswith("{") else {}
    return found if found.get("tag_name") == tag else None


def main() -> int:
    plan_path = Path(sys.argv[1]).resolve()
    plan = json.loads(plan_path.read_text())
    dry = "--dry-run" in sys.argv
    lock_path = None if dry else lock(plan_path)
    if not dry and lock_path is None:
        log(f"FAIL: another train runs this plan ({plan_path.name}.lock)")
        return 1
    try:
        return run_steps(plan, dry)
    finally:
        if lock_path is not None:
            lock_path.unlink(missing_ok=True)


def push_candidate(org: str, repo: Path, branch: str, tag: str | None) -> str:
    """The branch pushed, and the tag on it; the commit."""
    sha = run(["git", "rev-parse", "HEAD"], cwd=repo)
    pushed = run(["git", "ls-remote", "origin", f"refs/heads/{branch}"], cwd=repo).startswith(sha)
    if not pushed:
        run(["git", "push", "-q", "origin", branch], cwd=repo)
        log(f"pushed {branch} {sha[:8]}")
    if tag is None:
        return sha
    if not pushed:
        try:
            find_run(org, repo.name, branch, sha, 300)
        except RuntimeError as e:
            log(f"(no {branch} build run of the push: {e})")
    cancel_branch_builds(org, repo.name, branch)
    push_tag(repo, tag, sha)
    return sha


def push_tag(repo: Path, tag: str, sha: str) -> None:
    run(["git", "tag", "-a", tag, sha, "-m", f"{repo.name} {tag}"], cwd=repo)
    run(["git", "push", "-q", "origin", f"refs/tags/{tag}"], cwd=repo)
    log(f"pushed tag {tag} on {sha[:8]}")


def check_release(org: str, name: str, tag: str) -> None:
    release = gh(f"repos/{org}/{name}/releases/tags/{tag}")
    of = manifest(org, name, tag)
    if release["prerelease"] is not is_candidate(tag):  # type: ignore[index]
        raise RuntimeError(f"{name} {tag}: published with prerelease={release['prerelease']}")  # type: ignore[index]
    origin = f", the files of {of['promoted_from']}" if of.get("promoted_from") else ""
    log(f"OK {name} {tag}: {len(release['assets'])} files{origin}")  # type: ignore[index]


def run_steps(plan: dict, dry: bool) -> int:
    org, ws, branch = plan.get("org", "cscosine"), Path(plan["workspace"]), plan.get("branch", "main")
    problems = check(plan, ws, org, branch)
    for problem in problems:
        log(f"FAIL {problem}")
    if problems:
        return 1
    for step in plan["steps"]:
        name, tag = step["repo"], step.get("tag")
        repo = ws / name
        log(f"== {name} {tag or ''}")
        there = remote_tags(repo, tag) if tag else {}
        if dry:
            after = [f"stable to {tag}"] if step.get("stable") else []
            after += [f"tag {n} {t}" for n, t in step.get("tag_inner", {}).items()]
            what = (
                f"push {branch}"
                if tag is None
                else f"wait for the run of {tag}"
                if tag in there
                else f"push {branch}, tag {tag}"
                if is_candidate(tag)
                else f"tag {tag} on its last candidate"
            )
            log(f"[dry] {', then '.join((what, *after))}")
            continue
        if tag is None:
            push_candidate(org, repo, branch, None)
            continue
        if tag in there:
            sha = there[tag]
            log(f"{tag} already on GitHub: waiting for its run")
        elif is_candidate(tag):
            sha = push_candidate(org, repo, branch, tag)
        else:
            candidate = last_candidate(repo, tag)
            if candidate is None:
                raise RuntimeError(f"{name} {tag}: no candidate on GitHub")
            rc, sha = candidate
            log(f"{tag}: the files of {rc}, on {sha[:8]}")
            run(["git", "fetch", "-q", "--tags", "origin"], cwd=repo)
            push_tag(repo, tag, sha)
        tag_run = find_run(org, name, tag, sha, 600)
        log(f"tag run {tag_run['id']}: {tag_run['html_url']}")
        done = wait_with_reruns(org, name, tag_run["id"])
        if done["conclusion"] != "success":
            log(
                f"FAIL {name} {tag}: {done['conclusion']}; jobs: "
                f"{[j['name'][:80] for j in bad_jobs(org, name, tag_run['id'])][:10]}"
            )
            return 1
        check_release(org, name, tag)
        if step.get("stable"):
            run(["git", "push", "-q", "origin", f"{sha}:refs/heads/stable"], cwd=repo)  # refused when no fast-forward
            log(f"stable at {tag}")
        if step.get("tag_inner"):
            tag_inner(org, name, tag, step["tag_inner"])
    log("TRAIN DONE")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001
        log(f"FAIL: {e}")
        sys.exit(1)
