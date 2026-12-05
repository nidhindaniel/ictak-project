import test from 'node:test';
import assert from 'node:assert/strict';
import { normalizeName, searchTeams } from '../lib/teamSearch.js';

const teams = ['Arsenal', 'Manchester City', 'Liverpool', 'Atlético Madrid'].map((name) => ({ name }));
test('normalization handles case, accents and punctuation', () => {
  assert.equal(normalizeName('  ATLÉTICO - Madrid!  '), 'atletico madrid');
});
test('fuzzy search returns canonical club names', () => {
  assert.equal(searchTeams(teams, 'arsnal')[0].name, 'Arsenal');
  assert.equal(searchTeams(teams, 'manchster city')[0].name, 'Manchester City');
  assert.equal(searchTeams(teams, 'livrpool')[0].name, 'Liverpool');
  assert.equal(searchTeams(teams, 'atletico')[0].name, 'Atlético Madrid');
});
test('exclusion and empty query', () => {
  assert.equal(searchTeams(teams, '', 'Arsenal').length, 3);
  assert.ok(searchTeams(teams, 'arsnal', 'Arsenal').every((team) => team.name !== 'Arsenal'));
  assert.equal(searchTeams(teams, 'zzzzzz').length, 0);
});
