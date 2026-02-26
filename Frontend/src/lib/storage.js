export const STORAGE_KEY = "nba_chat_convos";
export const ACTIVE_KEY = "nba_chat_active";

export function safeParse(json, fallback) {
  try {
    const v = JSON.parse(json);
    return v ?? fallback;
  } catch {
    return fallback;
  }
}

export function loadConvos() {
  return safeParse(localStorage.getItem(STORAGE_KEY) || "null", []);
}

export function saveConvos(convos) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(convos));
}

export function loadActiveId() {
  return localStorage.getItem(ACTIVE_KEY) || "";
}

export function saveActiveId(id) {
  if (id) localStorage.setItem(ACTIVE_KEY, id);
}