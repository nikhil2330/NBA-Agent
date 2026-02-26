import React, { useEffect, useRef } from "react";
import MessageBubble from "./MessageBubble.jsx";

export default function ChatList({ messages }) {
  const listRef = useRef(null);

  useEffect(() => {
    if (!listRef.current) return;
    listRef.current.scrollTop = listRef.current.scrollHeight;
  }, [messages?.length]);

  return (
    <div className="chat-list" ref={listRef}>
      {(messages || []).map((m) => (
        <MessageBubble key={m.id} role={m.role} content={m.content} citations={m.citations} />
      ))}
    </div>
  );
}