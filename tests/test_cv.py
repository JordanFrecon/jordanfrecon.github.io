import copy
import importlib.util
from pathlib import Path
import tempfile
import unittest

import yaml

SPEC = importlib.util.spec_from_file_location('build_cv', Path(__file__).parents[1] / 'scripts/build_cv.py')
cv = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(cv)


class CVDataTest(unittest.TestCase):
    def fixture(self, path):
        (path / '_data').mkdir()
        for name in ['_config.yml', 'CNAME', '_data/profile.yml', '_data/timeline.yml']:
            (path / name).write_bytes((cv.ROOT / name).read_bytes())

    def test_all_documented_appointments_are_in_reverse_order(self):
        data, path = cv.build_data()
        source = cv.load_yaml(cv.ROOT / '_data/timeline.yml')
        self.assertEqual(len(data['entries']), len(source))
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
            self.assertEqual(data['entries'][0]['from'], 2028)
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


if __name__ == '__main__':
    unittest.main()
