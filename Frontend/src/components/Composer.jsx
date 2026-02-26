import React from "react";

export default function Composer({ value, onChange, onSend, disabled, error }) {
  function onSubmit(e) {
    e.preventDefault();
    onSend(value);
  }

  return (
    <footer className="composer">
      {error ? <div className="error-banner">{error}</div> : null}

      <form className="composer-row" onSubmit={onSubmit}>
        <textarea
          className="composer-input"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder='Ask: “How many points did LeBron have yesterday?”'
          rows={1}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              onSend(value);
            }
          }}
          disabled={disabled}
        />
        <button className="btn btn-primary" type="submit" disabled={disabled || !value.trim()}>
          Send
        </button>
      </form>

      <div className="composer-hint">
        <span>Enter to send</span>
        <span>•</span>
        <span>Shift+Enter for newline</span>
      </div>
    </footer>
  );
}