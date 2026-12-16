# Contributing

## Workflow

1. Pick an issue on the GitHub Projects board (or create one) and assign yourself.
2. Create a branch from `main`: `<type>/<issue-number>-<short-name>`, e.g. `feat/12-incremental-scan`.
3. Commit using [Conventional Commits](https://www.conventionalcommits.org/en/): `feat: add incremental scan`.
   Types: `feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `build`, `ci`, `chore`.
4. Open a pull request linked to the issue (`Closes #12`). Fill in the template.
5. The other team member reviews it. CI must pass. Merge with **squash** so `main` stays readable.

`main` is protected: no direct push, CI required, one approving review required.

## Branches

Use clear name for the Branches: `<type>/<short-topic>` with the Conventional Commits types
(`feat/`, `fix/`, `docs/`, `build/`, `chore/`), plus `spike/` for throwaway experiments.

## Setup

```sh
uv sync
uv run pre-commit install    # installs the pre-commit and commit-msg hooks
```

## Before pushing

```sh
uv run ruff check . && uv run ruff format --check .
uv run pytest
```

## Rules

- `core` and `player` never import `ui`, `api` or `extensions` (see `docs/technique/architecture.md`).
- Every change comes with tests and, if it changes behaviour, with its documentation.
- No secret, API key or media file in the repository.
- Decisions that change the stack or the architecture get an ADR in `docs/adr/`.

## Releases

Versions follow SemVer and are tagged `vX.Y.Z` at key milestones. Update `CHANGELOG.md` with each release.
