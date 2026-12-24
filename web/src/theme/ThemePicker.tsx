/** A button that opens the list of themes. */

import { type MouseEvent, useState } from "react";

import { currentTheme, switchTheme, type ThemeId, THEMES } from "./themes";

export function ThemePicker() {
  const [active, setActive] = useState<ThemeId>(currentTheme);

  /** Applies a theme, starting the reveal at the option that was chosen. */
  function choose(event: MouseEvent<HTMLButtonElement>, id: ThemeId) {
    const box = event.currentTarget.getBoundingClientRect();
    switchTheme(id, box.left + box.width / 2, box.top + box.height / 2);
    setActive(id);
  }

  return (
    <div className="theme-picker">
      <button type="button" className="quiet" popoverTarget="theme-list">
        Theme
      </button>
      <div id="theme-list" popover="auto" className="theme-list">
        {THEMES.map((theme) => (
          <button
            key={theme.id}
            type="button"
            className="theme-option"
            data-theme={theme.id}
            aria-pressed={theme.id === active}
            onClick={(event) => choose(event, theme.id)}
          >
            <span className="theme-swatch" aria-hidden="true" />
            <span className="theme-name">{theme.name}</span>
            <span className="theme-hint">{theme.hint}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
