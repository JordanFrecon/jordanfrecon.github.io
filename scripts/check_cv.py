#!/usr/bin/env python3
"""Check PDF content and its inclusion in the deployed Jekyll artifact."""
import argparse
import hashlib
from html.parser import HTMLParser
from pathlib import Path
import re
import subprocess
import unicodedata
from urllib.parse import unquote

from build_cv import ROOT, build_data, load_yaml, website_url


def normalized(text):
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', text)).strip()


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.anchors = []

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.anchors.append(dict(attrs))


def check(site_dir=None, baseurl=''):
    data, pdf = build_data()
    content = pdf.read_bytes()
    assert content.startswith(b'%PDF-') and len(content) > 1000, 'Generated CV is not a PDF'
    text = normalized(subprocess.check_output(['pdftotext', '-layout', str(pdf), '-'], text=True))
    assert normalized(data['name']) in text, 'Name missing from PDF'
    assert normalized(data['professional_title']) in text, 'Professional title missing from PDF'
    assert 'Academic appointments & education' in text, 'CV section missing'
    cursor = 0
    for item in data['entries']:
        cursor = text.find(normalized(item['title']), cursor)
        assert cursor >= 0, f"Missing or incorrectly ordered entry: {item['id']}"
        cursor += len(normalized(item['title']))
        for line in item['lines']:
            assert normalized(line) in text, f"Missing affiliation/program: {item['id']}"
        dates = str(item['from'])
        if item['to'] is None:
            dates += ' - Present'
        elif item['to'] != item['from']:
            dates += ' - ' + str(item['to'])
        assert dates in text, f"Date range missing: {item['id']}"
    if data['grants']:
        heading = 'Research funding and leadership'
        cursor = text.find(heading)
        assert cursor >= 0, 'Research funding section missing'
        for index, grant in enumerate(data['grants']):
            cursor = text.find(normalized(grant['title']), cursor)
            assert cursor >= 0, f"Missing or incorrectly ordered grant: {grant['id']}"
            next_entry = cursor + len(normalized(grant['title']))
            # Bound each check to this grant, so repeated titles cannot hide omissions.
            following = data['grants'][index + 1:index + 2]
            stop = text.find(normalized(following[0]['title']), next_entry) if following else len(text)
            assert stop >= 0, 'Following grant is missing'
            record = text[cursor:stop]
            for key in ['subtitle', 'funder', 'amount']:
                if grant[key]:
                    assert normalized(grant[key]) in record, f"Missing grant {key}: {grant['id']}"
            dates = str(grant['from'])
            if grant['to'] is None:
                dates += ' - Present'
            elif grant['to'] != grant['from']:
                dates += ' - ' + str(grant['to'])
            assert dates in record, f"Missing grant dates: {grant['id']}"
            cursor = next_entry
    if data['publications']:
        cursor = text.find('Publications')
        assert cursor >= 0, 'Publications section missing'
        for index, paper in enumerate(data['publications']):
            cursor = text.find(normalized(paper['title']), cursor)
            assert cursor >= 0, f"Missing or incorrectly ordered publication: {paper['id']}"
            next_entry = cursor + len(normalized(paper['title']))
            following = data['publications'][index + 1:index + 2]
            stop = text.find(normalized(following[0]['title']), next_entry) if following else len(text)
            assert stop >= 0, 'Following publication is missing'
            record = text[cursor:stop]
            authors = ', '.join(a['name'] for a in paper['authors'])
            assert normalized(authors) in record, f"Missing or reordered authors: {paper['id']}"
            assert normalized(paper['venue']) in record, f"Missing publication venue: {paper['id']}"
            if paper['rank']:
                assert 'Rank ' + paper['rank'] in record, f"Missing publication rank: {paper['id']}"
            # The year heading precedes the title and is shared by the year's entries.
            assert str(paper['year']) in text[:cursor], f"Missing publication year: {paper['id']}"
            cursor = next_entry
    urls = subprocess.check_output(['pdfinfo', '-url', str(pdf)], text=True)
    for contact in data['contacts']:
        assert contact['url'] in urls, f"Contact link missing: {contact['label']}"
    for paper in data['publications']:
        if paper['url']:
            assert paper['url'] in urls, f"Publication link missing: {paper['id']}"
        if paper['rank_url']:
            assert paper['rank_url'] in urls, f"Publication ranking link missing: {paper['id']}"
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
        assert any(a.get('href') == expected and 'download' in a for a in links.anchors), 'About download link is missing or has the wrong base URL'
        catalogue = Links()
        catalogue.feed((site_dir / 'publications/index.html').read_text(encoding='utf-8'))
        expected_papers = [baseurl.rstrip('/') + '/publications/' + re.sub(r'[^a-z0-9]+', '-', p['id'].lower()).strip('-') for p in data['publications']]
        expected_set = set(expected_papers)
        actual_papers = [a.get('href') for a in catalogue.anchors if a.get('href') in expected_set]
        assert actual_papers == expected_papers, 'CV publication order differs from website catalogue'
        base = website_url(ROOT, load_yaml(ROOT / '_config.yml'))
        for paper in data['publications']:
            if base and paper['url'].startswith(base.rstrip('/') + '/'):
                path = site_dir / unquote(paper['url'][len(base.rstrip('/')):].lstrip('/'))
                assert path.is_file() or path.with_suffix('.html').is_file() or (path / 'index.html').is_file(), f"Publication link target not published: {paper['id']}"
        assert not (site_dir / 'cv/cv.typ').exists(), 'Typst sources should not be published'
        for dependency in ['vendor', 'Gemfile', 'Gemfile.lock']:
            assert not (site_dir / dependency).exists(), f'Build dependencies were published: {dependency}'
    print(f"CV verified: {len(data['entries'])} career entries, {len(data['grants'])} grants, {len(data['publications'])} publications, A4, selectable text and clickable links" + ('; deployed PDF and About link match' if site_dir else ''))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site-dir', type=Path)
    parser.add_argument('--baseurl', default='')
    args = parser.parse_args()
    check(args.site_dir, args.baseurl)
