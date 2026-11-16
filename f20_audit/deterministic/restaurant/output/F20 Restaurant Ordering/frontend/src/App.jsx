import { useState } from "react";

import "./App.css";
import { APP_SUBTITLE, PAGE_LABELS } from "./appConfig.js";
import { useResources } from "./crud.js";
import {
  listCategories,
  createCategory,
  updateCategory,
  deleteCategory,
  listMenuItems,
  createMenuItem,
  updateMenuItem,
  deleteMenuItem,
  listCustomers,
  createCustomer,
  updateCustomer,
  deleteCustomer,
  listOrders,
  createOrder,
  updateOrder,
  deleteOrder,
  listOrderItems,
  createOrderItem,
  updateOrderItem,
  deleteOrderItem,
} from "./api.js";
import CategoryPage from "./pages/CategoryPage.jsx";
import MenuItemPage from "./pages/MenuItemPage.jsx";
import CustomerPage from "./pages/CustomerPage.jsx";
import OrderPage from "./pages/OrderPage.jsx";
import OrderItemPage from "./pages/OrderItemPage.jsx";

// The generated CRUD controller owns record state, record identity and every
// API call. App.jsx only wires the generated pages to that controller, so an
// edit or delete updates the list from the server response immediately.
// The page labels and subtitle come from ./appConfig.js, so application copy
// can change without a second shell implementation.
const resources = {
  category: { list: listCategories, create: createCategory, update: updateCategory, remove: deleteCategory },
  menu_item: { list: listMenuItems, create: createMenuItem, update: updateMenuItem, remove: deleteMenuItem },
  customer: { list: listCustomers, create: createCustomer, update: updateCustomer, remove: deleteCustomer },
  order: { list: listOrders, create: createOrder, update: updateOrder, remove: deleteOrder },
  order_item: { list: listOrderItems, create: createOrderItem, update: updateOrderItem, remove: deleteOrderItem },
};

export default function App() {
  const [active, setActive] = useState("category");
  const { items, error, create, update, remove } = useResources(resources);

  return (
    <main className="app">
      <header className="app__header">
        <h1>F20 Restaurant Ordering</h1>
        <p className="app__subtitle">
          {APP_SUBTITLE || "Manage category, menu item, customer, order, order item in one place."}
        </p>
        <nav className="tabs" aria-label="Sections">
          <button
            key="category"
            type="button"
            className={`tab ${active === "category" ? "tab--active" : ""}`}
            aria-current={active === "category" ? "page" : undefined}
            onClick={() => setActive("category")}
          >
            {PAGE_LABELS["category"] ?? "Categories"}
          </button>
          <button
            key="menu_item"
            type="button"
            className={`tab ${active === "menu_item" ? "tab--active" : ""}`}
            aria-current={active === "menu_item" ? "page" : undefined}
            onClick={() => setActive("menu_item")}
          >
            {PAGE_LABELS["menu_item"] ?? "Menu_items"}
          </button>
          <button
            key="customer"
            type="button"
            className={`tab ${active === "customer" ? "tab--active" : ""}`}
            aria-current={active === "customer" ? "page" : undefined}
            onClick={() => setActive("customer")}
          >
            {PAGE_LABELS["customer"] ?? "Customers"}
          </button>
          <button
            key="order"
            type="button"
            className={`tab ${active === "order" ? "tab--active" : ""}`}
            aria-current={active === "order" ? "page" : undefined}
            onClick={() => setActive("order")}
          >
            {PAGE_LABELS["order"] ?? "Orders"}
          </button>
          <button
            key="order_item"
            type="button"
            className={`tab ${active === "order_item" ? "tab--active" : ""}`}
            aria-current={active === "order_item" ? "page" : undefined}
            onClick={() => setActive("order_item")}
          >
            {PAGE_LABELS["order_item"] ?? "Order_items"}
          </button>
        </nav>
      </header>
      {error ? (
        <p className="form-error" role="alert">
          {error}
        </p>
      ) : null}
        {active === "category" ? (
          <CategoryPage
            items={items.category}
            onCreate={(payload) => create("category", payload)}
            onUpdate={(record, changes) => update("category", record, changes)}
            onDelete={(record) => remove("category", record)}
          />
        ) : null}
        {active === "menu_item" ? (
          <MenuItemPage
            items={items.menu_item}
            onCreate={(payload) => create("menu_item", payload)}
            onUpdate={(record, changes) => update("menu_item", record, changes)}
            onDelete={(record) => remove("menu_item", record)}
            onToggle={(record) => update("menu_item", record, { available: !record.available })}
          />
        ) : null}
        {active === "customer" ? (
          <CustomerPage
            items={items.customer}
            onCreate={(payload) => create("customer", payload)}
            onUpdate={(record, changes) => update("customer", record, changes)}
            onDelete={(record) => remove("customer", record)}
          />
        ) : null}
        {active === "order" ? (
          <OrderPage
            items={items.order}
            onCreate={(payload) => create("order", payload)}
            onUpdate={(record, changes) => update("order", record, changes)}
            onDelete={(record) => remove("order", record)}
          />
        ) : null}
        {active === "order_item" ? (
          <OrderItemPage
            items={items.order_item}
            onCreate={(payload) => create("order_item", payload)}
            onUpdate={(record, changes) => update("order_item", record, changes)}
            onDelete={(record) => remove("order_item", record)}
          />
        ) : null}
    </main>
  );
}
