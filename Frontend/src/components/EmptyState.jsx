import React from "react";

export default function EmptyState({ onPick }) {
  const quickPrompts = [
    "How many points did LeBron have yesterday?",
    "How much did Wemby have last game?",
    "Who had the most assists today in the Spurs game?",
    "Who won the Lakers game 3 days ago?",
  ];

  return (
    <div className="empty">
      <div className="empty-title">Ask something NBA-related</div>
      <div className="empty-sub">
        Stats, boxscores, “last game”, “3 days ago”, and short “why/how” analysis.
      </div>

      <div className="prompt-grid">
        {quickPrompts.map((p) => (
          <button key={p} className="prompt-card" onClick={() => onPick(p)}>
            <div className="prompt-card-title">{p}</div>
            <div className="prompt-card-sub">Click to send</div>
          </button>
        ))}
      </div>
    </div>
  );
}