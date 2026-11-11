import React, { useState, useEffect } from "react";
import "./App.css";

import ProductPage from "./pages/ProductPage.jsx";
import SupplierPage from "./pages/SupplierPage.jsx";
import StockMovementPage from "./pages/StockMovementPage.jsx";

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

export default function App() {
  const [products, setProducts] = useState([]);
  const [suppliers, setSuppliers] = useState([]);
  const [stockMovements, setStockMovements] = useState([]);
  const [error, setError] = useState("");

  // Fetch initial data
  useEffect(() => {
    async function fetchData() {
      try {
        const [prod, supp, mov] = await Promise.all([
          listProducts(),
          listSuppliers(),
          listStockMovements(),
        ]);
        setProducts(prod);
        setSuppliers(supp);
        setStockMovements(mov);
      } catch (e) {
        setError(e.message || "Failed to load data.");
      }
    }
    fetchData();
  }, []);

  // Product handlers
  const handleCreateProduct = async (product) => {
    try {
      const newProd = await createProduct(product);
      setProducts((prev) => [...prev, newProd]);
      setError("");
    } catch (e) {
      setError(e.message || "Failed to create product.");
    }
  };

  const handleUpdateProduct = async (product, updates) => {
    try {
      const updated = await updateProduct(product, updates);
      setProducts((prev) =>
        prev.map((p) => (p.id === updated.id ? updated : p))
      );
      setError("");
    } catch (e) {
      setError(e.message || "Failed to update product.");
    }
  };

  const handleDeleteProduct = async (product) => {
    try {
      await deleteProduct(product);
      setProducts((prev) => prev.filter((p) => p.id !== product.id));
      setError("");
    } catch (e) {
      setError(e.message || "Failed to delete product.");
    }
  };

  // Supplier handlers
  const handleCreateSupplier = async (supplier) => {
    try {
      const newSupp = await createSupplier(supplier);
      setSuppliers((prev) => [...prev, newSupp]);
      setError("");
    } catch (e) {
      setError(e.message || "Failed to create supplier.");
    }
  };

  const handleUpdateSupplier = async (supplier, updates) => {
    try {
      const updated = await updateSupplier(supplier, updates);
      setSuppliers((prev) =>
        prev.map((s) => (s.id === updated.id ? updated : s))
      );
      setError("");
    } catch (e) {
      setError(e.message || "Failed to update supplier.");
    }
  };

  const handleDeleteSupplier = async (supplier) => {
    try {
      await deleteSupplier(supplier);
      setSuppliers((prev) => prev.filter((s) => s.id !== supplier.id));
      setError("");
    } catch (e) {
      setError(e.message || "Failed to delete supplier.");
    }
  };

  // Stock movement handlers
  const handleCreateStockMovement = async (movement) => {
    try {
      const newMov = await createStockMovement(movement);
      setStockMovements((prev) => [...prev, newMov]);
      setError("");
    } catch (e) {
      setError(e.message || "Failed to create stock movement.");
    }
  };

  const handleUpdateStockMovement = async (movement, updates) => {
    try {
      const updated = await updateStockMovement(movement, updates);
      setStockMovements((prev) =>
        prev.map((m) => (m.id === updated.id ? updated : m))
      );
      setError("");
    } catch (e) {
      setError(e.message || "Failed to update stock movement.");
    }
  };

  const handleDeleteStockMovement = async (movement) => {
    try {
      await deleteStockMovement(movement);
      setStockMovements((prev) => prev.filter((m) => m.id !== movement.id));
      setError("");
    } catch (e) {
      setError(e.message || "Failed to delete stock movement.");
    }
  };

  return (
    <div className="app">
      <h1>Inventory Management System</h1>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      <ProductPage
        items={products}
        onCreate={handleCreateProduct}
        onUpdate={handleUpdateProduct}
        onDelete={handleDeleteProduct}
        onToggle={() => {}}
      />
      <SupplierPage
        items={suppliers}
        onCreate={handleCreateSupplier}
        onUpdate={handleUpdateSupplier}
        onDelete={handleDeleteSupplier}
        onToggle={() => {}}
      />
      <StockMovementPage
        items={stockMovements}
        onCreate={handleCreateStockMovement}
        onUpdate={handleUpdateStockMovement}
        onDelete={handleDeleteStockMovement}
        onToggle={() => {}}
      />
    </div>
  );
}