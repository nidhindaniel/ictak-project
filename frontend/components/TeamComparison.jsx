const metrics = [
  ['Elo', 'Elo rating'], ['Form3', 'Form (last 3)'], ['Form5', 'Form (last 5)'],
  ['Shots_Avg5', 'Shots average'], ['Target_Avg5', 'Shots on target'], ['Corners_Avg5', 'Corners average'],
  ['Yellow_Avg5', 'Yellow cards average'], ['HT_Avg5', 'HT average (last 5)'],
];

export default function TeamComparison({ prediction }) {
  if (!prediction) return null;
  const { home, away } = prediction.team_stats;
  return <section className="card comparisonCard" aria-labelledby="comparison-heading">
    <div className="comparisonHead"><div><span className="eyebrow">03 / TEAM SNAPSHOT</span><h2 id="comparison-heading">Side by side</h2></div><span>From the 2026 static dataset</span></div>
    <div className="comparisonNames"><strong>{prediction.home_team}</strong><span>METRIC</span><strong>{prediction.away_team}</strong></div>
    <div className="metricRows">{metrics.map(([key, label]) => {
      const first = home[key], second = away[key], total = Math.max(first + second, 0.001);
      return <div className="metricRow" key={key}><strong>{Number(first.toFixed(2))}</strong><div><span>{label}</span><div className="metricBars"><i style={{ width: `${100 * first / total}%` }} /><i style={{ width: `${100 * second / total}%` }} /></div></div><strong>{Number(second.toFixed(2))}</strong></div>;
    })}</div>
    <p className="comparisonNote">Bars compare clubs within each metric only. A higher value is not always better.</p>
  </section>;
}
