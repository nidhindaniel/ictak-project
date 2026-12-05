'use client';

import { useEffect, useRef, useState } from 'react';
import Header from '../components/Header';
import TeamCombobox from '../components/TeamCombobox';
import PredictionCard from '../components/PredictionCard';
import TeamComparison from '../components/TeamComparison';
import { apiRequest, isValidPrediction } from '../lib/api';

export default function HomePage() {
  const [leagues, setLeagues] = useState([]);
  const [league, setLeague] = useState('');
  const [teams, setTeams] = useState([]);
  const [home, setHome] = useState('');
  const [away, setAway] = useState('');
  const [prediction, setPrediction] = useState(null);
  const [classReady, setClassReady] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const generation = useRef(0);

  useEffect(() => {
    const controller = new AbortController();
    apiRequest('/leagues', { signal: controller.signal }).then((data) => {
      if (!Array.isArray(data?.leagues)) throw new Error('Invalid league response.');
      setLeagues(data.leagues);
    }).catch((err) => { if (err.name !== 'AbortError') setError(err.message); });
    apiRequest('/health', { signal: controller.signal, acceptUnavailable: true }).then((data) => setClassReady(data.class_prediction_ready === true)).catch(() => setClassReady(false));
    return () => controller.abort();
  }, []);

  useEffect(() => {
    if (!league) { setTeams([]); return; }
    const controller = new AbortController();
    apiRequest(`/teams?${new URLSearchParams({ league })}`, { signal: controller.signal }).then((data) => {
      if (!Array.isArray(data?.teams) || data.league !== league) throw new Error('Invalid team response.');
      setTeams(data.teams);
    }).catch((err) => { if (err.name !== 'AbortError') setError(err.message); });
    return () => controller.abort();
  }, [league]);

  function invalidate() { generation.current += 1; setPrediction(null); setError(''); setLoading(false); }
  function changeLeague(value) { invalidate(); setLeague(value); setTeams([]); setHome(''); setAway(''); }
  function changeHome(value) { invalidate(); setHome(value); if (away === value) setAway(''); }
  function changeAway(value) { invalidate(); setAway(value); }
  function swap() { invalidate(); setHome(away); setAway(home); }
  async function submit(event) {
    event.preventDefault();
    if (!league || !home || !away || home === away || loading) return;
    const current = ++generation.current;
    setLoading(true); setError(''); setPrediction(null);
    try {
      const data = await apiRequest('/predict', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ league, home_team: home, away_team: away }) });
      if (!isValidPrediction(data, league, home, away)) throw new Error('Invalid prediction response.');
      if (current === generation.current) setPrediction(data);
    } catch (err) { if (current === generation.current) setError(err.name === 'AbortError' ? 'The request timed out. Please retry.' : err.message); }
    finally { if (current === generation.current) setLoading(false); }
  }

  return <div id="top"><Header /><main className="shell">
    <div className="hero"><div><span className="eyebrow accent">FOOTBALL / MATCH ANALYSIS</span><h1>Predict the <em>next match.</em></h1><p>Browse clubs in the fixed season snapshot and prepare a matchup for the trained model.</p></div><div className="heroAside"><span>{leagues.length ? `01 — ${String(leagues.length).padStart(2, '0')}` : '—'}</span><strong>LEAGUES IN THE DATASET</strong><span className="heroLine" /></div></div>
    <div id="predictor" className="mainGrid"><section className="card selectorCard" aria-labelledby="selector-heading"><div className="cardTop"><span className="eyebrow">01 / BUILD YOUR MATCH</span><span className="cardTopNote">SAME LEAGUE ONLY</span></div><h2 id="selector-heading">Choose your clubs</h2><p className="sectionIntro">Select a league, then pick a home and away side.</p>
      <form onSubmit={submit}><label className="fieldLabel" htmlFor="league">League</label><div className="selectWrap"><select id="league" value={league} onChange={(event) => changeLeague(event.target.value)}><option value="">Select a league</option>{leagues.map((item) => <option key={item.name} value={item.name}>{item.name} · {item.team_count} teams</option>)}</select><span aria-hidden="true">⌄</span></div>
        <div className="selectionDivider"><span>HOME SIDE</span><span>AWAY SIDE</span></div>
        <TeamCombobox label="Home team" hint="Plays at home" teams={teams} value={home} onChange={changeHome} disabled={!league || !teams.length} />
        <div className="swapRow"><button type="button" className="swapButton" onClick={swap} disabled={!home || !away} aria-label="Swap home and away teams">⇅ <span>SWAP SIDES</span></button></div>
        <TeamCombobox label="Away team" hint="Plays away" teams={teams} value={away} onChange={changeAway} disabled={!home} excluded={home} />
        <button className="predictButton" type="submit" disabled={!home || !away || !classReady || loading}>{loading ? 'ANALYZING…' : 'PREDICT MATCH'}<span aria-hidden="true">↗</span></button>
        <p className="formNote">{!classReady ? 'Prediction is paused until the saved model is ready.' : 'Class prediction only. This model does not provide probabilities.'}</p>
        {error && <div className="errorBox" role="alert">{error} <button type="button" onClick={() => setError('')}>Dismiss</button></div>}
      </form></section>
      <PredictionCard prediction={prediction} home={home} away={away} loading={loading} classReady={classReady} />
    </div>
    <TeamComparison prediction={prediction} />
    <section id="methodology" className="methodology"><div><span className="eyebrow accent">THE METHOD</span><h2>What goes into the call.</h2></div><div className="methodGrid"><article><span>01</span><h3>Club snapshot</h3><p>Elo rating, recent form and match statistics come from a fixed CSV. They do not update with live fixtures.</p></article><article><span>02</span><h3>Match features</h3><p>Home advantage and Elo based proxy fields are combined with both clubs’ statistics in a fixed feature order.</p></article><article><span>03</span><h3>Saved model</h3><p>The notebook’s imputer adds six missing-value indicators before the saved scaler and SVM. The SVM predicts a class but has no probability output.</p></article></div></section>
  </main><footer className="siteFooter"><div className="shell"><strong>matchpredictor</strong><span>ICTAK final data science project · Static 2026 dataset</span><a href="#top">BACK TO TOP ↑</a></div></footer></div>;
}
