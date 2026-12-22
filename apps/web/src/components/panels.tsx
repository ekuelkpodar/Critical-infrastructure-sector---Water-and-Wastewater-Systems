import type { ReactNode } from "react";
import { Card, CardTitle } from "@atlas/ui";
import { BarChart, LineChart } from "@/components/charts";
import { getObs, sourceLine } from "@/lib/series";

type Pick = readonly [key: string, label: string];
type Common = { qs: string; picks: readonly Pick[]; heading: string; sub?: string; chartTitle: string; unit: string; action?: ReactNode; footnote?: ReactNode };

const provOf = (p: Record<string, any>) => sourceLine(Object.values(p)[0]);

/** One horizontal bar per entity for the latest period of a single metric and dataset (national). Renders a labelled gap when nothing is loaded. */
export async function EntityBars({ qs, picks, heading, sub, chartTitle, unit, action, footnote }: Common) {
  const d = await getObs(`${qs}&region=US&limit=5000`);
  const latest = d.rows.reduce((m, r) => (r.period > m ? r.period : m), "");
  const val = (k: string) => d.rows.find((r) => r.entity_key === k && r.period === latest)?.value ?? null;
  const shown = picks.filter(([k]) => d.rows.some((r) => r.entity_key === k));
  return (
    <Card>
      <CardTitle sub={sub} action={action}>{heading}</CardTitle>
      {shown.length === 0 ? <Missing /> : (
        <BarChart title={`${chartTitle}, ${latest.replace("/", " to ")}`} unit={unit} horizontal labels categories={shown.map(([, l]) => l)}
          series={[{ name: latest.replace("/", " to "), data: shown.map(([k]) => val(k)) }]} source={provOf(d.provenance)} />
      )}
      {footnote && <p className="mt-2 text-xs text-muted">{footnote}</p>}
    </Card>
  );
}

/** One line per entity over time for a single metric and dataset (national). */
export async function EntityLines({ qs, picks, heading, sub, chartTitle, unit, action, footnote, zeroBased, area }: Common & { zeroBased?: boolean; area?: boolean }) {
  const d = await getObs(`${qs}&region=US&limit=5000`);
  const series = picks.map(([k, name], i) => ({ name, slot: i, data: d.rows.filter((r) => r.entity_key === k).map((r) => [r.period, r.value] as [string, number | null]).sort((a, b) => a[0].localeCompare(b[0])) })).filter((s) => s.data.length);
  return (
    <Card>
      <CardTitle sub={sub} action={action}>{heading}</CardTitle>
      {series.length === 0 ? <Missing /> : <LineChart title={chartTitle} unit={unit} zeroBased={zeroBased} area={area} series={series} source={provOf(d.provenance)} />}
      {footnote && <p className="mt-2 text-xs text-muted">{footnote}</p>}
    </Card>
  );
}

/** One line per metric over time for a single entity and dataset (national). All metrics must share the unit. */
export async function MetricLines({ qs, picks, heading, sub, chartTitle, unit, action, footnote }: Common) {
  const d = await getObs(`${qs}&region=US&limit=5000`);
  const series = picks.map(([m, name], i) => ({ name, slot: i, data: d.rows.filter((r) => r.metric === m).map((r) => [r.period, r.value] as [string, number | null]).sort((a, b) => a[0].localeCompare(b[0])) })).filter((s) => s.data.length);
  return (
    <Card>
      <CardTitle sub={sub} action={action}>{heading}</CardTitle>
      {series.length === 0 ? <Missing /> : <LineChart title={chartTitle} unit={unit} zeroBased series={series} source={provOf(d.provenance)} />}
      {footnote && <p className="mt-2 text-xs text-muted">{footnote}</p>}
    </Card>
  );
}

function Missing() {
  return <p className="rounded-md border border-dashed border-line bg-surface-2 p-4 text-sm text-muted">This dataset is not loaded in this database. This is missing data, not zero. See Data and Methodology for the ingestion command.</p>;
}

export const USE: Pick[] = [["use:thermoelectric", "Thermoelectric power"], ["use:irrigation", "Irrigation"], ["use:public-supply", "Public supply"], ["use:industrial", "Self-supplied industrial"], ["use:aquaculture", "Aquaculture"], ["use:mining", "Mining"], ["use:domestic-self-supplied", "Self-supplied domestic"], ["use:livestock", "Livestock"]];
export const SIZES: Pick[] = [["pws:cws:size-very-small", "Very small (500 or fewer)"], ["pws:cws:size-small", "Small (501 to 3,300)"], ["pws:cws:size-medium", "Medium (3,301 to 10,000)"], ["pws:cws:size-large", "Large (10,001 to 100,000)"], ["pws:cws:size-very-large", "Very large (over 100,000)"]];
export const TYPES: Pick[] = [["pws:cws", "Community"], ["pws:ntncws", "Non-transient non-community"], ["pws:tncws", "Transient non-community"]];
export const OWNERS: Pick[] = [["pws:cws:owner-local-government", "Local government"], ["pws:cws:owner-private", "Private"], ["pws:cws:owner-public-private", "Mixed public/private"], ["pws:cws:owner-federal", "Federal government"], ["pws:cws:owner-state", "State government"], ["pws:cws:owner-tribal", "Native American"]];
export const SOURCES: Pick[] = [["pws:cws:groundwater", "Ground water"], ["pws:cws:surface-water", "Surface water (incl. purchased)"]];
export const DW_NEED: Pick[] = [["need:distribution-transmission", "Distribution and transmission"], ["need:treatment", "Treatment"], ["need:storage", "Storage"], ["need:source", "Source"], ["need:other", "Other"]];
export const DW_NEED_SYSTEMS: Pick[] = [["need:systems-large", "Large community systems (over 100,000)"], ["need:systems-medium", "Medium community systems (3,301 to 100,000)"], ["need:systems-small", "Small community systems (3,300 or fewer)"], ["need:systems-non-community", "Not-for-profit non-community systems"], ["need:systems-american-indian", "American Indian systems"], ["need:systems-alaska-native-village", "Alaska Native Village systems"]];
export const CW_NEED: Pick[] = [["need:clean-water-wastewater", "Wastewater"], ["need:clean-water-stormwater", "Stormwater"], ["need:clean-water-nonpoint-source", "Nonpoint source control"], ["need:clean-water-decentralized", "Decentralized treatment"]];
export const CPI: Pick[] = [["cpi:water-and-sewerage", "Water and sewerage maintenance"], ["cpi:water-sewer-trash", "Water, sewer and trash services"], ["cpi:all-items", "All items"]];

const SDW = "dataset=epa-sdwis-inventory";

export const WithdrawalsByUse = ({ action }: { action?: ReactNode }) => <EntityBars qs="dataset=usgs-water-use-2015&metric=water-withdrawals" picks={USE} unit="million gallons per day" action={action}
  heading="Who withdraws water" sub="Fresh and saline withdrawals by category of use, million gallons per day. Public supply is a small share of the water taken from rivers, lakes and aquifers." chartTitle="Water withdrawals by category of use, United States"
  footnote="Withdrawals are not consumption: most thermoelectric cooling water, for example, returns to its source. 2015 is the latest compilation that covers every category." />;

export const SystemsBySize = () => <EntityBars qs={`${SDW}&metric=pws-active-systems`} picks={SIZES} unit="systems" heading="Most community water systems are small" sub="Active community water systems by number of people served" chartTitle="Community water systems by size class, United States" />;
export const PopulationBySize = () => <EntityBars qs={`${SDW}&metric=pws-population-served`} picks={SIZES} unit="people" heading="Most people are served by large systems" sub="People served by active community water systems, by system size class" chartTitle="Population served by community water systems, by size class, United States"
  footnote="Sum of what systems report to their primacy agency. People served by more than one system are counted more than once." />;
export const SystemsByType = () => <EntityBars qs={`${SDW}&metric=pws-active-systems`} picks={TYPES} unit="systems" heading="Public water systems by type" sub="Community systems serve residents year-round; non-community systems serve places such as schools, workplaces and campgrounds." chartTitle="Active public water systems by type, United States" />;
export const SystemsByOwner = () => <EntityBars qs={`${SDW}&metric=pws-active-systems`} picks={OWNERS} unit="systems" heading="Who owns community water systems" sub="Active community water systems by owner type as recorded in SDWIS" chartTitle="Community water systems by owner type, United States" />;
export const PopulationBySource = () => <EntityBars qs={`${SDW}&metric=pws-population-served`} picks={SOURCES} unit="people" heading="Ground water or surface water" sub="People served by community water systems, by the system's primary source" chartTitle="Population served by community water systems, by primary source, United States"
  footnote="Ground-water systems are far more numerous, but surface-water systems tend to be larger." />;
export const DwNeed = () => <EntityBars qs="dataset=epa-dwinsa-7&metric=dw-infrastructure-need" picks={DW_NEED} unit="USD" heading="Drinking water need by project type" sub="20-year capital need reported in EPA's 7th Drinking Water Infrastructure Needs Survey, January 2021 dollars" chartTitle="Drinking water infrastructure need by project type, United States"
  footnote="A needs estimate for eligible projects - not spending, not a funding gap and not a measure of system condition." />;
export const DwNeedBySystem = () => <EntityBars qs="dataset=epa-dwinsa-7&metric=dw-infrastructure-need" picks={DW_NEED_SYSTEMS} unit="USD" heading="Drinking water need by kind of system" sub="20-year capital need by system size and type, January 2021 dollars" chartTitle="Drinking water infrastructure need by system type, United States" />;
export const CwNeed = () => <EntityBars qs="dataset=epa-cwns-2022-summary&metric=cw-need-by-category" picks={CW_NEED} unit="USD" heading="Clean water need by category" sub="20-year need reported in EPA's 2022 Clean Watersheds Needs Survey, January 2022 dollars" chartTitle="Clean water infrastructure need by category, United States"
  footnote="Transcribed from EPA's published national summary. Reporting was voluntary, so states that documented more needs show larger totals. Not comparable with the drinking water survey." />;
export const CpiLines = () => <EntityLines qs="dataset=bls-water-series&metric=consumer-price-index" picks={CPI} unit="index" heading="Water and sewer prices compared with all prices" sub="Consumer Price Index for All Urban Consumers, U.S. city average, not seasonally adjusted" chartTitle="Consumer price index: water and sewerage compared with all items"
  footnote="The series have different base periods, so compare how fast each line rises, not its level. An index measures price change; it is not a household bill." />;
export const EmploymentLine = () => <EntityLines qs="dataset=bls-water-series&metric=employment&entity=naics:2213" picks={[["naics:2213", "Employees"]]} unit="employees" area heading="Private-sector employment" sub="All employees, water, sewage and other systems (NAICS 2213), monthly, Current Employment Statistics" chartTitle="Private-sector employment in water, sewage and other systems"
  footnote="Private employers only. Most water and wastewater utility staff work for local governments and are not in this series." />;
export const TriLines = ({ action }: { action?: ReactNode }) => <MetricLines qs="dataset=epa-tri-water&entity=tri:all-industries" picks={[["tri-potw-transfers", "Transferred to publicly owned treatment works"], ["tri-water-releases", "Discharged to surface water"]]} unit="pounds" action={action}
  heading="What industry reports sending to water" sub="TRI-listed chemicals reported by all TRI-reporting industries, pounds per year" chartTitle="TRI surface water discharges and transfers to treatment works, all industries"
  footnote="A reported quantity is not a measure of exposure, toxicity, environmental harm or regulatory violation." />;
