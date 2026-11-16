import { useState } from 'react';
import { useResources } from './crud.js';
import {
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
} from './api.js';
import CategoryPage from './pages/CategoryPage.jsx';
import MenuItemPage from './pages/MenuItemPage.jsx';
import OrderPage from './pages/OrderPage.jsx';
import OrderItemPage from './pages/OrderItemPage.jsx';
import './App.css';

const resources = {
  category: { list: listCategories, create: createCategory, update: updateCategory, remove: deleteCategory },
  menu_item: { list: listMenuItems, create: createMenuItem, update: updateMenuItem, remove: deleteMenuItem },
  order: { list: listOrders, create: createOrder, update: updateOrder, remove: deleteOrder },
  order_item: { list: listOrderItems, create: createOrderItem, update: updateOrderItem, remove: deleteOrderItem },
};

export default function App() {
  const [active, setActive] = useState('category');
  const { items, error, create, update, remove } = useResources(resources);

  const renderPage = () => {
    switch (active) {
      case 'category':
        return (
          <CategoryPage
            items={items.category}
            onCreate={(payload) => create('category', payload)}
            onUpdate={(record, changes) => update('category', record, changes)}
            onDelete={(record) => remove('category', record)}
            onToggle={undefined}
          />
        );
      case 'menu_item':
        return (
          <MenuItemPage
            items={items.menu_item}
            onCreate={(payload) => create('menu_item', payload)}
            onUpdate={(record, changes) => update('menu_item', record, changes)}
            onDelete={(record) => remove('menu_item', record)}
            onToggle={undefined}
          />
        );
      case 'order':
        return (
          <OrderPage
            items={items.order}
            onCreate={(payload) => create('order', payload)}
            onUpdate={(record, changes) => update('order', record, changes)}
            onDelete={(record) => remove('order', record)}
            onToggle={undefined}
          />
        );
      case 'order_item':
        return (
          <OrderItemPage
            items={items.order_item}
            onCreate={(payload) => create('order_item', payload)}
            onUpdate={(record, changes) => update('order_item', record, changes)}
            onDelete={(record) => remove('order_item', record)}
            onToggle={undefined}
          />
        );
      default:
        return null;
    }
  };

  return (
    <main className="app">
      <h1>Restaurant Ordering System</h1>
      <nav className="nav">
        <button onClick={() => setActive('category')}>Category</button>
        <button onClick={() => setActive('menu_item')}>MenuItem</button>
        <button onClick={() => setActive('order')}>Order</button>
        <button onClick={() => setActive('order_item')}>OrderItem</button>
      </nav>
      {error && <div role="alert">{error}</div>}
      {renderPage()}
    </main>
  );
}