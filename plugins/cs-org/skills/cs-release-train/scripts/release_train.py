#!/usr/bin/env python3
"""Release train: release candidates (or releases) of several cscosine projects, one at a time.

    release_train.py <plan.json> [--dry-run]

Plan (JSON):

    {
      "org": "cscosine",
      "workspace": "/path/to/the/clones",
      "branch": "main",
      "steps": [
        {"repo": "third_party_base_libs", "tag": "v0.1.0-rc10",
         "commit_message": "...",                       # optional: regenerate the workflow and commit first
         "tag_inner": {"dir": "workspace", "branch": "main",
                       "tags": {"eigen3": "v5.0.1-cs.2", "fmt": "v12.2.1-cs.2"}}},   # optional
        {"repo": "csqt6", "tag": null},                 # push only (no build)
        {"repo": "csfoundation", "tag": "v0.1.0-rc10", "commit_message": "..."}
      ]
    }

Per step: (commit_message) regenerate the workflow (`./<repo>_project.py generate-github-workflow`, the providers'
new releases must exist by then) and commit with the repository's .venv; push the branch and cancel its build runs (the
push's, a scheduled one: the tag build is the test and the release); (tag_inner) record the inner repositories' heads;
push the tag; wait for the tag run; re-run its failed jobs while every failure is outside the build (no runner, an
Ubuntu mirror failing in apt, a network error downloading; up to 3 times); check the release; (tag_inner) tag the inner
repositories on the recorded heads. Stops at the first failure.

Resumable: start it again with the same plan. A step whose tag already exists on GitHub waits for its run instead of
pushing again; a step already committed (the clone clean, its last commit with the step's subject) is pushed and tagged
without committing again. One train per plan: a lock file next to the plan (`<plan>.lock`, the process id) makes a
second start stop; the lock of a process that no longer runs is taken over.

One build at a time on purpose: GitHub's runners are limited (macOS: 5 jobs at once on the Free plan).
"""

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

COAUTHOR = ""  # an agent adds its own trailer to commit_message if it wants one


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


def in_venv(repo: Path, script: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["bash", "-c", f"source .venv/bin/activate && {script}"], cwd=repo, capture_output=True,
                          text=True)


def commit(repo: Path, message: str, tmp: Path) -> None:
    msg_file = tmp / f"msg-{repo.name}.txt"
    msg_file.write_text(message + "\n")
    for _ in range(3):  # a hook may regenerate files (e.g. launch.json): add them and commit again
        run(["git", "add", "-A"], cwd=repo)
        r = in_venv(repo, f"git commit -q -F {msg_file}")
        if r.returncode == 0:
            return
    raise RuntimeError(f"{repo.name}: commit failed: {(r.stdout + r.stderr)[-1500:]}")


def committed(repo: Path, message: str) -> bool:
    """The step's commit is already made (a train stopped after committing): the clone is clean and its last commit
    has the subject of the step's message."""
    subject = message.splitlines()[0]
    clean = not run(["git", "status", "--porcelain"], cwd=repo)
    return clean and run(["git", "log", "-1", "--format=%s"], cwd=repo) == subject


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
        log(f"{repo}: {len(bad)} job(s) failed outside the build ({', '.join(sorted(set(reasons)))}): "  # type: ignore[arg-type]
            f"re-running ({i + 1})")
        gh(f"repos/{org}/{repo}/actions/runs/{run_id}/rerun-failed-jobs", "POST")
        time.sleep(60)
        done = wait_done(org, repo, run_id)
    return done


def main() -> int:
    plan_path = Path(sys.argv[1]).resolve()
    plan = json.loads(plan_path.read_text())
    dry = "--dry-run" in sys.argv
    lock_path = None if dry else lock(plan_path)
    if not dry and lock_path is None:
        log(f"FAIL: another train runs this plan ({plan_path.name}.lock)")
        return 1
    try:
        return run_steps(plan, plan_path.parent, dry)
    finally:
        if lock_path is not None:
            lock_path.unlink(missing_ok=True)


def run_steps(plan: dict, tmp: Path, dry: bool) -> int:  # type: ignore[type-arg]
    org, ws, branch = plan.get("org", "cscosine"), Path(plan["workspace"]), plan.get("branch", "main")
    for step in plan["steps"]:
        name, tag, message = step["repo"], step.get("tag"), step.get("commit_message")
        repo = ws / name
        log(f"== {name}")
        resumed = bool(tag) and bool(run(["git", "ls-remote", "origin", f"refs/tags/{tag}"], cwd=repo))
        done_commit = bool(message) and not resumed and committed(repo, message)
        if dry:
            what = "already committed, " if done_commit else "regenerate + commit, " if message else ""
            log(f"[dry] {'resume ' + tag if resumed else what + 'push ' + branch}"
                + (f", tag {tag}" if tag and not resumed else "") + (", tag inner" if step.get("tag_inner") else ""))
            continue
        inner = step.get("tag_inner")
        heads: dict[str, str] = {}
        if resumed:
            log(f"{tag} already on GitHub: waiting for its run")
            sha = run(["git", "rev-parse", f"{tag}^{{commit}}"], cwd=repo)
        else:
            if done_commit:
                log(f"already committed: {run(['git', 'log', '--oneline', '-1'], cwd=repo)}")
            elif message:
                r = in_venv(repo, f"./{name}_project.py generate-github-workflow")
                if r.returncode != 0:
                    log(f"FAIL {name}: workflow generation: {(r.stdout + r.stderr)[-1200:]}")
                    return 1
                commit(repo, message, tmp)
                log(f"committed {run(['git', 'log', '--oneline', '-1'], cwd=repo)}")
            if run(["git", "status", "--porcelain"], cwd=repo):
                log(f"FAIL {name}: uncommitted changes")
                return 1
            sha = run(["git", "rev-parse", "HEAD"], cwd=repo)
            run(["git", "push", "-q", "origin", branch], cwd=repo)
            log(f"pushed {branch} {sha[:8]}")
            if not tag:
                continue
            try:
                find_run(org, name, branch, sha, 300)
            except RuntimeError as e:
                log(f"(no {branch} build run of the push: {e})")
            cancel_branch_builds(org, name, branch)
            if inner:
                for r_name in inner["tags"]:
                    heads[r_name] = run(["git", "-C", str(repo / inner["dir"] / r_name), "ls-remote", "origin",
                                         f"refs/heads/{inner.get('branch', 'main')}"]).split()[0]
            run(["git", "tag", "-a", tag, sha, "-m", f"{name} {tag}"], cwd=repo)
            run(["git", "push", "-q", "origin", tag], cwd=repo)
            log(f"pushed tag {tag}")
        tag_run = find_run(org, name, tag, sha, 600)
        log(f"tag run {tag_run['id']}: {tag_run['html_url']}")
        done = wait_with_reruns(org, name, tag_run["id"])
        if done["conclusion"] != "success":
            log(f"FAIL {name} {tag}: {done['conclusion']}; jobs: "
                f"{[j['name'][:80] for j in bad_jobs(org, name, tag_run['id'])][:10]}")
            return 1
        rel = gh(f"repos/{org}/{name}/releases/tags/{tag}")
        log(f"OK {name} {tag}: prerelease={rel['prerelease']} assets={len(rel['assets'])}")  # type: ignore[index]
        if inner and heads:
            for r_name, r_tag in inner["tags"].items():
                r_dir = repo / inner["dir"] / r_name
                run(["git", "fetch", "-q", "origin"], cwd=r_dir)
                run(["git", "tag", "-a", r_tag, heads[r_name], "-m", f"{r_name} {r_tag}: built by {name} {tag}"],
                    cwd=r_dir)
                run(["git", "push", "-q", "origin", r_tag], cwd=r_dir)
            log(f"inner repositories tagged: {', '.join(f'{k} {v}' for k, v in inner['tags'].items())}")
    log("TRAIN DONE")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001
        log(f"FAIL: {e}")
        sys.exit(1)
