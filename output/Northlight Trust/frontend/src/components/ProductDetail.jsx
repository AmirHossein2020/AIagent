import { useState } from "react";
import Cover from "./Cover.jsx";
import { useBag } from "./BagContext.jsx";
import { href } from "../router.js";
import { SITE } from "../site.js";

export default function ProductDetail({ section }) {
  const item = section.product;
  const currency = section.currency || "£";
  const [quantity, setQuantity] = useState(1);
  const [added, setAdded] = useState(false);
  const { add, count } = useBag();
  const related = section.related || [];

  function addToBag() {
    add(item, quantity);
    setAdded(true);
  }

  return (
    <article className="product-detail" data-product-detail={item.id} data-product-shelf={item.category}>
      <nav className="breadcrumb" aria-label="Breadcrumb">
        <a href={href("/")}>Home</a>
        <span aria-hidden="true">/</span>
        <a href={href("/catalogue/")}>Shop</a>
        <span aria-hidden="true">/</span>
        <span aria-current="page">{item.name}</span>
      </nav>

      <div className="product-detail__grid">
        <div className="product-detail__gallery">
          <Cover label={item.name} seed={item.id} motif={item.motif} large />
          <p className="product-detail__art-note">Original illustrated artwork. Every piece is finished by hand, so small variations are part of it.</p>
        </div>
        <div className="product-detail__info">
          <p className="product-detail__eyebrow">{item.category}</p>
          <h1 className="product-detail__title">{item.name}</h1>
          <p className="product-detail__maker">Made by {item.maker || item.author}</p>
          <p className="product-detail__price" data-price={item.price}>{currency}{item.price.toFixed(2)}</p>
          <p className="product-detail__blurb">{item.blurb}</p>
          <ul className="product-detail__details">
            {(section.details || []).map((detail) => <li key={detail}>{detail}</li>)}
          </ul>
          <div className="product-detail__buy">
            <div className="quantity" role="group" aria-label="Quantity">
              <button type="button" data-quantity="down" aria-label="One fewer" onClick={() => setQuantity((value) => Math.max(1, value - 1))}>−</button>
              <span data-quantity-value={quantity}>{quantity}</span>
              <button type="button" data-quantity="up" aria-label="One more" onClick={() => setQuantity((value) => Math.min(9, value + 1))}>+</button>
            </div>
            <button type="button" className="button button--large" data-add-id={item.id} onClick={addToBag}>Add to bag</button>
          </div>
          {added ? (
            <p className="product-detail__added" data-added-status={item.id}>
              Added to your bag. <a href={href("/catalogue/") + "#bag"}>View the bag ({count})</a>
            </p>
          ) : null}
          <p className="product-detail__note">{SITE.disclaimers.bag}</p>
        </div>
      </div>

      {related.length ? (
        <section className="product-detail__related">
          <header className="section__header">
            <h2 className="section__title">Goes well with</h2>
            <p className="section__intro">More pieces from the same small collection.</p>
          </header>
          <div className="product-grid">
            {related.map((entry) => (
              <article className="product" key={entry.id} data-related-id={entry.id}>
                <a className="product__art-link" href={href(entry.route)} aria-label={"View " + entry.name}>
                  <Cover label={entry.name} seed={entry.id} motif={entry.motif} />
                </a>
                <div className="product__body">
                  <p className="product__shelf">{entry.category}</p>
                  <h3 className="product__title"><a href={href(entry.route)}>{entry.name}</a></h3>
                  <p className="product__price">{currency}{entry.price.toFixed(2)}</p>
                </div>
              </article>
            ))}
          </div>
        </section>
      ) : null}
    </article>
  );
}
