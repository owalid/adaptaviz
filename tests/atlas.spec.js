import { test, expect } from '@playwright/test'
import { readFile } from 'node:fs/promises'
test.beforeEach(async ({ page }) => {
  page.on('pageerror', (err) => {
    throw err
  })
  await page.goto('/')
  await expect(page.locator('.regions path')).toHaveCount(714)
})

test('filters, crop, URL and indicator change together', async ({ page }) => {
  const button = (name) => page.getByRole('button', { name })
  await expect(page.locator('.score-line strong')).toHaveText('63')
  await button('2090').click()
  await button(/SSP2-4.5/).click()
  await page.getByRole('dialog').getByText('SSP5-8.5').click()
  await button(/Culture étudiée/).click()
  await page.getByRole('searchbox').fill('mais')
  await page.keyboard.press('Enter')
  await expect(page.locator('.crop-button')).toContainText('Maïs')
  await expect(page).toHaveURL(/culture=mais.*horizon=2090.*scenario=ssp585/)
  await expect(page.locator('.score-line strong')).not.toHaveText('63')
  await button('Choisir l’indicateur de la carte').click()
  await button('Évolution de l’indice').click()
  await page.reload()
  await expect(page.locator('.legend')).toContainText('Évolution')
  await expect(page.locator('.crop-button')).toContainText('Maïs')
  await button('Voir le détail climatique').click()
  await expect(page.getByRole('dialog')).toContainText('2080–2099')
  await page
    .getByRole('dialog')
    .getByText('Précipitations', { exact: true })
    .click()
  await page.getByText('Valeurs mensuelles en mm', { exact: true }).click()
  await expect(page.locator('details:not(.ledger) tr')).toHaveCount(13)
  await page.keyboard.press('Escape')
  await expect(page.locator('dialog')).not.toBeVisible()
})

test('local place search, unavailable point, zoom, saved areas', async ({
  page,
}) => {
  const search = page.getByRole('combobox')
  await search.fill('Cannes')
  await page.getByRole('option', { name: /Cannes 06029/ }).click()
  await expect(page.getByRole('alert')).toBeVisible()
  await search.fill('Toulouse')
  await expect(page.getByRole('option').first()).toContainText('Toulouse')
  await search.press('Enter')
  await expect(page.locator('.location')).toContainText('Toulouse')
  await expect(page).toHaveURL(/zone=31390/)
  await page.getByRole('button', { name: 'Zoom avant' }).click()
  await page
    .getByRole('button', { name: 'Recentrer la carte sur la France' })
    .click()
  await page.getByRole('button', { name: 'Ajouter aux favoris' }).click()
  await page.reload()
  await expect(
    page.getByRole('button', { name: 'Retirer des favoris' }),
  ).toBeVisible()
  await search.fill('48.45, 1.48')
  await search.press('Enter')
  await expect(page.locator('.location')).toContainText('Point GPS')
  await page.getByRole('button', { name: 'Mes favoris' }).click()
  await page.getByRole('dialog').getByRole('button', { name: /31390/ }).click()
  await expect(page).toHaveURL(/zone=31390/)
  await page.locator('path[data-code="28342"]').dispatchEvent('click')
  await expect(page.locator('.location')).toContainText('Beauce')
})

test('comparison sorted by changes, crop selection, CSV', async ({ page }) => {
  await page.getByRole('button', { name: 'Comparer les cultures' }).click()
  await expect(page.locator('tbody tr')).toHaveCount(26)
  await page.getByRole('button', { name: 'Évolution' }).click()
  const amounts = await page.locator('tbody td:nth-child(3)').allTextContents()
  expect(amounts.map((n) => parseInt(n))).toEqual(
    amounts.map((n) => parseInt(n)).sort((a, b) => b - a),
  )
  await page.getByRole('button', { name: /Zones pour/ }).click()
  await page.getByRole('button', { name: 'Suivant' }).click()
  await expect(page.locator('.pages')).toContainText('2 / 18')
  await page.getByRole('searchbox').fill('28342')
  await expect(page.locator('tbody tr')).toHaveCount(1)
  await page.locator('tbody button').click()
  await expect(page.locator('.atlas')).toBeVisible()
  for (const [label, n] of [
    [/26 cultures/, 26],
    [/714 zones/, 714],
  ]) {
    await page.getByRole('button', { name: 'Exporter' }).click()
    const download = page.waitForEvent('download')
    await page.getByRole('dialog').getByRole('button', { name: label }).click()
    const content = await readFile(await (await download).path(), 'utf8')
    expect(content.trim().split('\r\n')).toHaveLength(n + 1)
    expect(content).toContain('SSP2-4.5')
    expect(content).toContain('Blé tendre')
  }
})

test('logo et tableaux lisibles sur petits écrans', async ({ page }) => {
  const home = page.getByRole('link', { name: 'Adaptaviz', exact: true })
  await expect(home).toHaveAttribute('href', '/')
  await home.getByRole('img').evaluate((logo) => logo.decode())
  await page.getByRole('button', { name: 'Comparateur' }).click()
  await page.getByRole('button', { name: /Zones pour/ }).click()
  await page.evaluate(() => document.fonts.ready)
  for (const width of [320, 901, 1131, 1280]) {
    await page.setViewportSize({ width, height: 720 })
    await expect(home).toBeInViewport({ ratio: 1 })
    expect(
      await page
        .locator('.table-wrap')
        .evaluate((table) => table.scrollWidth <= table.clientWidth),
    ).toBe(true)
    if (width > 900) {
      await expect(page.locator('.caution button')).toBeInViewport({ ratio: 1 })
    }
  }
})

test('small screens and keyboard access', async ({ page }) => {
  for (const width of [320, 375, 430, 768, 1024, 1440]) {
    await page.setViewportSize({ width, height: 800 })
    await expect
      .poll(() => page.evaluate(() => document.documentElement.scrollWidth))
      .toBe(width)
  }
  await page.setViewportSize({ width: 375, height: 790 })
  await page.getByRole('button', { name: 'Méthode', exact: true }).click()
  await expect(page.getByRole('dialog')).toContainText('FAO')
  await page.keyboard.press('Escape')
  await page.locator('.quick-result').click()
  await expect(page.locator('.score-line')).toBeInViewport()
  await page.locator('.crop-button').click()
  await page.getByRole('searchbox').fill('blé dur')
  await page.keyboard.press('Enter')
  await expect(page.locator('.crop-button')).toContainText('Blé dur')
  await page.getByRole('button', { name: 'Comparateur', exact: true }).click()
  await expect(page.locator('tbody tr')).toHaveCount(26)
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    375,
  )
})

test('pH de la parcelle sans modification du classement', async ({ page }) => {
  await page.getByRole('button', { name: 'Comparateur', exact: true }).click()
  const soil = page.getByLabel('pH de la parcelle')
  const rows = page.locator('tbody td:nth-child(2)')
  const indices = await rows.allTextContents()
  await soil.fill('15')
  await expect(page.getByRole('alert')).toContainText('entre 0 et 14')
  await soil.fill('6,5')
  await expect(
    page.locator('tbody tr').filter({ hasText: 'Blé tendre' }),
  ).toContainText('pH optimal')
  expect(await rows.allTextContents()).toEqual(indices)
})

test('référence et alerte sur un classement inversé', async ({ page }) => {
  await page.goto('/?modele=v4')
  await page
    .getByRole('button', { name: 'Choisir l’indicateur de la carte' })
    .click()
  await page.getByRole('button', { name: 'Référence 1995–2014' }).click()
  await expect(page.locator('.active-value')).toHaveText('91/100')
  await page.locator('.crop-button').click()
  await page.getByRole('button', { name: 'Fève Légumineuse' }).click()
  await expect(page.locator('.results .caution')).toContainText(
    'Corrélation négative',
  )
})

test('passage direct à une autre projection depuis la matrice climatique', async ({
  page,
}) => {
  await page.getByRole('button', { name: 'Voir le détail climatique' }).click()
  const matrix = page.locator('.matrix button')
  await expect(matrix).toHaveCount(12)
  const cell = page.getByRole('button', { name: /SSP1-2.6 en 2070/ })
  const value = await cell.innerText()
  await cell.click()
  await expect(page).toHaveURL(/horizon=2070.*scenario=ssp126/)
  await expect(page.locator('.score-line strong')).toHaveText(value)
})
test('stress actifs partagés par carte, matrice, classement et export', async ({
  page,
}) => {
  const choose = (name) => page.getByRole('button', { name, exact: true })
  await page.goto('/?modele=v4')
  const water = choose('Stress hydrique'),
    thermal = choose('Stress thermique')
  const value = page.locator('.score-line strong')
  await water.click()
  await expect(value).toHaveText('88')
  await expect(page.locator('.legend')).toContainText('Stress thermique seul')
  await expect(page).toHaveURL(/stress=heat/)
  await page.reload()
  await expect(water).toHaveAttribute('aria-pressed', 'false')
  await thermal.click()
  await expect(value).toHaveText('96')
  await expect(water).toHaveAttribute('aria-pressed', 'true')
  await choose('Voir le détail climatique').click()
  await expect(page.locator('.exposure')).toContainText('23,9')
  await expect(page.locator('.matrix [aria-pressed=true]')).toHaveText('96')
  await page.keyboard.press('Escape')
  await choose('Comparateur').click()
  await expect(page.locator('.compare')).toContainText('Stress hydrique seul')
  const wheat = page.locator('tbody tr').filter({ hasText: 'Blé tendre' })
  await expect(wheat.locator('td').first()).toHaveText('96')
  await choose('Exporter').click()
  const pending = page.waitForEvent('download')
  await page.locator('.export .options button').first().click()
  const file = await pending
  const csv = await readFile(await file.path(), 'utf8')
  expect(csv).toContain('Stress hydrique seul')
  expect(csv).toContain('23,93')
  await thermal.click()
  await expect(wheat.locator('td').first()).toHaveText('85')
})
test('confrontation, écarts de rang et effectifs insuffisants', async ({
  page,
}) => {
  await page.getByRole('button', { name: 'Rendements', exact: true }).click()
  const dlg = page.getByRole('dialog')
  await expect(dlg.locator('.scatter')).toBeVisible()
  await expect(dlg.locator('.selected-point')).toContainText('Eure-et-Loir')
  await dlg.getByRole('button', { name: '4 régions réservées' }).click()
  await expect(dlg.locator('details tbody tr')).toHaveCount(30)
  const select = dlg.locator('select').first()
  await select.selectOption('mais')
  await expect(dlg).toContainText('36 q/ha')
  await select.selectOption('basilic')
  await expect(dlg).toContainText('Test indisponible')
  await expect(dlg.locator('.scatter')).toHaveCount(0)
})
test('réserve, irrigation et variables de carte restent synchronisées', async ({
  page,
}) => {
  const choose = (name) => page.getByRole('button', { name, exact: true })
  await page.goto('/?culture=mais&zone=28342')
  const score = page.locator('.score-line strong')
  await expect(score).toHaveText('22')
  await choose('Sol et irrigation').click()
  await expect(page.locator('.soil-field')).toContainText('230 mm')
  await choose('Réf. Agreste').click()
  await expect(page.locator('.water')).toContainText('125,5 mm')
  await expect(page.locator('.water .climate-values')).toContainText('44/100')
  await page.locator('.preset').click()
  await expect(page.locator('#budget')).toHaveValue('126')
  await expect(page.locator('.water .climate-values')).toContainText('50/100')
  await choose('Appliquer à la simulation').click()
  await expect(page).toHaveURL(/eau=custom&mm=126/)
  await page.reload()
  await expect(score).toHaveText('50')
  await choose('Choisir l’indicateur de la carte').click()
  await choose('Déficit résiduel (mm)').click()
  await expect(page.locator('.active-value')).toHaveText('164,4 mm')
  await choose('Sol et irrigation').click()
  await page.getByLabel('Valeur locale (mm)').fill('999')
  await expect(choose('Appliquer à la simulation')).toBeDisabled()
  await page.getByLabel('Valeur locale (mm)').fill('140')
  await choose('Appliquer à la simulation').click()
  await choose('Choisir l’indicateur de la carte').click()
  await choose('Réserve utile (mm)').click()
  await expect(page.locator('.active-value')).toHaveText('140 mm')
  await expect(page).toHaveURL(/ru=140/)
  await choose('Voir le détail climatique').click()
  await expect(page.locator('dialog')).toContainText('Maïs G1')
  await expect(page.locator('.ledger tbody tr').first()).toBeAttached()
})
test('observations régionales et repli explicite sans irrigation documentée', async ({
  page,
}) => {
  const choose = (name) => page.getByRole('button', { name, exact: true })
  await choose('Voir le détail climatique').click()
  await expect(page.locator('dialog')).toContainText(
    'Céré’Obs pour Centre-Val de Loire',
  )
  await page.keyboard.press('Escape')
  await page.goto('/?zone=19421&culture=colza&eau=survey')
  await expect(page.locator('.settings .warning')).toContainText(
    'Calcul sans stock',
  )
  await expect(page.locator('.settings .warning')).toContainText(
    'Calcul pluvial',
  )
  await choose('Sol et irrigation').click()
  await expect(page.locator('.water .preset')).toContainText('34 mm')
  await choose('Irrigué').click()
  await page.locator('#budget').fill('601')
  await expect(choose('Appliquer à la simulation')).toBeDisabled()
})

test('le test en pluvial est distinct des pratiques Agreste et des apports personnalisés', async ({
  page,
}) => {
  await page.goto('/?culture=mais&zone=28342&eau=dry')
  await expect(page.locator('.results .caution')).toContainText(
    'Corrélation négative',
  )
  await page.locator('.results .caution button').click()
  await expect(page.locator('.evaluation')).toContainText(
    'Avec le calcul pluvial',
  )
  await page.keyboard.press('Escape')
  await page.setViewportSize({ width: 320, height: 680 })
  await page.getByRole('button', { name: 'Sol et irrigation' }).click()
  await page.locator('.preset').click()
  await expect(page.locator('.water-summary')).toBeInViewport({ ratio: 1 })
  await page.locator('.apply-water').click()
  await expect(page.locator('.results .caution')).toContainText(
    'Maïs irrigué · classement fragile',
  )
})
test('le calendrier variétal, le plafond de prélèvement et le retour en V4 persistent', async ({
  page,
}) => {
  const choose = (name) => page.getByRole('button', { name, exact: true })
  await page.goto('/?culture=mais&zone=28342&eau=custom&mm=126')
  await choose('Sol et irrigation').click()
  await page.getByLabel('Restrictions de prélèvement').selectOption('SUP')
  await expect(page.locator('.water-summary')).toContainText('48/100')
  await choose('Appliquer à la simulation').click()
  await choose('Choisir l’indicateur de la carte').click()
  await choose('Restriction (jours équivalents)').click()
  await expect(page.locator('.active-value')).toHaveText('43,6 j')
  await choose('Calendrier et météo').click()
  await page.getByLabel('Précocité du maïs').selectOption('G4')
  await page.getByLabel('Date de semis').press('ArrowRight')
  await page.getByRole('checkbox').uncheck()
  await choose('Appliquer le calendrier').click()
  await expect(page).toHaveURL(/groupe=G4&semis=116&ressource=SUP&exces=non/)
  await page.reload()
  await choose('Calendrier et météo').click()
  await expect(page.getByLabel('Précocité du maïs')).toHaveValue('G4')
  await expect(page.getByRole('checkbox')).not.toBeChecked()
  await choose('V4 · Mensuel').click()
  await choose('Appliquer le calendrier').click()
  await expect(page.locator('.score-line strong')).toHaveText('67')
})
test('confronter le maïs irrigué sur les mêmes départements et années', async ({
  page,
}) => {
  await page.goto('/?vue=rendements&culture=mais&eau=custom&mm=126')
  const panel = page.locator('.evaluation')
  await expect(panel).toContainText('64 départements')
  await expect(panel).toContainText('Sans 2022')
  await expect(panel).toContainText('-0,02')
  await panel.getByRole('button', { name: 'Non irrigué' }).click()
  await expect(panel).toContainText('72 départements')
  await panel.getByRole('button', { name: '4 régions réservées' }).click()
  await expect(panel).toContainText('20 départements')
  await page.keyboard.press('Escape')
  await expect(page).not.toHaveURL(/vue=rendements/)
})
test('le choix variétal du colza se retrouve dans les détails', async ({
  page,
}) => {
  await page.goto('/?culture=colza')
  await page.locator('.calendar-trigger').click()
  await page.getByLabel('Variété').selectOption('hostine')
  await page.getByRole('button', { name: 'Appliquer le calendrier' }).click()
  await expect(page).toHaveURL(/var-colza=hostine/)
  await page.locator('.details-link').click()
  await expect(page.locator('dialog')).toContainText('10 avr.')
  await expect(page.locator('dialog')).toContainText('Hostine')
})
test('restrictions historiques et inspection de chaque jour simulé', async ({
  page,
}) => {
  await page.goto('/?culture=mais&zone=28342&eau=custom&mm=126&ressource=SUP')
  await page.getByRole('button', { name: 'Sol et irrigation' }).click()
  const years = page.getByLabel('Année VigiEau à rejouer')
  await expect(years.locator('option')).toHaveCount(13)
  await years.selectOption('2024')
  await page.locator('.apply-water').click()
  await expect(page).toHaveURL(/arretes=2024/)
  await page.getByRole('button', { name: 'Voir le détail climatique' }).click()
  await page.locator('.day-trace summary').click()
  const trace = page.locator('.day-trace')
  const slider = trace.getByRole('slider')
  await trace.locator('select').selectOption('5')
  const before = await slider.getAttribute('aria-valuetext')
  await slider.press('ArrowRight')
  await expect(slider).not.toHaveAttribute('aria-valuetext', before)
  await expect(trace.locator('[aria-live]')).toContainText('alertes de 2024')
})
