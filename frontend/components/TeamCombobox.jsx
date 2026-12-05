'use client';

import { useEffect, useId, useRef, useState } from 'react';
import { searchTeams } from '../lib/teamSearch';

export default function TeamCombobox({ label, hint, teams, value, onChange, disabled, excluded = '' }) {
  const id = useId();
  const wrap = useRef(null);
  const typing = useRef(false);
  const [query, setQuery] = useState('');
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const results = searchTeams(teams, query, excluded);
  useEffect(() => { if (typing.current) { typing.current = false; return; } setQuery(value || ''); setOpen(false); setActive(0); }, [value, teams]);
  useEffect(() => {
    const close = (event) => { if (!wrap.current?.contains(event.target)) setOpen(false); };
    document.addEventListener('pointerdown', close);
    return () => document.removeEventListener('pointerdown', close);
  }, []);
  function select(team) { onChange(team.name); setQuery(team.name); setOpen(false); }
  function handleKeyDown(event) {
    if (event.key === 'ArrowDown') { event.preventDefault(); setOpen(true); setActive((current) => Math.min(current + 1, results.length - 1)); }
    if (event.key === 'ArrowUp') { event.preventDefault(); setOpen(true); setActive((current) => Math.max(current - 1, 0)); }
    if (event.key === 'Enter' && open && results[active]) { event.preventDefault(); select(results[active]); }
    if (event.key === 'Escape') setOpen(false);
    if (event.key === 'Tab') setOpen(false);
  }
  return <div className="teamField" ref={wrap}>
    <label htmlFor={id} className="fieldLabel">{label}</label>
    <span className="fieldHint">{hint}</span>
    <div className="comboShell">
      <input id={id} role="combobox" aria-autocomplete="list" aria-expanded={open} aria-controls={`${id}-list`} aria-activedescendant={open && results[active] ? `${id}-option-${active}` : undefined} autoComplete="off" placeholder={disabled ? 'Select a league first' : 'Search clubs'} value={query} disabled={disabled} onFocus={() => setOpen(true)} onChange={(event) => { setQuery(event.target.value); setActive(0); setOpen(true); if (value) { typing.current = true; onChange(''); } }} onKeyDown={handleKeyDown} />
      {query && !disabled ? <button className="clearButton" type="button" aria-label={`Clear ${label}`} onClick={() => { setQuery(''); onChange(''); setOpen(true); }}>×</button> : <span className="inputChevron" aria-hidden="true">⌄</span>}
    </div>
    {open && !disabled && <div id={`${id}-list`} className="comboList" role="listbox" aria-label={`${label} choices`}>
      {results.length ? results.map((team, index) => <button id={`${id}-option-${index}`} key={team.name} type="button" role="option" aria-selected={value === team.name} className={`comboOption ${index === active ? 'isActive' : ''}`} onMouseDown={(event) => event.preventDefault()} onClick={() => select(team)}><span className="miniBadge" aria-hidden="true">{team.name.slice(0, 2).toUpperCase()}</span>{team.name}</button>) : <div className="noResults">No matching clubs</div>}
    </div>}
    <span className="srOnly" aria-live="polite">{open ? `${results.length} clubs found` : ''}</span>
  </div>;
}
