import Fuse from 'fuse.js';

export function normalizeName(value) {
  return value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim().replace(/\s+/g, ' ');
}

export function searchTeams(teams, query, excluded = '') {
  const eligible = teams.filter((team) => team.name !== excluded).map((team) => ({ ...team, searchName: normalizeName(team.name), aliases: [] }));
  const needle = normalizeName(query);
  if (!needle) return eligible.sort((a, b) => a.name.localeCompare(b.name));
  const fuse = new Fuse(eligible, { keys: ['searchName', 'aliases'], threshold: 0.4, ignoreLocation: true, includeScore: true });
  return fuse.search(needle).sort((a, b) => {
    const rank = (item) => item.item.searchName === needle ? 0 : item.item.searchName.startsWith(needle) ? 1 : 2;
    return rank(a) - rank(b) || a.score - b.score || a.item.name.localeCompare(b.item.name);
  }).map((result) => result.item);
}
