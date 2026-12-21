#!/usr/bin/env python3
"""Build the About CV from shared website data with a pinned Typst compiler."""
from __future__ import annotations

import argparse
import calendar
from datetime import date
import hashlib
import io
import json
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
            status_label = 'Accepted; forthcoming' if year > as_of.year or status != 'accepted' else 'Accepted'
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
                       'acronym': venue.get('acronym', ''), 'category': category, 'status': status, 'status_label': status_label})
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
      for status, status_label in [('current', 'Current'), ('past', 'Former'), ('upcoming', 'Upcoming'), ('unspecified', 'Status not specified')]:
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
                        if paper['status'] != 'published':
                            outcome += ' (accepted)'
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


def teaching_data(root, base, institution, university=''):
    tracker = load_yaml(root / '_data/teaching_load.yml')
    translations = load_yaml(root / '_data/teaching_load_translations.yml')
    experience = {}
    duties = {}
    covered = set()
    for year in tracker['years']:
        academic_year = year['year']
        covered.add(academic_year)
        for course in year['courses']:
            name = translations.get('courses', {}).get(course['title'], {}).get('en', course['title'])
            component = course.get('component', '')
            host = institution if component == 'Télécom' else translations.get('components', {}).get(component, component)
            if component == 'UFR des Sciences' and university:
                host = university + ' · ' + host
            record = experience.setdefault((host, name), {'years': set(), 'programs': set(), 'source_titles': set()})
            record['years'].add(academic_year)
            record['source_titles'].add(course['title'])
            if course.get('program'):
                record['programs'].add(course['program'])
        for duty in year.get('institutional_duties', []):
            function = translations.get('functions', {}).get(duty['function'], duty['function'])
            context = translations.get('responsibilities', {}).get(duty.get('comments'), duty.get('comments', ''))
            host = institution if duty.get('structure') == 'Télécom' else duty.get('structure', '')
            duties.setdefault((function, context, host), set()).add(academic_year)
    # The tracker is authoritative for covered years; retain earlier documented teaching.
    for course in load_yaml(root / '_data/teaching.yml'):
        if course['year'] in covered:
            continue
        name = translations.get('courses', {}).get(course['title'], {}).get('en', course['title'])
        host = translations.get('institutions', {}).get(course['institution'], course['institution'])
        record = experience.setdefault((host, name), {'years': set(), 'programs': set(), 'source_titles': set()})
        record['years'].add(course['year'])
        record['source_titles'].add(course['title'])
    def normalized_title(value):
        return re.sub(r'[^\w]', '', value.casefold())
    materials = []
    for path, course in collection_records(root, 'courses'):
        if course.get('hidden'):
            continue
        materials.append({'id': path.stem, 'title': course['title'],
                          'keys': {normalized_title(t) for t in [course['title']] + course.get('teaching_titles', [])},
                          'level': str(course.get('year') or '').replace('2nd year', 'MSc 1').replace('1st year', 'BSc 3').replace('Msc', 'MSc'),
                          'institution': course.get('institution', ''), 'program': course.get('program', ''),
                          'url': absolute_url('/courses/' + path.stem, base)})
    linked_materials = set()
    groups = []
    for host in sorted({key[0] for key in experience}, key=lambda host: (-max(int(y[:4]) for key, value in experience.items() if key[0] == host for y in value['years']), host)):
        rows = []
        for (institution_name, name), record in sorted(experience.items()):
            if institution_name != host:
                continue
            name = re.sub(r'\bL([123])\b', r'BSc \1', name)
            name = re.sub(r'\bM([12])\b', r'MSc \1', name)
            links = []
            keys = {normalized_title(t) for t in record['source_titles'] | {name}}
            for material in materials:
                if keys & material['keys']:
                    linked_materials.add(material['id'])
                    if material['url']:
                        links.append({'label': 'Course materials' + (' (' + material['level'] + ')' if material['level'] else ''), 'url': material['url']})
            rows.append(cv_row(host + ':' + name, name, academic_period(record['years']), [', '.join(sorted(record['programs']))], links=links))
        groups.append({'title': host, 'rows': rows})
    # A new authored course without tracker history remains visible, without inventing dates.
    for material in materials:
        if material['id'] not in linked_materials:
            group = next((g for g in groups if g['title'] == material['institution']), None)
            if group is None:
                group = {'title': material['institution'], 'rows': []}
                groups.append(group)
            group['rows'].append(cv_row(material['id'], material['title'], material['level'],
                                       [' · '.join(filter(None, ['Course materials', material['program']]))], material['url']))
    duty_hosts = {host for function, context, host in duties}
    duty_rows = [cv_row(function + ':' + context, function + (': ' + context if context else ''), academic_period(years),
                        [] if len(duty_hosts) == 1 else [host])
                 for (function, context, host), years in sorted(duties.items(), key=lambda pair: (-int(max(pair[1])[:4]), pair[0]))]
    duty_heading = 'Teaching coordination' + (' · ' + next(iter(duty_hosts)) if len(duty_hosts) == 1 else '')
    return {'title': 'Teaching', 'groups': groups}, {'title': duty_heading, 'rows': duty_rows}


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
            role = 'Postdoctoral Researcher'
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
    output = root / profile['cv_pdf'].lstrip('/')
    if not output.resolve().is_relative_to(root.resolve()) or output.suffix != '.pdf':
        raise ValueError('cv_pdf must be a PDF path within the website')
    papers = publication_data(root, config)
    grants = grant_data(root)
    for entry in entries:
        if entry['education']:
            for paper in papers:
                if paper['type'] == 'thesis' and paper['year'] == entry['to']:
                    entry['links'].append({'label': 'Doctoral thesis', 'url': paper['url']})
    research = [item for path, item in collection_records(root, 'research', title_key='name') if item.get('status') == 'present']
    lectures, events, service, outreach = activity_sections(root, website_url(root, config))
    teaching_institutions = next((d.get('parts', []) for d in current.get('details', []) if d['label'] == 'Teaching institution'), [])
    teaching, teaching_duties = teaching_data(root, website_url(root, config), affiliations[0] if affiliations else '',
                                             teaching_institutions[1] if len(teaching_institutions) > 1 else '')
    if teaching_duties['rows']:
        teaching['groups'].insert(0, teaching_duties)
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
        {'title': 'Education and professional experience', 'kind': 'timeline', 'entries': entries},
        {'title': 'Research interests', 'kind': 'text', 'text': profile.get('research_statement', '')},
        {'title': 'Research funding and projects', 'kind': 'grants'},
        dict(supervision, kind='rows'), {'title': 'Publications', 'kind': 'publications'},
        dict(lectures, kind='rows'), dict(service, kind='rows'), dict(teaching, kind='rows')]
    return {'name': name, 'professional_title': title, 'affiliations': affiliations,
            'contacts': contacts, 'entries': entries, 'logos': logos,
            'grants': grants, 'publications': papers,
            'previous_publication_name': profile.get('previous_publication_name', ''),
            'publication_groups': publication_groups(papers), 'document': document,
            'research_interests': [r['name'] for r in sorted(research, key=lambda r: r.get('order', 999))],
            'sections': [s for s in sections if any(g['rows'] for g in s['groups'])]}, output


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


def build(root=ROOT, data_only=False):
    data, output = build_data(root)
    payload = root / '.cache/cv/data.json'
    write_if_changed(payload, (json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode())
    if data_only:
        return payload
    executable = compiler(root)
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix('.tmp.pdf')
    try:
        subprocess.run([executable, 'compile', '--root', str(root), '--ignore-system-fonts',
                        '--font-path', str(root / 'cv/fonts'),
                        '--input', 'data=/' + payload.relative_to(root).as_posix(),
                        str(root / 'cv/cv.typ'), str(temporary)], check=True)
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
    args = parser.parse_args()
    try:
        print(build(data_only=args.data_only))
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as error:
        raise SystemExit('CV build failed: ' + str(error))
