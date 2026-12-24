/** Short names for the generated result types. */

import type { components } from "./schema";

type Schemas = components["schemas"];

export type Snapshot = Schemas["Snapshot"];
export type Forecast = Schemas["ForecastReport"];
export type Scenario = Schemas["ScenarioReport"];
export type Segment = Schemas["Segment"];
export type Mover = Schemas["Mover"];
export type Cohort = Schemas["Cohort"];
export interface DatasetLink {
  key: string;
  title: string;
}
