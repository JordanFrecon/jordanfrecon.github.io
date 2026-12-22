#!/usr/bin/env python3
"""Verify CV content, pagination and inclusion in the deployed Jekyll artifact."""
import argparse
import hashlib
from html.parser import HTMLParser
from pathlib import Path
import re
import subprocess
import unicodedata
from urllib.parse import unquote

from build_cv import ROOT, build_data, cv_output, load_yaml, website_url


def normalized(text):
    text = re.sub(r'(?<=\w)-\s*\n\s*(?=\w)', '-', text)
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', text)).strip()


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.anchors = []

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.anchors.append(dict(attrs))


def dates(entry):
    return str(entry['from']) + (' - Present' if entry['to'] is None else
                               (' - ' + str(entry['to']) if entry['to'] != entry['from'] else ''))


def check_short_cv(data, site_dir=None, baseurl=''):
    pdf = cv_output(ROOT, 'short_cv_pdf')
    content = pdf.read_bytes()
    assert content.startswith(b'%PDF-'), 'Short CV is not a PDF'
    pages = [normalized(page) for page in subprocess.check_output(['pdftotext', '-raw', str(pdf), '-'], text=True).split('\f') if page.strip()]
    assert 1 <= len(pages) <= 2, f'Short CV exceeds two pages ({len(pages)} pages)'
    assert 'A4' in subprocess.check_output(['pdfinfo', str(pdf)], text=True), 'Short CV must use A4 pages'
    text = ' '.join(pages)
    urls = subprocess.check_output(['pdfinfo', '-url', str(pdf)], text=True)
    for label in [data['name'], data['professional_title'], data['document'][0]['text']]:
        assert normalized(label) in text, 'Short CV profile information missing'
    for contact in data['contacts']:
        assert contact['url'] in urls, 'Short CV contact link missing'
    if data['full_cv_url']:
        assert data['full_cv_url'] in urls, 'Short CV must link to the full CV'
    short = data['short_cv']
    records = [(entry['id'], [entry['title'], dates(entry)] + entry['lines']) for entry in short['career']]
    records += [(grant['id'], [grant['title'], grant['funder'], grant['role'], dates(grant), grant['scientific_role'], grant['scientific_context']]) for grant in short['grants']]
    for paper in short['publications']:
        records.append((paper['id'], [paper['title'], paper['venue'], str(paper['year'])] + [author['name'] for author in paper['authors']]))
        if paper['url']:
            assert paper['url'] in urls, 'Short CV paper link missing'
    for key in ['supervision', 'lectures', 'service', 'teaching']:
        for entry in short[key]:
            records.append((entry['id'], [entry['title'], entry['period']] + entry['lines']))
            if entry['url']:
                assert entry['url'] in urls, f'Short CV entry link missing: {entry["id"]}'
    for id, parts in records:
        required = [normalized(part) for part in parts if part]
        assert any(all(part in page for part in required) for page in pages), f'Short CV entry missing or split: {id}'
    for index, page in enumerate(pages, 1):
        assert normalized(data['name']) in page, 'Short CV name/footer missing'
        assert re.search(rf'\b{index}\s*/\s*{len(pages)}\b', page), 'Short CV page footer missing'
    if site_dir:
        relative = load_yaml(ROOT / '_data/profile.yml')['short_cv_pdf']
        published = site_dir / relative.lstrip('/')
        assert published.is_file() and published.read_bytes() == content, 'Published short CV missing or stale'
        links = Links()
        links.feed((site_dir / 'about/index.html').read_text())
        assert any(anchor.get('href') == baseurl.rstrip('/') + relative and anchor.get('target') == '_blank'
                   and 'download' not in anchor and 'about-cv-button' in anchor.get('class', '')
                   and 'noopener' in anchor.get('rel', '').split() for anchor in links.anchors), 'About short CV button missing or incorrect'
        assert not (site_dir / 'cv/short.typ').exists(), 'Short CV template should not be published'
    print(f'Short CV verified: {len(pages)} A4 pages, {len(short["publications"])} selected papers, intact entries and full CV link' + ('; published PDF and About button match' if site_dir else ''))


def check(site_dir=None, baseurl=''):
    data, pdf = build_data()
    content = pdf.read_bytes()
    assert content.startswith(b'%PDF-') and len(content) > 1000, 'Generated CV is not a PDF'
    # Logical order keeps wrapped titles intact when dates occupy a right column.
    raw_pages = subprocess.check_output(['pdftotext', '-raw', str(pdf), '-'], text=True).split('\f')
    pages = [normalized(page) for page in raw_pages if page.strip()]
    text = ' '.join(pages)
    urls = subprocess.check_output(['pdfinfo', '-url', str(pdf)], text=True)
    link_targets = []
    assert normalized(data['name']) in text, 'Name missing from PDF'
    assert normalized(data['professional_title']) in text, 'Professional title missing from PDF'
    if data['previous_publication_name']:
        assert normalized(data['previous_publication_name']) in text, 'Former publication name missing'
    for contact in data['contacts']:
        assert contact['url'] in urls, f"Contact link missing: {contact['label']}"
    cursor = 0
    displayed_papers = 0
    for section in data['document']:
        cursor = text.find(normalized(section['title']), cursor)
        assert cursor >= 0, f"Section missing or in the wrong order: {section['title']}"
        cursor += len(normalized(section['title']))
        records = []
        if section['kind'] == 'timeline':
            for entry in section['entries']:
                records.append((entry['id'], entry['title'], [dates(entry)] + entry['lines'], entry['links']))
        elif section['kind'] == 'text':
            assert normalized(section['text']) in text, 'Shared research statement missing'
            for theme in data['research_interests']:
                assert normalized(theme['title']) in text, f'Research theme missing: {theme["id"]}'
                if theme['url']:
                    assert theme['url'] in urls, f'Research theme link missing: {theme["id"]}'
                    link_targets.append((theme['id'], theme['url']))
        elif section['kind'] == 'grants':
            for grant in data['grants']:
                parts = [dates(grant), grant['funder'], grant['subtitle'], grant['scientific_role'], grant['scientific_context']] + grant['funding']
                records.append((grant['id'], grant['title'], parts, []))
        elif section['kind'] == 'publications':
            for group in data['publication_groups']:
                assert normalized(group['title']) in text, f"Publication category missing: {group['title']}"
                for paper in group['papers']:
                    parts = [str(paper['year']), ', '.join(a['name'] for a in paper['authors']), paper['venue'], paper['status_label']]
                    records.append((paper['id'], paper['title'], parts, [{'label': 'Paper', 'url': paper['url']}]))
                    displayed_papers += 1
        elif section['kind'] in {'rows', 'teaching'}:
            for group in section['groups']:
                if group['rows'] and group['title']:
                    assert normalized(group['title']) in text, f"Subsection missing: {group['title']}"
                for row in group['rows']:
                    links = row['links'] + ([{'label': 'Entry', 'url': row['url']}] if row['url'] else [])
                    parts = [row['period'], row.get('level', '')] + row['lines']
                    if section['kind'] == 'teaching' and group['part'] == 'Courses taught':
                        parts.append(row['hours'])
                    records.append((row['id'], row['title'], parts, links))
            if section['kind'] == 'teaching':
                for part in section['parts']:
                    assert normalized(part) in text, f'Teaching part missing: {part}'
                for material in section['additional_materials']:
                    assert normalized(material['title']) in text, 'Authored materials missing'
                    if material['url']:
                        assert material['url'] in urls, 'Authored materials link missing'
                        link_targets.append((material['id'], material['url']))
                teaching_text = text[text.find('Teaching coordination'):]
                assert 'FM37' not in teaching_text and '(1)' not in teaching_text, 'Internal responsibility codes were printed'
                assert 'Course materials (' not in teaching_text, 'Redundant material action rows were printed'
        for id, title, parts, links in records:
            position = text.find(normalized(title), cursor)
            assert position >= 0, f'Missing or incorrectly ordered entry: {id}'
            cursor = position + len(normalized(title))
            required = [normalized(part) for part in [title] + parts if part]
            assert any(all(part in page for part in required) for page in pages), f'Entry missing details or split across pages: {id}'
            for link in links:
                if link['url']:
                    assert link['url'] in urls, f'Link missing: {id} / {link["label"]}'
                    link_targets.append((id, link['url']))
    assert 'Rank A' not in text and 'Rank Q' not in text, 'Ranking badges should not be printed in the CV'
    if not any(g['funding'] for g in data['grants']):
        assert '€' not in text, 'Unqualified funding amounts must be omitted'
    # Headings are sticky; inspect the last body line of each physical page as a regression check.
    layout_pages = subprocess.check_output(['pdftotext', '-layout', str(pdf), '-'], text=True).split('\f')
    summary = data['publication_summary']
    counts = [*(summary['journal_ranks'][rank] for rank in ['Q1', 'Q2', 'Other']), summary['journals'],
              *(summary['conference_ranks'][rank] for rank in ['A*', 'A', 'B', 'Other']), summary['conferences']]
    summary_row = r'(?m)^\s*' + r'\s+'.join(map(str, counts)) + r'\s*$'
    assert any(all(label in page for label in ['Journal articles', 'Conference papers', 'Q1', 'Q2'])
               and re.search(summary_row, page) for page in layout_pages), 'Publication summary missing, incorrect or split'
    headings = {normalized(s['title']) for s in data['document']}
    headings.update(normalized(g['title']) for s in data['sections'] for g in s['groups'] if g['title'])
    headings.update(normalized(g['title']) for g in data['publication_groups'])
    headings.update(normalized(part) for section in data['document'] if section['kind'] == 'teaching' for part in section['parts'])
    for page in layout_pages:
        lines = [normalized(line) for line in page.splitlines() if line.strip()]
        if lines:
            assert lines[-1].startswith(data['name']), 'Name/page footer missing'
            if len(lines) > 1:
                assert lines[-2] not in headings, 'Orphaned heading at the bottom of a page'
    if len(pages) > 5:
        assert 'Publications (continued)' in text, 'Publication continuation heading missing'
    info = subprocess.check_output(['pdfinfo', str(pdf)], text=True)
    assert 'A4' in info, 'CV must use A4 pages'
    if site_dir:
        relative = load_yaml(ROOT / '_data/profile.yml')['cv_pdf']
        published = site_dir / relative.lstrip('/')
        assert published.exists(), 'PDF was omitted from the website build'
        assert hashlib.sha256(content).digest() == hashlib.sha256(published.read_bytes()).digest(), 'Published PDF is stale'
        links = Links()
        links.feed((site_dir / 'about/index.html').read_text(encoding='utf-8'))
        expected = baseurl.rstrip('/') + relative
        cv_links = [a for a in links.anchors if a.get('href') == expected and 'about-cv-button' in a.get('class', '')]
        assert cv_links, 'Boxed About CV link missing or has the wrong base URL'
        assert any(a.get('target') == '_blank' and 'download' not in a
                   and 'noopener' in a.get('rel', '').split() for a in cv_links), 'About CV link must open a new tab without forcing a download'
        catalogue = Links()
        catalogue.feed((site_dir / 'publications/index.html').read_text(encoding='utf-8'))
        expected_papers = [baseurl.rstrip('/') + '/publications/' + re.sub(r'[^a-z0-9]+', '-', p['id'].lower()).strip('-') for p in data['publications']]
        actual_papers = {a.get('href') for a in catalogue.anchors if a.get('href') in set(expected_papers)}
        assert actual_papers == set(expected_papers), 'Website and CV publication inventories differ'
        base = website_url(ROOT, load_yaml(ROOT / '_config.yml'))
        for id, url in link_targets:
            if base and url.startswith(base.rstrip('/') + '/'):
                relative_link = url[len(base.rstrip('/')):].split('#', 1)[0].split('?', 1)[0]
                path = site_dir / unquote(relative_link.lstrip('/'))
                assert path.is_file() or path.with_suffix('.html').is_file() or (path / 'index.html').is_file(), f'CV link target not published: {id}'
        assert not (site_dir / 'cv/cv.typ').exists(), 'Typst sources should not be published'
        for dependency in ['vendor', 'Gemfile', 'Gemfile.lock']:
            assert not (site_dir / dependency).exists(), f'Build dependencies were published: {dependency}'
    print(f'CV verified: {len(pages)} A4 pages, {len(data["document"])} sections, {displayed_papers} publication entries; intact entries, ordered content, footers and clickable links' + ('; deployed PDF and About link match' if site_dir else ''))
    check_short_cv(data, site_dir, baseurl)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site-dir', type=Path)
    parser.add_argument('--baseurl', default='')
    args = parser.parse_args()
    check(args.site_dir, args.baseurl)
