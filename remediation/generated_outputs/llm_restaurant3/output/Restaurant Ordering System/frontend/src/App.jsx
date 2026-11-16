import React, { useState, useEffect } from "react";
import "./App.css";

import CustomerPage from "./pages/CustomerPage.jsx";
import CategoryPage from "./pages/CategoryPage.jsx";
import MenuItemPage from "./pages/MenuItemPage.jsx";
import OrderPage from "./pages/OrderPage.jsx";
import OrderItemPage from "./pages/OrderItemPage.jsx";

import {
  listCustomers,
  createCustomer,
  updateCustomer,
  deleteCustomer,
  listCategories,
  createCategory,
  updateCategory,
  deleteCategory,
  listMenuItems,
  createMenuItem,
  updateMenuItem,
  deleteMenuItem,
  listOrders,
  createOrder,
  updateOrder,
  deleteOrder,
  listOrderItems,
  createOrderItem,
  updateOrderItem,
  deleteOrderItem,
} from "./api.js";

export default function App() {
  const [customers, setCustomers] = useState([]);
  const [categories, setCategories] = useState([]);
  const [menuItems, setMenuItems] = useState([]);
  const [orders, setOrders] = useState([]);
  const [orderItems, setOrderItems] = useState([]);
  const [error, setError] = useState("");

  // Fetch all resources on mount
  useEffect(() => {
    const fetchAll = async () => {
      try {
        const [
          custs,
          cats,
          items,
          ords,
          ordItems,
        ] = await Promise.all([
          listCustomers(),
          listCategories(),
          listMenuItems(),
          listOrders(),
          listOrderItems(),
        ]);
        setCustomers(custs);
        setCategories(cats);
        setMenuItems(items);
        setOrders(ords);
        setOrderItems(ordItems);
      } catch (e) {
        setError(e.message || "Failed to load data");
      }
    };
    fetchAll();
  }, []);

  // Generic CRUD helpers
  const handleCreate = async (apiCreate, setList, list) => async (data) => {
    try {
      const newItem = await apiCreate(data);
      setList([...list, newItem]);
    } catch (e) {
      setError(e.message || "Create failed");
    }
  };

  const handleUpdate = async (apiUpdate, setList, list) => async (id, data) => {
    try {
      const updated = await apiUpdate(id, data);
      setList(list.map((item) => (item.id === id ? updated : item)));
    } catch (e) {
      setError(e.message || "Update failed");
    }
  };

  const handleDelete = async (apiDelete, setList, list) => async (id) => {
    try {
      await apiDelete(id);
      setList(list.filter((item) => item.id !== id));
    } catch (e) {
      setError(e.message || "Delete failed");
    }
  };

  // Toggle status for orders
  const toggleOrderStatus = async (order) => {
    const statusOrder = ["pending", "preparing", "ready", "completed", "cancelled"];
    const currentIndex = statusOrder.indexOf(order.status);
    const nextStatus =
      currentIndex >= 0 && currentIndex < statusOrder.length - 1
        ? statusOrder[currentIndex + 1]
        : statusOrder[0];
    await handleUpdate(updateOrder, setOrders, orders)(order.id, {
      ...order,
      status: nextStatus,
    });
  };

  return (
    <main className="app">
      <h1>Restaurant Ordering System</h1>
      {error && (
        <div role="alert" className="error-alert">
          {error}
        </div>
      )}
      <CustomerPage
        items={customers}
        onCreate={handleCreate(createCustomer, setCustomers, customers)}
        onUpdate={handleUpdate(updateCustomer, setCustomers, customers)}
        onDelete={handleDelete(deleteCustomer, setCustomers, customers)}
        onToggle={() => {}}
      />
      <CategoryPage
        items={categories}
        onCreate={handleCreate(createCategory, setCategories, categories)}
        onUpdate={handleUpdate(updateCategory, setCategories, categories)}
        onDelete={handleDelete(deleteCategory, setCategories, categories)}
        onToggle={() => {}}
      />
      <MenuItemPage
        items={menuItems}
        onCreate={handleCreate(createMenuItem, setMenuItems, menuItems)}
        onUpdate={handleUpdate(updateMenuItem, setMenuItems, menuItems)}
        onDelete={handleDelete(deleteMenuItem, setMenuItems, menuItems)}
        onToggle={() => {}}
      />
      <OrderPage
        items={orders}
        onCreate={handleCreate(createOrder, setOrders, orders)}
        onUpdate={handleUpdate(updateOrder, setOrders, orders)}
        onDelete={handleDelete(deleteOrder, setOrders, orders)}
        onToggle={toggleOrderStatus}
      />
      <OrderItemPage
        items={orderItems}
        onCreate={handleCreate(createOrderItem, setOrderItems, orderItems)}
        onUpdate={handleUpdate(updateOrderItem, setOrderItems, orderItems)}
        onDelete={handleDelete(deleteOrderItem, setOrderItems, orderItems)}
        onToggle={() => {}}
      />
    </main>
  );
}