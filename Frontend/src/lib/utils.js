export function uid() {
  return Math.random().toString(16).slice(2) + Date.now().toString(16);
}

export function nowLabel() {
  const d = new Date();
  return d.toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
}

export function buildTitleFromFirstUserMessage(messages) {
  const first = messages.find((m) => m.role === "user")?.content?.trim();
  if (!first) return "New chat";
  return first.length > 32 ? first.slice(0, 32) + "…" : first;
}

export function cleanGlossaryAnswer(text = "") {
  // remove markdown bold markers
  let t = text.replace(/\*\*/g, "");

  // optional: turn heading into plain title
  // "## TS%" -> "TS%"
  t = t.replace(/^##\s+/gm, "");

  return t.trim();
}

export function clampHistory(messages, n = 30) {
  return (messages || []).slice(-n).map((m) => ({ role: m.role, content: m.content }));
}