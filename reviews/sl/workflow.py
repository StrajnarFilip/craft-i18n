#!/usr/bin/env python3
"""Audit the Slovene candidates and explicit votes; never fabricate missing work."""
import argparse
import hashlib
import json
import random
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
IDENTITY = ('id', 'catalog', 'context', 'source')


def read(path):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line]


def digest(candidates):
    return hashlib.sha256(json.dumps(candidates, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def indexed(paths):
    result = {}
    for path in paths:
        for row in read(path):
            if row['id'] in result:
                raise ValueError(f"duplicate ID {row['id']} in {path.name}")
            result[row['id']] = row
    return result


def placeholders(text):
    return sorted(re.findall(r'\{([^{}]*)\}', text))


def valid_escapes(text):
    position = 0
    while position < len(text):
        if text[position] == '\\':
            position += 1
            if position == len(text) or text[position] not in 'nt\\':
                return False
        position += 1
    return True


def candidate_errors(row):
    errors = []
    choices = row.get('candidates', [])
    if not 3 <= len(choices) <= 5:
        errors.append('expected 3-5 candidates')
    if len(set(choices)) < 3 and not (row.get('invariant') and row.get('invariant_reason')):
        errors.append('fewer than 3 distinct candidates without an explained literal invariant')
    for number, text in enumerate(choices, 1):
        prefix = f'candidate {number}: '
        if not isinstance(text, str) or not text.strip():
            errors.append(prefix + 'empty or non-text value')
            continue
        if any(ord(char) < 32 or char == '\ufeff' for char in text):
            errors.append(prefix + 'literal control character; use TSV escapes')
        if not valid_escapes(text):
            errors.append(prefix + 'invalid TSV escape')
        if row['context'] == '@id':
            continue
        forms = text.split('|') if row['context'] == '@plural' else [text]
        source = row['source'].split('|')[-1] if row['context'] == '@plural' else row['source']
        if row['context'] == '@plural' and (len(forms) != 4 or any(not f for f in forms)):
            errors.append(prefix + 'expected four nonempty Slovene plural forms')
        for form in forms:
            if placeholders(form) != placeholders(source):
                errors.append(prefix + 'placeholder mismatch')
            if sorted(re.findall(r'\$[0-9]+', form)) != sorted(re.findall(r'\$[0-9]+', source)):
                errors.append(prefix + 'numeric dollar-token mismatch')
            if Counter(re.findall(r'\\[nt\\]', form)) != Counter(re.findall(r'\\[nt\\]', source)):
                errors.append(prefix + 'newline/tab/literal-backslash escape counts differ')
            edges = lambda value: (len(value) - len(value.lstrip(' ')),
                                   len(value) - len(value.rstrip(' ')))
            if edges(form) != edges(source):
                errors.append(prefix + 'leading/trailing fragment spaces differ')
        if row['context'] != '@plural' and text.endswith('…') != source.endswith('…'):
            errors.append(prefix + 'trailing ellipsis mismatch')
    return errors


def state():
    sources = indexed([HERE / 'sources.jsonl'])
    candidates = indexed(sorted(HERE.glob('candidates-*.jsonl')))
    problems = []
    for key, row in candidates.items():
        if key not in sources:
            problems.append(f'{key}: unknown source ID')
            continue
        if any(row.get(k) != sources[key][k] for k in IDENTITY):
            problems.append(f'{key}: source identity changed')
        problems.extend(f'{key}: {e}' for e in candidate_errors(row))
    return sources, candidates, problems


def write_votes(reviewer, decisions, *, vote_filename=None):
    """Record explicitly supplied per-ID decisions; never fill missing votes."""
    if reviewer not in (1, 2, 3):
        raise ValueError('reviewer must be 1, 2 or 3')
    review = indexed([HERE / f'review-input-{reviewer}.jsonl'])
    path = HERE / (vote_filename or f'votes-{reviewer}.jsonl')
    previous = indexed([path])
    for key, decision in decisions.items():
        row = review[key]
        vote = decision if isinstance(decision, dict) else {'candidate': decision}
        number = vote.get('candidate')
        options = {option['candidate'] for option in row['options']}
        if number is None:
            if not vote.get('reason'):
                raise ValueError(f'{key}: rejection needs a reason')
        elif not isinstance(number, int) or isinstance(number, bool) or number not in options:
            raise ValueError(f'{key}: invalid candidate number')
        previous[key] = {**vote, 'id': key, 'candidate_sha256': row['candidate_sha256']}
    temporary = path.with_suffix('.tmp')
    temporary.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n'
                                 for key, row in sorted(previous.items())), encoding='utf-8')
    temporary.replace(path)
    return len(previous)


def write_draft_lists(root):
    """Keep AI revisions discoverable without treating AI votes as Reviewer acceptance."""
    baseline_path = HERE / 'publication-baseline-20261206.jsonl'
    if not baseline_path.exists():
        return
    baseline = {(row['catalog'], row['context'], row['source']): row['translation_sha256']
                for row in read(baseline_path)}
    # Weblate classifies shared keys across every locale, even before Slovene has the row.
    shared = {(row['context'], row['source']) for row in read(HERE / 'sources.jsonl')
              if row['catalog'] == 'common'}
    for line in (root / 'locales/sl/common.tsv').read_text(encoding='utf-8').splitlines():
        if line and not line.startswith('#'):
            context, source, _ = line.split('\t')
            shared.add((context, source))
    for path in sorted((root / 'locales/sl').glob('*.tsv')):
        draft_path = root / 'drafts/sl' / path.name
        previous = set()
        if draft_path.exists():
            previous = {tuple(line.split('\t')) for line in
                        draft_path.read_text(encoding='utf-8').splitlines()
                        if line and not line.startswith('#')}
        drafts = []
        for line in path.read_text(encoding='utf-8').splitlines():
            if not line or line.startswith('#'):
                continue
            context, source, text = line.split('\t')
            if context == '@id' or (path.stem != 'common' and (context, source) in shared):
                continue
            text_hash = hashlib.sha256(text.encode('utf-8')).hexdigest()
            if ((context, source) in previous or
                    baseline.get((path.stem, context, source)) != text_hash):
                drafts.append((context, source))
        if drafts or draft_path.exists():
            draft_path.parent.mkdir(parents=True, exist_ok=True)
            draft_path.write_text(
                '# AI-generated Slovene wording; no native-speaker Reviewer acceptance.\n'
                + ''.join(f'{context}\t{source}\n' for context, source in drafts),
                encoding='utf-8')


def publish(sources, candidates):
    """Write reviewed winners while preserving every pre-existing shared row."""
    root = HERE.parent.parent
    selections = indexed([HERE / 'selections.jsonl'])
    if sources.keys() != selections.keys():
        raise ValueError('publication requires selections for the entire source inventory')
    for key, selected in selections.items():
        row = candidates[key]
        if selected['candidate_sha256'] != digest(row['candidates']):
            raise ValueError(f'{key}: candidate set changed after selection')
        if selected['translation'] != row['candidates'][selected['candidate'] - 1]:
            raise ValueError(f'{key}: selected translation does not match its candidate')
    baseline = (HERE / 'common-baseline.tsv').read_text(encoding='utf-8')
    existing = {}
    for line in baseline.splitlines():
        if line and not line.startswith('#'):
            context, source, translation = line.split('\t')
            existing[(context, source)] = translation
    current = {}
    for line in (root / 'locales/sl/common.tsv').read_text(encoding='utf-8').splitlines():
        if line and not line.startswith('#'):
            context, source, translation = line.split('\t')
            current[(context, source)] = translation
    if any(current.get(key) != text for key, text in existing.items()):
        raise ValueError('existing common.tsv row changed since the baseline; resolve it explicitly')
    by_catalog = {}
    for row in selections.values():
        by_catalog.setdefault(row['catalog'], {})[(row['context'], row['source'])] = row['translation']
    shared_winners = by_catalog['common']
    shared = {**shared_winners, **current}
    names = {'cadcraft': 'CADCraft', 'craft-launcher': 'ArtCraft Launcher',
             'filmcraft': 'FilmCraft', 'pdfcraft': 'PdfCraft', 'photocraft': 'PhotoCraft',
             'vectorcraft': 'VectorCraft', 'wordcraft': 'WordCraft', 'common': 'every Crafting App',
             'anicraft': 'AniCraft', 'deckcraft': 'DeckCraft', 'designcraft': 'DesignCraft',
             'effectcraft': 'EffectCraft', 'gridcraft': 'GridCraft', 'lightcraft': 'LightCraft',
             'stencilcraft': 'StencilCraft', 'texturecraft': 'TextureCraft'}
    header = baseline[:baseline.index('\n\n') + 2]
    contents = {}
    for catalog, winners in by_catalog.items():
        if catalog == 'common':
            rows = shared
        else:
            alternatives = {key: text for key, text in shared_winners.items() if shared[key] != text}
            rows = {key: text for key, text in {**alternatives, **winners}.items() if shared.get(key) != text}
        lines = [header.replace('for every Crafting App.', f'for {names[catalog]}.')]
        lines.extend(f'{context}\t{source}\t{text}\n' for (context, source), text in
                     sorted(rows.items(), key=lambda pair: (pair[0][1].casefold(), pair[0][1], pair[0][0])))
        contents[root / f'locales/sl/{catalog}.tsv'] = ''.join(lines)
    for path, content in contents.items():
        path.write_text(content, encoding='utf-8')
    write_draft_lists(root)
    print(f'Published reviewed winners to {len(contents)} catalogs; {len(existing)} original shared rows preserved')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['status', 'validate', 'review-input', 'select', 'publish'])
    parser.add_argument('--allow-partial', action='store_true')
    parser.add_argument('--reviewer', type=int, choices=[1, 2, 3], help='prepare just this reviewer input')
    args = parser.parse_args()
    sources, candidates, problems = state()
    if args.command == 'status':
        panels = {str(n): read(HERE / f'votes-{n}.jsonl') for n in range(1, 4)}
        hashes = {key: digest(row['candidates']) for key, row in candidates.items()}
        current_panels = {n: [v for v in rows if v.get('candidate_sha256') == hashes.get(v['id'])]
                          for n, rows in panels.items()}
        accepted = {n: {v['id']: v['candidate'] for v in rows
                        if type(v.get('candidate')) is int
                        and 1 <= v['candidate'] <= len(candidates[v['id']]['candidates'])}
                    for n, rows in current_panels.items()}
        fully_reviewed = accepted['1'].keys() & accepted['2'].keys() & accepted['3'].keys()
        tie_breaks = indexed([HERE / 'tie-breaks.jsonl'])
        ties = [key for key in fully_reviewed
                if len({candidates[key]['candidates'][panel[key] - 1]
                        for panel in accepted.values()}) == 3]
        progress = {'source_entries': len(sources), 'drafted_entries': len(candidates),
                    'missing_drafts': len(sources.keys() - candidates.keys()),
                    'literal_invariants': sum(bool(r.get('invariant')) for r in candidates.values()),
                    'candidate_problems': len(problems),
                    'catalogs_drafted': dict(Counter(r['catalog'] for r in candidates.values())),
                    'votes': {n: len(rows) for n, rows in panels.items()},
                    'current_votes': {n: len(rows) for n, rows in accepted.items()},
                    'fully_reviewed_entries': len(fully_reviewed),
                    'three_way_ties': len(ties),
                    'unresolved_ties': sum(tie_breaks.get(key, {}).get('candidate_sha256') != hashes[key]
                                           for key in ties),
                    'stale_votes': {n: len(panels[n]) - len(rows) for n, rows in current_panels.items()},
                    'current_rejections': {n: sum(v.get('candidate') is None for v in rows)
                                           for n, rows in current_panels.items()}}
        text = json.dumps(progress, indent=2) + '\n'
        (HERE / 'progress.json').write_text(text, encoding='utf-8')
        print(text, end='')
        return
    if not args.allow_partial and sources.keys() != candidates.keys():
        problems.append(f'{len(sources.keys() - candidates.keys())} entries still need candidates')
    if problems:
        for problem in problems[:100]:
            print(problem)
        raise SystemExit(f'{len(problems)} problem(s); no output written')
    if args.command == 'validate':
        print(f'{len(candidates)} candidate sets passed structural validation')
        return
    if args.command == 'review-input':
        evidence = indexed([HERE / 'context-evidence.jsonl'])
        for reviewer in ([args.reviewer] if args.reviewer else range(1, 4)):
            rows = []
            for key, row in sorted(candidates.items()):
                options = [{'candidate': n, 'translation': text}
                           for n, text in enumerate(row['candidates'], 1)]
                random.Random(key).shuffle(options)
                offset = reviewer - 1
                options = options[offset:] + options[:offset]
                rows.append({**{k: row[k] for k in IDENTITY}, 'options': options,
                             'candidate_sha256': digest(row['candidates']),
                             'invariant_reason': row.get('invariant_reason'),
                             **({'source_context': evidence[key]} if key in evidence else {}),
                             'draft_notes': {k: row[k] for k in ('note', 'notes', 'meaning_note', 'context_note')
                                             if k in row}})
            (HERE / f'review-input-{reviewer}.jsonl').write_text(
                ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
            votes = indexed([HERE / f'votes-{reviewer}.jsonl'])
            pending = [row for row in rows
                       if votes.get(row['id'], {}).get('candidate_sha256') != row['candidate_sha256']]
            (HERE / f'pending-review-{reviewer}.jsonl').write_text(
                ''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in pending), encoding='utf-8')
            print(f'Reviewer {reviewer}: {len(pending)} sets without a decision on this snapshot')
        target = f'reviewer {args.reviewer}' if args.reviewer else 'all three reviewers'
        print(f'{len(candidates)} candidate sets prepared for {target} with shuffled option order')
        return
    votes = [indexed([HERE / f'votes-{n}.jsonl']) for n in range(1, 4)]
    ties = indexed([HERE / 'tie-breaks.jsonl'])
    selections = []
    for key, row in sorted(candidates.items()):
        candidate_hash = digest(row['candidates'])
        chosen = []
        for n, panel in enumerate(votes, 1):
            vote = panel.get(key)
            if not vote:
                problems.append(f'{key}: missing reviewer {n} vote')
                continue
            number = vote.get('candidate')
            if vote.get('candidate_sha256') != candidate_hash:
                problems.append(f'{key}: reviewer {n} vote is stale')
            if not isinstance(number, int) or isinstance(number, bool) or not 1 <= number <= len(row['candidates']):
                problems.append(f'{key}: reviewer {n} rejected or supplied an invalid vote')
            else:
                chosen.append(number)
        if len(chosen) != 3:
            continue
        normalized = [row['candidates'].index(row['candidates'][number - 1]) + 1 for number in chosen]
        counts = Counter(normalized)
        winner, count = counts.most_common(1)[0]
        tie_reason = None
        if count == 1:
            tie = ties.get(key, {})
            winner = tie.get('candidate')
            tie_reason = tie.get('reason')
            if winner not in counts or not tie_reason or tie.get('candidate_sha256') != candidate_hash:
                problems.append(f'{key}: three-way tie needs an explicit editorial decision')
                continue
        selections.append({**{k: row[k] for k in IDENTITY}, 'candidate': winner,
                           'translation': row['candidates'][winner - 1], 'votes': chosen,
                           'candidate_sha256': candidate_hash, 'tie_reason': tie_reason})
    if problems:
        for problem in problems[:100]:
            print(problem)
        raise SystemExit(f'{len(problems)} unresolved review problem(s); no selections written')
    (HERE / 'selections.jsonl').write_text(
        ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in selections), encoding='utf-8')
    print(f'{len(selections)} selections backed by three explicit votes each')
    if args.command == 'publish':
        publish(sources, candidates)


if __name__ == '__main__':
    main()
