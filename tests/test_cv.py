import copy
import importlib.util
from pathlib import Path
import shutil
import tempfile
import unittest

import yaml

SPEC = importlib.util.spec_from_file_location('build_cv', Path(__file__).parents[1] / 'scripts/build_cv.py')
cv = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(cv)


class CVDataTest(unittest.TestCase):
    def fixture(self, path):
        (path / '_data').mkdir()
        for name in ['_config.yml', 'CNAME', '_data/profile.yml', '_data/timeline.yml', '_data/venues.yml', '_data/students.yml', '_data/publication_sources.yml']:
            (path / name).write_bytes((cv.ROOT / name).read_bytes())
        shutil.copytree(cv.ROOT / '_grants', path / '_grants')
        shutil.copytree(cv.ROOT / '_publications', path / '_publications')

    def test_all_documented_appointments_are_in_reverse_order(self):
        data, path = cv.build_data()
        source = cv.load_yaml(cv.ROOT / '_data/timeline.yml')
        self.assertEqual(len(data['entries']), len(source) - 1)
        self.assertEqual({id for e in data['entries'] for id in e['source_ids']}, {e['id'] for e in source})
        self.assertEqual(data['entries'][0]['from'], 2022)
        self.assertEqual(data['entries'][0]['title'], 'Associate Professor')
        self.assertEqual(set(data['entries'][0]['source_ids']), {'malice-2023', 'data-intelligence-2022'})
        self.assertIn('since 2023', ' '.join(data['entries'][0]['lines']))
        litis = next(e for e in data['entries'] if e['id'] == 'litis-2020')
        self.assertIn('LITIS · INSA Rouen Normandie', litis['lines'])
        self.assertEqual([e['from'] for e in data['entries']], sorted([e['from'] for e in data['entries']], reverse=True))
        external = next(e for e in data['entries'] if e['id'] == 'iit-external-2021')
        self.assertEqual(external['from'], 2021)
        self.assertEqual(external['to'], 2021)
        self.assertIsNone(data['entries'][0]['to'])
        self.assertEqual(path, cv.ROOT / 'assets/cv/Jordan_Patracone_CV.pdf')

    def test_shared_website_data_changes_the_cv_without_a_second_database(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); self.fixture(root)
            config = cv.load_yaml(root / '_config.yml')
            config['title'] = 'Name with accents: Éléonore'
            config['author']['email'] = 'new@example.org'
            (root / '_config.yml').write_text(yaml.safe_dump(config))
            timeline = cv.load_yaml(root / '_data/timeline.yml')
            timeline[0]['title'] = 'Professor, Example University'
            timeline[0]['from'] = 2028
            timeline[0]['details'][0]['value'] = 'Updated research team'
            (root / '_data/timeline.yml').write_text(yaml.safe_dump(timeline))
            data, _ = cv.build_data(root)
            self.assertEqual(data['name'], config['title'])
            self.assertEqual(data['professional_title'], 'Professor in Machine Learning')
            self.assertIn('Updated research team', data['affiliations'])
            self.assertEqual(data['entries'][0]['from'], 2022)
            self.assertIn('since 2028', ' '.join(data['entries'][0]['lines']))
            self.assertEqual(data['contacts'][0]['url'], 'mailto:new@example.org')

    def test_missing_contact_fields_are_omitted_and_cv_has_no_research_descriptions(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); self.fixture(root)
            config = cv.load_yaml(root / '_config.yml'); config['author'] = {}; config.pop('url', None)
            (root / '_config.yml').write_text(yaml.safe_dump(config)); (root / 'CNAME').unlink()
            data, _ = cv.build_data(root)
            self.assertEqual(data['contacts'], [])
            self.assertNotIn('Towards safe artificial intelligence', str(data))
            self.assertNotIn('Keywords', str(data))

    def test_invalid_dates_and_duplicate_ids_fail_instead_of_inventing_values(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); self.fixture(root)
            original = cv.load_yaml(root / '_data/timeline.yml')
            timeline = copy.deepcopy(original); timeline[-1]['to'] = 2000
            (root / '_data/timeline.yml').write_text(yaml.safe_dump(timeline))
            with self.assertRaisesRegex(ValueError, 'ending year'): cv.build_data(root)
            timeline = copy.deepcopy(original); timeline[-1]['id'] = timeline[0]['id']
            (root / '_data/timeline.yml').write_text(yaml.safe_dump(timeline))
            with self.assertRaisesRegex(ValueError, 'unique'): cv.build_data(root)

    def test_all_grants_keep_their_roles_periods_and_funding(self):
        data, _ = cv.build_data()
        grants = {g['id']: g for g in data['grants']}
        self.assertEqual(set(grants), {p.stem for p in (cv.ROOT / '_grants').glob('*.md')})
        self.assertEqual([g['role'] for g in data['grants']], ['PI'] * 5 + ['Co-PI'] * 3 + ['Partner'] * 5)
        for role in ['PI', 'Co-PI', 'Partner']:
            starts = [g['from'] for g in data['grants'] if g['role'] == role]
            self.assertEqual(starts, sorted(starts, reverse=True))
        self.assertEqual(grants['2025_dynamo']['amount'], '€8k/year')
        self.assertEqual(grants['2023_unikpiml']['amount'], '1 PhD')
        self.assertEqual(grants['2024_unikpiml']['amount'], '€8.5k')
        self.assertEqual(grants['2026_prodige-ai']['amount'], '')
        self.assertEqual(grants['2023_ai-data-analysis']['amount'], '')
        self.assertEqual(grants['2022_elan']['to'], 2024)

    def test_grant_edits_flow_through_and_malformed_records_fail(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); self.fixture(root)
            path = root / '_grants/2030_new.md'
            path.write_text('---\ntitle: New award\nrole: PI\nstart: 2030\nend: Present\nfunder: Example funder\namount: €12k\n---\nBody excluded from CV.')
            data, _ = cv.build_data(root)
            self.assertEqual(data['grants'][0]['title'], 'New award')
            self.assertIsNone(data['grants'][0]['to'])
            self.assertEqual(data['grants'][0]['amount'], '€12k')
            self.assertNotIn('Body excluded', str(data['grants']))
            path.write_text('---\ntitle: New award\nrole: PI\nstart: 2030\nend: 2020\n---\n')
            with self.assertRaisesRegex(ValueError, 'grant ending year'): cv.build_data(root)
            path.write_text('No front matter')
            with self.assertRaisesRegex(ValueError, 'grants front matter'): cv.build_data(root)

    def test_publications_use_website_order_and_author_metadata(self):
        data, _ = cv.build_data()
        papers = data['publications']
        self.assertEqual({p['id'] for p in papers}, {p.stem for p in (cv.ROOT / '_publications').glob('*.md')})
        self.assertEqual([(-p['year'], p['tier']) for p in papers], sorted((-p['year'], p['tier']) for p in papers))
        hybrid = next(p for p in papers if p['id'] == '2026_Mezidi_AR_p-icml_hybridprox')
        self.assertEqual(hybrid['rank'], 'A*')
        self.assertEqual([a['name'] for a in hybrid['authors']], ['A.-R. Mezidi', 'J. Patracone', 'A. Habrard'])
        self.assertTrue(hybrid['authors'][0]['supervised'])
        self.assertTrue(hybrid['authors'][1]['self'])
        self.assertFalse(hybrid['authors'][2]['supervised'])
        self.assertEqual(hybrid['url'], 'https://hal.science/hal-05647774')
        old = next(p for p in papers if p['id'] == '2022_Frecon_J_p-icml_bnn')
        self.assertEqual(old['authors'][0]['name'], 'J. Frecon')
        self.assertTrue(old['authors'][0]['self'])
        self.assertTrue(old['url'].endswith('/download/2022_Frecon_J_p-icml_bnn.pdf'))
        self.assertNotIn('grants', hybrid)

    def test_publication_edits_types_and_unknown_supervision_are_respected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); self.fixture(root)
            path = root / '_publications/2030_example.md'
            item = {'title': 'New paper', 'authors': 'B. Gao and J. Frécon', 'supervised_authors': ['ben-gao'],
                    'publication': 'icml', 'type': 'workshop', 'year': 2030, 'arxiv': 'https://arxiv.org/abs/example'}
            def save(): path.write_text('---\n' + yaml.safe_dump(item, allow_unicode=True) + '---\nExcluded abstract')
            save()
            data, _ = cv.build_data(root)
            paper = data['publications'][0]
            self.assertEqual(paper['title'], 'New paper')
            self.assertEqual(paper['rank'], '')
            self.assertEqual(paper['tier'], 3)
            self.assertTrue(paper['authors'][1]['self'])
            self.assertEqual(paper['url'], item['arxiv'])
            self.assertNotIn('Excluded abstract', str(paper))
            config = cv.load_yaml(root / '_config.yml')
            config['baseurl'] = '/academic'
            (root / '_config.yml').write_text(yaml.safe_dump(config))
            self.assertTrue(cv.website_url(root, config).endswith('/academic'))
            item['supervised_authors'] = ['unknown-student']; save()
            with self.assertRaisesRegex(ValueError, 'Unknown supervised author'): cv.build_data(root)


if __name__ == '__main__':
    unittest.main()
