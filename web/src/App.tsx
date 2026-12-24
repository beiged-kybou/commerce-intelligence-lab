/** The pages and their addresses. */

import { Navigate, Route, Routes } from "react-router";

import { Shell } from "./components/Shell";
import { CustomersPage } from "./pages/CustomersPage";
import { DataPage } from "./pages/DataPage";
import { ForecastPage } from "./pages/ForecastPage";
import { OverviewPage } from "./pages/OverviewPage";
import { ProductsPage } from "./pages/ProductsPage";
import { ScenariosPage } from "./pages/ScenariosPage";

const PAGES = [
  { path: "/", name: "Overview", Page: OverviewPage },
  { path: "/customers", name: "Customers", Page: CustomersPage },
  { path: "/products", name: "Products", Page: ProductsPage },
  { path: "/forecast", name: "Forecast", Page: ForecastPage },
  { path: "/scenarios", name: "Scenarios", Page: ScenariosPage },
  { path: "/data", name: "Data", Page: DataPage },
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
