#!/usr/bin/env python3
"""Build the About CV from shared website data with a pinned Typst compiler."""
from __future__ import annotations

import argparse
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


def collection_records(root, name):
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
        if not isinstance(item, dict) or not isinstance(item.get('title'), str) or not item['title'].strip():
            raise ValueError(f'Missing {name} title: {path.name}')
        yield path, item


def grant_data(root):
    grants = []
    roles = {'PI': 0, 'Co-PI': 1, 'Partner': 2}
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
        grants.append({
            'id': path.stem, 'title': item['title'], 'role': item['role'],
            'from': start, 'to': end,
            'subtitle': item.get('subtitle') or '', 'funder': item.get('funder') or '',
            'amount': str(item['amount']) if item.get('amount') is not None else '',
        })
    return sorted(grants, key=lambda g: (roles[g['role']], -g['from'], g['title'].casefold(), g['id']))


def publication_data(root, config):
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
        doi = item.get('doi') or source.get('doi')
        url = ''
        if (root / 'download' / (path.stem + '.pdf')).is_file() and item.get('nopdf') is not True and base:
            url = base.rstrip('/') + '/download/' + quote(path.stem) + '.pdf'
        url = url or item.get('pdf_url') or item.get('hal') or item.get('arxiv') or source.get('hal')
        url = url or ('https://doi.org/' + re.sub(r'^https?://(?:dx\.)?doi.org/', '', doi) if doi else '')
        url = url or source.get('official_url') or ''
        if not url and base:
            slug = re.sub(r'[^a-z0-9]+', '-', path.stem.lower()).strip('-')
            route = item.get('permalink') or config['collections']['publications']['permalink']
            route = route.replace(':collection', 'publications').replace(':name', slug)
            url = base.rstrip('/') + '/' + route.lstrip('/')
        papers.append({'id': path.stem, 'title': item['title'], 'year': year, 'type': kind,
                       'venue': venue_name, 'rank': rank, 'rank_url': ranking.get('url', '') if valid_rank else '',
                       'tier': tier, 'authors': authors, 'url': url})
    # Liquid's year sort followed by reverse also reverses filename ties.
    papers.sort(key=lambda paper: paper['id'], reverse=True)
    return sorted(papers, key=lambda paper: (-paper['year'], paper['tier']))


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
    return {'name': name, 'professional_title': title, 'affiliations': affiliations,
            'contacts': contacts, 'entries': entries, 'logos': logos,
            'grants': grant_data(root), 'publications': publication_data(root, config)}, output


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
