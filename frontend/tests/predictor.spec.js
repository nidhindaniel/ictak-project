import { test, expect } from '@playwright/test';

test('selects canonical clubs and shows a mocked model response', async ({ page }) => {
  await page.route('**/api/health', (route) => route.fulfill({ json: { dataset_ready: true, model_ready: true, class_prediction_ready: true, status: 'ready' } }));
  await page.route('**/api/leagues', (route) => route.fulfill({ json: { leagues: [{ name: 'Premier League', team_count: 3 }, { name: 'La Liga', team_count: 2 }] } }));
  await page.route('**/api/teams?*', (route) => {
    const league = new URL(route.request().url()).searchParams.get('league');
    return route.fulfill({ json: { league, teams: (league === 'Premier League' ? ['Arsenal', 'Manchester City', 'Liverpool'] : ['Barcelona', 'Real Madrid']).map((name) => ({ name })) } });
  });
  await page.route('**/api/predict', (route) => route.fulfill({ json: {
    league: 'Premier League', home_team: 'Arsenal', away_team: 'Manchester City',
    predicted_outcome: 'home_win', probabilities: { home_win: 0.5, draw: 0.25, away_win: 0.25 },
    prediction_probability_disagreement: false,
    team_stats: { home: { Elo: 2039.8, Form3: 4, Form5: 10, Shots_Avg5: 17, Target_Avg5: 7.4, Corners_Avg5: 7.2, Yellow_Avg5: 1.6, HT_Avg5: 1 }, away: { Elo: 1997.45, Form3: 5, Form5: 6, Shots_Avg5: 16.2, Target_Avg5: 7, Corners_Avg5: 6.4, Yellow_Avg5: 2, HT_Avg5: 0.6 } },
  } }));
  await page.goto('/');
  await page.getByLabel('League', { exact: true }).selectOption('Premier League');
  await page.getByRole('combobox', { name: 'Home team' }).fill('arsnal');
  await page.getByRole('option', { name: /Arsenal/ }).click();
  await page.getByRole('combobox', { name: 'Away team' }).fill('manchster city');
  await expect(page.getByRole('option', { name: /Arsenal/ })).toHaveCount(0);
  await page.getByRole('option', { name: /Manchester City/ }).click();
  await page.getByRole('button', { name: 'PREDICT MATCH' }).click();
  await expect(page.getByText('Home win', { exact: true }).first()).toBeVisible();
  await expect(page.getByText('Side by side')).toBeVisible();
  await page.getByLabel('League', { exact: true }).selectOption('La Liga');
  await expect(page.getByRole('combobox', { name: 'Home team' })).toHaveValue('');
  await expect(page.getByText('Side by side')).toHaveCount(0);
});

test('responsive layouts have no horizontal overflow with live browsing API', async ({ page }) => {
  for (const width of [320, 390, 768, 1024, 1440, 1920]) {
    await page.setViewportSize({ width, height: 900 });
    await page.goto('/');
    await expect(page.getByRole('heading', { name: /Predict the next match/ })).toBeVisible();
    await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
    if (width === 1440) await page.screenshot({ path: '../docs/predictor-desktop.png', fullPage: true });
  }
});

test('live CSV browsing and class-only prediction work without made-up percentages', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByText('Your result starts here')).toBeVisible();
  await page.getByLabel('League', { exact: true }).selectOption('Premier League');
  await page.getByRole('combobox', { name: 'Home team' }).fill('arsnal');
  await page.getByRole('option', { name: /Arsenal/ }).click();
  await page.getByRole('combobox', { name: 'Away team' }).fill('manchster city');
  await expect(page.getByRole('option', { name: /Arsenal/ })).toHaveCount(0);
  await page.getByRole('option', { name: /Manchester City/ }).click();
  await page.getByRole('button', { name: 'PREDICT MATCH' }).click();
  await expect(page.getByText('Match outlook')).toBeVisible();
  await expect(page.getByText('This Linear SVM predicts the outcome class only.')).toBeVisible();
  await expect(page.getByText('Side by side')).toBeVisible();
  await expect(page.getByText('50.0%')).toHaveCount(0);
  await page.screenshot({ path: '../docs/predictor-result.png', fullPage: true });
});
