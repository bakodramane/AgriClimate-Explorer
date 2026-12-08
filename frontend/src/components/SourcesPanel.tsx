import { useData } from '../data/context';
import { useT } from '../i18n';
import type { SideView } from '../state/view';
import { formatDate } from '../utils/format';
import { citationText } from '../utils/exporters';

interface Module {
  id: string;
  title: { en: string; fr: string };
  status: 'verified' | 'experimental' | 'unavailable' | 'planned';
  note: { en: string; fr: string };
}

// Module status is stated explicitly: only verified modules are presented as working.
const MODULES: Module[] = [
  { id: 'p0', title: { en: 'Global agricultural atlas (FAOSTAT crops, land, temperature, emissions)', fr: 'Atlas agricole mondial (FAOSTAT)' }, status: 'verified', note: { en: 'Real FAOSTAT bulk data, validated release.', fr: 'Données FAOSTAT réelles, publication validée.' } },
  { id: 'p1-water', title: { en: 'Water & irrigation (FAOSTAT Land Use, SDG 6.4.1/6.4.2)', fr: 'Eau et irrigation (FAOSTAT, ODD 6.4.1/6.4.2)' }, status: 'verified', note: { en: 'Published official series; not recomputed.', fr: 'Séries officielles publiées ; non recalculées.' } },
  { id: 'p1-precip', title: { en: 'Precipitation totals, anomalies and SPI — Africa (CHIRPS v3.0)', fr: 'Cumuls, anomalies et IPS des précipitations — Afrique (CHIRPS v3.0)' }, status: 'experimental', note: { en: '53 countries, 1981–2025, baseline 1991–2020; SPI only after a passed gamma goodness-of-fit test; licence to be confirmed before public redistribution.', fr: '53 pays, 1981–2025, référence 1991–2020 ; IPS seulement après un test d’ajustement réussi ; licence à confirmer.' } },
  { id: 'p1-crop-season', title: { en: 'Crop-season rainfall, cropland-weighted (FAO Crop Calendar, CROPGRIDS)', fr: 'Pluies de la saison culturale, pondérées (calendrier FAO, CROPGRIDS)' }, status: 'experimental', note: { en: 'Maize, millet and sorghum where a plausible rainfed season exists in the FAO Crop Calendar; grain-maize calendars are rare.', fr: 'Maïs, mil et sorgho là où le calendrier FAO fournit une saison pluviale plausible ; calendriers du maïs-grain rares.' } },
  { id: 'p1-global', title: { en: 'Precipitation outside Africa, ERA5-Land', fr: 'Précipitations hors d’Afrique, ERA5-Land' }, status: 'planned', note: { en: 'Requires CHIRPS global files (about 12 GB) or CDS access for ERA5-Land.', fr: 'Nécessite les fichiers CHIRPS mondiaux (environ 12 Go) ou un accès CDS.' } },
  { id: 'p2-lc', title: { en: 'Forest land and EO land cover (FAOSTAT RL/LC)', fr: 'Forêts et couverture terrestre OT (FAOSTAT)' }, status: 'experimental', note: { en: 'Forest from FRA via FAOSTAT is official; MODIS land cover is EO-derived and labelled experimental.', fr: 'Forêt FRA officielle ; couverture MODIS dérivée d’OT, expérimentale.' } },
  { id: 'p2-raster', title: { en: 'Raster layers (CROPGRIDS, WaPOR, tiles)', fr: 'Couches raster (CROPGRIDS, WaPOR)' }, status: 'planned', note: { en: 'Not implemented in this release.', fr: 'Non implémenté dans cette version.' } },
  { id: 'p3-country', title: { en: 'Country adaptation toolkit (ADM1/ADM2 packs)', fr: 'Boîte à outils pays (ADM1/ADM2)' }, status: 'experimental', note: { en: 'Pack schema and offline validator available; only a synthetic test pack exists, so no subnational map is published.', fr: 'Schéma et validateur disponibles ; seul un paquet de test synthétique existe.' } },
];

const GLOSSARY: { term: { en: string; fr: string }; def: { en: string; fr: string } }[] = [
  { term: { en: 'Area harvested', fr: 'Superficie récoltée' }, def: { en: 'Area from which a crop is harvested; double cropping counts twice. Not the same as physical crop area.', fr: 'Superficie récoltée ; une double culture compte deux fois. Différente de la superficie physique.' } },
  { term: { en: 'Yield', fr: 'Rendement' }, def: { en: 'Production divided by area harvested for the same crop, country and year. Regional yields are ratios of sums, never averages of country yields.', fr: 'Production divisée par la superficie récoltée. Les rendements régionaux sont des rapports de sommes.' } },
  { term: { en: 'Cropland', fr: 'Terres cultivées' }, def: { en: 'Arable land plus permanent crops. Agricultural land additionally includes permanent meadows and pastures.', fr: 'Terres arables plus cultures permanentes ; les terres agricoles incluent aussi les prairies permanentes.' } },
  { term: { en: 'Temperature anomaly', fr: 'Anomalie de température' }, def: { en: 'Difference between a period’s mean temperature and a baseline mean (here 1951–1980, as published). Anomalies on different baselines are not directly comparable.', fr: 'Écart entre la température moyenne d’une période et une moyenne de référence (ici 1951–1980).' } },
  { term: { en: 'Percentage point (pp)', fr: 'Point de pourcentage (pt)' }, def: { en: 'The difference between two percentages: 10% → 12% is +2 pp (and +20%).', fr: 'Différence entre deux pourcentages : 10 % → 12 % = +2 pt.' } },
  { term: { en: 'Farm gate vs agrifood systems', fr: 'Ferme vs systèmes agroalimentaires' }, def: { en: 'Farm-gate emissions come from crop and livestock production and on-farm energy. Agrifood-system emissions add land-use change and pre- and post-production. The two overlap and must never be added.', fr: 'Les émissions agroalimentaires incluent celles de la ferme : ne jamais les additionner.' } },
  { term: { en: 'Area equipped for irrigation', fr: 'Superficie équipée pour l’irrigation' }, def: { en: 'Area with infrastructure to irrigate. The area actually irrigated in a given year is usually smaller.', fr: 'Superficie disposant d’infrastructures d’irrigation ; la superficie effectivement irriguée est souvent plus faible.' } },
  { term: { en: 'Water stress (SDG 6.4.2)', fr: 'Stress hydrique (ODD 6.4.2)' }, def: { en: 'Total freshwater withdrawal as a share of available renewable freshwater after environmental flow requirements. Values above 100% are valid.', fr: 'Prélèvements d’eau douce en part des ressources renouvelables disponibles. Peut dépasser 100 %.' } },
  { term: { en: 'Flags', fr: 'Indicateurs de qualité' }, def: { en: 'FAOSTAT codes describing each value: A official, E estimated, I imputed, X external source, M/O/L missing, Q suppressed, U low reliability. Shown as published.', fr: 'Codes FAOSTAT : A officiel, E estimé, I imputé, X source externe, M/O/L manquant, Q masqué, U faible fiabilité.' } },
  { term: { en: 'Earth observation (EO)', fr: 'Observation de la Terre (OT)' }, def: { en: 'Satellite-derived classifications (e.g. MODIS land cover) are modelled estimates, not official statistics; tree cover is not forest.', fr: 'Les classifications satellitaires sont des estimations modélisées, pas des statistiques officielles.' } },
];

export function SourcesPanel({ views }: { views: SideView[] }) {
  const { release } = useData();
  const { t, loc, lang } = useT();
  const m = release.manifest;
  return (
    <div className="sources" data-testid="sources-panel">
      <h2>{t('sources')}</h2>
      <p className="note">{m.disclaimer}</p>
      <section>
        <h3>{lang === 'fr' ? 'À propos du projet' : 'About the project'}</h3>
        <p>{lang === 'fr'
          ? 'Développé par Dramane Bako, AgriClimate Explorer est un atlas indépendant et open source qui rapproche les statistiques agricoles et les indicateurs environnementaux. Il facilite les comparaisons de la production, de l’utilisation des terres, de l’eau, du climat et des émissions, avec des métadonnées et des sources traçables. Les associations observées ne démontrent pas de liens de causalité ; les modules expérimentaux sont signalés et ne remplacent pas les sources officielles.'
          : 'Developed by Dramane Bako, AgriClimate Explorer is an independent open-source atlas bringing agricultural statistics and environmental indicators together. It supports comparisons of production, land use, water, climate and emissions with traceable sources and metadata. Observed associations do not establish causality; experimental modules are labelled and do not replace authoritative sources.'}</p>
        <p><a href="https://github.com/bakodramane/AgriClimate-Explorer" target="_blank" rel="noopener noreferrer">{lang === 'fr' ? 'Code source et documentation' : 'Source code and documentation'}</a> · <a href="https://bakodramane.github.io/" target="_blank" rel="noopener noreferrer">{lang === 'fr' ? 'Profil du développeur' : 'Developer portfolio'}</a></p>
      </section>
      <section>
        <h3>{t('dataRelease')}</h3>
        <dl className="kv">
          <dt>ID</dt>
          <dd>
            <code>{m.release_id}</code>
          </dd>
          <dt>{t('releaseDate')}</dt>
          <dd>{formatDate(m.generated_at_utc, lang)}</dd>
          <dt>{t('quality')}</dt>
          <dd>{m.quality ? t('qualityPassed', { r: m.quality.reconciled_records, w: m.quality.warning }) : '–'}</dd>
        </dl>
        <p className="muted small">
          {lang === 'fr'
            ? 'La date de publication des données diffère de l’année d’observation affichée sur la carte.'
            : 'The data release date differs from the observation year shown on the map.'}
        </p>
      </section>
      {views.map((v) => (
        <section key={v.side}>
          <h3>{loc(v.indicator.title)}</h3>
          <p>{loc(v.indicator.description)}</p>
          <dl className="kv">
            <dt>{t('unit')}</dt>
            <dd>{v.indicator.unit}</dd>
            {v.indicator.source && (
              <>
                <dt>{t('source')}</dt>
                <dd>
                  FAOSTAT {v.indicator.source.domain} · element {v.indicator.source.element_code}
                  {v.indicator.source.item_code ? ` · item ${v.indicator.source.item_code}` : ''}
                  {v.indicator.source.months_code ? ` · months ${v.indicator.source.months_code}` : ''}
                  {v.indicator.source.source_code ? ` · source ${v.indicator.source.source_code}` : ''} · raw unit {v.indicator.source.raw_unit}
                </dd>
              </>
            )}
            {v.indicator.derived && (
              <>
                <dt>{t('methodology')}</dt>
                <dd>
                  {v.indicator.derived.numerator} / {v.indicator.derived.denominator}
                </dd>
              </>
            )}
            {v.indicator.climate && (
              <>
                <dt>{t('source')}</dt>
                <dd>
                  CHIRPS · {v.indicator.climate.period} · {v.indicator.climate.method}
                </dd>
              </>
            )}
            {v.indicator.baseline && (
              <>
                <dt>{t('baseline')}</dt>
                <dd>
                  {v.indicator.baseline.period} — {v.indicator.baseline.provider}
                </dd>
              </>
            )}
            <dt>{t('aggregation')}</dt>
            <dd>{v.indicator.aggregation}</dd>
            {v.indicator.caveats && (
              <>
                <dt>{t('caveats')}</dt>
                <dd>{loc(v.indicator.caveats)}</dd>
              </>
            )}
          </dl>
        </section>
      ))}
      <section>
        <h3>{t('source')}</h3>
        <ul className="plain small">
          {m.sources.map((s) => (
            <li key={s.domain}>
              <strong>{s.domain}</strong> — {s.title}. {t('sourceUpdated')}: {s.catalogue_date_update?.slice(0, 10) ?? '–'}. {t('retrieved')}: {s.retrieved_at_utc?.slice(0, 10) ?? '–'}. {s.licence}.{' '}
              {s.licence === 'unverified' && <span className="warn small">{t('licenceUnverified')} </span>}
              <span className="muted">sha256 {s.sha256.slice(0, 12)}…</span>
            </li>
          ))}
        </ul>
        <h4>{t('citation')}</h4>
        <pre className="citation-text">{citationText(release, lang)}</pre>
      </section>
      <section>
        <h3>{t('disclaimerBoundaries')}</h3>
        <p className="small">
          {release.geographies.boundary.name}. {release.geographies.boundary.licence}.
        </p>
        <p className="small">{release.geographies.boundary.disclaimer[lang]}</p>
      </section>
      <section>
        <h3>{t('modulesTitle')}</h3>
        <ul className="modules">
          {MODULES.map((mod) => (
            <li key={mod.id}>
              <span className={`badge badge-${mod.status}`}>{t(mod.status === 'verified' ? 'verified' : mod.status === 'experimental' ? 'experimental' : mod.status === 'planned' ? 'planned' : 'unavailable')}</span>{' '}
              <strong>{mod.title[lang]}</strong>
              <span className="muted small"> — {mod.note[lang]}</span>
            </li>
          ))}
        </ul>
      </section>
      <section>
        <h3>{t('glossary')}</h3>
        <dl className="glossary">
          {GLOSSARY.map((g) => (
            <div key={g.term.en}>
              <dt>{g.term[lang]}</dt>
              <dd>{g.def[lang]}</dd>
            </div>
          ))}
        </dl>
        <p className="muted small">{t('keyboard')}</p>
      </section>
    </div>
  );
}
