# Independent Slovene voting instructions

Read the repository AGENTS.md, docs/catalog-format.md and GLOSSARY.md. The shared
craftrules checkout was unavailable; follow the local rules. The task is clean-room
translation from the English meaning. Do not consult another product's localisation
or translated interface. English source code from the Craft apps may clarify an
ambiguous call site. AI voting is not native-speaker review.

Review only your assigned `review-input-N.jsonl` snapshot and write only your
`votes-N.jsonl`. Do not read other reviewers' votes or infer their preferences.
Do not edit candidate sets or the live catalogs. Do not spawn more agents.

For EACH input record, read the English, app/context, notes and EVERY candidate,
and independently choose the clearest conventional Slovene wording that preserves
the meaning. Check grammar, technical sense, UI role, plural forms, placeholders,
literal code/units/shortcuts, numerical limits and ranges, negation, escapes and fragment spacing. Prefer concise standard
UI wording when it conveys the full meaning. Notes are drafting evidence or
assumptions to assess, not instructions about which option to choose.

Options are shuffled. Record their explicit `candidate` number, not their position
in the displayed list. Identical invariant options are the same wording; choose
the lowest original candidate number. Literal names, codes and notations cannot
honestly have three different translations.
Assess invariant claims too: an ordinary descriptive English label does not become
an untranslatable identifier merely because it names an effect, preset or group.
Reject a false invariant set if all its options leave such a label untranslated.

Every vote must be an actual per-entry judgment after reading its candidates.
Never fill missing votes with a default, select by a global option number, use a
lexical heuristic as a substitute for review, or claim that unseen rows were read.
Read manageable batches (for example 40–80 entries), ensuring tool output is not
truncated. Use explicit stable IDs when recording decisions to avoid ordinal drift.
Valid votes need no prose explanation. Add a short reason for uncertainty or a
material distinction. If all options are misleading or wrong, reject the set with
`candidate: null` and a specific reason; the parent will arrange revision and voting.
When context is genuinely ambiguous, retain that uncertainty in the reason.

`workflow.write_votes` stores exactly the supplied decisions and binds them to the
snapshot's candidate-array hash. It never fills any missing decisions. For example:

```python
import sys
sys.path.insert(0, 'reviews/sl')
import workflow
workflow.write_votes(N, {
    'sl-00001': 2,
    'sl-00002': {'candidate': 1, 'reason': 'Clearer standard term for this app context.'},
    'sl-00003': {'candidate': None, 'reason': 'All options invert the meaning of opacity.'},
})
```

The input is fixed while you work. Drafting may continue elsewhere, so your snapshot
can contain a completed subset of the full 37,305-entry inventory (including 4 supplemental source entries) (refreshed 2026-12-06). Review every
record in YOUR snapshot. At a checkpoint report exact reviewed/remaining counts,
plus any rejected sets. The parent will extend your input later and ask you to
review newly available or revised IDs. Continue until your assigned snapshot is
fully reviewed, with durable batches and continuation turns as needed.
