export async function apiRequest(path, options = {}) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 10000);
  const { acceptUnavailable = false, signal, ...fetchOptions } = options;
  if (signal) signal.addEventListener('abort', () => controller.abort(), { once: true });
  try {
    const response = await fetch(`/api${path}`, { ...fetchOptions, signal: controller.signal });
    const data = await response.json().catch(() => null);
    if (!response.ok && !(acceptUnavailable && response.status === 503 && data?.class_prediction_ready === true)) throw new Error(data?.error?.message || 'The server could not complete this request.');
    return data;
  } catch (error) {
    if (error.name === 'AbortError') throw error;
    throw new Error(error.message || 'Connection failed. Please retry.');
  } finally {
    clearTimeout(timeout);
  }
}

export function isValidPrediction(data, league, home, away) {
  const keys = ['home_win', 'draw', 'away_win'];
  const metrics = ['Elo', 'Form3', 'Form5', 'Shots_Avg5', 'Target_Avg5', 'Corners_Avg5', 'Yellow_Avg5', 'HT_Avg5'];
  const probabilities = data?.probabilities;
  if (data?.league !== league || data.home_team !== home || data.away_team !== away || !keys.includes(data.predicted_outcome)) return false;
  if (probabilities === null) {
    if (data.probability_status !== 'unavailable' || data.prediction_probability_disagreement !== null) return false;
  } else {
    if (!probabilities || !keys.every((key) => typeof probabilities[key] === 'number' && Number.isFinite(probabilities[key]) && probabilities[key] >= 0 && probabilities[key] <= 1)) return false;
    if (Math.abs(keys.reduce((sum, key) => sum + probabilities[key], 0) - 1) > 1e-6) return false;
  }
  return ['home', 'away'].every((side) => metrics.every((key) => typeof data.team_stats?.[side]?.[key] === 'number' && Number.isFinite(data.team_stats[side][key])));
}
