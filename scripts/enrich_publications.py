#!/usr/bin/env python3
"""Retrieve publisher BibTeX, HAL preprint BibTeX and OpenAlex citation counts.

Install scripts/requirements/publication-enrichment.txt. No Jekyll plugin or
visitor-side API is used. See docs/publication-enrichment.md for maintenance.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
from difflib import SequenceMatcher
import hashlib
import html
import json
import logging
import os
from pathlib import Path
import re
import time
import unicodedata
from urllib.parse import quote, urlencode, urljoin, urlsplit

import bibtexparser
from bibtexparser.customization import convert_to_unicode
from bs4 import BeautifulSoup
import requests
import yaml

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / '_data/publication_enrichment.yml'
SOURCES = ROOT / '_data/publication_sources.yml'
OFFICIAL_HOSTS = {
    'proceedings.mlr.press', 'proceedings.neurips.cc', 'papers.nips.cc',
    'openreview.net', 'api.openreview.net', 'api2.openreview.net',
    'link.springer.com', 'citation-needed.springer.com',
    'ieeexplore.ieee.org', 'dl.acm.org', 'api.crossref.org', 'api.datacite.org',
    'data.crosscite.org', 'doi.org', 'www.gretsi.fr', 'gretsi.fr',
}
BLOCKED_BIB_HOSTS = ('hal.science', 'archives-ouvertes.fr', 'arxiv.org')
HAL_API_HOSTS = {'api.hal.science', 'api.archives-ouvertes.fr'}
VENUE_ALIASES = {
    'icml': ['international conference on machine learning', 'machine learning research', 'proceedings.mlr.press'],
    'neurips': ['neural information processing', 'neurips', 'nips.cc'],
    'ecml-pkdd': ['machine learning and knowledge discovery', 'ecml', 'pkdd'],
    'gsi': ['geometric science of information', 'gsi'],
    'tsp': ['transactions on signal processing'], 'jbhi': ['biomedical and health informatics'],
    'icip': ['image processing', 'icip'], 'icassp': ['acoustics speech and signal processing', 'icassp'],
    'icpr': ['pattern recognition', 'icpr'], 'ivmsp': ['multidimensional signal processing', 'ivmsp'],
    'eusipco': ['european signal processing', 'eusipco'], 'embc': ['engineering in medicine', 'embc'],
    'tmlr': ['transactions on machine learning research'], 'gretsi': ['gretsi'],
    'cap': ['apprentissage', 'cap2021', 'cap2024'], 'diffsys': ['diffsys'], 'axiom': ['axiom'],
    'iclr': ['international conference on learning representations', 'iclr'],
    'icml-nonconvex': ['modern trends in nonconvex'], 'colt-uncertainty': ['predictions and uncertainty'],
    'ercoftac-mlfd': ['ercoftac'], 'fmia': ['fmia'], 'optique-bfc': ['optique bfc'],
}
logging.getLogger('bibtexparser').setLevel(logging.ERROR)


def load_yaml(path, default=None):
    return yaml.safe_load(path.read_text()) if path.exists() else default


def atomic_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_text() == text:
        return
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(text)
    temp.replace(path)


def plain(value):
    value = re.sub(r'</?(?:inf|sup|sub)>', '', html.unescape(str(value or '')))
    try:
        value = convert_to_unicode({'title': value})['title']
    except (ValueError, KeyError):
        pass
    return value.replace('\\backslash', '').replace('\\ell', 'l').replace('ell ', 'l ')


def norm(value):
    return re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFKD', plain(value)).encode('ascii', 'ignore').decode().lower())


def similarity(left, right):
    return SequenceMatcher(None, norm(left), norm(right)).ratio()


def split_authors(value):
    return re.split(r',\s*(?:and\s+)?|\s+and\s+', value or '')


def surname(value):
    value = plain(value).replace('{', '').replace('}', '').strip()
    if ',' in value:
        last = value.split(',')[0]
    else:
        tokens = value.split()
        last = ' '.join(tokens[-2:]) if len(tokens) > 1 and tokens[-2].lower() in {'de', 'van', 'von', 'el'} else (tokens[-1] if tokens else '')
    last = norm(last)
    return 'self' if last in {'frecon', 'patracone', 'frecondeloire', 'freconpatracone'} else last


def author_check(local, remote):
    left, right = [surname(n) for n in local], [surname(n) for n in remote]
    return Counter(left) == Counter(right), left == right


def doi(value):
    value = re.sub(r'^https?://(?:dx\.)?doi\.org/', '', str(value or '').strip(), flags=re.I)
    return value.lower() if re.match(r'^10\.\d{4,9}/\S+$', value) else None


def parse_bib(text):
    # A parser may find an embedded @entry in HTML/JSON; those responses are not
    # BibTeX files. Publisher HTML is extracted explicitly by publisher_bib().
    prefix = re.sub(r'(?m)^\s*%[^\n]*', '', text.lstrip('\ufeff')).lstrip()
    if not prefix.startswith('@'):
        return None
    try:
        entries = bibtexparser.loads(text.lstrip('\ufeff')).entries
    except Exception:
        return None
    if len(entries) != 1:
        return None
    return {k.lower(): v for k, v in entries[0].items()}


def inventory():
    venues = load_yaml(ROOT / '_data/venues.yml', {})
    papers = []
    for path in sorted((ROOT / '_publications').glob('*.md')):
        p = yaml.safe_load(path.read_text().split('---', 2)[1])
        p['id'] = path.stem
        p['type'] = p.get('type') or venues.get(p.get('publication', ''), {}).get('type', 'unpublished')
        p['venue'] = venues.get(p.get('publication', ''), {}).get('name', p.get('publication', ''))
        papers.append(p)
    return papers


def bib_issues(paper, entry, rules):
    if not entry:
        return ['invalid BibTeX']
    issues = []
    if not entry.get('title') or max(similarity(entry.get('title'), title) for title in [paper['title']] + rules.get('title_aliases', [])) < .91:
        issues.append('title differs')
    compatible, ordered = author_check(split_authors(paper['authors']), re.split(r'\s+and\s+', entry.get('author', '')))
    if not compatible:
        issues.append('authors differ')
    if not entry.get('year') or not str(entry['year']).isdigit():
        issues.append('missing year')
    elif abs(int(entry['year']) - int(paper['year'])) > 1:
        issues.append('year differs')
    if entry.get('entrytype') in {'unpublished', 'misc'} and paper['type'] not in {'preprint', 'unpublished'}:
        issues.append('preprint entry for a published record')
    if paper['type'] in {'conference', 'workshop'} and entry.get('entrytype') == 'proceedings':
        issues.append('whole-proceedings entry for an individual paper')
    if paper['type'] in {'conference', 'workshop', 'journal'} and not (entry.get('booktitle') or entry.get('journal')):
        issues.append('missing venue')
    return issues


class FetchError(Exception):
    pass


class Client:
    def __init__(self, cache, offline=False, refresh=False):
        self.cache, self.offline, self.refresh = cache, offline, refresh
        self.session = requests.Session()
        self.session.headers['User-Agent'] = 'AcademicPublicationEnrichment/1.0'
        self.last_request = {}
        self.fetched_at = None

    def get(self, url, *, params=None, accept=None, bib=False, allow_hal=False, redirects=0):
        if redirects > 5:
            raise FetchError('too many metadata redirects')
        params = dict(params or {})
        complete = url + ('?' + urlencode(params) if params else '')
        host = urlsplit(url).hostname or ''
        if bib and not (allow_hal and host in HAL_API_HOSTS):
            if any(host == h or host.endswith('.' + h) for h in BLOCKED_BIB_HOSTS) or host not in OFFICIAL_HOSTS:
                raise FetchError('BibTeX source is not an allowed official publisher/DOI service')
        key = hashlib.sha256((complete + '\n' + str(accept)).encode()).hexdigest()
        path = self.cache / (key + '.json')
        cached = json.loads(path.read_text()) if path.exists() else None
        if cached and (self.offline or (not self.refresh and cached['fetched_at'][:10] == datetime.now(timezone.utc).date().isoformat())):
            if cached.get('status', 200) != 200:
                raise FetchError(f"{host}: HTTP {cached['status']}")
            self.fetched_at = cached['fetched_at']
            return cached['text']
        if self.offline:
            raise FetchError('not available in local HTTP cache')
        delay = 1.1 - (time.monotonic() - self.last_request.get(host, 0))
        if delay > 0:
            time.sleep(delay)
        headers = {'Accept': accept} if accept else {}
        # Never put credentials in URLs, cache keys, data files, logs or browser code.
        if host == 'api.openalex.org' and os.getenv('OPENALEX_API_KEY'):
            headers['Authorization'] = 'Bearer ' + os.environ['OPENALEX_API_KEY']
        try:
            for attempt in range(3):
                self.last_request[host] = time.monotonic()
                response = self.session.get(url, params=params, headers=headers, timeout=25, allow_redirects=False)
                if response.status_code in {301, 302, 303, 307, 308}:
                    redirected = urljoin(response.url, response.headers['Location'])
                    # Re-check every BibTeX redirect; never leak API authorization to another origin.
                    return self.get(redirected, accept=accept, bib=bib, allow_hal=allow_hal, redirects=redirects + 1)
                if response.status_code != 429 or attempt == 2:
                    break
                retry_after = response.headers.get('Retry-After', '5')
                wait = int(retry_after) if retry_after.isdigit() else 5
                if wait > 15:
                    break
                time.sleep(max(wait, 2 ** (attempt + 1)))
            if response.status_code != 200:
                atomic_text(path, json.dumps({'url': complete, 'accept': accept, 'status': response.status_code, 'fetched_at': datetime.now(timezone.utc).isoformat(), 'text': ''}))
                raise FetchError(f'{host}: HTTP {response.status_code}')
        except requests.RequestException:
            raise FetchError(f'{host}: network request failed') from None
        if len(response.content) > 8_000_000:
            raise FetchError('metadata response exceeds expected size')
        if 'charset' not in response.headers.get('Content-Type', ''):
            response.encoding = 'utf-8'
        text = response.text
        self.fetched_at = datetime.now(timezone.utc).isoformat()
        atomic_text(path, json.dumps({'url': complete, 'accept': accept, 'fetched_at': self.fetched_at, 'text': text}, ensure_ascii=False))
        return text

    def json(self, url, **kwargs):
        try:
            return json.loads(self.get(url, **kwargs))
        except json.JSONDecodeError:
            raise FetchError('invalid JSON metadata response') from None


def retrieval_date(client):
    # Offline replays must retain the HTTP retrieval date, not appear freshly fetched.
    return (getattr(client, 'fetched_at', None) or datetime.now(timezone.utc).isoformat())[:10]


def official_record(client, paper, rules):
    """Use an official DOI deposit, or cautiously discover one by title + all authors."""
    identifier = doi(rules.get('doi') or paper.get('doi'))
    if not identifier:
        for extension in ['.bib', '.txt']:
            path = ROOT / 'download' / (paper['id'] + extension)
            if path.exists():
                entry = parse_bib(path.read_text(encoding='utf-8-sig'))
                identifier = doi((entry or {}).get('doi'))
                if identifier:
                    break
    if identifier:
        record = client.json('https://api.crossref.org/works/' + quote(identifier, safe='/'))['message']
        return record
    if paper['type'] in {'preprint', 'thesis', 'unpublished'}:
        return None
    candidates = client.json('https://api.crossref.org/works', params={'query.title': paper['title'], 'rows': 3}).get('message', {}).get('items', [])
    matches = []
    for record in candidates:
        title = ' '.join(record.get('title', []))
        remote = [a.get('family', '') for a in record.get('author', [])]
        if max(similarity(title, t) for t in [paper['title']] + rules.get('title_aliases', [])) >= .91 and author_check(split_authors(paper['authors']), remote)[0] and record.get('type') not in {'posted-content', 'peer-review'}:
            matches.append(record)
    return matches[0] if len(matches) == 1 else None


def publisher_bib(client, url):
    text = client.get(url, bib=True)
    if parse_bib(text):
        return text, url
    soup = BeautifulSoup(text, 'html.parser')
    for code in soup.select('pre, code, textarea'):
        value = code.get_text()
        if parse_bib(value):
            return value, url
    for a in soup.find_all('a', href=True):
        if a.get_text(strip=True).lower() in {'bibtex', 'bib'} or a['href'].endswith('.bib'):
            target = urljoin(url, a['href'])
            value = client.get(target, bib=True)
            if parse_bib(value):
                return value, target
    raise FetchError('official page has no exportable BibTeX entry')


def openreview_bib(client, note_id):
    record = client.json('https://api2.openreview.net/notes', params={'id': note_id}, bib=True)
    notes = record.get('notes', [])
    if not notes:
        raise FetchError('OpenReview note not found')
    content = notes[0].get('content', {})
    value = content.get('_bibtex', '')
    if isinstance(value, dict):
        value = value.get('value', '')
    if not parse_bib(value):
        raise FetchError('official OpenReview note has no BibTeX export')
    return value, 'https://openreview.net/forum?id=' + note_id


def verify_bib_record(paper, entry, record, rules):
    issues = bib_issues(paper, entry, rules)
    if issues:
        return issues
    if record:
        deposited = { 'title': ' '.join(record.get('title', [])), 'authors': [a.get('family', '') for a in record.get('author', [])] }
        if similarity(entry['title'], deposited['title']) < .95:
            issues.append('title does not agree with official DOI deposit')
        compatible, ordered = author_check(re.split(r'\s+and\s+', entry['author']), deposited['authors'])
        if not compatible:
            issues.append('authors do not agree with official DOI deposit')
        elif not ordered:
            issues.append('author order differs from official DOI deposit')
        venue = entry.get('journal') or entry.get('booktitle') or ''
        containers = record.get('container-title', [])
        if containers and not any(norm(venue) in norm(c) or norm(c) in norm(venue) or similarity(venue, c) >= .65 for c in containers):
            issues.append('venue differs from official DOI deposit')
        if doi(entry.get('doi')) and doi(entry['doi']) != doi(record.get('DOI')):
            issues.append('DOI differs from official deposit')
        expected_pages = rules.get('verified_pages') or record.get('page')
        if entry.get('pages') and expected_pages and re.sub(r'[^a-z0-9]', '', entry['pages'].lower()) != re.sub(r'[^a-z0-9]', '', expected_pages.lower()):
            issues.append('pages differ from official deposit')
        official_years = {date['date-parts'][0][0] for key in ['published', 'published-print', 'published-online', 'issued'] if (date := record.get(key)) and date.get('date-parts')}
        if official_years and int(entry['year']) not in official_years:
            issues.append('year differs from official deposit')
    return issues


def hal_bibtex(client, paper, rules):
    """Export HAL BibTeX for preprints or an explicitly verified published record."""
    if paper['type'] != 'preprint' and not rules.get('hal_bibtex'):
        raise FetchError('HAL BibTeX is only enabled for preprints or explicitly verified records')
    endpoint = 'https://api.hal.science/search/'
    hal_url = rules.get('hal') or paper.get('hal')
    if hal_url:
        parsed = urlsplit(hal_url)
        if not (parsed.hostname == 'hal.science' or (parsed.hostname or '').endswith('.hal.science')):
            raise FetchError('invalid HAL record URL')
        match = re.fullmatch(r'/(hal-\d+)(?:v\d+)?/?', parsed.path)
        if not match:
            raise FetchError('invalid HAL record identifier')
        query = 'halId_s:' + match[1]
    else:
        query = 'title_t:' + json.dumps(paper['title'], ensure_ascii=False)
    data = client.json(endpoint, params={'q': query, 'wt': 'json', 'rows': 5,
        'fl': 'halId_s,title_s,authFullName_s,producedDateY_i,uri_s,doiId_s,conferenceTitle_s,journalTitle_s'}, bib=True, allow_hal=True)
    matches = [doc for doc in data.get('response', {}).get('docs', [])
        if max(similarity(title, paper['title']) for title in doc.get('title_s', [''])) >= .95
        and author_check(split_authors(paper['authors']), doc.get('authFullName_s', []))[0]
        and abs(int(doc.get('producedDateY_i') or 0) - int(paper['year'])) <= 1]
    if len(matches) != 1:
        raise FetchError('No unique HAL preprint matched the title, authors and year')
    doc = matches[0]
    if paper['type'] != 'preprint':
        venue = doc.get('conferenceTitle_s') or doc.get('journalTitle_s') or ''
        if not any(norm(alias) in norm(venue) for alias in VENUE_ALIASES.get(paper.get('publication'), [paper['venue']])):
            raise FetchError('HAL venue does not match this publication')
    if not re.fullmatch(r'hal-\d+', doc.get('halId_s', '')):
        raise FetchError('invalid HAL identifier in response')
    text = client.get(endpoint, params={'q': 'halId_s:' + doc['halId_s'], 'wt': 'bibtex', 'rows': 1}, bib=True, allow_hal=True)
    entry = parse_bib(text)
    issues = bib_issues(paper, entry, rules)
    if not issues:
        if not author_check(re.split(r'\s+and\s+', entry['author']), doc['authFullName_s'])[1]:
            issues.append('BibTeX author order differs from HAL record')
        if int(entry['year']) != doc['producedDateY_i']:
            issues.append('BibTeX year differs from HAL record')
        if max(similarity(entry['title'], title) for title in doc['title_s']) < .95:
            issues.append('BibTeX title differs from HAL record')
        if doi(entry.get('doi')) != doi(doc.get('doiId_s')):
            issues.append('BibTeX DOI differs from HAL record')
        if paper['type'] != 'preprint':
            exported_venue = entry.get('booktitle') or entry.get('journal') or ''
            if not (norm(venue) in norm(exported_venue) or norm(exported_venue) in norm(venue) or similarity(venue, exported_venue) >= .65):
                issues.append('BibTeX venue differs from HAL record')
    if issues:
        raise FetchError('; '.join(issues))
    return text, endpoint + '?' + urlencode({'q': 'halId_s:' + doc['halId_s'], 'wt': 'bibtex', 'rows': 1})


def get_bibtex(client, paper, rules, record, old):
    previous = []
    for extension in ['.bib', '.txt']:
        path = ROOT / 'download' / (paper['id'] + extension)
        if not path.exists():
            continue
        text = path.read_text(encoding='utf-8-sig')
        entry = parse_bib(text)
        issues = verify_bib_record(paper, entry, record, rules)
        if not issues:
            result = {'status': 'preserved', 'path': '/' + path.relative_to(ROOT).as_posix(), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'verified_against': record.get('URL') if record else rules.get('official_url'), 'verification': 'official_record' if record else 'existing_metadata'}
            if old.get('path') == result['path'] and old.get('status') in {'retrieved', 'preserved', 'curated'} and old.get('sha256') == result['sha256']:
                result = old
            return result, None
        previous.append({'path': '/' + path.relative_to(ROOT).as_posix(), 'issues': issues})
    if paper['type'] in {'unpublished', 'thesis'}:
        return {'status': 'skipped', 'reason': 'No new BibTeX is retrieved for unpublished or thesis records.', 'existing_issues': previous}, None
    errors = []
    attempts = []
    is_preprint = paper['type'] == 'preprint'
    if is_preprint:
        attempts.append(lambda: hal_bibtex(client, paper, rules))
    if not is_preprint and rules.get('bibtex_url'):
        attempts.append(lambda: publisher_bib(client, rules['bibtex_url']))
    if not is_preprint and rules.get('official_url') and 'openreview.net/' not in rules['official_url']:
        attempts.append(lambda: publisher_bib(client, rules['official_url']))
    if not is_preprint and rules.get('openreview_id'):
        attempts.append(lambda: openreview_bib(client, rules['openreview_id']))
    if not is_preprint and rules.get('hal_bibtex'):
        attempts.append(lambda: hal_bibtex(client, paper, rules))
    identifier = doi((record or {}).get('DOI') or rules.get('doi') or paper.get('doi'))
    if identifier and not is_preprint:
        if identifier.startswith('10.1007/'):
            attempts.append(lambda: (client.get('https://citation-needed.springer.com/v2/references/' + quote(identifier, safe='/'), params={'format': 'bibtex', 'flavour': 'citation'}, bib=True), 'https://link.springer.com/' + ('chapter/' if paper['type'] != 'journal' else 'article/') + identifier))
        attempts.append(lambda: (client.get('https://api.crossref.org/works/' + quote(identifier, safe='/') + '/transform/application/x-bibtex', accept='application/x-bibtex', bib=True), 'https://api.crossref.org/works/' + identifier))
        attempts.append(lambda: (client.get('https://data.crosscite.org/application/x-bibtex/' + quote(identifier, safe='/'), bib=True), 'https://doi.org/' + identifier))
    for attempt in attempts:
        try:
            text, source = attempt()
            entry = parse_bib(text)
            issues = verify_bib_record(paper, entry, None if is_preprint else record, rules)
            if issues:
                errors.extend(issues)
                continue
            path = ROOT / 'download' / (paper['id'] + '.bib')
            if path.exists():
                # Invalid existing files are reported for manual repair, never overwritten.
                return {'status': 'needs_review', 'reason': 'Existing .bib file needs manual verification; it was not overwritten.', 'existing_issues': previous}, None
            text = text.strip() + '\n'
            # Crossref can escape the publisher's subscript markup in BibTeX titles.
            # Convert representation only; never supply missing bibliographic fields.
            clean_title = html.unescape(entry['title'])
            clean_title = re.sub(r'<(?:inf|sub)>(.*?)</(?:inf|sub)>', lambda m: '$_{' + m[1] + '}$', clean_title)
            clean_title = re.sub(r'<sup>(.*?)</sup>', lambda m: '$^{' + m[1] + '}$', clean_title)
            if clean_title != entry['title']:
                text = text.replace(entry['title'], clean_title, 1)
                entry = parse_bib(text)
            _, ordered = author_check(split_authors(paper['authors']), re.split(r'\s+and\s+', entry['author']))
            result = {'status': 'retrieved', 'path': '/' + path.relative_to(ROOT).as_posix(), 'source': source, 'retrieved_at': retrieval_date(client), 'sha256': hashlib.sha256(text.encode()).hexdigest(), 'verified_fields': {k: entry[k] for k in ['title', 'author', 'year', 'booktitle', 'journal', 'doi', 'pages'] if entry.get(k)}, 'existing_issues': previous}
            if is_preprint:
                result['source_kind'] = 'hal_preprint'
                if int(entry['year']) != int(paper['year']):
                    result['record_note'] = f"HAL export year {entry['year']} is preserved; curated page year {paper['year']} is unchanged."
            elif urlsplit(source).hostname in HAL_API_HOSTS:
                result['source_kind'] = 'hal_record'
            if not ordered:
                result['metadata_note'] = 'The official author order differs from curated page metadata; the official order is preserved in BibTeX.'
            if rules.get('record_note'):
                result['record_note'] = rules['record_note']
            return result, text
        except FetchError as error:
            errors.append(str(error))
    reason = 'No validated HAL preprint BibTeX export found.' if is_preprint else 'No validated official BibTeX export found.'
    return {'status': 'not_found', 'reason': reason, 'existing_issues': previous, 'details': sorted(set(errors))}, None


def curated_bibtex(paper, rules, missing):
    """Format known, author-curated metadata when no matching export is available."""
    path = ROOT / 'download' / (paper['id'] + '.bib')
    if path.exists():
        return missing, None
    entry_type = {'journal': 'article', 'conference': 'inproceedings', 'workshop': 'inproceedings',
                  'preprint': 'unpublished', 'unpublished': 'unpublished', 'thesis': 'phdthesis'}.get(paper['type'], 'misc')
    fields = {'ENTRYTYPE': entry_type, 'ID': paper['id'], 'title': '{' + paper['title'] + '}',
              'author': ' and '.join(split_authors(paper['authors'])), 'year': str(paper['year'])}
    if paper['type'] in {'conference', 'workshop', 'journal'}:
        fields['journal' if paper['type'] == 'journal' else 'booktitle'] = paper['venue']
    elif paper['type'] in {'preprint', 'unpublished'}:
        fields['note'] = 'Preprint'
    # Explicit reviewed corrections may use original author materials, never guesses.
    fields.update(rules.get('bibtex_fields', {}))
    entry = {k.lower(): v for k, v in fields.items()}
    issues = bib_issues(paper, entry, rules)
    if issues:
        raise FetchError('Cannot format curated BibTeX: ' + '; '.join(issues))
    database = bibtexparser.bibdatabase.BibDatabase()
    database.entries = [fields]
    text = '% Formatted from author-curated metadata; not a publisher BibTeX export.\n' + bibtexparser.dumps(database)
    result = {'status': 'curated', 'path': '/' + path.relative_to(ROOT).as_posix(),
              'source_kind': 'curated_metadata', 'source': rules.get('metadata_source') or '_publications/' + paper['id'] + '.md',
              'sha256': hashlib.sha256(text.encode()).hexdigest(),
              'verified_fields': {k: v for k, v in fields.items() if k not in {'ID', 'ENTRYTYPE'}},
              'record_note': 'Formatted from existing author-curated metadata; unavailable DOI, pages and publisher details are omitted.',
              'export_search': missing}
    return result, text


def work_authors(work):
    return [a.get('raw_author_name') or a.get('author', {}).get('display_name', '') for a in work.get('authorships', [])]


def published_work(work):
    identifier = doi(work.get('doi'))
    if identifier and not identifier.startswith(('10.48550/', '10.20944/', '10.21203/')) and work.get('type') not in {'preprint', 'dissertation'}:
        return True
    for location in work.get('locations', []) + [work.get('primary_location') or {}]:
        if location.get('is_published') or location.get('version') == 'publishedVersion':
            return True
        if (urlsplit(location.get('landing_page_url') or '').hostname or '') in {'proceedings.mlr.press', 'proceedings.neurips.cc'}:
            return True
    return False


def work_matches(paper, rules, work, identifier=None):
    aliases = [paper['title']] + rules.get('title_aliases', [])
    title_score = max(similarity(work.get('title'), title) for title in aliases)
    if title_score < .91 or not author_check(split_authors(paper['authors']), work_authors(work))[0]:
        return False
    if abs(int(work.get('publication_year') or 0) - int(paper['year'])) > 1:
        return False
    if identifier:
        return doi(work.get('doi')) == identifier
    if paper['type'] in {'preprint', 'thesis'}:
        return True
    if not published_work(work):
        # A unique, exact repository record can be the only indexed version of a
        # published work. Prefer a publisher record below whenever one exists.
        return title_score >= .98 and work.get('publication_year') == paper['year']
    locations = work.get('locations', []) + [work.get('primary_location') or {}]
    urls = [location.get('landing_page_url', '') or '' for location in locations]
    if rules.get('official_url') and rules['official_url'].rstrip('/') in [u.rstrip('/') for u in urls]:
        return True
    venue_text = ' '.join((l.get('source') or {}).get('display_name', '') + ' ' + (l.get('landing_page_url') or '') for l in locations)
    return any(norm(alias) in norm(venue_text) for alias in VENUE_ALIASES.get(paper.get('publication'), [paper['venue']]))


def compact_work(work):
    return {'id': work['id'], 'title': work.get('title'), 'year': work.get('publication_year'), 'doi': work.get('doi'), 'published_version': published_work(work)}


def get_citations(client, paper, rules, record):
    identifier = doi((record or {}).get('DOI') or rules.get('doi') or paper.get('doi'))
    candidates, method = [], None
    if identifier and not identifier.startswith('10.48550/'):
        try:
            work = client.json('https://api.openalex.org/works/https://doi.org/' + quote(identifier, safe='/'))
            if work_matches(paper, rules, work, identifier):
                candidates, method = [work], 'doi'
        except FetchError as error:
            if 'HTTP 404' not in str(error):
                raise
    if not candidates and (known_id := rules.get('openalex_id') or paper.get('openalex_id')):
        work_id = known_id.rstrip('/').split('/')[-1]
        if not re.fullmatch(r'W\d+', work_id):
            raise FetchError('invalid configured OpenAlex work ID')
        work = client.json('https://api.openalex.org/works/' + work_id)
        if work_matches(paper, rules, work, identifier):
            candidates, method = [work], 'openalex_id'
    search_results = []
    if not candidates:
        titles = [paper['title']] + rules.get('title_aliases', [])
        found = {}
        for title in titles:
            result = client.json('https://api.openalex.org/works', params={'search': title, 'per-page': 5})
            found.update({w['id']: w for w in result.get('results', [])})
        search_results = list(found.values())
        candidates = [w for w in search_results if work_matches(paper, rules, w, identifier)]
        official = [w for w in candidates if published_work(w)]
        if official:
            candidates = official
        method = 'title_authors_year_venue'
    if len(candidates) != 1:
        plausible = [w for w in search_results if max(similarity(w.get('title'), title) for title in [paper['title']] + rules.get('title_aliases', [])) >= .95 and author_check(split_authors(paper['authors']), work_authors(w))[0]]
        result = {'status': 'ambiguous' if candidates or plausible else 'unmatched', 'citation_count': None, 'checked_at': datetime.now(timezone.utc).date().isoformat(), 'candidates': [compact_work(w) for w in (candidates or search_results) if max(similarity(w.get('title'), title) for title in [paper['title']] + rules.get('title_aliases', [])) > .65]}
        if plausible and not candidates:
            result['reason'] = 'Title and authors are plausible, but publication year or venue/version needs manual verification.'
        return result
    work = candidates[0]
    count = work.get('cited_by_count')
    if not isinstance(count, int) or isinstance(count, bool) or count < 0:
        raise FetchError('OpenAlex returned no valid citation count')
    short_id = work['id'].rstrip('/').split('/')[-1]
    if not re.fullmatch(r'W\d+', short_id):
        raise FetchError('invalid OpenAlex ID in response')
    result = {'status': 'matched', 'openalex_id': short_id, 'citation_count': count, 'openalex_url': 'https://openalex.org/' + short_id, 'citing_url': 'https://openalex.org/works?filter=cites:' + short_id, 'retrieved_at': retrieval_date(client), 'match_method': method, 'matched_title': work.get('title'), 'matched_year': work.get('publication_year'), 'matched_doi': work.get('doi'), 'published_version': published_work(work)}
    if not result['published_version'] and paper['type'] not in {'preprint', 'thesis'}:
        result['match_note'] = 'Only an exact-title, same-author, same-year repository record was found in OpenAlex; no published-version counts were added.'
    return result


def run(args):
    papers = inventory()
    unknown = set(args.publication or []) - {p['id'] for p in papers}
    if unknown:
        raise SystemExit('Unknown publication identifiers: ' + ', '.join(sorted(unknown)))
    sources = load_yaml(SOURCES, {}) or {}
    manifest = load_yaml(MANIFEST, {}) or {}
    client = Client(args.cache, args.offline, args.refresh)
    counts = Counter()
    for paper in papers:
        if args.publication and paper['id'] not in args.publication:
            continue
        key = paper['id']
        old = manifest.get(key, {})
        fingerprint = hashlib.sha256(json.dumps({k: paper.get(k) for k in ['title', 'authors', 'year', 'publication']}, sort_keys=True).encode()).hexdigest()
        result = {'publication_fingerprint': fingerprint}
        rules = sources.get(key, {})
        record = None
        try:
            record = official_record(client, paper, rules)
        except FetchError as error:
            result['official_record_note'] = str(error)
        bib, text = get_bibtex(client, paper, rules, record, old.get('bibtex', {}))
        if not bib.get('path') and getattr(args, 'fill_from_metadata', False):
            bib, text = curated_bibtex(paper, rules, bib)
        result['bibtex'] = bib
        if text and not args.dry_run:
            atomic_text(ROOT / bib['path'].lstrip('/'), text)
        if text:
            counts['new_bibtex_files'] += 1
        elif bib.get('path'):
            counts['existing_bibtex_files_retained'] += 1
        counts['bibtex_' + bib['status']] += 1
        if getattr(args, 'bibtex_only', False):
            result['openalex'] = old.get('openalex', {'status': 'not_requested', 'citation_count': None})
        else:
            try:
                result['openalex'] = get_citations(client, paper, rules, record)
            except FetchError as error:
                previous = old.get('openalex', {})
                if previous.get('status') == 'matched' and old.get('publication_fingerprint') == fingerprint:
                    result['openalex'] = {**previous, 'last_refresh_status': 'error', 'last_refresh_error': str(error), 'last_attempted_at': datetime.now(timezone.utc).date().isoformat()}
                else:
                    result['openalex'] = {'status': 'error', 'citation_count': None, 'checked_at': datetime.now(timezone.utc).date().isoformat(), 'reason': str(error)}
            counts['openalex_' + result['openalex']['status']] += 1
        if record:
            result['official_record'] = {k: record[k] for k in ['DOI', 'URL', 'title', 'author', 'container-title', 'page', 'published', 'published-print', 'published-online'] if record.get(k)}
        manifest[key] = result
        message = 'not refreshed' if getattr(args, 'bibtex_only', False) else result['openalex']['status']
        print(f"{key}: BibTeX {bib['status']}; OpenAlex {message}", flush=True)
        # Save progress atomically so an interrupted/rate-limited run remains useful.
        if not args.dry_run:
            atomic_text(MANIFEST, yaml.safe_dump(dict(sorted(manifest.items())), allow_unicode=True, sort_keys=False, width=100))
    print(json.dumps(dict(sorted(counts.items())), indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--publication', action='append', help='Limit to an exact existing publication identifier; repeatable.')
    parser.add_argument('--cache', type=Path, default=ROOT / '.cache/publication-enrichment')
    parser.add_argument('--offline', action='store_true', help='Read cached HTTP responses only; never use the network.')
    parser.add_argument('--refresh', action='store_true', help='Refresh cached HTTP responses, retaining valid local BibTeX files.')
    parser.add_argument('--dry-run', action='store_true', help='Do not write BibTeX files or the Jekyll data file.')
    parser.add_argument('--bibtex-only', action='store_true', help='Update BibTeX without requesting OpenAlex counts; retain historical local counts.')
    parser.add_argument('--fill-from-metadata', action='store_true', help='Fill remaining gaps using known publication metadata, with explicit provenance.')
    run(parser.parse_args())
