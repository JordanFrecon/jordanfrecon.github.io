#!/usr/bin/env python3
"""Check network metadata and independently audit counts against publication sources.

Requires Python 3, PyYAML and Node.js. Does not write generated site data.
"""
import argparse
import datetime
import json
from pathlib import Path
import re
import subprocess
import unicodedata

import yaml

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    return yaml.safe_load((ROOT / path).read_text())


def collection(folder):
    return [dict(yaml.safe_load(p.read_text().split('---', 2)[1]), id=p.stem)
            for p in sorted((ROOT / folder).glob('*.md'))]


def normalize(name):
    return re.sub('[^a-z0-9]', '', unicodedata.normalize('NFD', name).encode('ascii', 'ignore').decode().lower())


def as_list(value):
    return [] if value is None else value if isinstance(value, list) else [value]


def check(year):
    settings = load('_data/research_network.yml')
    collaborators = load('_data/collaborators.yml')
    students = {s['id']: s for s in reversed(load('_data/students.yml'))}
    institutions = load('_data/institutions.yml')
    papers = collection('_publications')
    themes = {t['keyword'] for t in collection('_research') if t.get('keyword')}
    grant_ids = {g['id'] for g in collection('_grants')}
    venues = load('_data/venues.yml')
    errors = []
    institution_ids = {i['id'] for i in institutions}
    if len(institution_ids) != len(institutions): errors.append('Duplicate institution ID')
    if len({c['id'] for c in collaborators}) != len(collaborators): errors.append('Duplicate collaborator ID')
    if settings['home_institution'] not in institution_ids: errors.append('Unknown home institution')
    excluded = set(settings.get('excluded_institutions', []))
    if excluded - institution_ids: errors.append('Unknown excluded institution')
    aliases, people = {}, {}
    for c in collaborators:
        student = students.get(c.get('student_id'), {})
        if c.get('student_id') and not student: errors.append(f"Unknown student: {c['student_id']}")
        people[c['id']] = {**student, **c}
        names = as_list(c.get('author_names')) + as_list(student.get('author_names')) + [c.get('name', student.get('name'))]
        for name in filter(None, names):
            key = normalize(name)
            if key in aliases and aliases[key] != c['id']: errors.append(f'Ambiguous author alias: {name}')
            aliases[key] = c['id']
        if c.get('institution') and c['institution'] not in institution_ids: errors.append(f"Unknown institution for {c['id']}")
        for affiliation in c.get('affiliation_history', []):
            if affiliation['institution'] not in institution_ids: errors.append(f"Unknown historical affiliation for {c['id']}")
            if affiliation['from'] > affiliation['to']: errors.append(f"Reversed affiliation dates: {c['id']}")
        for theme in c.get('research_themes', []):
            if theme not in themes: errors.append(f'Unknown theme: {theme}')
        for grant in c.get('grants', []):
            if grant not in grant_ids: errors.append(f'Unknown grant: {grant}')
    for institution in institutions:
        if not -90 <= institution['latitude'] <= 90 or not -180 <= institution['longitude'] <= 180: errors.append(f"Invalid coordinates: {institution['id']}")
    self_names = {normalize(n) for n in settings['self_author_names']}
    reference_papers = []
    for p in papers:
        p['type'] = p.get('type', venues.get(str(p.get('publication', '')).lower(), {}).get('type', 'unpublished'))
        for theme in as_list(p.get('research')):
            if theme not in themes: errors.append(f"Unknown publication theme: {p['id']} → {theme}")
        for grant in p.get('grants', []):
            if grant not in grant_ids: errors.append(f"Unknown publication grant: {p['id']} → {grant}")
        names = [normalize(n.strip()) for n in re.split(r',\s*(?:and\s+)?|\s+and\s+', p['authors']) if n.strip()]
        if not self_names.intersection(names): continue
        coauthors = set()
        for name in names:
            if name in self_names: continue
            if name not in aliases: errors.append(f"Unresolved author in {p['id']}: {name}")
            else: coauthors.add(aliases[name])
        if p['type'] in ['unpublished', 'thesis'] or p.get('status') in ['draft', 'submitted', 'in-preparation']: continue
        if p['year'] > year and p['type'] not in ['conference', 'journal', 'workshop'] and p.get('status') not in ['accepted', 'forthcoming']: continue
        if coauthors: reference_papers.append((p, coauthors))
    if errors: raise SystemExit('\n'.join(errors))
    data = dict(settings=settings, collaborators=collaborators, institutions=institutions, students=list(students.values()), publications=papers)
    driver = r'''
const fs = require('fs');
const {buildModel, selectNetwork} = require('./assets/js/research-network-model.js');
const input = JSON.parse(fs.readFileSync(0, 'utf8'));
const model = buildModel(input.data);
if (model.issues.length) throw Error(model.issues.join('\n'));
const result = {};
for (const filter of ['active','5','10','all']) {
 const s = selectNetwork(model, filter, input.year);
 result[filter] = {people:s.peopleCount, papers:s.publicationCount, institutions:Object.fromEntries(s.institutions.map(g=>[g.id, {papers:[...g.publications.keys()].sort(), people:g.people.map(p=>p.id).sort()}]))};
}
process.stdout.write(JSON.stringify(result));
'''
    result = json.loads(subprocess.run(['node', '-e', driver], cwd=ROOT, input=json.dumps({'data': data, 'year': year}), capture_output=True, text=True, check=True).stdout)
    active = {c['id'] for c in collaborators if c.get('active') is True}
    print(f'Publication database: {len(papers)} records; calendar year: {year}')
    for period in ['active', '5', '10', 'all']:
        start = year - int(period) + 1 if period in ['5', '10'] else 0
        expected_people = set()
        groups, selected_papers = {}, set()
        if period == 'active':
            for person_id in active:
                institution = people[person_id].get('institution', 'unverified')
                if institution in excluded: continue
                expected_people.add(person_id)
                groups.setdefault(institution, {'papers': set(), 'people': set()})['people'].add(person_id)
        for paper, authors in reference_papers:
            if paper['year'] < start: continue
            authors = authors & active if period == 'active' else authors
            if not authors: continue
            for person_id in authors:
                person = people[person_id]
                institution = person.get('institution', 'unverified')
                if period != 'active':
                    history = [h for h in person.get('affiliation_history', []) if h['from'] <= paper['year'] <= h['to']]
                    if history: institution = max(history, key=lambda h: h['from'])['institution']
                if institution in excluded: continue
                expected_people.add(person_id)
                selected_papers.add(paper['id'])
                group = groups.setdefault(institution, {'papers': set(), 'people': set()})
                group['papers'].add(paper['id']); group['people'].add(person_id)
        reference = {'people': len(expected_people), 'papers': len(selected_papers), 'institutions': {k: {field: sorted(values) for field, values in g.items()} for k, g in groups.items()}}
        assert reference == result[period], f'Count mismatch for {period}'
        print(f"  {period:6}: {len(expected_people):2} collaborators, {len(selected_papers):2} unique publications — counts verified")
    unlocated = set()
    for period in ['active', 'all']:
        unlocated.update(result[period]['institutions'].get('unverified', {}).get('people', []))
    missing = [people[person_id]['name'] for person_id in sorted(unlocated)]
    print('Affiliations requiring manual completion: ' + (', '.join(missing) or 'none'))
    print('PASS: author aliases, references, coordinates and unique person/institution publication counts.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--year', type=int, default=datetime.date.today().year)
    check(parser.parse_args().year)
