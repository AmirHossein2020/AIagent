import React from 'react';
import './App.css';
import axios from 'axios';

function App() {
  return (
    <div className="App">
      <header className="App-header">
        <h1>Shopping Website</h1>
        <button onClick={() => {
          axios.get('http://localhost:8000/api/products/').then(response => {
            console.log(response.data);
          });
        }}>
          Get Products
        </button>
      </header>
    </div>
  );
}

export default App;