import copy
from datetime import date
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
    def test_short_cv_derives_a_bounded_research_selection_from_shared_records(self):
        data, _ = cv.build_data()
        short = data['short_cv']
        expected = [paper['id'] for paper in data['publications'] if paper['selected'] and paper['type'] != 'thesis'][:3]
        self.assertEqual([paper['id'] for paper in short['publications']], expected)
        self.assertLessEqual(len(short['grants']), 5)
        featured = [grant['id'] for grant in data['grants'] if grant['featured'] and
                    (grant['to'] is None or grant['to'] >= date.today().year)]
        self.assertEqual([grant['id'] for grant in short['grants'][:len(featured)]], featured)
        self.assertTrue(all(grant['role'] in {'PI', 'Co-PI'} for grant in short['grants']))
        self.assertEqual([entry['id'] for entry in short['career']], [entry['id'] for entry in data['entries']])
        self.assertEqual([entry['lines'] for entry in short['career']], [entry['lines'][:1] for entry in data['entries']])
        self.assertTrue(all('intern' not in entry['title'].lower() for entry in short['supervision']))
        self.assertLessEqual(len(short['lectures']), 2)

    def test_short_cv_selection_updates_automatically_and_cannot_overwrite_full_cv(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); self.fixture(root)
            for year in range(2030, 2034):
                item = {'title': f'Selected paper {year}', 'authors': 'J. Patracone', 'publication': 'icml',
                        'year': year, 'status': 'accepted', 'selected': True}
                (root / f'_publications/{year}_selected.md').write_text('---\n' + yaml.safe_dump(item) + '---\n')
            data, _ = cv.build_data(root)
            self.assertEqual([paper['year'] for paper in data['short_cv']['publications']], [2033, 2032, 2031])
            item['selected'] = False
            (root / '_publications/2033_selected.md').write_text('---\n' + yaml.safe_dump(item) + '---\n')
            data, _ = cv.build_data(root)
            self.assertEqual([paper['year'] for paper in data['short_cv']['publications']], [2032, 2031, 2030])
            profile = cv.load_yaml(root / '_data/profile.yml')
            profile['short_cv_pdf'] = profile['cv_pdf']
            (root / '_data/profile.yml').write_text(yaml.safe_dump(profile))
            with self.assertRaisesRegex(ValueError, 'different PDF paths'):
                cv.build_data(root)

    def fixture(self, path):
        (path / '_data').mkdir()
        for name in ['_config.yml', 'CNAME', '_data/profile.yml', '_data/timeline.yml', '_data/venues.yml', '_data/students.yml', '_data/publication_sources.yml',
                     '_data/invited_talks.yaml', '_data/presentations.yaml', '_data/scientific_animation.yaml', '_data/responsibilities.yaml',
                     '_data/reviews.yaml', '_data/dissemination.yaml', '_data/teaching.yml', '_data/teaching_load.yml', '_data/teaching_load_translations.yml', '_data/teaching_timeline.yml']:
            (path / name).write_bytes((cv.ROOT / name).read_bytes())
        shutil.copytree(cv.ROOT / '_grants', path / '_grants')
        shutil.copytree(cv.ROOT / '_publications', path / '_publications')
        shutil.copytree(cv.ROOT / '_research', path / '_research')
        shutil.copytree(cv.ROOT / '_courses', path / '_courses')

    def test_all_documented_appointments_are_in_reverse_order(self):
        data, path = cv.build_data()
        source = cv.load_yaml(cv.ROOT / '_data/timeline.yml')
        groups = [s.get('position_group') or s['id'] for s in source]
        self.assertEqual(len(data['entries']), len(set(groups)))
        self.assertEqual({id for e in data['entries'] for id in e['source_ids']}, {e['id'] for e in source})
        combined = next(e for e in data['entries'] if 'malice-2023' in e['source_ids'])
        self.assertEqual(set(combined['source_ids']), {'malice-2023', 'data-intelligence-2022'})
        self.assertEqual(combined['from'], min(e['from'] for e in source if e['id'] in combined['source_ids']))
        litis = next(e for e in data['entries'] if e['id'] == 'litis-2020')
        self.assertIn('LITIS · INSA Rouen Normandie', litis['lines'])
        self.assertEqual([e['from'] for e in data['entries']], sorted([e['from'] for e in data['entries']], reverse=True))
        external = next(e for e in data['entries'] if e['id'] == 'iit-external-2021')
        self.assertEqual(external['from'], 2021)
        self.assertEqual(external['to'], 2021)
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
            self.assertEqual(data['professional_title'], 'Professor in machine learning')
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
        source = {p.stem: item for p, item in cv.collection_records(cv.ROOT, 'grants')}
        self.assertEqual([g['role'] for g in data['grants']], sorted((item['role'] for item in source.values()), key={'PI': 0, 'Co-PI': 1, 'Partner': 2}.get))
        for role in ['PI', 'Co-PI', 'Partner']:
            starts = [g['from'] for g in data['grants'] if g['role'] == role]
            self.assertEqual(starts, sorted(starts, reverse=True))
        for id, grant in grants.items():
            self.assertEqual(grant['amount'], str(source[id]['amount']) if source[id].get('amount') is not None else '')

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
        self.assertEqual(hybrid['url'], 'https://proceedings.mlr.press/v306/mezidi26a.html')
        old = next(p for p in papers if p['id'] == '2022_Frecon_J_p-icml_bnn')
        self.assertEqual(old['authors'][0]['name'], 'J. Frecon')
        self.assertTrue(old['authors'][0]['self'])
        self.assertEqual(old['url'], 'https://proceedings.mlr.press/v162/frecon22a.html')
        self.assertNotIn('grants', hybrid)

    def test_publication_summary_excludes_manuscripts_and_keeps_workshops_separate(self):
        def paper(kind, category, rank='', status='published'):
            return {'type': kind, 'category': category, 'rank': rank, 'status': status}
        summary = cv.publication_summary([
            paper('journal', 'journals', 'Q1'),
            paper('journal', 'journals', 'Q2'),
            paper('journal', 'journals', 'Q3'),
            paper('journal', 'journals'),
            paper('conference', 'conferences', 'A*', 'accepted'),
            paper('conference', 'conferences', 'A'),
            paper('conference', 'conferences', 'B'),
            paper('conference', 'conferences', 'C'),
            paper('conference', 'conferences'),
            paper('workshop', 'other'),
            paper('thesis', 'other'),
            paper('preprint', 'preprints'),
            paper('conference', 'preprints', 'A*', 'under_review'),
            paper('conference', 'preprints', 'A*', 'unconfirmed'),
        ])
        self.assertEqual(summary, {'journals': 4, 'journal_ranks': {'Q1': 1, 'Q2': 1, 'Other': 2}, 'conferences': 5,
                                  'conference_ranks': {'A*': 1, 'A': 1, 'B': 1, 'Other': 2}})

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

    def test_full_cv_uses_shared_sections_and_preserves_supervision_periods(self):
        data, _ = cv.build_data()
        self.assertEqual(len(data['research_interests']), sum(r.get('status') == 'present' for p, r in cv.collection_records(cv.ROOT, 'research', title_key='name')))
        themes = data['research_interests']
        self.assertEqual([theme['order'] for theme in themes], sorted(theme['order'] for theme in themes))
        self.assertEqual(themes[0]['title'], 'Structured neural architectures')
        self.assertEqual(themes[0]['url'], cv.website_url(cv.ROOT, cv.load_yaml(cv.ROOT / '_config.yml')) + '/research/deep-learning')
        self.assertNotIn('Fetal heart rate analysis', [theme['title'] for theme in themes])
        sections = {s['title']: s for s in data['sections']}
        self.assertEqual(list(sections), ['Research supervision', 'Invited talks and seminars', 'Academic service', 'Teaching'])
        self.assertEqual([s['title'] for s in data['document']], ['Research interests', 'Education and professional experience',
                         'Research funding and projects', 'Research supervision', 'Publications', 'Invited talks and seminars', 'Academic service', 'Teaching'])
        self.assertEqual(sum(len(s['entries']) for s in data['document'] if s['kind'] == 'timeline'), len(data['entries']))
        supervision = sections['Research supervision']
        rows = [r for g in supervision['groups'] for r in g['rows']]
        students = cv.load_yaml(cv.ROOT / '_data/students.yml')
        self.assertEqual(len(rows), len(students))
        self.assertEqual(len([r for r in rows if r['title'] == 'Abdel-Rahim Mezidi']), 2)
        matthieu = next(r for r in rows if r['title'] == 'Matthieu Muller')
        self.assertEqual(matthieu['period'], 'February 2026 - Present')
        self.assertNotIn('0 publications', str(supervision))
        self.assertNotIn('profile_url', str(supervision))
        self.assertNotIn(students[0]['title'], str(supervision))
        ben = next(r for r in rows if r['title'] == 'Ben Gao')
        self.assertIn('Selected outcomes:', ' '.join(ben['lines']))
        self.assertIn('ICLR 2027', ' '.join(ben['lines']))
        self.assertNotIn('(accepted)', ' '.join(ben['lines']))
        diego = next(r for r in rows if r['title'] == 'Diego Pinto-Suarez')
        self.assertTrue(any(line.startswith('Selected ') for line in diego['lines']))
        self.assertTrue(any(g['title'] == 'Postdoctoral researchers - former' for g in supervision['groups']))
        self.assertEqual(cv.academic_period(['2022-2023', '2023-2024', '2025-2026']), '2022 - 2024, 2025 - 2026')

    def test_activities_omit_upcoming_lectures_and_merge_duplicate_reviewing(self):
        lectures, events, service, outreach = cv.activity_sections(cv.ROOT, 'https://example.test', date(2026, 12, 21))
        lecture_ids = {r['id'] for r in lectures['groups'][0]['rows']}
        self.assertNotIn('2027-sampta', lecture_ids)
        self.assertIn('2019-iit-riken', lecture_ids)
        self.assertIn('2026-mlds-deds', lecture_ids)
        early, _, _, _ = cv.activity_sections(cv.ROOT, None, date(2026, 3, 1))
        self.assertNotIn('2026-piml-day', {r['id'] for r in early['groups'][0]['rows']})
        journal = next(r for r in service['groups'][0]['rows'] if r['title'] == 'Journals')
        self.assertEqual(journal['lines'][0].count('IEEE TSP ('), 1)

    def test_website_teaching_timeline_uses_cv_periods_roles_and_source_groups(self):
        data, _ = cv.build_data()
        timeline = cv.teaching_timeline_data(cv.ROOT, data)['experiences']
        self.assertEqual([entry['period'] for entry in timeline], ['2022 - Present', '2021 - 2022', '2013 - 2016'])
        self.assertEqual(timeline[0]['position'], data['professional_title'].split(' in ')[0])
        self.assertIn('Postdoctoral researcher', timeline[1]['position'])
        self.assertEqual(timeline[1]['appointment_period'], '2020 - 2022')
        self.assertEqual(timeline[2]['appointment_period'], '2013 - 2016')
        self.assertIn('ENS de Lyon', timeline[2]['title'])
        self.assertIn('Université Claude Bernard Lyon 1', timeline[2]['title'])
        cv_ids = {row['id'] for group in data['document'][-1]['groups'] for row in group['rows'] if group['format'] != 'earlier'}
        cv_ids.update(row['id'] for group in data['document'][-1]['groups'] if group['format'] == 'earlier'
                      for summary in group['rows'] for row in summary['course_details'])
        self.assertEqual({row['id'] for entry in timeline for group in entry['groups'] for row in group['rows']}, cv_ids)
        import json
        public = json.dumps(timeline)
        for field in ['eqTD', 'required_eqtd', 'load_reductions', 'annual_hours']:
            self.assertNotIn(field, public)
        self.assertTrue(all(not row['url'] or row['url'].startswith('/') for entry in timeline for group in entry['groups'] for row in group['rows']))

    def test_website_teaching_export_refreshes_from_shared_sources_without_a_pdf_build(self):
        import json
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); self.fixture(root)
            shutil.copytree(cv.ROOT / 'images/logos', root / 'images/logos')
            legacy = cv.load_yaml(root / '_data/teaching.yml')
            next(row for row in legacy if row['id'] == '2021-dataScience')['title'] = 'Updated teaching subject'
            (root / '_data/teaching.yml').write_text(yaml.safe_dump(legacy))
            labels = cv.load_yaml(root / '_data/teaching_load_translations.yml')
            labels['responsibilities']['Data Science (1)'] = 'Updated coordination'
            (root / '_data/teaching_load_translations.yml').write_text(yaml.safe_dump(labels))
            cv.build(root, data_only=True)
            output = root / '_data/generated_teaching.json'
            exported = output.read_text()
            self.assertIn('Updated teaching subject', exported)
            self.assertIn('Updated coordination', exported)
            self.assertEqual(len(json.loads(exported)['experiences']), 3)
            modified = output.stat().st_mtime_ns
            cv.build(root, data_only=True)
            self.assertEqual(output.stat().st_mtime_ns, modified)
            self.assertFalse((root / 'assets/cv/Jordan_Patracone_CV.pdf').exists())

    def test_teaching_uses_tracker_translations_and_earlier_records_without_private_totals(self):
        teaching = cv.teaching_data(cv.ROOT, 'https://example.test/cv', 'Télécom Saint-Etienne')
        rows = [r for g in teaching['groups'] for r in g['rows']]
        earlier = [detail for g in teaching['groups'] if g['format'] == 'earlier' for summary in g['rows'] for detail in summary['course_details']]
        self.assertTrue(any(r['title'] == 'C programming, algorithms and data structures' for r in rows))
        self.assertTrue(any(r['title'] == 'Electromagnetism' and r['level'] == 'BSc 1' for r in earlier))
        self.assertEqual(teaching['parts'], ['Teaching coordination', 'Courses taught', 'Project and internship supervision', 'Earlier teaching experience'])
        self.assertFalse(any(g['title'] == 'Course materials' for g in teaching['groups']))
        materials = {link['url'] for row in rows for link in row['links']}
        materials.update(row['url'] for row in rows if row['url'].startswith('https://example.test/cv/courses/'))
        expected = {'https://example.test/cv/courses/' + p.stem for p, c in cv.collection_records(cv.ROOT, 'courses') if not c.get('hidden')}
        self.assertEqual(materials, expected)
        self.assertTrue(all(url.startswith('https://example.test/cv/courses/') for url in materials))
        self.assertTrue(any(g['title'].startswith('Course and block coordination') for g in teaching['groups']))
        self.assertNotIn('load_reductions', str(teaching))
        self.assertNotIn('eqTD', str(teaching))
        first = next(r for r in rows if r['title'] == 'Algorithms and data structures')
        second = next(r for r in rows if r['title'] == 'C programming, algorithms and data structures')
        self.assertEqual(first['url'], second['url'])
        self.assertNotEqual(first['sources'], second['sources'])
        self.assertEqual(first['level'], 'BSc 3')
        self.assertEqual(next(r for r in earlier if 'physics agrégation' in r['title'])['level'], '')
        self.assertTrue(any('Electromagnetism (BSc 1)' in ' '.join(r['lines']) for g in teaching['groups'] if g['format'] == 'earlier' for r in g['rows']))

    def test_teaching_preserves_every_source_record_once_and_merges_only_known_aliases(self):
        teaching = cv.teaching_data(cv.ROOT, None, 'Télécom Saint-Etienne')
        tracker = cv.load_yaml(cv.ROOT / '_data/teaching_load.yml')
        covered = {year['year'] for year in tracker['years']}
        expected = set()
        for year in tracker['years']:
            expected.update(f'tracker:{year["year"]}:{index}' for index, row in enumerate(year['courses']))
            expected.update(f'duty:{year["year"]}:{index}' for index, row in enumerate(year.get('institutional_duties', [])))
        expected.update('legacy:' + str(row.get('id', index)) for index, row in enumerate(cv.load_yaml(cv.ROOT / '_data/teaching.yml')) if row['year'] not in covered)
        rows = [r for g in teaching['groups'] for r in g['rows']]
        actual = [source for row in rows for source in row['sources']]
        self.assertEqual(set(actual), expected)
        self.assertEqual(len(actual), len(set(actual)))
        duty_rows = [r for g in teaching['groups'] if g['format'] == 'responsibilities' for r in g['rows']]
        self.assertEqual(len([r for r in duty_rows if r['title'] == 'Digital technologies and communications']), 1)
        self.assertEqual(next(r for r in duty_rows if r['title'] == 'Digital technologies and communications')['period'], '2024 - 2027')
        self.assertEqual(next(r for r in duty_rows if r['title'] == 'Work-study programme, MSc 2')['period'], '2022 - 2026')
        self.assertTrue(any(r['title'] == 'Data science' for r in duty_rows))
        self.assertTrue(any(r['title'] == 'Data science and engineering' for r in duty_rows))
        activities = next(g for g in teaching['groups'] if g['part'] == 'Project and internship supervision')['rows']
        self.assertTrue(any(r['title'] == 'Big data project' for r in activities))
        self.assertTrue(any(r['title'] == 'Work-study supervision' for r in activities))

    def test_teaching_additions_keep_gaps_unknown_levels_and_unmatched_authorship(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); self.fixture(root)
            tracker = cv.load_yaml(root / '_data/teaching_load.yml')
            tracker['years'].append({'year': '2028-2029', 'courses': [
                {'title': 'Algorithmique et structures de données', 'component': 'Télécom', 'program': 'FISE 1'},
                {'title': 'New subject', 'component': 'Télécom', 'program': 'Undocumented programme'},
                {'title': 'New research activity', 'component': 'Télécom', 'program': 'FISE 3', 'activity': 'project'}], 'institutional_duties': []})
            (root / '_data/teaching_load.yml').write_text(yaml.safe_dump(tracker))
            (root / '_courses/new-materials.md').write_text('---\ntitle: New authored materials\nyear: MSc 2\n---\n')
            teaching = cv.teaching_data(root, 'https://example.test', 'Télécom Saint-Etienne')
            rows = [r for g in teaching['groups'] for r in g['rows']]
            algorithms = next(r for r in rows if r['title'] == 'Algorithms and data structures')
            self.assertEqual(algorithms['period'], '2022 - 2027, 2028 - 2029')
            self.assertEqual(next(r for r in rows if r['title'] == 'New subject')['level'], '')
            self.assertTrue(any(r['title'] == 'New research activity' for g in teaching['groups'] if g['part'] == 'Project and internship supervision' for r in g['rows']))
            self.assertFalse(any(r['title'] == 'New authored materials' for r in rows))
            self.assertTrue(any(m['title'] == 'New authored materials' for m in teaching['additional_materials']))
            __import__('json').dumps(teaching)

    def test_teaching_hours_distinguish_contact_time_credit_and_missing_values(self):
        self.assertEqual(cv.teaching_hours({'hours': {'CM': 10, 'TD': 5, 'TP': 2}}, 1.5), (17, 22))
        self.assertEqual(cv.teaching_hours({'hours': {'CM': 10, 'TD': 5}}, 1.5), (None, None))
        self.assertEqual(cv.teaching_hours({'hours': 20}), (None, None))
        self.assertEqual(cv.teaching_hours({'hours': 20, 'hours_unit': 'contact'}), (20, None))
        self.assertEqual(cv.teaching_hours({'eqTD': 20}), (None, 20))
        annual, label = cv.annual_teaching_hours({'2022-2023': {'contact': [10, 5], 'eqtd': [15, 5]}, '2023-2024': {'contact': [25], 'eqtd': [30]}})
        self.assertEqual(label, '15-25')
        self.assertEqual(annual[0]['contact'], 15)
        self.assertEqual(annual[0]['eqtd'], 20)
        self.assertEqual(cv.annual_teaching_hours({'2022-2023': {'contact': [None], 'eqtd': [20]}})[1], '20 EqTD')
        self.assertEqual(cv.annual_teaching_hours({'2022-2023': {'contact': [10], 'eqtd': [15]}, '2023-2024': {'contact': [None], 'eqtd': [None]}})[1], '10*')
        with self.assertRaisesRegex(ValueError, 'Teaching hours'):
            cv.teaching_hours({'hours': {'CM': -1, 'TD': 0, 'TP': 0}}, 1.5)

    def test_shared_full_cv_sources_update_without_duplicate_content(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); self.fixture(root)
            responsibilities = cv.load_yaml(root / '_data/responsibilities.yaml')
            responsibilities[0]['role'] = 'Updated institutional role'
            (root / '_data/responsibilities.yaml').write_text(yaml.safe_dump(responsibilities))
            translations = cv.load_yaml(root / '_data/teaching_load_translations.yml')
            translations['courses']['Langage C, Algorithmie et structures de données']['en'] = 'Updated English course'
            (root / '_data/teaching_load_translations.yml').write_text(yaml.safe_dump(translations))
            (root / '_courses/hidden-example.md').write_text('---\ntitle: Hidden draft course\nhidden: true\n---\n')
            data, _ = cv.build_data(root)
            self.assertIn('Updated institutional role', str(data['sections']))
            self.assertIn('Updated English course', str(data['sections']))
            self.assertNotIn('Hidden draft course', str(data['sections']))

    def test_scoped_funding_and_publication_categories(self):
        data, _ = cv.build_data()
        raw_grants = {p.stem: g for p, g in cv.collection_records(cv.ROOT, 'grants')}
        for grant in data['grants']:
            source = raw_grants[grant['id']]
            if not source.get('team_amount') and not source.get('consortium_amount') and source.get('amount_scope') not in {'team', 'consortium'}:
                self.assertFalse(grant['funding'])
        dynamo = next(g for g in data['grants'] if g['title'] == 'DYNAMO')
        self.assertEqual(dynamo['scientific_role'], 'Founder and scientific coordinator')
        self.assertIn('IIT Genoa', dynamo['scientific_context'])
        service_rows = [r for s in data['sections'] if s['title'] == 'Academic service' for g in s['groups'] for r in g['rows']]
        self.assertFalse(any(r['id'] == dynamo['responsibility_id'] for r in service_rows))
        grouped = [p for g in data['publication_groups'] for p in g['papers']]
        self.assertEqual(len(grouped), sum(p['type'] != 'thesis' for p in data['publications']))
        self.assertFalse(any(p['type'] == 'thesis' for p in grouped))
        dated_papers = cv.publication_data(cv.ROOT, cv.load_yaml(cv.ROOT / '_config.yml'), date(2026, 12, 21))
        accepted = next(p for p in dated_papers if p['id'] == '2026_Gao_B_p-iclr_hedgeDM')
        self.assertEqual(accepted['status'], 'accepted')
        self.assertEqual(accepted['category'], 'conferences')
        self.assertEqual(accepted['status_label'], '')
        for group in data['publication_groups']:
            self.assertEqual([p['year'] for p in group['papers']], sorted((p['year'] for p in group['papers']), reverse=True))
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); self.fixture(root)
            path = root / '_grants/2030_scoped.md'
            path.write_text('---\ntitle: Scoped funding\nrole: PI\nstart: 2030\nend: 2034\nconsortium_amount: €500k\nteam_amount: €80k\n---\n')
            grants = cv.grant_data(root)
            self.assertEqual(grants[0]['funding'], ['Consortium budget: €500k', 'Team funding: €80k'])
        intern = {'year': 2030, 'month': 'April-July'}
        self.assertEqual(cv.supervision_status(intern, date(2030, 5, 1)), 'current')
        self.assertEqual(cv.supervision_status(intern, date(2030, 12, 1)), 'past')
        self.assertEqual(cv.supervision_status(intern, date(2029, 12, 1)), 'upcoming')


if __name__ == '__main__':
    unittest.main()
