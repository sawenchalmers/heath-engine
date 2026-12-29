# heath-engine

The simulation engine behind [Heath](https://github.com/sawenchalmers/heath.js): a fork of
[SB-Chalmers/ace-sim-api](https://github.com/SB-Chalmers/ace-sim-api). This file describes what is ours: releases,
how we follow upstream, and our own changes.

## Keeping up with upstream

- The **Upstream check** workflow runs every Monday (and by hand from the Actions tab). It fails when ace-sim-api's
  `main` has commits that our `main` doesn't, and lists them; GitHub emails the maintainer about the failed run.
- Then merge upstream by pull request, so CI checks it: a branch from `main`, `git merge upstream/main`, and an issue
  to check the pull request against.
- **What we follow upstream for** (decided 2026-12-21): the calculations, i.e. the daylight and energy models and
  their bug fixes (`simulation/`, `worker/`). Keep our changes there small and additive, so those merges stay clean.
- **What is ours:** the API, the deployment and the docs. Change them whenever heath-engine needs it, without bending
  them to match upstream; API changes stay additive, so clients keep working. When a merge conflicts in the README or
  the API, keep our version and bring over anything upstream's change adds that we need.
- Changes that fit upstream (e.g. `GET /v1/whoami`, #1) can be offered back to ace-sim-api as pull requests, case by
  case.

## Commits

Commit subjects follow [Conventional Commits](https://www.conventionalcommits.org/):
`<type>(<optional scope>): <summary>`, e.g. `feat(daylight): accept context as meshes`. Commits merged from upstream
keep their own style.

## Our changes to the API

Additions only, so ace-sim-api's clients keep working.

- **`context_meshes`** (`/v1/daylight`, `/v1/simulate`): context as meshes, e.g. from a site model, next to
  `context_buildings`' footprints. Each mesh is `vertices` (`[[x, y, z], ...]` in metres, z up, +Y north; used as
  given: not rotated by the room's `orientation_offset`) and `faces` (3 or 4 vertex indices). Each face becomes a
  detached shade in the daylight model; quads are split into triangles, and slivers under 0.01 m² are skipped. At
  most 50 000 faces and 200 000 vertices per request, so send only the context near the building. Energy studies
  ignore it for now, and so do the downloads (`/v1/grasshopper/*`, `/v1/hbjson/*`), which leave out
  `context_buildings` from the daylight model too. The Chalmers campus within 200 m (about 10 000 faces) took a
  3-storey annual study from about 0.7 s to 2–2.6 s on a laptop GPU (Foton `auto`), about half of the extra in
  building the model.

- **Constructions from properties** (`energy.constructions` in every request that has it): each of `wall`, `floor`, `roof` and
  `window` takes either an EPSM name, as before, or an object with the construction's properties:
  - wall, floor, roof: `{"u_value_w_m2k": 0.2, "heat_capacity_kj_m2k": 165}`. A wall or
    roof is simulated as two layers that together reach the U-value (with 0.17 m²K/W of surface resistance, as in
    EPSM's U-values): insulation on the outside, and on the inside a layer with the heat capacity. A floor, between two
    storeys, is one even layer. Heat capacity: about 20 is light (timber), 165 medium (10 cm of brick) and 390 heavy
    (20 cm of concrete). Allowed: U-value 0.05–4, heat capacity 5–400.
    These made-up layers are a work-around for heath.js 1.0, to be replaced by constructions with real layers
    (sawenchalmers/heath.js#182).
  - window: `{"u_value_w_m2k": 0.9, "g_value": 0.5}`. Allowed: U-value 0.3–6, g-value 0.05–0.9. EPSM windows
    keep a fixed g-value of 0.40.

  An engine without this rejects the object with a 422, so a client never gets results for another construction. The
  Grasshopper files (`/v1/grasshopper/*`) look constructions up in EPSM by name, so they reject these for now;
  `/v1/hbjson/*` supports them.

## Releases

A release is tagged when it's deployed to the engine machine, not on every pull request.

1. Check upstream first: run the Upstream check by hand, and merge anything new.
2. Tag `main` as `vX.Y.Z` and publish a GitHub release whose notes name the ace-sim-api commit it includes and our
   own changes since the last release. The version in `api/main.py` stays upstream's, so it never clashes with a
   merge.
3. Deploy on the engine machine: `git fetch --tags && git checkout vX.Y.Z`, then
   `sudo ENGINE_VERSION=$(git describe --tags --always --dirty) docker compose up -d --build`. `/health` then reports
   `vX.Y.Z`, or `vX.Y.Z-dirty` if a tracked file was edited on the machine; a build without the variable reports
   `dev`. The variable goes after `sudo`, because sudo drops variables set before it. This is the version to check
   against, not the `0.2.0` that `/docs` shows, which is upstream's (step 2).
4. In heath.js, say which engine version it was tested against when it depends on a change.
