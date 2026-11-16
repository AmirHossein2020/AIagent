import { useState } from "react";

import "./App.css";
import { APP_SUBTITLE, PAGE_LABELS } from "./appConfig.js";
import { useResources } from "./crud.js";
import {
  listProducts,
  createProduct,
  updateProduct,
  deleteProduct,
  listSuppliers,
  createSupplier,
  updateSupplier,
  deleteSupplier,
  listStockMovements,
  createStockMovement,
  updateStockMovement,
  deleteStockMovement,
} from "./api.js";
import ProductPage from "./pages/ProductPage.jsx";
import SupplierPage from "./pages/SupplierPage.jsx";
import StockMovementPage from "./pages/StockMovementPage.jsx";

// The generated CRUD controller owns record state, record identity and every
// API call. App.jsx only wires the generated pages to that controller, so an
// edit or delete updates the list from the server response immediately.
// The page labels and subtitle come from ./appConfig.js, so application copy
// can change without a second shell implementation.
const resources = {
  product: { list: listProducts, create: createProduct, update: updateProduct, remove: deleteProduct },
  supplier: { list: listSuppliers, create: createSupplier, update: updateSupplier, remove: deleteSupplier },
  stock_movement: { list: listStockMovements, create: createStockMovement, update: updateStockMovement, remove: deleteStockMovement },
};

export default function App() {
  const [active, setActive] = useState("product");
  const { items, error, create, update, remove } = useResources(resources);

  return (
    <main className="app">
      <header className="app__header">
        <h1>F20 Inventory Management</h1>
        <p className="app__subtitle">
          {APP_SUBTITLE || "Manage product, supplier, stock movement in one place."}
        </p>
        <nav className="tabs" aria-label="Sections">
          <button
            key="product"
            type="button"
            className={`tab ${active === "product" ? "tab--active" : ""}`}
            aria-current={active === "product" ? "page" : undefined}
            onClick={() => setActive("product")}
          >
            {PAGE_LABELS["product"] ?? "Products"}
          </button>
          <button
            key="supplier"
            type="button"
            className={`tab ${active === "supplier" ? "tab--active" : ""}`}
            aria-current={active === "supplier" ? "page" : undefined}
            onClick={() => setActive("supplier")}
          >
            {PAGE_LABELS["supplier"] ?? "Suppliers"}
          </button>
          <button
            key="stock_movement"
            type="button"
            className={`tab ${active === "stock_movement" ? "tab--active" : ""}`}
            aria-current={active === "stock_movement" ? "page" : undefined}
            onClick={() => setActive("stock_movement")}
          >
            {PAGE_LABELS["stock_movement"] ?? "Stock_movements"}
          </button>
        </nav>
      </header>
      {error ? (
        <p className="form-error" role="alert">
          {error}
        </p>
      ) : null}
        {active === "product" ? (
          <ProductPage
            items={items.product}
            onCreate={(payload) => create("product", payload)}
            onUpdate={(record, changes) => update("product", record, changes)}
            onDelete={(record) => remove("product", record)}
          />
        ) : null}
        {active === "supplier" ? (
          <SupplierPage
            items={items.supplier}
            onCreate={(payload) => create("supplier", payload)}
            onUpdate={(record, changes) => update("supplier", record, changes)}
            onDelete={(record) => remove("supplier", record)}
          />
        ) : null}
        {active === "stock_movement" ? (
          <StockMovementPage
            items={items.stock_movement}
            onCreate={(payload) => create("stock_movement", payload)}
            onUpdate={(record, changes) => update("stock_movement", record, changes)}
            onDelete={(record) => remove("stock_movement", record)}
          />
        ) : null}
    </main>
  );
}
