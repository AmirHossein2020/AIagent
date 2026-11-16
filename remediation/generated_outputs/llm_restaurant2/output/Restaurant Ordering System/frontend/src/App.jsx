import { useState, useEffect } from "react";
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
  const [error, setError] = useState(null);

  // Fetch all resources on mount
  useEffect(() => {
    const fetchAll = async () => {
      try {
        const [
          customersData,
          categoriesData,
          menuItemsData,
          ordersData,
          orderItemsData,
        ] = await Promise.all([
          listCustomers(),
          listCategories(),
          listMenuItems(),
          listOrders(),
          listOrderItems(),
        ]);
        setCustomers(customersData);
        setCategories(categoriesData);
        setMenuItems(menuItemsData);
        setOrders(ordersData);
        setOrderItems(orderItemsData);
        setError(null);
      } catch (e) {
        setError(e.message || "Failed to load data");
      }
    };
    fetchAll();
  }, []);

  // Customer handlers
  const handleCreateCustomer = async (data) => {
    try {
      const newCustomer = await createCustomer(data);
      setCustomers((prev) => [...prev, newCustomer]);
      setError(null);
    } catch (e) {
      setError(e.message || "Failed to create customer");
    }
  };
  const handleUpdateCustomer = async (updated) => {
    try {
      const customer = await updateCustomer(updated);
      setCustomers((prev) =>
        prev.map((c) => (c.id === customer.id ? customer : c))
      );
      setError(null);
    } catch (e) {
      setError(e.message || "Failed to update customer");
    }
  };
  const handleDeleteCustomer = async (id) => {
    try {
      await deleteCustomer(id);
      setCustomers((prev) => prev.filter((c) => c.id !== id));
      setError(null);
    } catch (e) {
      setError(e.message || "Failed to delete customer");
    }
  };
  const handleToggleCustomer = () => {};

  // Category handlers
  const handleCreateCategory = async (data) => {
    try {
      const newCategory = await createCategory(data);
      setCategories((prev) => [...prev, newCategory]);
      setError(null);
    } catch (e) {
      setError(e.message || "Failed to create category");
    }
  };
  const handleUpdateCategory = async (updated) => {
    try {
      const category = await updateCategory(updated);
      setCategories((prev) =>
        prev.map((c) => (c.id === category.id ? category : c))
      );
      setError(null);
    } catch (e) {
      setError(e.message || "Failed to update category");
    }
  };
  const handleDeleteCategory = async (id) => {
    try {
      await deleteCategory(id);
      setCategories((prev) => prev.filter((c) => c.id !== id));
      setError(null);
    } catch (e) {
      setError(e.message || "Failed to delete category");
    }
  };
  const handleToggleCategory = () => {};

  // MenuItem handlers
  const handleCreateMenuItem = async (data) => {
    try {
      const newItem = await createMenuItem(data);
      setMenuItems((prev) => [...prev, newItem]);
      setError(null);
    } catch (e) {
      setError(e.message || "Failed to create menu item");
    }
  };
  const handleUpdateMenuItem = async (updated) => {
    try {
      const item = await updateMenuItem(updated);
      setMenuItems((prev) =>
        prev.map((i) => (i.id === item.id ? item : i))
      );
      setError(null);
    } catch (e) {
      setError(e.message || "Failed to update menu item");
    }
  };
  const handleDeleteMenuItem = async (id) => {
    try {
      await deleteMenuItem(id);
      setMenuItems((prev) => prev.filter((i) => i.id !== id));
      setError(null);
    } catch (e) {
      setError(e.message || "Failed to delete menu item");
    }
  };
  const handleToggleMenuItem = () => {};

  // Order handlers
  const handleCreateOrder = async (data) => {
    try {
      const newOrder = await createOrder(data);
      setOrders((prev) => [...prev, newOrder]);
      setError(null);
    } catch (e) {
      setError(e.message || "Failed to create order");
    }
  };
  const handleUpdateOrder = async (updated) => {
    try {
      const order = await updateOrder(updated);
      setOrders((prev) =>
        prev.map((o) => (o.id === order.id ? order : o))
      );
      setError(null);
    } catch (e) {
      setError(e.message || "Failed to update order");
    }
  };
  const handleDeleteOrder = async (id) => {
    try {
      await deleteOrder(id);
      setOrders((prev) => prev.filter((o) => o.id !== id));
      setError(null);
    } catch (e) {
      setError(e.message || "Failed to delete order");
    }
  };
  const handleToggleOrder = async (order) => {
    try {
      const newStatus =
        order.status === "completed" ? "pending" : "completed";
      const updated = await updateOrder({ ...order, status: newStatus });
      setOrders((prev) =>
        prev.map((o) => (o.id === updated.id ? updated : o))
      );
      setError(null);
    } catch (e) {
      setError(e.message || "Failed to toggle order status");
    }
  };

  // OrderItem handlers
  const handleCreateOrderItem = async (data) => {
    try {
      const newItem = await createOrderItem(data);
      setOrderItems((prev) => [...prev, newItem]);
      setError(null);
    } catch (e) {
      setError(e.message || "Failed to create order item");
    }
  };
  const handleUpdateOrderItem = async (updated) => {
    try {
      const item = await updateOrderItem(updated);
      setOrderItems((prev) =>
        prev.map((i) => (i.id === item.id ? item : i))
      );
      setError(null);
    } catch (e) {
      setError(e.message || "Failed to update order item");
    }
  };
  const handleDeleteOrderItem = async (id) => {
    try {
      await deleteOrderItem(id);
      setOrderItems((prev) => prev.filter((i) => i.id !== id));
      setError(null);
    } catch (e) {
      setError(e.message || "Failed to delete order item");
    }
  };
  const handleToggleOrderItem = () => {};

  return (
    <div className="app">
      <h1>Restaurant Ordering System</h1>
      {error && (
        <div role="alert" className="error-alert">
          {error}
        </div>
      )}
      <CustomerPage
        items={customers}
        onCreate={handleCreateCustomer}
        onUpdate={handleUpdateCustomer}
        onDelete={handleDeleteCustomer}
        onToggle={handleToggleCustomer}
      />
      <CategoryPage
        items={categories}
        onCreate={handleCreateCategory}
        onUpdate={handleUpdateCategory}
        onDelete={handleDeleteCategory}
        onToggle={handleToggleCategory}
      />
      <MenuItemPage
        items={menuItems}
        onCreate={handleCreateMenuItem}
        onUpdate={handleUpdateMenuItem}
        onDelete={handleDeleteMenuItem}
        onToggle={handleToggleMenuItem}
      />
      <OrderPage
        items={orders}
        onCreate={handleCreateOrder}
        onUpdate={handleUpdateOrder}
        onDelete={handleDeleteOrder}
        onToggle={handleToggleOrder}
      />
      <OrderItemPage
        items={orderItems}
        onCreate={handleCreateOrderItem}
        onUpdate={handleUpdateOrderItem}
        onDelete={handleDeleteOrderItem}
        onToggle={handleToggleOrderItem}
      />
    </div>
  );
}