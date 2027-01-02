"use client"

import { useState, FormEvent } from "react"

type ChatMessage = {
    role: "system" | "assistant" | "user" | "tool"
    content: string
}

export function DigitalTwinWidget() {
    const [isOpen, setIsOpen] = useState(false)
    const [isExpanded, setIsExpanded] = useState(false)
    const [input, setInput] = useState("")
    const [loading, setLoading] = useState(false)
    const [error, setError] = useState<string | null>(null)
    const [messages, setMessages] = useState<ChatMessage[]>([
        {   role: "assistant",
            content: "Hi! Ask me about my experience, skills, education, or how to reach me.",
        },
    ])


    async function handleSubmit(e: FormEvent) {
        e.preventDefault()
        const trimmed = input.trim()
        if (!trimmed || loading) return;
        
        const nextMessages: ChatMessage[] = [...messages, {role: "user", content: trimmed}]
        setMessages(nextMessages)
        setInput("")
        setLoading(true)

        // console.log(`api-key: ${process.env.OPENAI_API_KEY}`)

        try {
            const res = await fetch("/api/chat", {
                method: "POST",
                headers: {"Content-Type": "application/json"},
                body: JSON.stringify({messages: nextMessages}),
            })
            const data = await res.json()
            if (!res.ok) {
              throw new Error(data?.error || `Request failed (${res.status})`)
            }
            if (Array.isArray(data.messages)) {
              const displayble = (data.messages as ChatMessage[]).filter(
                (m) => m.role == "user" || (m.role === "assistant" && m.content)
              )
              setMessages(displayble)
            } else if (typeof data.reply === "string") {
              setMessages([...nextMessages, {role: "assistant", content: data.reply}])
            }
        } catch (err){
            setError(err instanceof Error ? err.message : "Failed to send message")    
        } finally {
            setLoading(false)
        }   
    }
   return (
    <div className="fixed bottom-5 right-5 z-50 flex flex-col items-end gap-3">
      {error && <p role="aler">{error}</p>}
      {isOpen && (
        <div
          id="digital-twin-panel"
          className={`flex flex-col overflow-hidden rounded-2xl border border-purple-500/30 bg-zinc-950/95 text-zinc-100 shadow-2xl backdrop-blur-md transition-all ${
            isExpanded ? "h-[80vh] w-[92vw] max-w-2xl" : "h-[520px] w-[360px] max-w-[92vw]"
          }`}
        >
          <div className="flex items-center justify-between border-b border-zinc-800 px-4 py-3">
            <div>
              <div className="text-sm font-semibold">Digital Twin</div>
              <div className="text-xs text-zinc-400">Ask about career &amp; projects</div>
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => setIsExpanded((prev) => !prev)}
                aria-label="Toggle panel size"
                className="rounded px-2 py-1 text-xs text-zinc-400 hover:bg-zinc-800 hover:text-zinc-100"
              >
                {isExpanded ? "Minimize" : "Expand"}
              </button>
              <button
                type="button"
                onClick={() => setIsOpen(false)}
                aria-label="Close chat"
                className="rounded px-2 py-1 text-xs text-zinc-400 hover:bg-zinc-800 hover:text-zinc-100"
              >
                ✕
              </button>
            </div>
          </div>

          <div className="flex-1 space-y-3 overflow-y-auto p-4 text-sm">
            {messages.map((m, idx) => (
              <div
                key={idx}
                className={`max-w-[85%] whitespace-pre-wrap rounded-xl px-3.5 py-2.5 ${
                  m.role === "user"
                    ? "ml-auto bg-purple-900/60 text-purple-100"
                    : "bg-zinc-900 text-zinc-200"
                }`}
              >
                {m.content}
              </div>
            ))}
            {loading && <div className="text-xs text-zinc-400">Thinking...</div>}
          </div>

          <form onSubmit={handleSubmit} className="border-t border-zinc-800 p-3">
            <div className="flex gap-2">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask about experience, skills, education..."
                className="flex-1 rounded-xl border border-zinc-800 bg-zinc-900 px-3 py-2 text-sm text-zinc-100 placeholder:text-zinc-500 focus:border-purple-500 focus:outline-none"
              />
              <button
                type="submit"
                disabled={loading}
                className="rounded-xl bg-purple-700 px-4 py-2 text-sm font-medium text-white hover:bg-purple-600 disabled:opacity-50"
              >
                Send
              </button>
            </div>
            <p className="mt-2 text-center text-[11px] text-zinc-500">
              AI can make mistakes.
            </p>
          </form>
        </div>
      )}

      <button
        type="button"
        onClick={() => setIsOpen((prev) => !prev)}
        aria-expanded={isOpen}
        aria-controls="digital-twin-panel"
        className="flex items-center gap-2 rounded-2xl border border-purple-500/30 bg-zinc-950/90 px-4 py-3 text-sm font-medium text-purple-300 shadow-lg backdrop-blur-md transition hover:border-purple-400/50 hover:text-purple-200"
      >
        <span>{isOpen ? "✕" : "💬"}</span>
        <span>Digital Twin</span>
      </button>
    </div>
  );

}