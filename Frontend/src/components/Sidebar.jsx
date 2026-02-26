import React from "react";

export default function Sidebar({
  convos,
  activeId,
  onSelect,
  onNew,
  onDelete,
  onClear,
  healthHref,
}) {
  return (
    <aside className="sidebar">
      <div className="sidebar-top">
        <div className="brand">
          <img className="brand-logo" src="/nba-logo.png" alt="NBA" />
          <div className="brand-text">
            <div className="brand-title">NBA Chat</div>
            <div className="brand-sub">Scores • Boxscores • Quick takes</div>
          </div>

          <div className="brand-pill">LIVE</div>
        </div>

        <button className="btn btn-primary" onClick={onNew}>
          + New chat
        </button>
      </div>

      <div className="sidebar-section-title">History</div>

      <div className="convo-list">
        {convos.map((c) => (
          <div
            key={c.id}
            className={"convo-item " + (c.id === activeId ? "active" : "")}
            onClick={() => onSelect(c.id)}
            role="button"
            tabIndex={0}
          >
            <div className="convo-title">{c.title || "New chat"}</div>
            <div className="convo-meta">
              <span>{new Date(c.updatedAt || c.createdAt).toLocaleDateString()}</span>
              <span>•</span>
              <span>{c.messages?.length || 0} msgs</span>
            </div>

            <button
              className="icon-btn"
              onClick={(e) => {
                e.stopPropagation();
                onDelete(c.id);
              }}
              title="Delete chat"
              aria-label="Delete chat"
            >
              ✕
            </button>
          </div>
        ))}
      </div>

      <div className="sidebar-footer">
        <button className="btn btn-ghost" onClick={onClear} disabled={!activeId}>
          Clear chat
        </button>
        <a className="footer-link" href={healthHref} target="_blank" rel="noreferrer">
          Health
        </a>
      </div>
    </aside>
  );
}