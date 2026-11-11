import ProductForm from "../components/ProductForm.jsx";
import ProductList from "../components/ProductList.jsx";

export default function ProductPage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>Product</h2>
      <ProductForm onCreate={onCreate} />
      <ProductList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
