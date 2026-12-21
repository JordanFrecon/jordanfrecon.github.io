"""Deterministic tests: no network or publication-source mutations."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import yaml

SPEC = importlib.util.spec_from_file_location('enrichment', Path(__file__).parents[1] / 'scripts/enrich_publications.py')
enrich = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(enrich)

PAPER = {'id': '2025_example', 'title': 'A Verified Example', 'authors': 'J. Frecon and S. Salzo', 'year': 2025, 'type': 'conference', 'publication': 'icml', 'venue': 'International Conference on Machine Learning'}
BIB = '@inproceedings{official, title={A Verified Example}, author={Fr{\\\'e}con, Jordan and Salzo, Saverio}, year={2025}, booktitle={Proceedings of ICML}, pages={1--8}}\n'


def work(id, *, published=False, count=3, year=2025, title='A Verified Example'):
    return {'id': 'https://openalex.org/' + id, 'title': title, 'publication_year': year, 'cited_by_count': count,
            'type': 'conference-paper' if published else 'preprint',
            'authorships': [{'author': {'display_name': n}} for n in ['Jordan Frécon', 'Saverio Salzo']],
            'locations': [{'is_published': published, 'source': {'display_name': 'International Conference on Machine Learning' if published else 'Repository'}}]}


class PublicationsTest(unittest.TestCase):
    def test_parser_rejects_transport_html_and_incomplete_bibtex(self):
        self.assertIsNone(enrich.parse_bib('<html><pre>' + BIB + '</pre></html>'))
        self.assertIsNone(enrich.parse_bib('@inproceedings{broken, title={Unclosed'))
        self.assertEqual(enrich.parse_bib('% UTF-8\n' + BIB)['year'], '2025')

    def test_names_preserve_original_surname_and_resolve_for_matching(self):
        entry = enrich.parse_bib(BIB)
        self.assertIn('con, Jordan', entry['author'])
        self.assertEqual(enrich.bib_issues(PAPER, entry, {}), [])
        self.assertTrue(enrich.author_check(['J. Patracone', 'S. Salzo'], ['Jordan Frécon', 'Saverio Salzo'])[0])

    def test_missing_venue_and_wrong_author_order_are_reported(self):
        entry = enrich.parse_bib(BIB)
        self.assertIn('missing venue', enrich.bib_issues(PAPER, {k: v for k, v in entry.items() if k != 'booktitle'}, {}))
        record = {'title': ['A Verified Example'], 'author': [{'family': 'Salzo'}, {'family': 'Frecon'}]}
        self.assertIn('author order differs from official DOI deposit', enrich.verify_bib_record(PAPER, entry, record, {}))

    def test_valid_existing_file_is_byte_preserved_and_no_bibtex_is_requested(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(enrich, 'ROOT', Path(temp)):
            path = Path(temp) / 'download/2025_example.bib'
            path.parent.mkdir(); path.write_text(BIB)
            result, text = enrich.get_bibtex(None, PAPER, {}, None, {})
            self.assertEqual(result['status'], 'preserved')
            self.assertIsNone(text)
            self.assertEqual(path.read_text(), BIB)

    def test_preprint_without_hal_match_does_not_fall_back_to_arxiv(self):
        client = SimpleNamespace(json=lambda *args, **kwargs: {'response': {'docs': []}})
        with tempfile.TemporaryDirectory() as temp, patch.object(enrich, 'ROOT', Path(temp)):
            result, text = enrich.get_bibtex(client, {**PAPER, 'type': 'preprint'}, {'official_url': 'https://arxiv.org/abs/example'}, None, {})
            self.assertEqual(result['status'], 'not_found'); self.assertIsNone(text)
            self.assertIn('No unique HAL preprint', result['details'][0])

    def test_hal_preprint_export_preserves_original_fields_and_provenance(self):
        doc = {'title_s': ['A Verified Example'], 'authFullName_s': ['Jordan Frécon', 'Saverio Salzo'], 'producedDateY_i': 2025, 'halId_s': 'hal-12345678'}
        text = BIB.replace('@inproceedings', '@unpublished')
        client = SimpleNamespace(json=lambda *args, **kwargs: {'response': {'docs': [doc]}}, get=lambda *args, **kwargs: text)
        with tempfile.TemporaryDirectory() as temp, patch.object(enrich, 'ROOT', Path(temp)):
            result, exported = enrich.get_bibtex(client, {**PAPER, 'type': 'preprint', 'year': 2026}, {}, None, {})
            self.assertEqual(result['status'], 'retrieved')
            self.assertEqual(result['source_kind'], 'hal_preprint')
            self.assertEqual(exported, text)
            self.assertEqual(result['verified_fields']['year'], '2025')
            self.assertIn('curated page year 2026', result['record_note'])
            # A different author order in an export must not be trusted.
            doc['authFullName_s'].reverse()
            with self.assertRaisesRegex(enrich.FetchError, 'author order'):
                enrich.hal_bibtex(client, {**PAPER, 'type': 'preprint'}, {})

    def test_hal_export_scope_excludes_published_papers_and_arbitrary_urls(self):
        with self.assertRaisesRegex(enrich.FetchError, 'only enabled for preprints'):
            enrich.hal_bibtex(None, PAPER, {})
        with self.assertRaisesRegex(enrich.FetchError, 'invalid HAL record URL'):
            enrich.hal_bibtex(None, {**PAPER, 'type': 'preprint', 'hal': 'https://example.com/hal-12345678'}, {})
        with tempfile.TemporaryDirectory() as temp:
            client = enrich.Client(Path(temp))
            client.session.get = lambda *args, **kwargs: SimpleNamespace(status_code=200, headers={'Content-Type': 'text/plain; charset=utf-8'}, content=BIB.encode(), text=BIB)
            self.assertEqual(client.get('https://api.hal.science/search/', bib=True, allow_hal=True), BIB)
            for url in ['https://arxiv.org/example', 'https://hal.science/hal-12345678/bibtex']:
                with self.assertRaises(enrich.FetchError): client.get(url, bib=True, allow_hal=True)

    def test_explicit_hal_published_record_must_match_venue(self):
        doc = {'title_s': ['A Verified Example'], 'authFullName_s': ['Jordan Frécon', 'Saverio Salzo'],
               'producedDateY_i': 2025, 'halId_s': 'hal-12345678', 'conferenceTitle_s': PAPER['venue']}
        text = BIB.replace('Proceedings of ICML', PAPER['venue'])
        client = SimpleNamespace(json=lambda *args, **kwargs: {'response': {'docs': [doc]}}, get=lambda *args, **kwargs: text)
        self.assertEqual(enrich.hal_bibtex(client, PAPER, {'hal_bibtex': True})[0], text)
        doc['conferenceTitle_s'] = 'A different workshop'
        with self.assertRaisesRegex(enrich.FetchError, 'venue does not match'):
            enrich.hal_bibtex(client, PAPER, {'hal_bibtex': True})

    def test_curated_bibtex_formats_known_fields_without_inventing_identifiers(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(enrich, 'ROOT', Path(temp)):
            result, text = enrich.curated_bibtex(PAPER, {}, {'status': 'not_found'})
            entry = enrich.parse_bib(text)
            self.assertEqual(result['status'], 'curated')
            self.assertEqual(result['source_kind'], 'curated_metadata')
            self.assertIn('not a publisher BibTeX export', text)
            self.assertEqual(entry['year'], '2025')
            self.assertEqual(entry['author'], 'J. Frecon and S. Salzo')
            self.assertEqual(entry['booktitle'], PAPER['venue'])
            self.assertNotIn('doi', entry); self.assertNotIn('pages', entry)
            self.assertEqual(enrich.bib_issues(PAPER, entry, {}), [])
            preprint = {**PAPER, 'type': 'preprint'}
            _, text = enrich.curated_bibtex(preprint, {}, {'status': 'not_found'})
            entry = enrich.parse_bib(text)
            self.assertEqual(entry['entrytype'], 'unpublished')
            self.assertNotIn('booktitle', entry)

    def test_bibtex_only_does_not_query_or_change_historical_counts(self):
        previous = {'openalex': {'status': 'matched', 'citation_count': 4, 'retrieved_at': '2025-01-01'}}
        with tempfile.TemporaryDirectory() as temp:
            manifest = Path(temp) / 'data.yml'; manifest.write_text(yaml.safe_dump({PAPER['id']: previous}))
            args = SimpleNamespace(cache=Path(temp), offline=True, refresh=False, publication=None, dry_run=False, bibtex_only=True)
            with patch.object(enrich, 'MANIFEST', manifest), patch.object(enrich, 'SOURCES', Path(temp) / 'none'), patch.object(enrich, 'inventory', return_value=[PAPER]), patch.object(enrich, 'official_record', return_value=None), patch.object(enrich, 'get_bibtex', return_value=({'status': 'preserved'}, None)), patch.object(enrich, 'get_citations') as query, contextlib.redirect_stdout(io.StringIO()):
                enrich.run(args)
                query.assert_not_called()
            self.assertEqual(yaml.safe_load(manifest.read_text())[PAPER['id']]['openalex'], previous['openalex'])

    def test_html_export_is_extracted_and_official_author_order_preserved(self):
        client = SimpleNamespace(get=lambda *args, **kwargs: '<html><pre>' + BIB + '</pre></html>')
        text, source = enrich.publisher_bib(client, 'https://proceedings.mlr.press/example.html')
        self.assertEqual(text, BIB)
        self.assertNotIn('<html>', text)

    def test_hal_arxiv_and_unapproved_bib_hosts_rejected_before_network(self):
        with tempfile.TemporaryDirectory() as temp:
            client = enrich.Client(Path(temp))
            for url in ['https://hal.science/example', 'https://inria.hal.science/example', 'https://arxiv.org/example', 'https://example.com/example.bib']:
                with self.assertRaises(enrich.FetchError): client.get(url, bib=True)

    def test_published_version_preferred_without_summing_counts(self):
        published, preprint = work('W1', published=True, count=7), work('W2', count=12)
        client = SimpleNamespace(json=lambda *args, **kwargs: {'results': [preprint, published]})
        result = enrich.get_citations(client, PAPER, {}, None)
        self.assertEqual(result['openalex_id'], 'W1')
        self.assertEqual(result['citation_count'], 7)
        self.assertTrue(result['published_version'])

    def test_zero_is_matched_and_distinct_from_unmatched_and_ambiguous(self):
        client = SimpleNamespace(json=lambda *args, **kwargs: {'results': [work('W1', published=True, count=0)]})
        result = enrich.get_citations(client, PAPER, {}, None)
        self.assertEqual(result['status'], 'matched'); self.assertEqual(result['citation_count'], 0)
        client.json = lambda *args, **kwargs: {'results': []}
        result = enrich.get_citations(client, PAPER, {}, None)
        self.assertEqual(result['status'], 'unmatched'); self.assertIsNone(result['citation_count'])
        client.json = lambda *args, **kwargs: {'results': [work('W1', published=True), work('W2', published=True)]}
        result = enrich.get_citations(client, PAPER, {}, None)
        self.assertEqual(result['status'], 'ambiguous'); self.assertIsNone(result['citation_count'])

    def test_doi_is_priority_but_an_incorrect_record_is_not_trusted(self):
        record = work('W1', published=True); record['doi'] = 'https://doi.org/10.1234/official'
        calls = []
        def query(url, **kwargs):
            calls.append(url)
            return record if 'doi.org/' in url else {'results': []}
        result = enrich.get_citations(SimpleNamespace(json=query), PAPER, {'doi': '10.1234/official'}, None)
        self.assertEqual(result['match_method'], 'doi'); self.assertEqual(len(calls), 1)
        record['title'] = 'An Unrelated Paper'
        result = enrich.get_citations(SimpleNamespace(json=query), PAPER, {'doi': '10.1234/official'}, None)
        self.assertEqual(result['status'], 'unmatched')

    def test_api_key_is_only_a_header_and_never_saved_to_cache(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(enrich.os.environ, {'OPENALEX_API_KEY': 'test-secret-do-not-save'}):
            client = enrich.Client(Path(temp)); calls = []
            def fetch(url, **kwargs):
                calls.append((url, kwargs))
                return SimpleNamespace(status_code=200, headers={'Content-Type': 'application/json; charset=utf-8'}, content=b'{}', text='{}')
            client.session.get = fetch
            self.assertEqual(client.json('https://api.openalex.org/works/W1'), {})
            self.assertEqual(calls[0][1]['headers']['Authorization'], 'Bearer test-secret-do-not-save')
            self.assertNotIn('test-secret', ''.join(path.read_text() for path in Path(temp).glob('*.json')))
            self.assertNotIn('api_key', calls[0][0])

    def test_offline_retrieval_keeps_the_original_http_date(self):
        import hashlib
        with tempfile.TemporaryDirectory() as temp:
            url = 'https://api.openalex.org/works/W1'
            key = hashlib.sha256((url + '\nNone').encode()).hexdigest()
            Path(temp, key + '.json').write_text(json.dumps({'text': '{}', 'fetched_at': '2025-01-02T10:00:00+00:00'}))
            client = enrich.Client(Path(temp), offline=True)
            self.assertEqual(client.json(url), {})
            self.assertEqual(enrich.retrieval_date(client), '2025-01-02')

    def test_transient_refresh_failure_retains_the_previous_count_and_date(self):
        import hashlib
        fingerprint = hashlib.sha256(json.dumps({k: PAPER.get(k) for k in ['title', 'authors', 'year', 'publication']}, sort_keys=True).encode()).hexdigest()
        previous = {'publication_fingerprint': fingerprint, 'openalex': {'status': 'matched', 'citation_count': 4, 'retrieved_at': '2025-01-01'}}
        with tempfile.TemporaryDirectory() as temp:
            manifest = Path(temp) / 'data.yml'; manifest.write_text(yaml.safe_dump({PAPER['id']: previous}))
            args = SimpleNamespace(cache=Path(temp) / 'cache', offline=True, refresh=False, publication=None, dry_run=False)
            with patch.object(enrich, 'MANIFEST', manifest), patch.object(enrich, 'SOURCES', Path(temp) / 'none'), patch.object(enrich, 'inventory', return_value=[PAPER]), patch.object(enrich, 'official_record', return_value=None), patch.object(enrich, 'get_bibtex', return_value=({'status': 'not_found'}, None)), patch.object(enrich, 'get_citations', side_effect=enrich.FetchError('rate limited')), contextlib.redirect_stdout(io.StringIO()):
                enrich.run(args)
            result = yaml.safe_load(manifest.read_text())[PAPER['id']]['openalex']
            self.assertEqual(result['citation_count'], 4)
            self.assertEqual(result['retrieved_at'], '2025-01-01')
            self.assertEqual(result['last_refresh_status'], 'error')


if __name__ == '__main__':
    unittest.main()
