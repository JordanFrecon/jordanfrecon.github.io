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
import shutil
import subprocess
import sys
import tarfile
import urllib.request

try:
    import yaml
except ImportError:
    raise SystemExit('Install CV dependencies: python3 -m pip install -r scripts/requirements/cv.txt')

ROOT = Path(__file__).resolve().parents[1]


def load_yaml(path):
    return yaml.safe_load(path.read_text(encoding='utf-8'))


def detail_text(detail):
    return ', '.join(detail['parts']) if 'parts' in detail else detail.get('value', '')


def website_url(root, config):
    if config.get('url'):
        return config['url'].rstrip('/') + config.get('baseurl', '')
    cname = root / 'CNAME'
    return 'https://' + cname.read_text().strip() if cname.exists() else None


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
    for label in ['Teaching institution', 'Team', 'Laboratory']:
        affiliations.extend(detail_text(d) for d in current.get('details', []) if d['label'] == label)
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
        institutions = [detail_text(d) for d in item.get('details', [])
                        if d['label'] in {'Institution', 'Teaching institution', 'Laboratory'}]
        studies = [detail_text(d) for d in item.get('details', [])
                   if d['label'] in {'Program', 'Major', 'Specialty'}]
        lines = list(dict.fromkeys(filter(None, institutions)))
        if studies:
            lines.append(' · '.join(studies))
        entries.append({'id': item['id'], 'title': item.get('degree') or item['title'], 'from': start, 'to': end, 'lines': lines})
    entries.sort(key=lambda item: (item['from'], item['to'] or 9999), reverse=True)
    output = root / profile['cv_pdf'].lstrip('/')
    if not output.resolve().is_relative_to(root.resolve()) or output.suffix != '.pdf':
        raise ValueError('cv_pdf must be a PDF path within the website')
    return {'name': name, 'professional_title': title, 'affiliations': affiliations,
            'contacts': contacts, 'entries': entries}, output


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
