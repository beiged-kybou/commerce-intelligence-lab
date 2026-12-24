/** Starts the dashboard. */

import "@fontsource-variable/anek-bangla";
import "@fontsource-variable/pixelify-sans";
import "./theme/themes.css";
import "./base.css";
import "./components/components.css";
import "./scene/scene.css";
import "./theme/theme.css";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router";

import { App } from "./App";
import { WeatherLayer } from "./theme/WeatherLayer";

// The result files change only with a new release, so one load per visit is enough.
const queries = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity } } });

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queries}>
      <WeatherLayer />
      <BrowserRouter>
        <App />
      </BrowserRouter>
    </QueryClientProvider>
  </StrictMode>,
);
