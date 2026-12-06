# sl: refresh Slovenian catalogs across the Craft apps

Slovenian users get refreshed catalogs for all 15 Craft apps and the shared UI. The update covers 37,301 published English keys and four additional context labels. The WordCraft changes overlap #84. This refresh also covers the other 14 apps and keeps existing shared rows intact. App overrides carry the selected wording where it differs from shared text.

Three independent AI reviewers voted on each of the 37,305 entries. New and revised wording is marked in the Draft lists where supported. Native-speaker and in-app review are pending. The candidates, votes and coverage audit are on the [review evidence branch](https://github.com/StrajnarFilip/craft-i18n/tree/codex/sl-review-evidence/reviews/sl).

TextureCraft needs the [companion context patch](https://github.com/StrajnarFilip/craft-i18n/blob/codex/sl-review-evidence/reviews/sl/texturecraft-normal-context.patch) to distinguish the ordinary blend mode from surface normals when it adopts these catalogs.

Local verification passed for formatting, workspace Clippy, all 54 workspace tests and all 47 helper tests. The Rust catalog parser accepted all 111,915 candidate slots.
