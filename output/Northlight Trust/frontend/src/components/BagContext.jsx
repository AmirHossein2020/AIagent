import { createContext, useContext, useMemo, useState } from "react";

const BagContext = createContext(null);

// A single in-memory bag shared by every storefront surface. Nothing is persisted
// and nothing is ordered; the drawer and the header read the same state.
export function BagProvider({ children }) {
  const [entries, setEntries] = useState([]);

  function add(item, quantity = 1) {
    setEntries((current) => {
      const existing = current.find((entry) => entry.id === item.id);
      if (existing) {
        return current.map((entry) =>
          entry.id === item.id ? { ...entry, count: entry.count + quantity } : entry
        );
      }
      return [...current, { id: item.id, name: item.name, price: item.price, count: quantity }];
    });
  }

  function step(itemId, delta) {
    setEntries((current) =>
      current
        .map((entry) => (entry.id === itemId ? { ...entry, count: entry.count + delta } : entry))
        .filter((entry) => entry.count > 0)
    );
  }

  const value = useMemo(() => {
    const count = entries.reduce((total, entry) => total + entry.count, 0);
    const total = entries.reduce((sum, entry) => sum + entry.price * entry.count, 0);
    return { entries, count, total, add, step, clear: () => setEntries([]) };
  }, [entries]);

  return <BagContext.Provider value={value}>{children}</BagContext.Provider>;
}

export function useBag() {
  return useContext(BagContext);
}
