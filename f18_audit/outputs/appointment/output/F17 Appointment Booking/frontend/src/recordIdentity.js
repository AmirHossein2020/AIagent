// One definition of record identity for the whole generated frontend.
//
// A record is any object carrying an `id`; an id is a number or a non-empty
// string. Everything that compares, replaces or removes records goes through
// these helpers, so a record is never compared with a bare id.

export function recordId(value) {
  if (value === null || value === undefined) {
    return null;
  }
  if (typeof value === "object") {
    return recordId(value.id);
  }
  if (typeof value === "number") {
    return Number.isFinite(value) ? value : null;
  }
  if (typeof value !== "string") {
    return null;
  }
  const text = value.trim();
  return text === "" ? null : text;
}

export function sameRecord(left, right) {
  const a = recordId(left);
  const b = recordId(right);
  return a !== null && b !== null && String(a) === String(b);
}

export function requireRecordId(target, action) {
  const id = recordId(target);
  if (id === null) {
    throw new Error(`${action} needs a saved record.`);
  }
  return id;
}

export function mergeRecord(list, updated) {
  if (!Array.isArray(list) || recordId(updated) === null) {
    return list;
  }
  return list.map((entry) =>
    sameRecord(entry, updated) ? { ...entry, ...updated, id: entry.id } : entry
  );
}

export function removeRecord(list, target) {
  if (!Array.isArray(list) || recordId(target) === null) {
    return list;
  }
  return list.filter((entry) => !sameRecord(entry, target));
}
