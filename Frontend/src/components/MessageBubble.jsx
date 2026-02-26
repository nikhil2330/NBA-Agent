import React from "react";

function renderMultiline(text) {
  const s = String(text || "");
  const lines = s.split("\n");
  return lines.map((line, i) => (
    <React.Fragment key={i}>
      {line}
      {i !== lines.length - 1 ? <br /> : null}
    </React.Fragment>
  ));
}

function isGlossaryish(text) {
  const s = String(text || "").toLowerCase();
  return (
    s.includes("**definition:**") ||
    s.includes("**formula:**") ||
    s.includes("\n## ") ||
    s.startsWith("## ")
  );
}

function cleanGlossaryText(text) {
  let t = String(text || "");
  // remove markdown bold markers
  t = t.replace(/\*\*/g, "");
  // turn headings into plain titles
  t = t.replace(/^##\s+/gm, "");
  // collapse extra blank lines
  t = t.replace(/\n{3,}/g, "\n\n");
  return t.trim();
}

export default function MessageBubble({ role, content, citations }) {
  const isUser = role === "user";
  const glossary = !isUser && isGlossaryish(content);

  const displayText = glossary ? cleanGlossaryText(content) : content;

  return (
    <div className={"msg-row " + (isUser ? "right" : "left")}>
      <div className={"msg " + (isUser ? "msg-user" : "msg-bot")}>
        <div className="msg-role">{isUser ? "You" : "Assistant"}</div>

        <div className="msg-content">{renderMultiline(displayText)}</div>

        {!isUser && citations?.length ? (
          <div className="msg-cites">
            <span className="msg-cites-label">Source:</span>{" "}
            {citations.map((c, idx) => {
              const href = c.href || c.url || "#";
              const label = c.label || "Reference";
              return (
                <React.Fragment key={idx}>
                  <a className="cite-link" href={href} target="_blank" rel="noreferrer">
                    {label}
                  </a>
                  {idx !== citations.length - 1 ? <span className="cite-sep"> · </span> : null}
                </React.Fragment>
              );
            })}
          </div>
        ) : null}
      </div>
    </div>
  );
}