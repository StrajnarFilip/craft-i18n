# Slovenian catalog review evidence

This branch records the AI review for the Slovenian catalog refresh. The catalog
commit is `fa0f9b78` on `codex/sl-catalog-refresh`, based on upstream `b6e281ef`.
The refresh covers 37,301 published English keys across 15 apps and their shared
catalog, plus four labels documented in `supplemental-sources-20261206.jsonl`.

Each of the 37,305 entries has three candidate slots and three independent AI
votes. There are 36,826 sets of distinct formulations and 479 documented literal
invariants. All 263 three-way ties have an editorial decision with a reason.
Native-speaker and in-app review are pending.

- `sources.jsonl` and `candidates-*.jsonl` preserve the source identities and
  candidate options. Notes omit local checkout paths.
- `votes-1.jsonl`, `votes-2.jsonl`, and `votes-3.jsonl` are the authoritative votes.
  Each decision identifies the candidate array by its SHA-256 hash.
- `selections.jsonl` identifies the winner for each entry. `tie-breaks.jsonl`
  records editorial decisions and `repairs.jsonl` records revisions. Superseded
  votes and retired entries retain their own records.
- `publication-audit.json` records catalog coverage, shared-row preservation,
  checks, and file hashes. `source-inventory-audit-20261206.json` records the
  comparison against upstream.

Run `python3 reviews/sl/workflow.py validate` to validate the candidate sets and
`python3 reviews/sl/workflow.py status` to check the current votes. The `select`
command regenerates selections from the authoritative votes and tie-breaks.

The shared catalog preserves existing wording. App overrides carry differing
winners, with each app's own reviewed wording taking precedence. The audit
verified 55,421 effective lookups. Formatting, Clippy, 54 workspace tests and
47 helper tests passed. The Rust catalog parser accepted all 111,915 candidate
slots.

## TextureCraft companion patch

`texturecraft-normal-context.patch` gives ordinary blend modes a `blendMode`
translation context so they can be distinguished from surface normals. It applies
against `storytold/texturecraft` commit `77d374a` and must ship with the updated
catalog for that distinction to take effect. The companion was committed locally
as `71199d6`. GitHub denied the fork request, so the patch is included here for
review and application.

Formatting, all-target compilation and 16 i18n tests passed for the companion
change. Clippy reported the same warnings on the patch and clean base, as
recorded in `texturecraft-normal-context.json`.
