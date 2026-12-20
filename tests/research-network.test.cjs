const {test} = require('node:test');
const assert = require('node:assert/strict');
const {buildModel, selectNetwork} = require('../assets/js/research-network-model.js');

const fixture = () => ({
  settings: {home_institution: 'home', self_author_names: ['J. Frecon', 'Jordan Frécon', 'J. Patracone', 'Jordan Patracone']},
  institutions: [{id: 'home', name: 'Home', latitude: 45, longitude: 4}, {id: 'lab', name: 'Lab', country: 'France', city: 'Paris', latitude: 48, longitude: 2}],
  students: [{id: 'student', name: 'Student', author_names: ['S. Student'], research_themes: ['physics']}],
  collaborators: [{id: 'a', name: 'Alice', author_names: ['A. Example', 'A. Éxample'], active: true, institution: 'lab'}, {id: 'student', student_id: 'student', institution: 'lab'}, {id: 'unpublished', name: 'New collaborator', active: true}, {id: 'unknown', name: 'Unknown location', author_names: ['U. Location']}],
  publications: [
    {id: 'old', title: 'Old', authors: 'J. Frecon, A. Example and S. Student', year: 2017, type: 'conference'},
    {id: 'edge10', title: 'Ten-year boundary', authors: 'A. Éxample, Jordan Frécon, and S. Student', year: 2018, type: 'journal'},
    {id: 'edge5', title: 'Five-year boundary', authors: 'J. Patracone and A. Example', year: 2023, type: 'preprint'},
    {id: 'current', title: 'Current', authors: 'Jordan Patracone, A. Example, S. Student and U. Location', year: 2027, type: 'conference'},
    {id: 'accepted', title: 'Forthcoming', authors: 'J. Patracone and A. Example', year: 2028, type: 'conference'},
    {id: 'future-preprint', title: 'Not public yet', authors: 'J. Patracone and A. Example', year: 2028, type: 'preprint'},
    {id: 'draft', title: 'Draft', authors: 'J. Patracone and A. Example', year: 2027, type: 'conference', status: 'draft'},
    {id: 'unrelated', title: 'Not a joint paper', authors: 'A. Example and S. Student', year: 2027, type: 'journal'}
  ]
});

test('current-calendar-year windows include their boundary and listed forthcoming accepted papers', () => {
  const model = buildModel(fixture());
  const five = selectNetwork(model, '5', 2027);
  assert.equal(five.startYear, 2023);
  assert.equal(five.publicationCount, 3);
  assert.equal(five.forthcomingCount, 1);
  assert.equal(selectNetwork(model, '10', 2027).publicationCount, 4);
  assert.equal(selectNetwork(model, 'all', 2027).publicationCount, 5);
  assert.equal(selectNetwork(model, '5', 2028).startYear, 2024);
});

test('active status is manual, including unpublished and unlocated collaborators', () => {
  const active = selectNetwork(buildModel(fixture()), 'active', 2027);
  assert.equal(active.peopleCount, 2);
  assert.equal(active.publicationCount, 5);
  assert.equal(active.mapped.length, 1);
  assert.equal(active.unlocatedCount, 1);
  assert.equal(active.institutions.find(g => g.id === 'unverified').people[0].publications.length, 0);
});

test('aliases, student metadata and unique institution counts do not duplicate papers or people', () => {
  const model = buildModel(fixture());
  assert.deepEqual(model.issues, []);
  const result = selectNetwork(model, 'all', 2027);
  const lab = result.institutions.find(g => g.id === 'lab');
  assert.equal(lab.people.length, 2);
  assert.equal(lab.publications.size, 5);
  assert.equal(lab.people.find(p => p.id === 'a').publications.length, 5);
  assert.equal(lab.people.find(p => p.id === 'student').publications.length, 3);
  assert(lab.themes.has('physics'));
  assert.equal(result.peopleCount, 3);
  assert.equal(result.unlocatedCount, 1);
});

test('unregistered authors stay visible without an invented identity or location', () => {
  const data = fixture();
  data.publications.push({id: 'new', title: 'New', authors: 'J. Patracone and X. New', year: 2027, type: 'journal'});
  const model = buildModel(data);
  assert.deepEqual(model.issues, ['Unresolved co-author: X. New']);
  const unverified = selectNetwork(model, 'all', 2027).institutions.find(g => g.id === 'unverified');
  assert(unverified.people.some(p => p.name === 'X. New' && !p.institution));
});

test('historical affiliations split location counts while preserving unique researcher and paper totals', () => {
  const data = fixture();
  data.institutions.push({id: 'previous', name: 'Previous lab', country: 'Italy', city: 'Rome', latitude: 42, longitude: 12});
  data.collaborators[0].affiliation_history = [{institution: 'previous', from: 2017, to: 2018}];
  const model = buildModel(data);
  const historical = selectNetwork(model, 'all', 2027);
  assert.equal(historical.peopleCount, 3);
  assert.equal(historical.publicationCount, 5);
  const previous = historical.institutions.find(g => g.id === 'previous');
  assert.equal(previous.publications.size, 2);
  assert(previous.people[0].historicalAffiliation);
  assert.equal(historical.institutions.find(g => g.id === 'lab').publications.size, 5);
  assert(!selectNetwork(model, 'active', 2027).institutions.some(g => g.id === 'previous'));
});

test('ambiguous researcher aliases fail explicitly rather than merging identities', () => {
  const data = fixture();
  data.collaborators.push({id: 'collision', name: 'Someone else', author_names: ['A. Example']});
  assert.throws(() => buildModel(data), /Ambiguous author alias/);
});

test('excluded institutions disappear from every view while cross-institution papers and source metadata remain', () => {
  const data = fixture();
  data.settings.excluded_institutions = ['lab'];
  const model = buildModel(data);
  assert(model.people.has('a'));
  assert(model.publications.find(p => p.id === 'current').authorIds.includes('a'));
  for (const filter of ['5', '10', 'all']) {
    const network = selectNetwork(model, filter, 2027);
    assert(!network.institutions.some(g => g.id === 'lab'));
    assert.equal(network.peopleCount, 1);
    assert.equal(network.publicationCount, 1);
    assert.equal(network.institutions[0].people[0].id, 'unknown');
  }
  const active = selectNetwork(model, 'active', 2027);
  assert.equal(active.peopleCount, 1);
  assert.equal(active.publicationCount, 0);
  assert.equal(active.institutions[0].people[0].id, 'unpublished');
});
