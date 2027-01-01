import { dateLabel, waterModes } from './agronomy.js'
import { stressModes } from './model.js'
const quote = (value) => '"' + String(value ?? '').replaceAll('"', '""') + '"'

export function csv(rows, scenario, period, version, calibration) {
  const header = [
    'Code PRA',
    'Région agricole',
    'Culture',
    'Espèce',
    'Scénario',
    'Période',
    'Indice /100',
    'Référence 1995-2014 /100',
    'Écart (points)',
    'Indice température',
    'Indice hydrique',
    'Température annuelle (°C)',
    'Précipitations annuelles (mm)',
    'pH minimal',
    'pH optimal min',
    'pH optimal max',
    'pH maximal',
    'Source',
    'Fiche FAO',
    'Version CCKP',
    'Version du réglage',
    'Stress retenu',
    'Début période sensible',
    'Fin période sensible',
    'Origine du calendrier',
    'Stade',
    'Date indicative',
    'Région Céré’Obs',
    'Première année',
    'Dernière année',
    'Seuil de 25 °C (j)',
    'Jours ≥ 30 °C',
    'Jours ≥ 35 °C',
    'Jours de gel',
    'Pluie sur la fenêtre (mm)',
    'ET0 (mm)',
    'Demande (mm)',
    'Stock initial (mm)',
    'Stock final (mm)',
    'Déficit pluvial (mm)',
    'Déficit résiduel (mm)',
    'Réserve utile (mm)',
    'Source du sol',
    'Part accessible (%)',
    'Mode demandé',
    'Mode appliqué',
    'Part irriguée (%)',
    'Apport sur surface irriguée (mm)',
    'Apport utile moyen (mm)',
    'Exposant chaleur V4',
    'Exposant hydrique V4',
    'Poids hydrique V3 conservé',
    'Exposant thermique V3 conservé',
    'Station principale',
    'Années de séquences',
    'Groupe ou variété',
    'Semis',
    'Décalage variétal (jours)',
    'Floraison atteinte (séquences)',
    'Maturité atteinte (séquences)',
    'Excédent pluvial (mm)',
    'Jours avec excédent sur 3 jours',
    'Pénalité excès active',
    'Plus longue période sèche (jours)',
    'Plus longue vague de chaleur (jours)',
    'Origine prélèvement simulée',
    'Année VigiEau',
    'Jours équivalents de restriction',
    'Volume brut utilisé sur fraction irriguée (mm)',
    'Exposant chaleur V5',
    'Exposant hydrique V5',
    'Exposant excès V5',
  ]
  const decimal = (n) => (n == null ? null : n.toFixed(2).replace('.', ','))
  const values = rows.map(({ region, crop, score }) => {
    const d = score?.site.daily
    const site = score?.site,
      season = site?.season
    return [
      region.id,
      region.name,
      crop.name,
      crop.latin,
      scenario.label,
      period,
      score?.total,
      score?.before?.total,
      score?.change,
      score?.heat,
      score?.water,
      score?.temp.toFixed(2).replace('.', ','),
      score?.rain.toFixed(1).replace('.', ','),
      ...(crop.ph ?? [null, null, null, null]).map((v) =>
        v?.toLocaleString('fr-FR'),
      ),
      (d ? 'Adaptaviz V5 · Météo-France · VigiEau' : 'Adaptaviz V4') +
        ' · World Bank CCKP CMIP6 (médianes mensuelles) · FAO EcoCrop · Indice exploratoire',
      crop.source,
      version,
      calibration,
      stressModes[score?.mode],
      season?.begin && dateLabel(season.begin),
      season?.end && dateLabel(season.end - 1),
      season
        ? d?.variety
          ? 'Somme thermique ARVALIS'
          : season.observed
            ? 'Céré’Obs (date régionale indicative)'
            : 'Hypothèse fixe'
        : null,
      season?.stage,
      season?.day && dateLabel(season.day),
      season?.observed ? season.territory : null,
      season?.observed ? season.firstYear : null,
      season?.observed ? season.lastYear : null,
      ...[
        'warm',
        'hot',
        'veryHot',
        'frost',
        'seasonalRain',
        'et0',
        'demand',
        'opening',
        'storage',
        'rainfedDeficit',
        'deficit',
      ].map((k) => decimal(score?.[k])),
      site?.ru,
      site
        ? site.customRu
          ? 'Saisie locale'
          : site.ru == null
            ? 'Inconnu · sans stock'
            : 'INRAE · estimation régionale'
        : null,
      season ? decimal(season.fraction * 100) : null,
      waterModes[site?.requested],
      waterModes[site?.regime],
      site ? decimal(site.share * 100) : null,
      decimal(site?.budget),
      site ? decimal(score.supplemental * site.share) : null,
      d ? null : decimal(crop.stageProfile?.heatPower),
      d ? null : decimal(crop.stageProfile?.waterPower),
      crop.stageProfile ? null : decimal(crop.profile?.weight),
      crop.stageProfile ? null : decimal(crop.profile?.exponent),
      d?.series.stationId,
      d?.series.years.join(' '),
      d?.group ?? d?.offsetGroup?.label,
      d?.sowing && dateLabel(d.sowing),
      d?.offsetGroup?.offset,
      season?.flowers,
      d?.variety ? score.records.filter((r) => r.maturity).length : null,
      decimal(score?.excess),
      site?.ru != null ? decimal(score?.wetDays) : null,
      d ? (d.excess && site.ru != null ? 'oui' : 'non') : null,
      decimal(score?.dryRun),
      decimal(score?.hotRun),
      d?.source,
      d?.limits ? d.ruleYear : null,
      decimal(score?.lossDays),
      decimal(score?.gross),
      d && crop.stageProfile ? d.profile.heatPower : null,
      d && crop.stageProfile ? d.profile.waterPower : null,
      d?.profile.wetPower,
    ]
  })
  return (
    '\uFEFF' +
    [header, ...values].map((line) => line.map(quote).join(';')).join('\r\n') +
    '\r\n'
  )
}

export function download(filename, text) {
  const link = document.createElement('a')
  link.download = filename
  link.href = URL.createObjectURL(
    new Blob([text], { type: 'text/csv;charset=utf-8' }),
  )
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 1000)
}
