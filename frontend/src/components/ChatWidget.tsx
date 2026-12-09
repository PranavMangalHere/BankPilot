import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/auth-context';
import { chatApi, getErrorMessage, type ChatReply } from '../services/api';

interface Msg {
  role: 'user' | 'assistant';
  text: string;
  extra?: ChatReply;
}

const GREETING: Msg = {
  role: 'assistant',
  text: 'Hi! I can help you find a loan, check your applications or book an officer. What do you need?',
};

const rupees = (n: number) => `₹${Math.round(n).toLocaleString('en-IN')}`;

export default function ChatWidget() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState<Msg[]>([GREETING]);
  const [threadId, setThreadId] = useState<string | null>(null);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [amount, setAmount] = useState<Record<number, string>>({});
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView?.({ behavior: 'smooth' });
  }, [messages, open]);

  if (!user) return null;

  const send = async (text: string) => {
    const message = text.trim();
    if (!message || sending) return;
    setMessages((m) => [...m, { role: 'user', text: message }]);
    setInput('');
    setSending(true);
    try {
      const res = await chatApi.send(message, threadId);
      // An expired or closed thread is replaced on the customer's next message.
      setThreadId(res.expired ? null : res.thread_id);
      setMessages((m) => [...m, { role: 'assistant', text: res.reply, extra: res }]);
    } catch (err) {
      setMessages((m) => [...m, { role: 'assistant', text: getErrorMessage(err) }]);
    } finally {
      setSending(false);
    }
  };

  const reset = () => {
    if (threadId) chatApi.close(threadId).catch(() => {});
    setThreadId(null);
    setMessages([GREETING]);
  };

  return (
    <div className="fixed bottom-4 right-4 z-50">
      {open ? (
        <div className="w-80 sm:w-96 h-[32rem] bg-white rounded-lg shadow-xl border border-gray-200 flex flex-col">
          <div className="flex items-center justify-between px-4 py-2 bg-indigo-600 text-white rounded-t-lg">
            <span className="font-semibold">BankPilot Assistant</span>
            <span className="flex gap-3 text-sm">
              <button onClick={reset} className="hover:underline">New chat</button>
              <button onClick={() => setOpen(false)} aria-label="Close chat">✕</button>
            </span>
          </div>

          <div className="flex-1 overflow-y-auto p-3 space-y-3 text-sm">
            {messages.map((m, i) => (
              <div key={i} className={m.role === 'user' ? 'text-right' : ''}>
                <p
                  className={`inline-block max-w-[90%] whitespace-pre-line rounded-lg px-3 py-2 text-left ${
                    m.role === 'user' ? 'bg-indigo-600 text-white' : 'bg-gray-100 text-gray-900'
                  }`}
                >
                  {m.text}
                </p>

                {m.extra?.suggested_amounts && i === messages.length - 1 && (
                  <div className="mt-2 text-left">
                    <p className="text-xs text-gray-500 mb-1">
                      {rupees(m.extra.suggested_amounts.min)} – {rupees(m.extra.suggested_amounts.max)}
                    </p>
                    <input
                      type="range"
                      aria-label="Loan amount"
                      min={m.extra.suggested_amounts.min}
                      max={m.extra.suggested_amounts.max}
                      step={10000}
                      value={amount[i] ?? m.extra.suggested_amounts.min}
                      onChange={(e) => setAmount((a) => ({ ...a, [i]: e.target.value }))}
                      className="w-full"
                    />
                    <button
                      onClick={() => send(`I'd like to borrow ${rupees(Number(amount[i] ?? m.extra!.suggested_amounts!.min))}`)}
                      className="text-xs bg-indigo-50 text-indigo-700 border border-indigo-200 rounded px-2 py-1"
                    >
                      Use {rupees(Number(amount[i] ?? m.extra.suggested_amounts.min))}
                    </button>
                  </div>
                )}

                {m.extra && m.extra.recommendations.length > 0 && (
                  <ul className="mt-2 space-y-1 text-left">
                    {m.extra.recommendations.map((r) => (
                      <li key={r.product_id} className="border border-gray-200 rounded p-2">
                        <p className="font-medium">{r.product_name}</p>
                        <p className="text-xs text-gray-600">{r.reasoning}</p>
                      </li>
                    ))}
                  </ul>
                )}

                {m.extra?.prefill && (
                  <div className="mt-2 flex gap-2">
                    <button
                      onClick={() => navigate('/loans/apply', { state: { prefill: m.extra!.prefill } })}
                      className="text-xs bg-indigo-600 text-white rounded px-2 py-1"
                    >
                      Apply
                    </button>
                    <button
                      onClick={() => navigate('/branches')}
                      className="text-xs border border-indigo-300 text-indigo-700 rounded px-2 py-1"
                    >
                      Book officer
                    </button>
                  </div>
                )}
              </div>
            ))}
            {sending && <p className="text-gray-400 text-xs">Thinking…</p>}
            <div ref={bottomRef} />
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              void send(input);
            }}
            className="border-t border-gray-200 p-2 flex gap-2"
          >
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              maxLength={1000}
              placeholder="Type a message…"
              aria-label="Message"
              className="flex-1 border border-gray-300 rounded px-2 py-1 text-sm"
            />
            <button
              disabled={sending || !input.trim()}
              className="bg-indigo-600 text-white px-3 rounded text-sm disabled:opacity-50"
            >
              Send
            </button>
          </form>
        </div>
      ) : (
        <button
          onClick={() => setOpen(true)}
          className="bg-indigo-600 text-white rounded-full px-4 py-3 shadow-lg hover:bg-indigo-700"
        >
          Chat
        </button>
      )}
    </div>
  );
}
