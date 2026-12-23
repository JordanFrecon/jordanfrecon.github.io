#!/usr/bin/env python3
"""Build full and short About CVs from shared website data with a pinned Typst compiler."""
from __future__ import annotations

import argparse
import calendar
from datetime import date
import hashlib
import io
import json
import math
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import urllib.request
from urllib.parse import quote

try:
    import yaml
except ImportError:
    raise SystemExit('Install CV dependencies: python3 -m pip install -r scripts/requirements/cv.txt')

ROOT = Path(__file__).resolve().parents[1]


def load_yaml(path):
    return yaml.safe_load(path.read_text(encoding='utf-8'))


def detail_text(detail):
    return ', '.join(detail['parts']) if 'parts' in detail else detail.get('value', '')


def career_lines(item):
    details = {d['label']: d for d in item.get('details', [])}
    primary = next((details[k] for k in ['Teaching institution', 'Institution', 'Laboratory'] if k in details), None)
    lines = [primary.get('short_name') or detail_text(primary)] if primary else []
    role = item['title'].split(',')[0]
    if role == 'Postdoc' and 'Institution' in details and 'Laboratory' in details:
        laboratory = details['Laboratory']
        lines[0] = (laboratory.get('short_name') or detail_text(laboratory)) + ' · ' + lines[0]
    if item.get('position_group'):
        parts = [details[k].get('short_name') or detail_text(details[k]) for k in ['Laboratory', 'Team'] if k in details]
        if parts:
            lines.append(' · '.join(parts) + ' since ' + str(item['from']))
    elif item.get('degree') and 'Title' in details:
        lines.append(detail_text(details['Title']))
    elif role == 'Postdoc':
        focus = details.get('Keywords') if 'Institution' in details else details.get('Team')
        if focus:
            lines.append(detail_text(focus))
    return list(dict.fromkeys(filter(None, lines)))


def website_url(root, config):
    if config.get('url'):
        return config['url'].rstrip('/') + config.get('baseurl', '')
    cname = root / 'CNAME'
    return 'https://' + cname.read_text().strip() + config.get('baseurl', '') if cname.exists() else None


def collection_records(root, name, title_key='title'):
    """Read Jekyll front matter without importing Markdown bodies."""
    collection = root / ('_' + name)
    if not collection.is_dir():
        raise ValueError(f'Shared {name} collection is missing: _{name}')
    for path in sorted(collection.iterdir()):
        if path.suffix not in {'.md', '.markdown'}:
            continue
        match = re.match(r'\A---[ \t]*\n(.*?)\n---[ \t]*(?:\n|$)', path.read_text(encoding='utf-8'), re.S)
        if not match:
            raise ValueError(f'Missing {name} front matter: {path.name}')
        item = yaml.safe_load(match.group(1))
        if not isinstance(item, dict) or not isinstance(item.get(title_key), str) or not item[title_key].strip():
            raise ValueError(f'Missing {name} title: {path.name}')
        yield path, item


def grant_data(root):
    grants = []
    roles = {'PI': 0, 'Co-PI': 1, 'Partner': 2}
    responsibilities = {r['id']: r for r in load_yaml(root / '_data/responsibilities.yaml')}
    for path, item in collection_records(root, 'grants'):
        if item.get('role') not in roles:
            raise ValueError(f'Unsupported grant role: {path.name}')
        start, end = item.get('start'), item.get('end')
        if not isinstance(start, int) or isinstance(start, bool):
            raise ValueError(f'Invalid grant starting year: {path.name}')
        if end in {None, 'Present'}:
            end = None
        elif not isinstance(end, int) or isinstance(end, bool) or end < start:
            raise ValueError(f'Invalid grant ending year: {path.name}')
        funding = []
        for field, label in [('consortium_amount', 'Consortium budget'), ('team_amount', 'Team funding')]:
            if item.get(field):
                funding.append(label + ': ' + str(item[field]))
        # An unqualified amount is retained in source data but omitted from the CV.
        scope = item.get('amount_scope')
        if scope not in {None, 'unspecified', 'team', 'consortium'}:
            raise ValueError(f'Unsupported grant funding scope: {path.name}')
        if item.get('amount') and scope in {'team', 'consortium'} and not item.get(scope + '_amount'):
            funding.append(('Team funding' if scope == 'team' else 'Consortium budget') + ': ' + str(item['amount']))
        responsibility = responsibilities.get(item.get('responsibility_id'), {})
        if item.get('responsibility_id') and not responsibility:
            raise ValueError(f'Unknown grant responsibility: {path.name}')
        grants.append({
            'id': path.stem, 'title': item['title'], 'role': item['role'],
            'from': start, 'to': end,
            'subtitle': item.get('subtitle') or '', 'funder': item.get('funder') or '',
            'amount': str(item['amount']) if item.get('amount') is not None else '',
            'funding': funding, 'scientific_role': responsibility.get('role', ''),
            'scientific_context': responsibility.get('organization', ''), 'responsibility_id': item.get('responsibility_id'),
            'featured': item['title'] in {'MONALISA', 'DYNAMO'} and item['role'] == 'PI',
        })
    return sorted(grants, key=lambda g: (roles[g['role']], -g['from'], {'MONALISA': 0, 'DYNAMO': 1}.get(g['title'], 2), g['title'].casefold(), g['id']))


def bibliographic_links(root, id):
    """Extract simple DOI/URL fields from the existing BibTeX, without new dependencies."""
    fields = {}
    for extension in ['.bib', '.txt']:
        path = root / 'download' / (id + extension)
        if path.is_file():
            for key, value in re.findall(r'(?im)^\s*(doi|url)\s*=\s*[{"]([^{}"\n]+)[}"]', path.read_text(encoding='utf-8')):
                fields.setdefault(key.lower(), value.strip())
    return fields


def publication_data(root, config, as_of=None):
    as_of = as_of or date.today()
    venues = load_yaml(root / '_data/venues.yml')
    students = load_yaml(root / '_data/students.yml')
    source_path = root / '_data/publication_sources.yml'
    sources = (load_yaml(source_path) or {}) if source_path.exists() else {}
    aliases = {}
    for student in students:
        aliases.setdefault(student['id'], set()).update([student['name']] + student.get('author_names', []))
    base = website_url(root, config)
    papers = []
    for path, item in collection_records(root, 'publications'):
        year = item.get('year')
        if not isinstance(year, int) or isinstance(year, bool):
            raise ValueError(f'Invalid publication year: {path.name}')
        if not isinstance(item.get('authors'), str) or not item['authors'].strip():
            raise ValueError(f'Missing publication authors: {path.name}')
        venue_key = str(item.get('publication') or '').strip().lower()
        venue = venues.get(venue_key, {})
        kind = item.get('type') or venue.get('type') or 'unpublished'
        venue_name = venue.get('name') or item.get('publication') or 'Forthcoming'
        if venue.get('acronym'):
            venue_name += ' (' + venue['acronym'] + ')'
        ranking = venue.get('ranking') or {}
        valid_rank = bool(ranking.get('rank') and ranking.get('url') and kind == venue.get('type'))
        rank = ranking['rank'] if valid_rank else ''
        # Match the website's year/ranking order; workshop overrides cannot inherit a parent rank.
        tier = 3
        if kind == 'preprint':
            tier = 2
        elif valid_rank:
            if kind == 'conference' and ranking.get('system') in {'CORE', 'ICORE'}:
                tier = {'A*': 0, 'A': 1}.get(rank, 3)
            elif kind == 'journal':
                tier = {'Q1': 0, 'Q2': 1}.get(rank, 3)
        supervised = item.get('supervised_authors') or []
        if not isinstance(supervised, list) or any(id not in aliases for id in supervised):
            raise ValueError(f'Unknown supervised author in {path.name}')
        author_names = [name.strip() for name in re.split(r',\s*(?:and\s+)?|\s+and\s+', item['authors']) if name.strip()]
        authors = [{'name': name,
                    'self': name in {'J. Patracone', 'J. Frecon', 'J. Frécon', 'Jordan Patracone', 'Jordan Frecon', 'Jordan Frécon'},
                    'supervised': any(name in aliases[id] for id in supervised)} for name in author_names]
        for id in supervised:
            if not any(name in aliases[id] for name in author_names):
                raise ValueError(f'Supervised author {id} does not match the author list: {path.name}')
        source = sources.get(path.stem, {})
        bib = bibliographic_links(root, path.stem)
        doi = item.get('doi') or source.get('doi') or bib.get('doi')
        url = source.get('official_url') or item.get('official_url') or ''
        url = url or ('https://doi.org/' + re.sub(r'^https?://(?:dx\.)?doi\.org/', '', doi) if doi else '')
        url = url or bib.get('url') or item.get('hal') or item.get('arxiv') or source.get('hal') or ''
        if not url and item.get('pdf_url'):
            url = item['pdf_url'].replace('openreview.net/pdf?', 'openreview.net/forum?')
        if not url and (root / 'download' / (path.stem + '.pdf')).is_file() and item.get('nopdf') is not True and base:
            url = base.rstrip('/') + '/download/' + quote(path.stem) + '.pdf'
        if not url and base:
            slug = re.sub(r'[^a-z0-9]+', '-', path.stem.lower()).strip('-')
            route = item.get('permalink') or config['collections']['publications']['permalink']
            route = route.replace(':collection', 'publications').replace(':name', slug)
            url = base.rstrip('/') + '/' + route.lstrip('/')
        status = item.get('status') or ('preprint' if kind == 'preprint' else ('unconfirmed' if year > as_of.year else 'published'))
        if status in {'accepted', 'forthcoming', 'in_press'}:
            status_label = ''
        elif status in {'submitted', 'under_review'}:
            status_label = 'Submitted; under review'
        else:
            status_label = 'Publication status unconfirmed' if status == 'unconfirmed' else ''
        category = {'journal': 'journals', 'conference': 'conferences', 'preprint': 'preprints'}.get(kind, 'other')
        if status in {'submitted', 'under_review', 'unconfirmed'}:
            category = 'preprints'
        papers.append({'id': path.stem, 'title': item['title'], 'year': year, 'type': kind,
                       'venue': venue_name, 'rank': rank, 'rank_url': ranking.get('url', '') if valid_rank else '',
                       'tier': tier, 'authors': authors, 'supervised_ids': supervised, 'url': url,
                       'acronym': venue.get('acronym', ''), 'category': category, 'status': status, 'status_label': status_label,
                       'selected': item.get('selected') is True})
    # Liquid's year sort followed by reverse also reverses filename ties.
    papers.sort(key=lambda paper: paper['id'], reverse=True)
    return sorted(papers, key=lambda paper: (-paper['year'], paper['tier']))


def absolute_url(value, base):
    if not value:
        return ''
    return base.rstrip('/') + value if value.startswith('/') and base else ('' if value.startswith('/') else value)


def period(years, ongoing=False):
    years = sorted(set(years))
    if not years:
        return ''
    if ongoing:
        return str(years[0]) + ' - Present'
    if years == list(range(years[0], years[-1] + 1)):
        return str(years[0]) if len(years) == 1 else f'{years[0]} - {years[-1]}'
    return ', '.join(map(str, years))


def academic_period(years):
    """Compress consecutive academic years, without filling undocumented gaps."""
    starts = []
    for year in years:
        match = re.fullmatch(r'(\d{4})-(\d{4})', year)
        if not match or int(match[2]) != int(match[1]) + 1:
            raise ValueError(f'Invalid academic year: {year}')
        starts.append(int(match[1]))
    runs = []
    for start in sorted(set(starts)):
        if runs and start == runs[-1][1]:
            runs[-1][1] = start + 1
        else:
            runs.append([start, start + 1])
    return ', '.join(f'{start} - {end}' for start, end in runs)


def cv_row(id, title, dates='', lines=(), url='', links=()):
    return {'id': id, 'title': title, 'period': dates, 'lines': list(filter(None, lines)),
            'url': url, 'links': list(links)}


def supervision_status(student, as_of=None):
    if student.get('status'):
        return student['status']
    as_of = as_of or date.today()
    year = student['year']
    if year < as_of.year:
        return 'past'
    if year > as_of.year:
        return 'upcoming'
    months = {name: index for index, name in enumerate(calendar.month_name) if name}
    endpoints = student.get('month', '').split('-')
    if len(endpoints) == 2 and all(endpoint in months for endpoint in endpoints):
        start, end = [months[m] for m in endpoints]
        return 'upcoming' if as_of.month < start else ('past' if as_of.month > end else 'current')
    return 'unspecified'


def supervision_data(root, papers):
    students = load_yaml(root / '_data/students.yml')
    groups = []
    for kind, label in [('phd', 'PhD students'), ('postdoc', 'Postdoctoral researchers'), ('internship', 'Research interns')]:
      for status, status_label in [('current', 'current'), ('past', 'former'), ('upcoming', 'upcoming'), ('unspecified', 'status not specified')]:
        rows = []
        selected = [s for s in students if s['type'] == kind and
                    supervision_status(s) == status]
        for student in sorted(selected, key=lambda s: (-s['year'], s['name'])):
            month = student.get('month', '').removeprefix('starting: ')
            dates = (month + ' ' + str(student['year'])).strip()
            if student.get('status') == 'current':
                dates += ' - Present'
            lines = []
            if kind != 'internship':
                topic = student.get('research_topics') or student.get('title')
                if topic:
                    lines.append(topic)
            if student.get('cosupervisor'):
                lines.append('Co-supervised with ' + student['cosupervisor'])
            if kind != 'internship':
                outcomes = []
                for paper in papers:
                    if student['id'] in paper['supervised_ids'] and paper['type'] in {'conference', 'journal'} and paper['status'] in {'published', 'accepted', 'forthcoming', 'in_press'}:
                        outcome = (paper['acronym'] or paper['venue']) + ' ' + str(paper['year'])
                        if outcome not in outcomes:
                            outcomes.append(outcome)
                if outcomes:
                    lines.append('Selected outcomes: ' + ', '.join(outcomes[:4]))
                else:
                    related = [p for p in papers if student['id'] in p['supervised_ids']]
                    work = next((p for p in related if p['type'] == 'workshop' and p['status'] in {'published', 'accepted', 'forthcoming'}), next(iter(related), None))
                    if work:
                        if work['type'] == 'workshop':
                            lines.append('Selected outcome: ' + (work['acronym'] or work['venue']) + ' workshop ' + str(work['year']))
                        else:
                            lines.append('Selected preprint: ' + work['title'])
                if student.get('next_position'):
                    lines.append('Next position: ' + student['next_position'])
            row = cv_row(f"{student['id']}:{kind}:{student['year']}", student['name'], dates, lines)
            row['compact'] = kind == 'internship'
            rows.append(row)
        if rows:
            groups.append({'title': label + ' - ' + status_label, 'rows': rows})
    return {'title': 'Research supervision', 'groups': groups}


def activity_sections(root, base, as_of=None):
    as_of = as_of or date.today()
    talks = load_yaml(root / '_data/invited_talks.yaml') + load_yaml(root / '_data/presentations.yaml')
    rows = []
    for talk in sorted(talks, key=lambda t: (t['year'], str(t.get('date') or '')), reverse=True):
        known_date = str(talk.get('date') or '')
        if talk.get('status') == 'upcoming' or talk['year'] > as_of.year or (known_date and known_date > as_of.isoformat()):
            continue
        dates = str(talk['year'])
        if known_date:
            parsed = date.fromisoformat(known_date + '-01' if len(known_date) == 7 else known_date)
            dates = parsed.strftime('%b %Y') if len(known_date) == 7 else f"{parsed.day} {parsed.strftime('%b %Y')}"
        links = []
        for key, label in [('slides', 'Slides'), ('recording', 'Recording')]:
            if talk.get(key) and (not talk[key].startswith('/') or (root / talk[key].lstrip('/')).is_file()):
                if url := absolute_url(talk[key], base):
                    links.append({'label': label, 'url': url})
        rows.append(cv_row(talk['id'], talk.get('title') or talk['event'], dates,
                           [' · '.join(filter(None, [talk.get('event') if talk.get('title') else '', talk.get('place')]))],
                           absolute_url(talk.get('url'), base), links))
    lectures = {'title': 'Invited lectures', 'groups': [{'title': '', 'rows': rows}]}
    events = load_yaml(root / '_data/scientific_animation.yaml')
    event_rows = [cv_row(e['id'], e['event'], period(e['years']),
                         [' · '.join(filter(None, [e.get('role'), e.get('place')]))], absolute_url(e.get('url'), base))
                  for e in sorted(events, key=lambda e: max(e['years']), reverse=True)]
    organization = {'title': 'Scientific event organization', 'groups': [{'title': '', 'rows': event_rows}]}
    responsibilities = load_yaml(root / '_data/responsibilities.yaml')
    responsibility_rows = [cv_row(e['id'], e.get('title') or e['organization'], period(e['years'], e.get('ongoing', False)),
                                 [' · '.join(filter(None, [e['role'], e['organization'] if e.get('title') else '']))])
                           for e in sorted(responsibilities, key=lambda e: max(e['years']), reverse=True)]
    reviews = load_yaml(root / '_data/reviews.yaml')
    review_rows = []
    for categories, label in [({'Conference', 'Workshop'}, 'Conferences and workshops'), ({'Journal'}, 'Journals'), ({'Funding agency'}, 'Funding agencies')]:
        venues = {}
        for review in reviews:
            if review['category'] in categories:
                entry = venues.setdefault(review['id'], {'label': review.get('short_name') or review['id'], 'years': set()})
                entry['years'].update(review['years'])
        if venues:
            summary = [entry['label'] + ' (' + ', '.join(map(str, sorted(entry['years']))) + ')'
                       for key, entry in sorted(venues.items())]
            review_rows.append(cv_row(label, label, lines=['; '.join(summary)]))
    service = {'title': 'Academic service and responsibilities', 'groups': [
        {'title': 'Reviewing', 'rows': review_rows}, {'title': 'Responsibilities and committees', 'rows': responsibility_rows}]}
    outreach = load_yaml(root / '_data/dissemination.yaml')
    outreach_rows = [cv_row(e['id'], e.get('title') or e['event'], period(e['years'], e.get('ongoing', False)),
                           [' · '.join(filter(None, [e.get('event') if e.get('title') else '', e.get('place')]))], absolute_url(e.get('url'), base))
                     for e in sorted(outreach, key=lambda e: max(e['years']), reverse=True)]
    return lectures, organization, service, {'title': 'Scientific outreach', 'groups': [{'title': '', 'rows': outreach_rows}]}


def teaching_level(value):
    value = str(value or '').strip().replace('Msc', 'MSc')
    value = {'1st year': 'BSc 3', '2nd year': 'MSc 1'}.get(value, value)
    match = re.fullmatch(r'(BSc|MSc)\s*([123])', value)
    if match and (match[1] == 'BSc' or match[2] in {'1', '2'}):
        return match[1] + ' ' + match[2]
    match = re.fullmatch(r'([LM])([123])', value)
    if match and (match[1] == 'L' or match[2] in {'1', '2'}):
        return ('BSc ' if match[1] == 'L' else 'MSc ') + match[2]
    return ''


def teaching_hours(course, cm_coefficient=None):
    """Keep contact hours and EqTD credit separate; missing components are unknown."""
    def number(value):
        if value is None:
            return None
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise ValueError('Teaching hours must be finite non-negative numbers')
        return float(value)
    raw = course.get('hours')
    contact, eqtd = None, number(course.get('eqTD'))
    if isinstance(raw, dict):
        values = [number(raw.get(kind)) for kind in ['CM', 'TD', 'TP']]
        if all(value is not None for value in values):
            contact = sum(values)
            if cm_coefficient is not None and eqtd is None:
                eqtd = number(cm_coefficient) * values[0] + values[1] + values[2]
    elif course.get('hours_unit') == 'contact':
        contact = number(raw)
    elif course.get('hours_unit') == 'eqtd':
        eqtd = number(raw)
    return contact, eqtd


def annual_teaching_hours(years):
    annual = []
    for year, values in sorted(years.items()):
        totals = {'year': year}
        for kind in ['contact', 'eqtd']:
            totals[kind] = sum(values[kind]) if all(value is not None for value in values[kind]) else None
        annual.append(totals)
    for kind in ['contact', 'eqtd']:
        known = [row[kind] for row in annual if row[kind] is not None]
        if known:
            low, high = min(known), max(known)
            label = f'{low:g}' if low == high else f'{low:g}-{high:g}'
            if kind == 'eqtd':
                label += ' EqTD'
            if len(known) < len(annual):
                label += '*'
            return annual, label
    return annual, ''


def teaching_data(root, base, institution, university=''):
    tracker = load_yaml(root / '_data/teaching_load.yml')
    translations = load_yaml(root / '_data/teaching_load_translations.yml')
    programmes = translations.get('programmes', {})
    experience, duties, covered = {}, {}, set()
    level_order = {'BSc 1': 0, 'BSc 2': 1, 'BSc 3': 2, 'MSc 1': 3, 'MSc 2': 4}
    def add_course(host, name, source_title, year, program, activity, source_id, origin, level='', hours=(None, None)):
        if activity not in {'course', 'project', 'internship', 'work_study'}:
            raise ValueError(f'Unsupported teaching activity: {source_title} / {activity}')
        record = experience.setdefault((host, name, activity, origin), {
            'years': set(), 'programs': set(), 'source_titles': set(), 'levels': set(), 'sources': [], 'hours': {}})
        record['years'].add(year)
        record['source_titles'].add(source_title)
        record['sources'].append(source_id)
        annual = record['hours'].setdefault(year, {'contact': [], 'eqtd': []})
        annual['contact'].append(hours[0]); annual['eqtd'].append(hours[1])
        if program:
            record['programs'].add(program)
        known_level = teaching_level(level) or teaching_level(programmes.get(program, {}).get('level'))
        if known_level:
            record['levels'].add(known_level)
    for year in tracker['years']:
        academic_year = year['year']
        covered.add(academic_year)
        for index, course in enumerate(year['courses']):
            labels = translations.get('courses', {}).get(course['title'], {})
            name = labels.get('en', course['title'])
            component = course.get('component', '')
            host = institution if component == 'Télécom' else translations.get('components', {}).get(component, component)
            if component == 'UFR des Sciences' and university:
                host = university + ' · ' + host
            activity = course.get('activity') or labels.get('activity') or 'course'
            add_course(host, name, course['title'], academic_year, course.get('program', ''), activity,
                       f'tracker:{academic_year}:{index}', 'tracker', course.get('level'), teaching_hours(course, tracker.get('cm_coefficient')))
        for index, duty in enumerate(year.get('institutional_duties', [])):
            raw_context = duty.get('comments', '')
            canonical = translations.get('responsibility_aliases', {}).get(raw_context, raw_context)
            context = translations.get('responsibilities', {}).get(canonical, canonical)
            # Clean only the printed label; distinct identities are not merged by this operation.
            context = re.sub(r'\s+\(\d+\)$', '', context)
            for program, labels in programmes.items():
                if program in context and labels.get('level'):
                    context = context.replace(program, labels['level'])
            host = institution if duty.get('structure') == 'Télécom' else duty.get('structure', '')
            key = (host, duty['function'], canonical)
            record = duties.setdefault(key, {'years': set(), 'label': context, 'sources': []})
            record['years'].add(academic_year)
            record['sources'].append(f'duty:{academic_year}:{index}')
    # The tracker is authoritative for covered years; retain earlier documented teaching.
    for index, course in enumerate(load_yaml(root / '_data/teaching.yml')):
        if course['year'] in covered:
            continue
        labels = translations.get('courses', {}).get(course['title'], {})
        name = labels.get('en', course['title'])
        match = re.search(r'\((L[123]|M[12])\)$', name)
        level = course.get('level') or (match[1] if match else '')
        if match:
            name = name[:match.start()].strip()
        host = translations.get('institutions', {}).get(course['institution'], course['institution'])
        add_course(host, name, course['title'], course['year'], course.get('program', ''),
                   course.get('activity') or labels.get('activity') or 'course',
                   f'legacy:{course.get("id", index)}', 'legacy', level, teaching_hours(course))
    def normalized_title(value):
        return re.sub(r'[^\w]', '', value.casefold())
    materials = []
    for path, course in collection_records(root, 'courses'):
        if not course.get('hidden'):
            materials.append({'id': path.stem, 'title': course['title'],
                'keys': {normalized_title(t) for t in [course['title']] + course.get('teaching_titles', [])},
                'level': teaching_level(course.get('year')), 'institution': course.get('institution', ''),
                'url': absolute_url('/courses/' + path.stem, base)})
    linked_materials, groups = set(), []
    for function in sorted({key[1] for key in duties}, key=lambda f: (f != 'Responsable de bloc', f)):
        for host in sorted({key[0] for key in duties if key[1] == function}):
            role = {'Responsable de bloc': 'Course and block coordination',
                    'Responsable pédagogique': 'Programme responsibilities'}.get(
                        function, translations.get('functions', {}).get(function, function))
            rows = []
            for (duty_host, duty_function, identity), record in sorted(duties.items(), key=lambda pair: (-int(max(pair[1]['years'])[:4]), pair[1]['label'])):
                if duty_host == host and duty_function == function:
                    row = cv_row(host + ':' + function + ':' + identity, record['label'] or role, academic_period(record['years']))
                    row['sources'] = record['sources']
                    rows.append(row)
            groups.append({'part': 'Teaching coordination', 'title': role, 'institution': host,
                           'format': 'responsibilities', 'rows': rows, 'note': ''})
    for part in ['Courses taught', 'Project and internship supervision', 'Earlier teaching experience']:
        selected = {key: record for key, record in experience.items()
                    if (part == 'Earlier teaching experience' and key[3] == 'legacy')
                    or (key[3] == 'tracker' and ((part == 'Courses taught' and key[2] == 'course')
                        or (part == 'Project and internship supervision' and key[2] != 'course')))}
        hosts = sorted({key[0] for key in selected}, key=lambda host: (-max(int(y[:4]) for key, record in selected.items() if key[0] == host for y in record['years']), host))
        for host in hosts:
            rows, pathways = [], set()
            for (entry_host, name, activity, origin), record in sorted(selected.items(), key=lambda pair: pair[0][1].casefold()):
                if entry_host != host:
                    continue
                keys = {normalized_title(t) for t in record['source_titles'] | {name}}
                links = []
                levels = set(record['levels'])
                for material in materials:
                    if activity == 'course' and keys & material['keys']:
                        linked_materials.add(material['id'])
                        if material['url']:
                            links.append({'label': material['title'], 'url': material['url']})
                        if not levels and material['level'] and host.startswith(material['institution']):
                            levels.add(material['level'])
                for program in record['programs']:
                    if pathway := programmes.get(program, {}).get('pathway'):
                        pathways.add(pathway)
                row = cv_row(host + ':' + name + ':' + origin, name, academic_period(record['years']),
                             url=links[0]['url'] if links else '', links=links[1:])
                annual_hours, hours_label = annual_teaching_hours(record['hours'])
                row.update(level=', '.join(sorted(levels, key=level_order.get)), sources=record['sources'],
                           activity=activity, programs=sorted(record['programs']), material_urls=[link['url'] for link in links],
                           annual_hours=annual_hours, hours=hours_label, academic_years=sorted(record['years']))
                rows.append(row)
            if part == 'Earlier teaching experience':
                subjects = [row['title'] + (' (' + row['level'] + ')' if row['level'] else '') for row in rows]
                summary = cv_row('earlier:' + host, host, academic_period([year for row in rows for year in row['academic_years']]), ['; '.join(subjects)])
                summary['sources'] = [source for row in rows for source in row['sources']]
                summary['course_details'] = rows
                groups.append({'part': part, 'title': '', 'format': 'earlier', 'rows': [summary], 'note': ''})
            else:
                groups.append({'part': part, 'title': host, 'format': 'table' if part == 'Courses taught' else 'supervision', 'rows': rows, 'note': ''})
    additional = [{key: value for key, value in m.items() if key != 'keys'} for m in materials if m['id'] not in linked_materials]
    parts = ['Teaching coordination', 'Courses taught', 'Project and internship supervision', 'Earlier teaching experience']
    return {'title': 'Teaching', 'kind': 'teaching', 'groups': groups,
            'parts': [part for part in parts if any(g['part'] == part for g in groups) or (part == 'Courses taught' and additional)],
            'additional_materials': additional}


def teaching_timeline_data(root, data):
    """Public website projection of the CV's teaching groups, without workload totals.

    Timeline annotations link existing appointments to tracker components or legacy
    institution keys. Periods, subjects and responsibilities remain derived data.
    """
    timeline = load_yaml(root / '_data/timeline.yml')
    appointments = {item['id']: item for item in timeline}
    teaching_references = load_yaml(root / '_data/teaching_timeline.yml')['appointments']
    translations = load_yaml(root / '_data/teaching_load_translations.yml')
    tracker = load_yaml(root / '_data/teaching_load.yml')
    legacy = load_yaml(root / '_data/teaching.yml')
    website_base = website_url(root, load_yaml(root / '_config.yml'))
    sources = {}
    for year in tracker['years']:
        for index, course in enumerate(year['courses']):
            sources[f'tracker:{year["year"]}:{index}'] = course.get('component', '')
        for index, duty in enumerate(year.get('institutional_duties', [])):
            sources[f'duty:{year["year"]}:{index}'] = duty.get('structure', '')
    for index, course in enumerate(legacy):
        sources['legacy:' + str(course.get('id', index))] = course['institution']
    teaching = next(section for section in data['document'] if section['kind'] == 'teaching')
    experiences = []
    for item in timeline:
        annotation = teaching_references.get(item['id'])
        if not annotation:
            continue
        components = set(annotation.get('tracker_components', []))
        institutions = annotation.get('legacy_institutions', [])
        selected_sources = components or set(institutions)
        grouped, years, programs = {}, set(), set()
        for group in teaching['groups']:
            rows = group['rows']
            if group['format'] == 'earlier':
                rows = [row for summary in rows for row in summary['course_details']]
            for row in rows:
                if not any(sources.get(source) in selected_sources for source in row['sources']):
                    continue
                if components:
                    label = group['title'] if group['format'] == 'responsibilities' else group['part']
                else:
                    # Preserve institution distinctions within the shared PhD period.
                    label = next(
                        translations.get('institutions', {}).get(sources[source], sources[source])
                        for source in row['sources'] if sources.get(source) in selected_sources)
                url = row.get('url', '')
                if website_base and url.startswith(website_base + '/'):
                    url = url[len(website_base):]
                record = {'id': row['id'], 'title': row['title'], 'period': row['period'],
                          'level': row.get('level', ''), 'url': url}
                target = grouped.setdefault(label, {'title': label,
                    'show_periods': group['format'] == 'responsibilities',
                    'show_levels': group['format'] == 'earlier', 'rows': []})
                target['rows'].append(record)
                years.update(row.get('academic_years', []))
                programs.update(row.get('programs', []))
        if not grouped:
            continue
        appointment = next(entry for entry in data['entries'] if item['id'] in entry['source_ids'])
        if components:
            details = next(detail for detail in item['details'] if detail['label'] == 'Teaching institution')
            title = ' · '.join(details['parts'][:2])
            start, end = appointment['from'], appointment['to']
            period_label = str(start) + ' - ' + ('Present' if end is None else str(end))
        else:
            title = ' · '.join(translations.get('institutions', {}).get(host, host) for host in institutions)
            start = min(int(year[:4]) for year in years)
            end = max(int(year[5:]) for year in years)
            period_label = academic_period(years)
            if start < item['from'] or (isinstance(item.get('to'), int) and end > item['to']):
                raise ValueError(f'Teaching period falls outside the documented appointment: {item["id"]}')
        logos = annotation.get('logos', appointments.get(annotation.get('logo_reference'), item).get('logos', []))
        for logo in logos:
            if not (root / logo['light'].lstrip('/')).is_file():
                raise ValueError(f'Missing teaching timeline logo: {logo["light"]}')
        position = appointment['title']
        if annotation.get('context'):
            position += ' · ' + annotation['context']
        experiences.append({'id': item['id'], 'from': start, 'to': end if end is not None else 'Present',
            'period': period_label, 'title': title, 'position': position,
            'appointment_period': str(appointment['from']) + ' - ' + str(appointment['to'] or 'Present'),
            'logos': logos, 'groups': list(grouped.values()),
            'programmes': list(dict.fromkeys(translations.get('programmes', {}).get(program, {}).get('pathway', '')
                for program in sorted(programs) if translations.get('programmes', {}).get(program, {}).get('pathway')))})
    return {'generated_by': 'scripts/build_cv.py', 'experiences': sorted(experiences, key=lambda entry: entry['from'], reverse=True)}


def publication_groups(papers):
    groups = []
    for category, title in [('journals', 'Peer-reviewed journal articles'),
                            ('conferences', 'International peer-reviewed conference proceedings'),
                            ('preprints', 'Preprints'), ('other', 'Workshops and other scientific communications')]:
        selected = [p for p in papers if p['category'] == category and p['type'] != 'thesis']
        selected.sort(key=lambda p: p['id'], reverse=True)
        selected.sort(key=lambda p: p['year'], reverse=True)
        if selected:
            groups.append({'title': title, 'papers': selected})
    return groups


def publication_summary(papers):
    eligible = [paper for paper in papers if paper['status'] in {'published', 'accepted', 'forthcoming', 'in_press'}
                and paper['category'] != 'preprints' and paper['type'] != 'thesis']
    conferences = [paper for paper in eligible if paper['category'] == 'conferences']
    journals = [paper for paper in eligible if paper['category'] == 'journals']
    ranks = {rank: 0 for rank in ['A*', 'A', 'B', 'Other']}
    for paper in conferences:
        ranks[paper['rank'] if paper['rank'] in ranks else 'Other'] += 1
    quartiles = {rank: 0 for rank in ['Q1', 'Q2', 'Other']}
    for paper in journals:
        quartiles[paper['rank'] if paper['rank'] in quartiles else 'Other'] += 1
    return {'journals': len(journals), 'journal_ranks': quartiles,
            'conferences': len(conferences), 'conference_ranks': ranks}


def short_cv_data(data, as_of=None):
    """A bounded research-focused selection, derived from the same website records."""
    as_of = as_of or date.today()
    roles = {'PI': 0, 'Co-PI': 1, 'Partner': 2}
    grants = [grant for grant in data['grants'] if grant['role'] != 'Partner'
              and (grant['to'] is None or grant['to'] >= as_of.year)]
    featured_order = {grant['id']: index for index, grant in enumerate(data['grants']) if grant['featured']}
    grants.sort(key=lambda grant: (not grant['featured'], featured_order.get(grant['id'], 999),
                                   -grant['from'], roles[grant['role']], grant['id']))
    sections = {section['title']: section for section in data['sections']}
    supervision = []
    for group in sections.get('Research supervision', {}).get('groups', []):
        if group['title'].endswith(' - current') and group['title'].startswith(('PhD', 'Postdoctoral')):
            kind = 'PhD student' if group['title'].startswith('PhD') else 'Postdoctoral researcher'
            for entry in group['rows']:
                supervision.append(dict(entry, title=entry['title'] + ' · ' + kind,
                                        lines=[line for line in entry['lines'] if line.startswith('Co-supervised with ')]))
    activities = sections.get('Academic service', {}).get('groups', [])
    service = []
    for group in activities:
        if group['title'] == 'Scientific event organization':
            service.extend(group['rows'][:2])
        elif group['title'] == 'Responsibilities and committees':
            service.extend(entry for entry in group['rows'] if entry['period'].endswith('Present'))
        elif group['title'] == 'Reviewing':
            for entry in group['rows']:
                service.append(dict(entry, lines=[re.sub(r'\s*\([^)]*\)', '', line) for line in entry['lines']]))
    teaching = sections.get('Teaching', {})
    course_groups = [group for group in teaching.get('groups', []) if group['format'] == 'table']
    years = [year for group in course_groups for entry in group['rows'] for year in entry['academic_years']]
    latest = max(years) if years else None
    teaching_summary = []
    for group in course_groups:
        courses = [entry for entry in group['rows'] if latest in entry['academic_years']]
        if courses:
            teaching_summary.append(cv_row('courses:' + group['title'], group['title'], latest,
                                          ['; '.join(entry['title'] + (' (' + entry['level'] + ')' if entry['level'] else '') for entry in courses)]))
    for group in teaching.get('groups', []):
        if group['format'] == 'responsibilities':
            duties = [entry for entry in group['rows'] if any(source.startswith('duty:' + str(latest) + ':') for source in entry['sources'])]
            if duties:
                teaching_summary.append(cv_row('coordination:' + group['title'], group['title'], latest,
                                              ['; '.join(entry['title'] for entry in duties)]))
    return {
        'career': [dict(entry, lines=entry['lines'][:1]) for entry in data['entries']],
        'grants': grants[:5],
        'publications': [paper for paper in data['publications'] if paper['selected'] and paper['type'] != 'thesis'][:3],
        'supervision': supervision,
        'lectures': [row for group in sections.get('Invited talks and seminars', {}).get('groups', []) for row in group['rows']][:2],
        'service': service,
        'teaching': teaching_summary,
    }


def cv_output(root, key):
    path = root / load_yaml(root / '_data/profile.yml')[key].lstrip('/')
    if not path.resolve().is_relative_to(root.resolve()) or path.suffix != '.pdf':
        raise ValueError(f'{key} must be a PDF path within the website')
    return path


def build_data(root=ROOT):
    config = load_yaml(root / '_config.yml')
    profile = load_yaml(root / '_data/profile.yml')
    timeline = load_yaml(root / '_data/timeline.yml')
    appointments = {item['id']: item for item in timeline}
    if len(appointments) != len(timeline):
        raise ValueError('Timeline IDs must be unique')
    current = appointments[profile['current_appointment']]
    if current.get('to') not in {None, 'Present'}:
        raise ValueError('The current appointment must be ongoing')
    name = config.get('title')
    if not name:
        raise ValueError('The website title must supply the CV name')
    affiliations = []
    for label in ['Teaching institution', 'Laboratory', 'Team']:
        for detail in current.get('details', []):
            if detail['label'] == label:
                affiliations.append(detail['parts'][0] if detail.get('parts') else detail.get('short_name') or detail_text(detail))
    title = current['title'].split(',')[0]
    if profile.get('field'):
        title += ' in ' + profile['field']
    contacts = []
    author = config.get('author', {})
    portrait = None
    if image := author.get('image'):
        image_path = root / image.lstrip('/')
        if image_path.resolve().is_relative_to(root.resolve()) and image_path.is_file():
            portrait = {'path': '/' + image_path.relative_to(root).as_posix(), 'alt': name}
    if author.get('email'):
        contacts.append({'label': author['email'], 'url': 'mailto:' + author['email']})
    if url := website_url(root, config):
        contacts.append({'label': url.removeprefix('https://').removeprefix('http://'), 'url': url})
    if author.get('github'):
        contacts.append({'label': 'GitHub', 'url': 'https://github.com/' + author['github']})
    if author.get('orcid'):
        contacts.append({'label': 'ORCID', 'url': 'https://orcid.org/' + author['orcid'].removeprefix('https://orcid.org/')})
    if scholar := author.get('google_scholar') or author.get('scholar'):
        contacts.append({'label': 'Google Scholar', 'url': scholar if scholar.startswith('https://') else 'https://scholar.google.com/citations?user=' + quote(scholar)})
    if hal := author.get('hal'):
        contacts.append({'label': 'HAL', 'url': hal if hal.startswith('https://') else 'https://cv.hal.science/' + quote(hal)})
    entries = []
    for item in timeline:
        start = item['from']
        end = item.get('to')
        if not isinstance(start, int) or isinstance(start, bool):
            raise ValueError(f"Invalid starting year for {item['id']}")
        if end in {None, 'Present'}:
            end = None
        elif not isinstance(end, int) or isinstance(end, bool) or end < start:
            raise ValueError(f"Invalid ending year for {item['id']}")
        role = item.get('degree') or item['title'].split(',')[0]
        if role == 'Postdoc':
            role = 'Postdoctoral researcher'
        if role == 'B.Sc. & M.Sc.':
            major = next((d['value'] for d in item.get('details', []) if d['label'] == 'Major'), None)
            role = 'BSc & MSc' + (' in ' + major if major else '')
        entries.append({'id': item['id'], 'title': role, 'from': start, 'to': end,
                        'lines': career_lines(item), 'source_ids': [item['id']],
                        'education': bool(item.get('degree') or item['title'].startswith('B.Sc.')), 'links': [],
                        'position_group': item.get('position_group')})
    entries.sort(key=lambda item: (item['from'], item['to'] or 9999), reverse=True)
    grouped = []
    groups = {}
    for item in entries:
        group = item.pop('position_group')
        if group and group in groups:
            combined = groups[group]
            combined['from'] = min(combined['from'], item['from'])
            combined['to'] = None if None in [combined['to'], item['to']] else max(combined['to'], item['to'])
            combined['source_ids'].extend(item['source_ids'])
        else:
            grouped.append(item)
            if group:
                groups[group] = item
    entries = sorted(grouped, key=lambda item: (item['from'], item['to'] or 9999), reverse=True)
    logos = [{'path': logo['light'], 'alt': logo['alt']} for logo in current.get('logos', [])
             if (root / logo['light'].lstrip('/')).is_file()][:3]
    output = cv_output(root, 'cv_pdf')
    if cv_output(root, 'short_cv_pdf').resolve() == output.resolve():
        raise ValueError('The full and short CV must have different PDF paths')
    papers = publication_data(root, config)
    grants = grant_data(root)
    for entry in entries:
        if entry['education']:
            for paper in papers:
                if paper['type'] == 'thesis' and paper['year'] == entry['to']:
                    entry['links'].append({'label': 'Doctoral thesis', 'url': paper['url']})
    research = []
    for path, item in collection_records(root, 'research', title_key='name'):
        if item.get('status') != 'present':
            continue
        slug = re.sub(r'[^a-z0-9]+', '-', path.stem.lower()).strip('-')
        route = item.get('permalink') or config['collections']['research']['permalink']
        route = route.replace(':collection', 'research').replace(':name', slug)
        research.append({'id': path.stem, 'title': item['name'], 'order': item.get('order', 999),
                         'url': absolute_url(route, website_url(root, config))})
    research.sort(key=lambda theme: (theme['order'], theme['title']))
    lectures, events, service, outreach = activity_sections(root, website_url(root, config))
    teaching_institutions = next((d.get('parts', []) for d in current.get('details', []) if d['label'] == 'Teaching institution'), [])
    teaching = teaching_data(root, website_url(root, config), affiliations[0] if affiliations else '',
                                             teaching_institutions[1] if len(teaching_institutions) > 1 else '')
    service['title'] = 'Academic service'
    funding_roles = {grant['responsibility_id'] for grant in grants if grant['responsibility_id']}
    for group in service['groups']:
        group['rows'] = [row for row in group['rows'] if row['id'] not in funding_roles]
    service['groups'].insert(0, {'title': 'Scientific event organization', 'rows': events['groups'][0]['rows']})
    service['groups'].append({'title': 'Scientific outreach', 'rows': outreach['groups'][0]['rows']})
    lectures['title'] = 'Invited talks and seminars'
    supervision = supervision_data(root, papers)
    sections = [supervision, lectures, service, teaching]
    document = [
        {'title': 'Research interests', 'kind': 'text', 'text': profile.get('research_statement', '')},
        {'title': 'Education and professional experience', 'kind': 'timeline', 'entries': entries},
        {'title': 'Research funding and projects', 'kind': 'grants'},
        dict(supervision, kind='rows'), {'title': 'Publications', 'kind': 'publications'},
        dict(lectures, kind='rows'), dict(service, kind='rows'), teaching]
    data = {'name': name, 'professional_title': title, 'affiliations': affiliations,
            'contacts': contacts, 'entries': entries, 'logos': logos, 'portrait': portrait,
            'grants': grants, 'publications': papers,
            'previous_publication_name': profile.get('previous_publication_name', ''),
            'publication_groups': publication_groups(papers), 'publication_summary': publication_summary(papers), 'document': document,
            'research_interests': research,
            'sections': [s for s in sections if any(g['rows'] for g in s['groups'])],
            'full_cv_url': absolute_url(profile['cv_pdf'], website_url(root, config))}
    data['short_cv'] = short_cv_data(data)
    return data, output


def write_if_changed(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_bytes() == data:
        return
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_bytes(data)
    temp.replace(path)


def compiler(root=ROOT):
    toolchain = json.loads((root / 'cv/toolchain.json').read_text())
    version = toolchain['version']
    candidates = [os.getenv('TYPST_BIN'), shutil.which('typst'),
                  str(root / '.cache/cv' / ('typst-' + version))]
    for candidate in filter(None, candidates):
        if Path(candidate).is_file():
            actual = subprocess.check_output([candidate, '--version'], text=True).split()
            if len(actual) >= 2 and actual[1] == version:
                return str(candidate)
            if candidate == os.getenv('TYPST_BIN'):
                raise ValueError(f'TYPST_BIN must point to Typst {version}')
    if platform.system() != 'Linux' or platform.machine() not in {'x86_64', 'amd64'}:
        raise ValueError(f'Install Typst {version} and add it to PATH (or set TYPST_BIN)')
    asset = toolchain['linux_x86_64']
    print(f'Downloading Typst {version} from the official release...', flush=True)
    request = urllib.request.Request(asset['url'], headers={'User-Agent': 'AcademicCVBuilder/1.0'})
    with urllib.request.urlopen(request, timeout=90) as response:
        archive = response.read()
    if hashlib.sha256(archive).hexdigest() != asset['sha256']:
        raise ValueError('Typst release checksum mismatch')
    # Extract only the expected executable, not arbitrary archive members.
    with tarfile.open(fileobj=io.BytesIO(archive), mode='r:xz') as tar:
        binary = tar.extractfile('typst-x86_64-unknown-linux-musl/typst')
        if binary is None:
            raise ValueError('Typst executable is missing from release archive')
        destination = root / '.cache/cv' / ('typst-' + version)
        write_if_changed(destination, binary.read())
    destination.chmod(0o755)
    return str(destination)


def build(root=ROOT, data_only=False, variant='full'):
    if variant not in {'full', 'short'}:
        raise ValueError('CV variant must be full or short')
    data, output = build_data(root)
    if variant == 'short':
        output = cv_output(root, 'short_cv_pdf')
    payload = root / '.cache/cv/data.json'
    write_if_changed(payload, (json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode())
    # Jekyll consumes this derived snapshot directly, including on a fresh checkout.
    # Refresh it whenever shared data is built; it is never a manually curated database.
    write_if_changed(root / '_data/generated_teaching.json',
        (json.dumps(teaching_timeline_data(root, data), ensure_ascii=False, indent=2) + '\n').encode())
    if data_only:
        return payload
    executable = compiler(root)
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix('.tmp.pdf')
    try:
        subprocess.run([executable, 'compile', '--root', str(root), '--ignore-system-fonts',
                        '--font-path', str(root / 'cv/fonts'),
                        '--input', 'data=/' + payload.relative_to(root).as_posix(),
                        str(root / ('cv/short.typ' if variant == 'short' else 'cv/cv.typ')), str(temporary)], check=True)
        result = temporary.read_bytes()
        if not result.startswith(b'%PDF-') or len(result) < 1000:
            raise ValueError('Typst did not produce a valid PDF')
        write_if_changed(output, result)
    finally:
        temporary.unlink(missing_ok=True)
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-only', action='store_true', help='Export shared data without compiling')
    parser.add_argument('--variant', choices=['full', 'short', 'all'], default='all', help='PDF variant (default: all)')
    args = parser.parse_args()
    try:
        for variant in (['full', 'short'] if args.variant == 'all' and not args.data_only else [args.variant if args.variant != 'all' else 'full']):
            print(build(data_only=args.data_only, variant=variant))
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as error:
        raise SystemExit('CV build failed: ' + str(error))
