import { useEffect, useState } from "react";

import "./App.css";
import {
  listAuthors,
  createAuthor,
  updateAuthor,
  deleteAuthor,
  listBooks,
  createBook,
  updateBook,
  deleteBook,
  listMembers,
  createMember,
  updateMember,
  deleteMember,
  listLoans,
  createLoan,
  updateLoan,
  deleteLoan,
} from "./api.js";
import AuthorPage from "./pages/AuthorPage.jsx";
import BookPage from "./pages/BookPage.jsx";
import MemberPage from "./pages/MemberPage.jsx";
import LoanPage from "./pages/LoanPage.jsx";

const loaders = {
  author: listAuthors,
  book: listBooks,
  member: listMembers,
  loan: listLoans,
};

const creators = {
  author: createAuthor,
  book: createBook,
  member: createMember,
  loan: createLoan,
};

const updaters = {
  author: updateAuthor,
  book: updateBook,
  member: updateMember,
  loan: updateLoan,
};

const deleters = {
  author: deleteAuthor,
  book: deleteBook,
  member: deleteMember,
  loan: deleteLoan,
};

const resourceNames = ["author", "book", "member", "loan"];

export default function App() {
  const [active, setActive] = useState("author");
  const [items, setItems] = useState({ author: [], book: [], member: [], loan: [] });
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



  return (
    <main className="app">
      <header className="app__header">
        <h1>Remediation Library Management</h1>
        <p className="app__subtitle">Manage author, book, member, loan in one place.</p>
        <nav className="tabs">
          <button
            key="author"
            type="button"
            className={`tab ${active === "author" ? "tab--active" : ""}`}
            onClick={() => setActive("author")}
          >
            Authors
          </button>
          <button
            key="book"
            type="button"
            className={`tab ${active === "book" ? "tab--active" : ""}`}
            onClick={() => setActive("book")}
          >
            Books
          </button>
          <button
            key="member"
            type="button"
            className={`tab ${active === "member" ? "tab--active" : ""}`}
            onClick={() => setActive("member")}
          >
            Members
          </button>
          <button
            key="loan"
            type="button"
            className={`tab ${active === "loan" ? "tab--active" : ""}`}
            onClick={() => setActive("loan")}
          >
            Loans
          </button>
        </nav>
      </header>
      {error ? (
        <p className="form-error" role="alert">
          {error}
        </p>
      ) : null}
        {active === "author" ? (
          <AuthorPage
            items={items.author}
            onCreate={(payload) => handleCreate("author", payload)}
            onUpdate={(record, payload) => handleUpdate("author", record, payload)}
            onDelete={(record) => handleDelete("author", record)}
          />
        ) : null}
        {active === "book" ? (
          <BookPage
            items={items.book}
            onCreate={(payload) => handleCreate("book", payload)}
            onUpdate={(record, payload) => handleUpdate("book", record, payload)}
            onDelete={(record) => handleDelete("book", record)}
          />
        ) : null}
        {active === "member" ? (
          <MemberPage
            items={items.member}
            onCreate={(payload) => handleCreate("member", payload)}
            onUpdate={(record, payload) => handleUpdate("member", record, payload)}
            onDelete={(record) => handleDelete("member", record)}
          />
        ) : null}
        {active === "loan" ? (
          <LoanPage
            items={items.loan}
            onCreate={(payload) => handleCreate("loan", payload)}
            onUpdate={(record, payload) => handleUpdate("loan", record, payload)}
            onDelete={(record) => handleDelete("loan", record)}
          />
        ) : null}
    </main>
  );
}
