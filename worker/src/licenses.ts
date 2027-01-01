export const GOLD_MARTS = [
  "eu_macro_panel",
  "eu_parliament_votes",
  "eu_energy_flows",
  "ted_dk_eu_tenders",
  "ted_procurement_summary",
  "eu_lobby_register_summary",
  "eu_sanctions_summary",
  "eu_tobacco_measures",
  "eu_indonesia_agreements",
  "eu_indonesia_tariff_lines",
  "news_signals",
  "dim_country",
  "dim_organization",
  "bridge_org_signals",
] as const;

export type GoldMart = (typeof GOLD_MARTS)[number];

export interface MartMeta {
  description: string;
  sources: string[];
  licenses: string[];
  flowDownRequired: boolean;
  geoColumns: string[];
  dateColumns: string[];
  filters: string[];
}

export const MART_META: Record<GoldMart, MartMeta> = {
  eu_macro_panel: {
    description:
      "Open macro panel for Denmark, EU-27, EFTA, candidate countries and EU aggregates across Eurostat, ECB, DST, EEA and OECD.",
    sources: ["central_banks", "eurostat", "ecb", "dst", "eea", "oecd"],
    licenses: [
      "EU-2011-833-EUROSTAT",
      "ESCB-REUSE",
      "DST-FREE-REUSE",
      "CC-BY-4.0-EEA",
      "OECD-TERMS-DATA",
    ],
    flowDownRequired: true,
    geoColumns: ["geo_code", "geo_iso2", "country_code"],
    dateColumns: ["period_start", "period"],
    filters: ["geo", "dataset_code", "indicator", "source_id", "date_from", "date_to", "limit", "offset", "format"],
  },
  eu_parliament_votes: {
    description:
      "European Parliament plenary votes with Danish MEP vote splits and party-discipline scores from the Open Data Portal.",
    sources: ["ep_opendata"],
    licenses: ["EP-ODP-REUSE"],
    flowDownRequired: false,
    geoColumns: [],
    dateColumns: ["vote_date"],
    filters: ["date_from", "date_to", "limit", "offset", "format"],
  },
  eu_energy_flows: {
    description:
      "ENTSO-E CC BY 4.0 energy series: physical flows, day-ahead load forecasts and imbalance prices. Day-ahead prices are excluded.",
    sources: ["entsoe"],
    licenses: ["CC-BY-4.0-ENTSOE"],
    flowDownRequired: false,
    geoColumns: ["geo_code", "geo_iso2", "in_domain", "out_domain"],
    dateColumns: ["period_start", "period"],
    filters: ["geo", "date_from", "date_to", "limit", "offset", "format"],
  },
  ted_dk_eu_tenders: {
    description:
      "Recent high-value EU and Danish public procurement notices from the TED Search API, including buyer, CPV code and estimated value.",
    sources: ["ted"],
    licenses: ["EU-TED-REUSE"],
    flowDownRequired: false,
    geoColumns: ["geo_iso2", "buyer_country"],
    dateColumns: ["publication_date"],
    filters: ["geo", "date_from", "date_to", "limit", "offset", "format"],
  },
  ted_procurement_summary: {
    description:
      "TED procurement summary by buyer country and CPV division, with notice counts and estimated-value totals for Danish and EU tenders.",
    sources: ["ted"],
    licenses: ["EU-TED-REUSE"],
    flowDownRequired: false,
    geoColumns: ["geo_iso2", "buyer_country"],
    dateColumns: ["latest_publication_date"],
    filters: ["geo", "date_from", "date_to", "limit", "offset", "format"],
  },
  eu_lobby_register_summary: {
    description:
      "EU Transparency Register organisations with country, category, declared lobby spend, FTEs and European Parliament accreditations. European Union open data, CC BY 4.0.",
    sources: ["transparency_register"],
    licenses: ["EU-TR-REUSE"],
    flowDownRequired: false,
    geoColumns: ["country_code"],
    dateColumns: ["last_update_date", "registration_date"],
    filters: ["geo", "date_from", "date_to", "limit", "offset", "format"],
  },
  eu_sanctions_summary: {
    description:
      "EU financial sanctions summary by programme and entity type, including listing counts and additions in the last 90 days. EU Sanctions Map, European Union open data, CC BY 4.0.",
    sources: ["eu_sanctions"],
    licenses: ["EU-SANCTIONS-REUSE"],
    flowDownRequired: false,
    geoColumns: [],
    dateColumns: ["latest_listed_on"],
    filters: ["date_from", "date_to", "limit", "offset", "format"],
  },
  eu_tobacco_measures: {
    description:
      "Tobacco and nicotine measures per country from Europaposten's own editorial compilation: minimum sales age, plain packaging, vape flavour bans, retail display bans and generational sales bans for the EU-27 and the United Kingdom.",
    sources: ["ep_tobacco_measures"],
    licenses: ["EP-COMPILED-EDITORIAL"],
    flowDownRequired: false,
    geoColumns: ["country_code"],
    dateColumns: ["generational_cutoff", "in_force_from", "_access_date"],
    filters: ["geo", "date_from", "date_to", "limit", "offset", "format"],
  },
  eu_indonesia_agreements: {
    description:
      "EU-Indonesia CEPA and IPA from Europaposten's own editorial compilation: signature, provisional application from 1 January 2027, European Parliament consent votes and 2025 bilateral trade and investment figures.",
    sources: ["ep_indonesia_agreements"],
    licenses: ["EP-COMPILED-EDITORIAL"],
    flowDownRequired: false,
    geoColumns: [],
    dateColumns: [
      "signed_on",
      "provisional_application_from",
      "entry_into_force",
      "ep_consent_date",
      "negotiations_concluded",
      "indonesia_leaves_gsp_on",
      "_access_date",
    ],
    filters: ["date_from", "date_to", "limit", "offset", "format"],
  },
  eu_indonesia_tariff_lines: {
    description:
      "EU-Indonesia CEPA tariff schedule: share of tariff lines made duty-free on day one and in the final state, per direction of trade, with the Commission's estimate of annual duty savings for EU exporters.",
    sources: ["ep_indonesia_agreements"],
    licenses: ["EP-COMPILED-EDITORIAL"],
    flowDownRequired: false,
    geoColumns: [],
    dateColumns: ["_access_date"],
    filters: ["date_from", "date_to", "limit", "offset", "format"],
  },
  news_signals: {
    description:
      "Structured Danish news signals derived from the open macro panel, TED procurement, the EU Transparency Register and EU sanctions listings, with rank extremes, standard-deviation breaks, quarterly shifts and revisions.",
    sources: ["eurostat", "ted", "transparency_register", "eu_sanctions"],
    licenses: ["EU-2011-833-EUROSTAT", "EU-TED-REUSE", "EU-TR-REUSE", "EU-SANCTIONS-REUSE"],
    flowDownRequired: false,
    geoColumns: ["geo_code"],
    dateColumns: ["period"],
    filters: ["geo", "date_from", "date_to", "limit", "offset", "format"],
  },
  dim_country: {
    description:
      "Unified European geography dimension mapping ISO-2, ISO-3, Eurostat geo, NUTS-0 and ENTSO-E EIC area codes.",
    sources: [],
    licenses: ["EU-ONTOLOGY-CODES"],
    flowDownRequired: false,
    geoColumns: ["iso2", "iso3", "eurostat_geo", "nuts0", "country_key"],
    dateColumns: [],
    filters: ["geo", "limit", "offset", "format"],
  },
  dim_organization: {
    description:
      "Cross-source organisation dimension resolved with deterministic normalised-name matching across the Transparency Register, TED buyers and EU sanctions.",
    sources: ["transparency_register", "ted", "eu_sanctions"],
    licenses: ["EU-TR-REUSE", "EU-TED-REUSE", "EU-SANCTIONS-REUSE"],
    flowDownRequired: false,
    geoColumns: ["country_code"],
    dateColumns: [],
    filters: ["geo", "limit", "offset", "format"],
  },
  bridge_org_signals: {
    description:
      "Bridge linking resolved organisations to lobby spend, TED tenders and sanctions listings where deterministic matches exist.",
    sources: ["transparency_register", "ted", "eu_sanctions"],
    licenses: ["EU-TR-REUSE", "EU-TED-REUSE", "EU-SANCTIONS-REUSE"],
    flowDownRequired: false,
    geoColumns: ["country_code"],
    dateColumns: [],
    filters: ["geo", "limit", "offset", "format"],
  },
};

export const SOURCE_LICENSES = [
  {
    source_id: "eurostat",
    license_id: "EU-2011-833-EUROSTAT",
    commercial_reuse: true,
    flow_down_required: false,
  },
  {
    source_id: "ecb",
    license_id: "ESCB-REUSE",
    commercial_reuse: true,
    flow_down_required: false,
  },
  {
    source_id: "dst",
    license_id: "DST-FREE-REUSE",
    commercial_reuse: true,
    flow_down_required: false,
  },
  {
    source_id: "ep_opendata",
    license_id: "EP-ODP-REUSE",
    commercial_reuse: true,
    flow_down_required: false,
  },
  {
    source_id: "eea",
    license_id: "CC-BY-4.0-EEA",
    commercial_reuse: true,
    flow_down_required: false,
  },
  {
    source_id: "oecd",
    license_id: "OECD-TERMS-DATA",
    commercial_reuse: true,
    flow_down_required: true,
  },
  {
    source_id: "entsoe",
    license_id: "CC-BY-4.0-ENTSOE",
    commercial_reuse: true,
    flow_down_required: false,
  },
  {
    source_id: "ted",
    license_id: "EU-TED-REUSE",
    commercial_reuse: true,
    flow_down_required: false,
  },
  {
    source_id: "transparency_register",
    license_id: "EU-TR-REUSE",
    commercial_reuse: true,
    flow_down_required: false,
  },
  {
    source_id: "eu_sanctions",
    license_id: "EU-SANCTIONS-REUSE",
    commercial_reuse: true,
    flow_down_required: false,
  },
  {
    source_id: "ep_tobacco_measures",
    license_id: "EP-COMPILED-EDITORIAL",
    commercial_reuse: true,
    flow_down_required: false,
  },
  {
    source_id: "ep_indonesia_agreements",
    license_id: "EP-COMPILED-EDITORIAL",
    commercial_reuse: true,
    flow_down_required: false,
  },
] as const;

export function isGoldMart(name: string): name is GoldMart {
  return (GOLD_MARTS as readonly string[]).includes(name);
}
