import { useState } from "react";

import "./App.css";
import { useResources } from "./crud.js";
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

// The generated CRUD controller owns record state, record identity and every
// API call. App.jsx only wires the generated pages to that controller, so an
// edit or delete updates the list from the server response immediately.
const resources = {
  author: { list: listAuthors, create: createAuthor, update: updateAuthor, remove: deleteAuthor },
  book: { list: listBooks, create: createBook, update: updateBook, remove: deleteBook },
  member: { list: listMembers, create: createMember, update: updateMember, remove: deleteMember },
  loan: { list: listLoans, create: createLoan, update: updateLoan, remove: deleteLoan },
};

export default function App() {
  const [active, setActive] = useState("author");
  const { items, error, create, update, remove } = useResources(resources);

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
            onCreate={(payload) => create("author", payload)}
            onUpdate={(record, changes) => update("author", record, changes)}
            onDelete={(record) => remove("author", record)}
          />
        ) : null}
        {active === "book" ? (
          <BookPage
            items={items.book}
            onCreate={(payload) => create("book", payload)}
            onUpdate={(record, changes) => update("book", record, changes)}
            onDelete={(record) => remove("book", record)}
          />
        ) : null}
        {active === "member" ? (
          <MemberPage
            items={items.member}
            onCreate={(payload) => create("member", payload)}
            onUpdate={(record, changes) => update("member", record, changes)}
            onDelete={(record) => remove("member", record)}
          />
        ) : null}
        {active === "loan" ? (
          <LoanPage
            items={items.loan}
            onCreate={(payload) => create("loan", payload)}
            onUpdate={(record, changes) => update("loan", record, changes)}
            onDelete={(record) => remove("loan", record)}
          />
        ) : null}
    </main>
  );
}
