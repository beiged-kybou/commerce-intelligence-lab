/** The pages and their addresses. */

import type { ComponentType } from "react";
import { Navigate, Route, Routes } from "react-router";

import { type PageLink, Shell } from "./components/Shell";
import { BangladeshPage } from "./pages/BangladeshPage";
import { CustomersPage } from "./pages/CustomersPage";
import { DataPage } from "./pages/DataPage";
import { DeliveryPage } from "./pages/DeliveryPage";
import { ForecastPage } from "./pages/ForecastPage";
import { MarketingPage } from "./pages/MarketingPage";
import { OverviewPage } from "./pages/OverviewPage";
import { ProductsPage } from "./pages/ProductsPage";
import { ScenariosPage } from "./pages/ScenariosPage";

const PAGES: (PageLink & { Page: ComponentType })[] = [
  { path: "/", name: "Overview", Page: OverviewPage },
  { path: "/customers", name: "Customers", Page: CustomersPage },
  { path: "/marketing", name: "Marketing", Page: MarketingPage, needs: "marketing" },
  { path: "/products", name: "Products", Page: ProductsPage },
  { path: "/delivery", name: "Delivery", Page: DeliveryPage, needs: "delivery" },
  { path: "/forecast", name: "Forecast", Page: ForecastPage },
  { path: "/scenarios", name: "Scenarios", Page: ScenariosPage },
  { path: "/data", name: "Data", Page: DataPage },
  { path: "/bangladesh", name: "Bangladesh", Page: BangladeshPage, standalone: true },
];

export function App() {
  return (
    <Routes>
      <Route element={<Shell links={PAGES} />}>
        {PAGES.map(({ path, Page }) => (
          <Route key={path} path={path} element={<Page />} />
        ))}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
