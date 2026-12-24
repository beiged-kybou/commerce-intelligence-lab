/** The frame around every page: name, navigation, theme and the choice of dataset. */

import { NavLink, Outlet, useLocation } from "react-router";

import { useDatasets, useSnapshotFile } from "../lib/data";
import { ThemePicker } from "../theme/ThemePicker";
import { Choice } from "./Choice";
import { SlidingMarker } from "./SlidingMarker";

export function Shell({ links }: { links: { path: string; name: string }[] }) {
  const { pathname, search } = useLocation();
  const { datasets, current, choose, error: indexError } = useDatasets();
  const { data: snapshot, error } = useSnapshotFile(current?.key);
  const problem = indexError ?? error;
  return (
    <>
      <header className="top-bar">
        <span className="brand">Intelligence Lab</span>
        <nav aria-label="Main">
          <SlidingMarker className="tabs" current={pathname}>
            {links.map(({ path, name }) => (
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
      <main key={pathname + current?.key} className="page">
        {problem && <p className="empty">{problem.message}</p>}
        {snapshot && current && (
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
