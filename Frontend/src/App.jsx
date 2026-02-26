import React, { useEffect, useMemo, useState } from "react";
import "./App.css";

import Sidebar from "./components/Sidebar.jsx";
import Topbar from "./components/Topbar.jsx";
import ChatList from "./components/Chatlist.jsx";
import Composer from "./components/Composer.jsx";
import EmptyState from "./components/EmptyState.jsx";

import { postChat, healthUrl } from "./lib/api.js";
import { loadActiveId, loadConvos, saveActiveId, saveConvos } from "./lib/storage.js";
import { buildTitleFromFirstUserMessage, clampHistory, nowLabel, uid } from "./lib/utils.js";

export default function App() {
  const [convos, setConvos] = useState(() => loadConvos());
  const [activeId, setActiveId] = useState(() => loadActiveId());

  const active = useMemo(() => convos.find((c) => c.id === activeId) || null, [convos, activeId]);

  // bootstrap: ensure at least one conversation
  useEffect(() => {
    if (convos.length === 0) {
      const id = uid();
      const c = { id, title: "New chat", createdAt: Date.now(), updatedAt: Date.now(), messages: [] };
      setConvos([c]);
      setActiveId(id);
      return;
    }
    if (!activeId) setActiveId(convos[0].id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // persist
  useEffect(() => saveConvos(convos), [convos]);
  useEffect(() => saveActiveId(activeId), [activeId]);

  const [input, setInput] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState("");

  const sortedConvos = useMemo(() => {
    return convos.slice().sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0));
  }, [convos]);

  function updateActive(updater) {
    setConvos((prev) => prev.map((c) => (c.id === activeId ? updater(c) : c)));
  }

  function newChat() {
    const id = uid();
    const c = { id, title: "New chat", createdAt: Date.now(), updatedAt: Date.now(), messages: [] };
    setConvos((prev) => [c, ...prev]);
    setActiveId(id);
    setInput("");
    setError("");
  }

  function deleteChat(id) {
    setConvos((prev) => prev.filter((c) => c.id !== id));
    if (id === activeId) {
      const next = convos.find((c) => c.id !== id);
      setActiveId(next?.id || "");
    }
  }

  function clearActive() {
    if (!active) return;
    updateActive((c) => ({ ...c, title: "New chat", updatedAt: Date.now(), messages: [] }));
    setError("");
  }

  async function sendMessage(text) {
    const msg = text.trim();
    if (!msg || !active || isSending) return;

    setError("");
    setIsSending(true);

    const userMsg = { id: uid(), role: "user", content: msg, at: Date.now() };

    updateActive((c) => {
      const nextMessages = [...c.messages, userMsg];
      const nextTitle = c.messages.length === 0 ? buildTitleFromFirstUserMessage(nextMessages) : c.title;
      return { ...c, title: nextTitle, updatedAt: Date.now(), messages: nextMessages };
    });

    setInput("");

    try {
      const history = clampHistory([...(active.messages || []), userMsg], 30);
      const data = await postChat({ message: msg, history });

      const botText = data?.answer ? String(data.answer) : "No answer returned.";
      const botMsg = { id: uid(), role: "assistant", content: botText, at: Date.now() };

      updateActive((c) => ({ ...c, updatedAt: Date.now(), messages: [...c.messages, botMsg] }));
    } catch (e) {
      setError(e?.message || "Something went wrong.");
      const botMsg = {
        id: uid(),
        role: "assistant",
        content: "⚠️ I couldn’t reach the backend. Check the server + CORS + VITE_API_BASE.",
        at: Date.now(),
      };
      updateActive((c) => ({ ...c, updatedAt: Date.now(), messages: [...c.messages, botMsg] }));
    } finally {
      setIsSending(false);
    }
  }

  return (
    <div className="app-shell">
      <Sidebar
        convos={sortedConvos}
        activeId={activeId}
        onSelect={setActiveId}
        onNew={newChat}
        onDelete={deleteChat}
        onClear={clearActive}
        healthHref={healthUrl()}
      />

      <main className="main">
        <Topbar title={active?.title || "New chat"} subtitle={nowLabel()} isSending={isSending} />

        <section className="chat">
          {(!active?.messages || active.messages.length === 0) ? (
            <div className="chat-list">
              <EmptyState onPick={(p) => sendMessage(p)} />
            </div>
          ) : (
            <ChatList messages={active.messages} />
          )}

          <Composer
            value={input}
            onChange={setInput}
            onSend={sendMessage}
            disabled={isSending}
            error={error}
          />
        </section>
      </main>
    </div>
  );
}