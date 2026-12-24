/** The frame around every page: name, navigation, theme and the choice of dataset. */

import { NavLink, Outlet, useLocation } from "react-router";

import { useDatasets, useSnapshotFile } from "../lib/data";
import type { Snapshot } from "../lib/types";
import { ThemePicker } from "../theme/ThemePicker";
import { Choice } from "./Choice";
import { SlidingMarker } from "./SlidingMarker";

export interface PageLink {
  path: string;
  name: string;
  /** The result without which the page is not offered. */
  needs?: keyof Snapshot;
  /** Shows the same figures whatever dataset is chosen. */
  standalone?: boolean;
}

export function Shell({ links }: { links: PageLink[] }) {
  const { pathname, search } = useLocation();
  const { datasets, current, choose, error: indexError } = useDatasets();
  const { data: snapshot, error } = useSnapshotFile(current?.key);
  const problem = indexError ?? error;
  const standalone = links.some((link) => link.standalone && link.path === pathname);
  const offered = links.filter(({ needs }) => !needs || snapshot?.[needs]);
  return (
    <>
      <header className="top-bar">
        <span className="brand">Intelligence Lab</span>
        <nav aria-label="Main">
          <SlidingMarker className="tabs" current={pathname + offered.length}>
            {offered.map(({ path, name }) => (
              <NavLink key={path} to={{ pathname: path, search }} end>
                {name}
              </NavLink>
            ))}
          </SlidingMarker>
        </nav>
        <div className="top-actions">
          <ThemePicker />
        </div>
      </header>
      <main key={standalone ? pathname : pathname + current?.key} className="page">
        {standalone && <Outlet />}
        {!standalone && problem && <p className="empty">{problem.message}</p>}
        {!standalone && snapshot && current && (
          <>
            <Choice
              label="Dataset"
              options={datasets.map(({ key, title }) => ({ value: key, label: title }))}
              value={current.key}
              onChange={choose}
            />
            <Outlet context={snapshot} />
          </>
        )}
      </main>
    </>
  );
}
