import styles from './PredictionCard.module.css';

const labels = { home_win: 'Home win', draw: 'Draw', away_win: 'Away win' };

export default function PredictionCard({ prediction, home, away, loading, classReady }) {
  return <section className="card outcomeCard" aria-labelledby="outcome-heading">
    <div className="cardTop"><span className="eyebrow">02 / OUTCOME</span><span className="cardTopNote">MODEL ANALYSIS</span></div>
    {!prediction ? <div className="outcomeEmpty">
      <div className="pitchGraphic" aria-hidden="true"><div className="pitchCircle">✦</div></div>
      <h2 id="outcome-heading">{loading ? 'Analyzing matchup…' : 'Your result starts here'}</h2>
      <p>{loading ? 'The trained model is processing your selection.' : classReady ? 'Choose two clubs from the same league, then run the class prediction.' : 'Browse clubs and prepare a matchup. Predictions will appear when verified model artifacts are available.'}</p>
      {!classReady && <span className={styles.readinessPill}>MODEL NOT READY</span>}
    </div> : <div className="resultContent">
      <h2 id="outcome-heading" className="resultHeading">Match outlook</h2>
      <div className="matchupDisplay"><div><span className="clubBadge">{home.slice(0, 2).toUpperCase()}</span><strong title={home}>{home}</strong><small>HOME</small></div><span className="versus">VS</span><div><span className="clubBadge away">{away.slice(0, 2).toUpperCase()}</span><strong title={away}>{away}</strong><small>AWAY</small></div></div>
      <div className="resultCall"><span>MODEL PICK</span><strong>{labels[prediction.predicted_outcome]}</strong></div>
      {prediction.probabilities ? <div className="probabilityList" aria-label="Outcome probabilities">{Object.entries(labels).map(([key, label]) => <div className="probabilityRow" key={key}><div><span>{label}</span><strong>{(prediction.probabilities[key] * 100).toFixed(1)}%</strong></div><div className="probTrack"><span className={key} style={{ width: `${Math.min(100, Math.max(0, prediction.probabilities[key] * 100))}%` }} /></div></div>)}</div> : <p className="resultNote">This Linear SVM predicts the outcome class only. It has no calibrated probability estimates.</p>}
      {prediction.prediction_probability_disagreement && <p className="resultNote">The model’s predicted class differs from the class with the highest estimated probability.</p>}
      <p className="resultFoot">Uses Elo based proxies where training used bookmaker values. This estimate is not a guarantee.</p>
    </div>}
  </section>;
}
