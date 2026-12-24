/** Loads the prepared result files and remembers in the address which one is shown. */

import { useQuery } from "@tanstack/react-query";
import { useOutletContext, useSearchParams } from "react-router";

import type { CardPayments, DatasetLink, Snapshot } from "./types";

const DATA_PATH = "/results";
const DATASET_PARAM = "data";

/** Fetches one JSON file. */
async function load<Data>(file: string): Promise<Data> {
  const response = await fetch(`${DATA_PATH}/${file}`);
  if (!response.ok) throw new Error("The results could not be loaded. Reload the page to try again.");
  return (await response.json()) as Data;
}

/** Address of the Excel report of a dataset. */
export const reportUrl = (key: string): string => `${DATA_PATH}/${key}.xlsx`;

/** Lists the datasets; the first is shown unless the address names another. */
export function useDatasets() {
  const [params, setParams] = useSearchParams();
  const { data: datasets = [], error } = useQuery({
    queryKey: ["index"],
    queryFn: () => load<DatasetLink[]>("index.json"),
  });
  const wanted = params.get(DATASET_PARAM);
  const current = datasets.find(({ key }) => key === wanted) ?? datasets[0];
  return { datasets, current, error, choose: (key: string) => setParams({ [DATASET_PARAM]: key }) };
}

/** Loads all results of one dataset. */
export function useSnapshotFile(key: string | undefined) {
  return useQuery({
    queryKey: ["snapshot", key],
    queryFn: () => load<Snapshot>(`${key}.json`),
    enabled: key !== undefined,
  });
}

/** Loads the national figures of Bangladesh Bank, which belong to no dataset. */
export function useCardPayments() {
  return useQuery({
    queryKey: ["card-payments"],
    queryFn: () => load<CardPayments>("bangladesh_card_payments.json"),
  });
}

/** Gives a page the results that the frame around it has loaded. */
export const useSnapshot = (): Snapshot => useOutletContext<Snapshot>();
