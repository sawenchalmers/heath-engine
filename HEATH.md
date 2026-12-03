# heath-engine

The simulation engine behind [Heath](https://github.com/sawenchalmers/heath.js): a fork of
[SB-Chalmers/ace-sim-api](https://github.com/SB-Chalmers/ace-sim-api), kept equal to it apart from a few changes of
our own. The README is upstream's; this file is ours, so merging upstream never conflicts with it.

## Keeping up with upstream

- The **Upstream check** workflow runs every Monday (and by hand from the Actions tab). It fails when ace-sim-api's
  `main` has commits that our `main` doesn't, and lists them; GitHub emails the maintainer about the failed run.
- Then merge upstream by pull request, so CI checks it: a branch from `main`, `git merge upstream/main`, and an issue
  to check the pull request against.
- Keep our own changes small and separate, so they merge cleanly. Changes that fit upstream (e.g. `GET /v1/whoami`,
  #1) can be offered back to ace-sim-api as pull requests, case by case.

## Releases

A release is tagged when it's deployed to the engine machine, not on every pull request.

1. Check upstream first: run the Upstream check by hand, and merge anything new.
2. Tag `main` as `vX.Y.Z` and publish a GitHub release whose notes name the ace-sim-api commit it includes and our
   own changes since the last release. The version in `api/main.py` stays upstream's, so it never clashes with a
   merge.
3. Deploy on the engine machine: `git fetch --tags && git checkout vX.Y.Z && docker compose up -d --build`, as in
   the README's Deployment section.
4. In heath.js, say which engine version it was tested against when it depends on a change.
