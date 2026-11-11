import { useEffect, useState } from "react";

import "./App.css";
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

const loaders = {
  category: listCategories,
  menu_item: listMenuItems,
  customer: listCustomers,
  order: listOrders,
  order_item: listOrderItems,
};

const creators = {
  category: createCategory,
  menu_item: createMenuItem,
  customer: createCustomer,
  order: createOrder,
  order_item: createOrderItem,
};

const updaters = {
  category: updateCategory,
  menu_item: updateMenuItem,
  customer: updateCustomer,
  order: updateOrder,
  order_item: updateOrderItem,
};

const deleters = {
  category: deleteCategory,
  menu_item: deleteMenuItem,
  customer: deleteCustomer,
  order: deleteOrder,
  order_item: deleteOrderItem,
};

const resourceNames = ["category", "menu_item", "customer", "order", "order_item"];

export default function App() {
  const [active, setActive] = useState("category");
  const [items, setItems] = useState({ category: [], menu_item: [], customer: [], order: [], order_item: [] });
  const [error, setError] = useState("");

  useEffect(() => {
    let alive = true;
    Promise.all(
      resourceNames.map((name) =>
        loaders[name]().then((data) => [name, Array.isArray(data) ? data : data.results ?? []])
      )
    )
      .then((entries) => {
        if (alive) {
          setItems((current) => ({ ...current, ...Object.fromEntries(entries) }));
        }
      })
      .catch((loadError) => {
        if (alive) {
          setError(loadError.message || "Could not load records from the API.");
        }
      });
    return () => {
      alive = false;
    };
  }, []);

  async function handleCreate(resource, payload) {
    const created = await creators[resource](payload);
    setItems((current) => ({ ...current, [resource]: [created, ...current[resource]] }));
  }

  async function handleUpdate(resource, record, payload) {
    const updated = await updaters[resource](record.id, payload);
    setItems((current) => ({
      ...current,
      [resource]: current[resource].map((entry) => (entry.id === updated.id ? updated : entry)),
    }));
  }

  async function handleDelete(resource, record) {
    await deleters[resource](record.id);
    setItems((current) => ({
      ...current,
      [resource]: current[resource].filter((entry) => entry.id !== record.id),
    }));
  }

  async function handleToggleMenuItem(record) {
    await handleUpdate("menu_item", record, { available: !record.available });
  }

  return (
    <main className="app">
      <header className="app__header">
        <h1>Remediation Restaurant Ordering</h1>
        <p className="app__subtitle">Manage category, menu item, customer, order, order item in one place.</p>
        <nav className="tabs">
          <button
            key="category"
            type="button"
            className={`tab ${active === "category" ? "tab--active" : ""}`}
            onClick={() => setActive("category")}
          >
            Categories
          </button>
          <button
            key="menu_item"
            type="button"
            className={`tab ${active === "menu_item" ? "tab--active" : ""}`}
            onClick={() => setActive("menu_item")}
          >
            Menu_items
          </button>
          <button
            key="customer"
            type="button"
            className={`tab ${active === "customer" ? "tab--active" : ""}`}
            onClick={() => setActive("customer")}
          >
            Customers
          </button>
          <button
            key="order"
            type="button"
            className={`tab ${active === "order" ? "tab--active" : ""}`}
            onClick={() => setActive("order")}
          >
            Orders
          </button>
          <button
            key="order_item"
            type="button"
            className={`tab ${active === "order_item" ? "tab--active" : ""}`}
            onClick={() => setActive("order_item")}
          >
            Order_items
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
            onCreate={(payload) => handleCreate("category", payload)}
            onUpdate={(record, payload) => handleUpdate("category", record, payload)}
            onDelete={(record) => handleDelete("category", record)}
          />
        ) : null}
        {active === "menu_item" ? (
          <MenuItemPage
            items={items.menu_item}
            onCreate={(payload) => handleCreate("menu_item", payload)}
            onUpdate={(record, payload) => handleUpdate("menu_item", record, payload)}
            onDelete={(record) => handleDelete("menu_item", record)} onToggle={handleToggleMenuItem}
          />
        ) : null}
        {active === "customer" ? (
          <CustomerPage
            items={items.customer}
            onCreate={(payload) => handleCreate("customer", payload)}
            onUpdate={(record, payload) => handleUpdate("customer", record, payload)}
            onDelete={(record) => handleDelete("customer", record)}
          />
        ) : null}
        {active === "order" ? (
          <OrderPage
            items={items.order}
            onCreate={(payload) => handleCreate("order", payload)}
            onUpdate={(record, payload) => handleUpdate("order", record, payload)}
            onDelete={(record) => handleDelete("order", record)}
          />
        ) : null}
        {active === "order_item" ? (
          <OrderItemPage
            items={items.order_item}
            onCreate={(payload) => handleCreate("order_item", payload)}
            onUpdate={(record, payload) => handleUpdate("order_item", record, payload)}
            onDelete={(record) => handleDelete("order_item", record)}
          />
        ) : null}
    </main>
  );
}
