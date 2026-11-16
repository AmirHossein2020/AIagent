import { useState } from "react";

import PaymentMethodItem from "./PaymentMethodItem.jsx";
import { useResourceStatus } from "../resourceStatus.js";

// A page size that never hides records: every page is reachable from the pager.
const PAGE_SIZE = 50;

export default function PaymentMethodList({ items = [], onToggle, onUpdate, onDelete }) {
  const [page, setPage] = useState(0);
  const status = useResourceStatus("payment_method");
  const total = items.length;
  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const current = Math.min(page, pages - 1);
  const visible = items.slice(current * PAGE_SIZE, current * PAGE_SIZE + PAGE_SIZE);

  if (status.status === "loading" && total === 0) {
    return (
      <p className="empty-state" role="status">
        Loading records...
      </p>
    );
  }
  if (status.status === "error" && total === 0) {
    return (
      <p className="form-error" role="alert">
        {status.message || "Could not load records."}
      </p>
    );
  }
  if (total === 0) {
    return <p className="empty-state">No records yet. Add the first one above.</p>;
  }
  return (
    <>
      <ul className="item-list">
        {visible.map((item) => (
          <PaymentMethodItem
            key={item.id}
            item={item}
            onToggle={onToggle}
            onUpdate={onUpdate}
            onDelete={onDelete}
          />
        ))}
      </ul>
      {pages > 1 ? (
        <nav className="pager" aria-label="Pagination">
          <button
            type="button"
            className="button"
            disabled={current === 0}
            onClick={() => setPage(current - 1)}
          >
            Previous
          </button>
          <span className="pager__status">
            Page {current + 1} of {pages} - {total} records
          </span>
          <button
            type="button"
            className="button"
            disabled={current >= pages - 1}
            onClick={() => setPage(current + 1)}
          >
            Next
          </button>
        </nav>
      ) : null}
    </>
  );
}
