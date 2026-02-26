import React from "react";

export default function Topbar({ title, subtitle, isSending }) {
  return (
    <header className="topbar">
      <div className="topbar-left">
        <div className="page-title">{title}</div>
        <div className="page-sub">{subtitle}</div>
      </div>
      <div className="topbar-right">
        <span className={"pill " + (isSending ? "pill-warn" : "pill-ok")}>
          {isSending ? "Thinking…" : "Ready"}
        </span>
      </div>
    </header>
  );
}