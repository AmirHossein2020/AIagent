import { useEffect, useState } from "react";

import "./App.css";
import {
  listCategories,
  createCategory,
  updateCategory,
  deleteCategory,
  listProducts,
  createProduct,
  updateProduct,
  deleteProduct,
  listCarts,
  createCart,
  updateCart,
  deleteCart,
  listCartItems,
  createCartItem,
  updateCartItem,
  deleteCartItem,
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
import ProductPage from "./pages/ProductPage.jsx";
import CartPage from "./pages/CartPage.jsx";
import CartItemPage from "./pages/CartItemPage.jsx";
import OrderPage from "./pages/OrderPage.jsx";
import OrderItemPage from "./pages/OrderItemPage.jsx";

const loaders = {
  category: listCategories,
  product: listProducts,
  cart: listCarts,
  cart_item: listCartItems,
  order: listOrders,
  order_item: listOrderItems,
};

const creators = {
  category: createCategory,
  product: createProduct,
  cart: createCart,
  cart_item: createCartItem,
  order: createOrder,
  order_item: createOrderItem,
};

const updaters = {
  category: updateCategory,
  product: updateProduct,
  cart: updateCart,
  cart_item: updateCartItem,
  order: updateOrder,
  order_item: updateOrderItem,
};

const deleters = {
  category: deleteCategory,
  product: deleteProduct,
  cart: deleteCart,
  cart_item: deleteCartItem,
  order: deleteOrder,
  order_item: deleteOrderItem,
};

const resourceNames = ["category", "product", "cart", "cart_item", "order", "order_item"];

export default function App() {
  const [active, setActive] = useState("category");
  const [items, setItems] = useState({ category: [], product: [], cart: [], cart_item: [], order: [], order_item: [] });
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

  async function handleToggleCart(record) {
    await handleUpdate("cart", record, { is_active: !record.is_active });
  }

  return (
    <main className="app">
      <header className="app__header">
        <h1>ecommerce_retail_platform</h1>
        <p className="app__subtitle">Manage category, product, cart, cart item, order, order item in one place.</p>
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
            key="product"
            type="button"
            className={`tab ${active === "product" ? "tab--active" : ""}`}
            onClick={() => setActive("product")}
          >
            Products
          </button>
          <button
            key="cart"
            type="button"
            className={`tab ${active === "cart" ? "tab--active" : ""}`}
            onClick={() => setActive("cart")}
          >
            Carts
          </button>
          <button
            key="cart_item"
            type="button"
            className={`tab ${active === "cart_item" ? "tab--active" : ""}`}
            onClick={() => setActive("cart_item")}
          >
            Cart_items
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
        {active === "product" ? (
          <ProductPage
            items={items.product}
            onCreate={(payload) => handleCreate("product", payload)}
            onUpdate={(record, payload) => handleUpdate("product", record, payload)}
            onDelete={(record) => handleDelete("product", record)}
          />
        ) : null}
        {active === "cart" ? (
          <CartPage
            items={items.cart}
            onCreate={(payload) => handleCreate("cart", payload)}
            onUpdate={(record, payload) => handleUpdate("cart", record, payload)}
            onDelete={(record) => handleDelete("cart", record)} onToggle={handleToggleCart}
          />
        ) : null}
        {active === "cart_item" ? (
          <CartItemPage
            items={items.cart_item}
            onCreate={(payload) => handleCreate("cart_item", payload)}
            onUpdate={(record, payload) => handleUpdate("cart_item", record, payload)}
            onDelete={(record) => handleDelete("cart_item", record)}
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
