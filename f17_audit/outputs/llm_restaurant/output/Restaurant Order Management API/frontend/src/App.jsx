import { useState } from 'react';
import { useResources } from './crud.js';
import { listCustomers, createCustomer, updateCustomer, deleteCustomer, listCategories, createCategory, updateCategory, deleteCategory, listMenuItems, createMenuItem, updateMenuItem, deleteMenuItem, listOrders, createOrder, updateOrder, deleteOrder, listOrderItems, createOrderItem, updateOrderItem, deleteOrderItem } from './api.js';
import CustomerPage from './pages/CustomerPage.jsx';
import CategoryPage from './pages/CategoryPage.jsx';
import MenuItemPage from './pages/MenuItemPage.jsx';
import OrderPage from './pages/OrderPage.jsx';
import OrderItemPage from './pages/OrderItemPage.jsx';
import './App.css';

const resources = {
  customer: { list: listCustomers, create: createCustomer, update: updateCustomer, remove: deleteCustomer },
  category: { list: listCategories, create: createCategory, update: updateCategory, remove: deleteCategory },
  menu_item: { list: listMenuItems, create: createMenuItem, update: updateMenuItem, remove: deleteMenuItem },
  order: { list: listOrders, create: createOrder, update: updateOrder, remove: deleteOrder },
  order_item: { list: listOrderItems, create: createOrderItem, update: updateOrderItem, remove: deleteOrderItem },
};

export default function App() {
  const [active] = useState('customer'); // placeholder for future navigation
  const { items, error, create, update, remove } = useResources(resources);

  const noop = () => {};

  return (
    <main className="app">
      <h1>Restaurant Order Management</h1>
      {error && <div role="alert">{error}</div>}
      <CustomerPage
        items={items.customer}
        onCreate={(payload) => create('customer', payload)}
        onUpdate={(record, changes) => update('customer', record, changes)}
        onDelete={(record) => remove('customer', record)}
        onToggle={noop}
      />
      <CategoryPage
        items={items.category}
        onCreate={(payload) => create('category', payload)}
        onUpdate={(record, changes) => update('category', record, changes)}
        onDelete={(record) => remove('category', record)}
        onToggle={noop}
      />
      <MenuItemPage
        items={items.menu_item}
        onCreate={(payload) => create('menu_item', payload)}
        onUpdate={(record, changes) => update('menu_item', record, changes)}
        onDelete={(record) => remove('menu_item', record)}
        onToggle={noop}
      />
      <OrderPage
        items={items.order}
        onCreate={(payload) => create('order', payload)}
        onUpdate={(record, changes) => update('order', record, changes)}
        onDelete={(record) => remove('order', record)}
        onToggle={noop}
      />
      <OrderItemPage
        items={items.order_item}
        onCreate={(payload) => create('order_item', payload)}
        onUpdate={(record, changes) => update('order_item', record, changes)}
        onDelete={(record) => remove('order_item', record)}
        onToggle={noop}
      />
    </main>
  );
}