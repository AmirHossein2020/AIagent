import React, { useState, useEffect } from "react";
import "./App.css";

import AuthorPage from "./pages/AuthorPage.jsx";
import BookPage from "./pages/BookPage.jsx";
import MemberPage from "./pages/MemberPage.jsx";
import LoanPage from "./pages/LoanPage.jsx";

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

export default function App() {
  const [authors, setAuthors] = useState([]);
  const [books, setBooks] = useState([]);
  const [members, setMembers] = useState([]);
  const [loans, setLoans] = useState([]);
  const [error, setError] = useState(null);

  const fetchAuthors = async () => {
    try {
      const data = await listAuthors();
      setAuthors(data);
    } catch (e) {
      setError(`Failed to load authors: ${e.message}`);
    }
  };

  const fetchBooks = async () => {
    try {
      const data = await listBooks();
      setBooks(data);
    } catch (e) {
      setError(`Failed to load books: ${e.message}`);
    }
  };

  const fetchMembers = async () => {
    try {
      const data = await listMembers();
      setMembers(data);
    } catch (e) {
      setError(`Failed to load members: ${e.message}`);
    }
  };

  const fetchLoans = async () => {
    try {
      const data = await listLoans();
      setLoans(data);
    } catch (e) {
      setError(`Failed to load loans: ${e.message}`);
    }
  };

  useEffect(() => {
    fetchAuthors();
    fetchBooks();
    fetchMembers();
    fetchLoans();
  }, []);

  const handleCreateAuthor = async (author) => {
    setError(null);
    try {
      await createAuthor(author);
      await fetchAuthors();
    } catch (e) {
      setError(`Failed to create author: ${e.message}`);
    }
  };

  const handleUpdateAuthor = async (author) => {
    setError(null);
    try {
      await updateAuthor(author);
      await fetchAuthors();
    } catch (e) {
      setError(`Failed to update author: ${e.message}`);
    }
  };

  const handleDeleteAuthor = async (author) => {
    setError(null);
    try {
      await deleteAuthor(author);
      await fetchAuthors();
    } catch (e) {
      setError(`Failed to delete author: ${e.message}`);
    }
  };

  const handleCreateBook = async (book) => {
    setError(null);
    try {
      await createBook(book);
      await fetchBooks();
    } catch (e) {
      setError(`Failed to create book: ${e.message}`);
    }
  };

  const handleUpdateBook = async (book) => {
    setError(null);
    try {
      await updateBook(book);
      await fetchBooks();
    } catch (e) {
      setError(`Failed to update book: ${e.message}`);
    }
  };

  const handleDeleteBook = async (book) => {
    setError(null);
    try {
      await deleteBook(book);
      await fetchBooks();
    } catch (e) {
      setError(`Failed to delete book: ${e.message}`);
    }
  };

  const handleCreateMember = async (member) => {
    setError(null);
    try {
      await createMember(member);
      await fetchMembers();
    } catch (e) {
      setError(`Failed to create member: ${e.message}`);
    }
  };

  const handleUpdateMember = async (member) => {
    setError(null);
    try {
      await updateMember(member);
      await fetchMembers();
    } catch (e) {
      setError(`Failed to update member: ${e.message}`);
    }
  };

  const handleDeleteMember = async (member) => {
    setError(null);
    try {
      await deleteMember(member);
      await fetchMembers();
    } catch (e) {
      setError(`Failed to delete member: ${e.message}`);
    }
  };

  const handleCreateLoan = async (loan) => {
    setError(null);
    try {
      await createLoan(loan);
      await fetchLoans();
    } catch (e) {
      setError(`Failed to create loan: ${e.message}`);
    }
  };

  const handleUpdateLoan = async (loan) => {
    setError(null);
    try {
      await updateLoan(loan);
      await fetchLoans();
    } catch (e) {
      setError(`Failed to update loan: ${e.message}`);
    }
  };

  const handleDeleteLoan = async (loan) => {
    setError(null);
    try {
      await deleteLoan(loan);
      await fetchLoans();
    } catch (e) {
      setError(`Failed to delete loan: ${e.message}`);
    }
  };

  return (
    <div className="App">
      <h1>Library Management System</h1>
      {error && (
        <div role="alert" className="error-alert">
          {error}
        </div>
      )}
      <AuthorPage
        items={authors}
        onCreate={handleCreateAuthor}
        onUpdate={handleUpdateAuthor}
        onDelete={handleDeleteAuthor}
        onToggle={() => {}}
      />
      <BookPage
        items={books}
        onCreate={handleCreateBook}
        onUpdate={handleUpdateBook}
        onDelete={handleDeleteBook}
        onToggle={() => {}}
      />
      <MemberPage
        items={members}
        onCreate={handleCreateMember}
        onUpdate={handleUpdateMember}
        onDelete={handleDeleteMember}
        onToggle={() => {}}
      />
      <LoanPage
        items={loans}
        onCreate={handleCreateLoan}
        onUpdate={handleUpdateLoan}
        onDelete={handleDeleteLoan}
        onToggle={() => {}}
      />
    </div>
  );
}