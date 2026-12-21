---
name: cs-release-train
description: Release several cscosine projects in a row (a release train): third_party_base_libs, csqt6, csopencvcpu, csfoundation, csoptimization, csImgTracker, csSkiTracker, csopencvcuda, one build at a time, each pinning the releases of the previous ones. Use when the user asks to rebuild or release the chain, to propagate a csCMake / provider release to the projects, or to make release candidates or final releases of several cscosine projects.
---

# Release train

A train runs the projects in the release-chain order, **one build at a time** (GitHub's runners are limited; a
project needs the previous one's release anyway): third_party_base_libs → csqt6 → csopencvcpu → csfoundation →
csoptimization → csImgTracker → csSkiTracker → csopencvcuda. csopencvcuda goes last: no project of the train uses it
and its build takes hours, so the others do not wait for it. Rules of the releases: the `cs-workflow` skill.

Two rounds, both in this order:

1. **The candidates** (`vX.Y.Z-rcN`): hours, every project is built. Each names the candidates of its providers.
2. **The finals** (`vX.Y.Z`), once the candidates are good: minutes, nothing is built. Each final publishes the files of its
   last candidate; its providers' finals must be there before it, from the very candidates it was built against. No
   recipe changes between the two rounds.

## 1. Prepare the candidates (the user reviews before anything is pushed)

For each project that changes, in its clone (`<workspace>/<repo>`, on `main`, clean):

- the recipe, `<repo>_project.py`: the csCMake version (`CSCMAKE_REF`), the providers
  (`p.provider("csfoundation", version="0.5.0-rc3")`), the refs of the inner repositories;
- the version when the last one is released: the final one, never `-rcN` (`pyproject.toml`; `VERSION` in the recipe of
  csqt6, csopencvcpu and csopencvcuda; `CMakeLists.txt` of the applications too);
- `csorchestrator generate github`, offline: it does not need the providers to be released yet;
- the commit. The tags of the train are known in advance (the next rc of each project), so the consumers name them before
  they exist.

A provider that gets a new candidate: every project built on it needs a new candidate too, against that one, or its final
is refused.

A project whose inputs did not change is not in the train: its release is still good. A change of it that needs no build:
commit with `[skip ci]` in the message, `"tag": null` in the plan (push only).

## 2. The plan file

Write `plan.json` next to a scratch folder (format in `scripts/release_train.py`'s docstring): one step per project and
tag. A train may have the candidates only, the finals only, or both; between the two the user tries the candidates and says
so, so usually two plans. For a final:

- `"stable": true`: `stable` is moved to it, as after every final;
- `"tag_inner": {"csCore": "v0.3.0"}`: the inner repositories that get a tag, on the commits the release was built from (its
  manifest says them): third_party_base_libs the forks `-cs.N`, csfoundation / csoptimization the libraries, in their own
  versions. One already tagged on GitHub is left as it is.

## 3. Run

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/skills/cs-release-train/scripts/release_train.py plan.json --dry-run
python3 ${CLAUDE_PLUGIN_ROOT}/skills/cs-release-train/scripts/release_train.py plan.json | tee train.log
```

The dry run checks the whole plan and says what each step would do; the train makes the same checks before its first push.
Finals and tags of inner repositories cannot be undone: show the user the dry run, and start on their word.

Run it in the background (hours: OpenCV takes about two) and watch the log for `OK`, `FAIL`, `re-running`,
`TRAIN DONE`. Report each project as it is released.

## 4. When it stops

- The script re-runs the failed jobs (up to 3 times) when every failure is outside the build: a job cancelled without a
  runner (GitHub capacity), apt failing on an Ubuntu mirror (`503`, `Connection failed`, `Mirror sync in progress`), or
  a network error of a step (`socket hang up`, `ECONNRESET`, `ETIMEDOUT`, a `502` / `503` / `504`, e.g. downloading a
  provider's release). A `FAIL` with such jobs: they failed 3 times; re-run later
  (`gh api -X POST repos/cscosine/<repo>/actions/runs/<id>/rerun-failed-jobs`), then start the script again.
- Start it again with the same plan, never a shortened copy: the steps whose tag exists wait for their run. A second start
  while a train runs the plan stops (`<plan>.lock`).
- A real build failure: read the failed job's log (`gh run view <id> --log-failed`), fix on `main`, delete the rc
  (`gh release delete <tag> --cleanup-tag`; nothing was published if the run failed), use the next rc number in the
  plan and in the recipes of its consumers, run again.
- A final that fails built nothing and published nothing; its log says what is missing (a candidate on its commit, a
  provider's final). Release that, then run the failed job again: the tag stays.
- Before the train: runs started by branch operations (creating / renaming branches) hold the runners; cancel them.
