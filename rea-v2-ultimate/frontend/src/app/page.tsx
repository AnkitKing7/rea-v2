"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  Bot,
  ChevronRight,
  Command,
  Copy,
  Github,
  Globe,
  Loader2,
  Radio,
  Send,
  Sparkles,
  Terminal,
  Zap,
} from "lucide-react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

type Role = "user" | "assistant" | "system" | "tool";

interface Message {
  id: string;
  role: Role;
  content: string;
  meta?: string;
  pending?: boolean;
}

const SLASH: { cmd: string; desc: string }[] = [
  { cmd: "/help", desc: "All commands" },
  { cmd: "/status", desc: "Health · agents · MCP" },
  { cmd: "/clone <url>", desc: "Analyze + reconstruct pipeline" },
  { cmd: "/analyze <url>", desc: "Website analysis only" },
  { cmd: "/reconstruct <id>", desc: "Scaffold from project id" },
  { cmd: "/github <q>", desc: "GitHub search" },
  { cmd: "/mcp", desc: "MCP servers & tools" },
  { cmd: "/rea-external", desc: "morluto/rea bridge status" },
  { cmd: "/agents", desc: "List agents" },
  { cmd: "/models", desc: "AI providers" },
  { cmd: "/clear", desc: "Clear chat" },
];

function uid() {
  return Math.random().toString(36).slice(2, 10);
}

export default function ReaV2ClaudeUI() {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: "welcome",
      role: "system",
      content:
        "REA v2 Ultimate  ·  Claude Code–style session\n\n" +
        "Website intelligence · agents · MCP (incl. optional morluto/rea tools)\n\n" +
        "Try:\n  /clone https://example.com\n  /status\n  /rea-external\n  /mcp",
      meta: "Powered by AnkitCoder",
    },
  ]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [showSlash, setShowSlash] = useState(false);
  const [sidebar, setSidebar] = useState<{
    health?: string;
    agents: string[];
    mcp: string;
  }>({ agents: [], mcp: "—" });
  const bottomRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  const refreshSidebar = useCallback(async () => {
    try {
      const [h, sys, mcp] = await Promise.all([
        fetch(`${API}/health`).then((r) => r.json()).catch(() => null),
        fetch(`${API}/api/v1/system/status`).then((r) => r.json()).catch(() => null),
        fetch(`${API}/api/v1/mcp/health`).then((r) => r.json()).catch(() => null),
      ]);
      setSidebar({
        health: h?.status || "offline",
        agents: sys?.agents || [],
        mcp: mcp
          ? `${mcp.connected}/${mcp.configured} connected`
          : "offline",
      });
    } catch {
      /* ignore */
    }
  }, []);

  useEffect(() => {
    refreshSidebar();
    const t = setInterval(refreshSidebar, 15000);
    return () => clearInterval(t);
  }, [refreshSidebar]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const push = useCallback((m: Omit<Message, "id"> & { id?: string }) => {
    const id = m.id || uid();
    setMessages((prev) => [...prev, { ...m, id }]);
    return id;
  }, []);

  const update = useCallback((id: string, patch: Partial<Message>) => {
    setMessages((prev) => prev.map((x) => (x.id === id ? { ...x, ...patch } : x)));
  }, []);

  async function runCommand(raw: string) {
    const line = raw.trim();
    if (!line) return;
    push({ role: "user", content: line });
    setInput("");
    setShowSlash(false);
    setBusy(true);
    const pid = push({ role: "assistant", content: "…", pending: true, meta: "rea" });
    try {
      const out = await dispatch(line);
      update(pid, {
        content: out,
        pending: false,
        meta: "rea · Powered by AnkitCoder",
      });
      refreshSidebar();
    } catch (e: any) {
      update(pid, {
        content: `Error: ${e?.message || e}`,
        pending: false,
        meta: "error",
      });
    } finally {
      setBusy(false);
      inputRef.current?.focus();
    }
  }

  async function dispatch(line: string): Promise<string> {
    if (line === "/clear") {
      setMessages([]);
      return "Cleared.";
    }
    if (line === "/help" || line === "?") {
      return SLASH.map((s) => `${s.cmd.padEnd(26)} ${s.desc}`).join("\n");
    }
    if (line === "/status") {
      const [health, system, mcp] = await Promise.all([
        fetch(`${API}/health`).then((r) => r.json()).catch(() => null),
        fetch(`${API}/api/v1/system/status`).then((r) => r.json()).catch(() => null),
        fetch(`${API}/api/v1/mcp/health`).then((r) => r.json()).catch(() => null),
      ]);
      return [
        `Backend: ${health?.status || "offline"}  v${health?.version || "?"}`,
        `Agents: ${(system?.agents || []).join(", ") || "none"}`,
        mcp ? `MCP: ${mcp.connected} connected / ${mcp.configured} configured` : "MCP: offline",
        "Brand: Powered by AnkitCoder",
      ].join("\n");
    }
    if (line === "/agents") {
      const data = await fetch(`${API}/api/v1/agents/`).then((r) => r.json());
      return (data.agents || [])
        .map((a: any) => `• ${a.name}\n  ${a.description || a.role}`)
        .join("\n\n") || "No agents.";
    }
    if (line === "/models") {
      const data = await fetch(`${API}/api/v1/models/providers/health`)
        .then((r) => r.json())
        .catch(() => null);
      if (!data) return "Providers offline.";
      return (
        Object.entries(data.providers || {})
          .map(
            ([k, v]: any) =>
              `• ${k}: ${v.status}${v.error ? " — " + v.error : ""}`
          )
          .join("\n") || "No providers. Set API keys in .env"
      );
    }
    if (line === "/mcp") {
      const servers = await fetch(`${API}/api/v1/mcp/servers`).then((r) => r.json());
      const tools = await fetch(`${API}/api/v1/mcp/tools`)
        .then((r) => r.json())
        .catch(() => ({ tools: [], count: 0 }));
      return [
        "MCP servers:",
        ...(servers.servers || []).map(
          (s: any) =>
            `  ${s.name}  enabled=${s.enabled}  ${s.runtime_status}  tools=${s.tool_count}`
        ),
        "",
        `Active tools (${tools.count || 0}):`,
        ...(tools.tools || []).slice(0, 15).map(
          (t: any) => `  [${t.server}] ${t.name}`
        ),
      ].join("\n");
    }
    if (line === "/rea-external") {
      const st = await fetch(`${API}/api/v1/external-rea/status`).then((r) =>
        r.json()
      );
      return [
        `Upstream: ${st.upstream}`,
        `Status: ${st.status}`,
        st.cli_path
          ? `CLI: ${st.cli_path} (${st.cli_version || "?"})`
          : "CLI: not on PATH",
        `Setup: ${st.setup_command}`,
        `MCP suggest: ${st.mcp?.command} ${(st.mcp?.args || []).join(" ")}`,
        "",
        st.disclaimer,
        "",
        "Register: POST /api/v1/external-rea/register-mcp",
        "Connect:  POST /api/v1/mcp/servers/morluto-rea/connect",
      ].join("\n");
    }
    if (line.startsWith("/analyze ")) {
      const url = line.slice(9).trim();
      return await analyzeOnly(url);
    }
    if (line.startsWith("/clone ")) {
      const url = line.slice(7).trim();
      return await clonePipeline(url);
    }
    if (line.startsWith("/github ")) {
      const q = line.slice(8).trim();
      const data = await fetch(
        `${API}/api/v1/github/search?q=${encodeURIComponent(q)}&per_page=8`
      ).then((r) => r.json());
      if (data.detail) return `GitHub: ${data.detail}`;
      return (
        (data.repositories || [])
          .map(
            (r: any) =>
              `★${r.stars}  ${r.full_name}\n  ${r.description || ""}\n  ${r.html_url}`
          )
          .join("\n\n") || "No results."
      );
    }
    if (line.startsWith("/reconstruct ")) {
      const id = line.slice(13).trim();
      const data = await fetch(`${API}/api/v1/reconstruction/generate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ project_id: id }),
      }).then(async (r) => {
        const b = await r.json();
        if (!r.ok) throw new Error(JSON.stringify(b));
        return b;
      });
      return `Generated ${data.pages_generated} pages\nDir: ${data.output_dir}\nIndex: ${data.index}`;
    }
    if (!line.startsWith("/")) {
      return [
        "Natural language received.",
        "For full pipelines use:",
        "  /clone <url>     analyze + reconstruct",
        "  /analyze <url>",
        "  /rea-external    morluto tools bridge",
        "",
        "Powered by AnkitCoder",
      ].join("\n");
    }
    return "Unknown. /help";
  }

  async function analyzeOnly(url: string) {
    if (!url.startsWith("http")) return "Usage: /analyze https://example.com";
    const project = await post(`${API}/api/v1/projects/`, {
      name: `Analysis ${hostname(url)}`,
      website_url: url,
      analysis_depth: "shallow",
    });
    const analysis = await post(`${API}/api/v1/analysis/start`, {
      project_id: project.id,
      depth: "shallow",
      run_ocr: true,
    });
    return [
      `Project: ${project.id}`,
      `Pages: ${analysis.pages_found ?? "?"}  screenshots: ${analysis.screenshots_captured ?? 0}`,
      analysis.screenshot_dir ? `Shots: ${analysis.screenshot_dir}` : "",
      analysis.errors?.length ? `Notes: ${analysis.errors.join("; ")}` : "ok",
    ]
      .filter(Boolean)
      .join("\n");
  }

  async function clonePipeline(url: string) {
    if (!url.startsWith("http")) return "Usage: /clone https://example.com";
    const project = await post(`${API}/api/v1/projects/`, {
      name: `Clone ${hostname(url)}`,
      website_url: url,
      analysis_depth: "shallow",
    });
    const analysis = await post(`${API}/api/v1/analysis/start`, {
      project_id: project.id,
      depth: "shallow",
      run_ocr: true,
    });
    let recon = null as any;
    try {
      recon = await post(`${API}/api/v1/reconstruction/generate`, {
        project_id: project.id,
      });
    } catch (e: any) {
      return [
        `Project: ${project.id}`,
        `Analysis pages: ${analysis.pages_found ?? "?"}`,
        `Reconstruct failed: ${e.message}`,
        "(Need successful analysis with pages first)",
      ].join("\n");
    }
    return [
      "══ /clone pipeline ══",
      `URL: ${url}`,
      `Project: ${project.id}`,
      `Analyzed pages: ${analysis.pages_found}`,
      `Screenshots: ${analysis.screenshots_captured ?? 0}`,
      `Reconstruction pages: ${recon.pages_generated}`,
      `Output: ${recon.output_dir}`,
      `Index: ${recon.index}`,
      "",
      "Structural scaffold only — not pixel-perfect clone.",
      "Powered by AnkitCoder",
    ].join("\n");
  }

  function onKeyDown(e: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      if (!busy) runCommand(input);
    }
  }

  return (
    <div className="flex h-screen bg-[#0a0a0a] text-[#e8e8e8]">
      {/* Sidebar */}
      <aside className="hidden w-56 flex-shrink-0 flex-col border-r border-[#1a1a1a] bg-[#0e0e0e] md:flex">
        <div className="flex items-center gap-2 border-b border-[#1a1a1a] px-4 py-3">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-violet-500 to-fuchsia-600 shadow-lg shadow-violet-900/30">
            <Terminal className="h-4 w-4 text-white" />
          </div>
          <div>
            <div className="text-sm font-semibold tracking-tight">REA v2</div>
            <div className="text-[10px] text-violet-400">AnkitCoder</div>
          </div>
        </div>
        <div className="flex-1 space-y-4 overflow-y-auto p-3 text-[11px]">
          <Section title="Session">
            <Row icon={<Radio className="h-3 w-3" />} label="API" value={sidebar.health || "…"} />
            <Row icon={<Bot className="h-3 w-3" />} label="MCP" value={sidebar.mcp} />
          </Section>
          <Section title="Agents">
            {sidebar.agents.length ? (
              sidebar.agents.map((a) => (
                <div key={a} className="truncate rounded px-1.5 py-0.5 text-[#999] hover:bg-[#161616]">
                  {a}
                </div>
              ))
            ) : (
              <div className="text-[#555]">—</div>
            )}
          </Section>
          <Section title="Commands">
            {["/clone", "/analyze", "/mcp", "/rea-external", "/status"].map((c) => (
              <button
                key={c}
                type="button"
                className="block w-full truncate rounded px-1.5 py-0.5 text-left font-mono text-violet-300/80 hover:bg-[#161616]"
                onClick={() => {
                  setInput(c + (c === "/clone" || c === "/analyze" ? " " : ""));
                  inputRef.current?.focus();
                }}
              >
                {c}
              </button>
            ))}
          </Section>
        </div>
        <div className="border-t border-[#1a1a1a] p-3 text-[10px] text-[#444]">
          Powered by AnkitCoder
        </div>
      </aside>

      {/* Main chat */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-12 items-center justify-between border-b border-[#1a1a1a] px-4">
          <div className="flex items-center gap-2 text-sm">
            <Sparkles className="h-4 w-4 text-violet-400" />
            <span className="font-medium">Claude-style workspace</span>
            <span className="rounded bg-[#161616] px-1.5 py-0.5 text-[10px] text-[#666]">
              website · MCP · agents
            </span>
          </div>
          <div className="flex items-center gap-3 text-[11px] text-[#555]">
            <span className="hidden items-center gap-1 sm:flex">
              <Globe className="h-3 w-3" /> authorized targets only
            </span>
            <span className="text-violet-400/90">Powered by AnkitCoder</span>
          </div>
        </header>

        <main className="flex-1 overflow-y-auto px-3 py-5 sm:px-6">
          <div className="mx-auto max-w-3xl space-y-5">
            {messages.map((m) => (
              <div key={m.id}>
                <div className="mb-1 flex items-center gap-2 text-[10px] uppercase tracking-wider text-[#555]">
                  {m.role === "user" ? (
                    <>
                      <ChevronRight className="h-3 w-3 text-violet-400" /> you
                    </>
                  ) : m.role === "system" ? (
                    <>
                      <Zap className="h-3 w-3 text-amber-400" /> system
                    </>
                  ) : (
                    <>
                      <Bot className="h-3 w-3 text-emerald-400" /> rea
                    </>
                  )}
                  {m.meta && (
                    <span className="normal-case tracking-normal text-[#444]">
                      · {m.meta}
                    </span>
                  )}
                </div>
                <div
                  className={`whitespace-pre-wrap rounded-xl px-3.5 py-3 font-mono text-[13px] leading-relaxed ${
                    m.role === "user"
                      ? "bg-[#141414] text-[#d4d4d4]"
                      : m.role === "system"
                        ? "border border-[#222] bg-[#0f0f0f] text-[#a3a3a3]"
                        : "border border-[#1a1a1a] bg-[#111] text-[#e5e5e5]"
                  }`}
                >
                  {m.pending ? (
                    <span className="inline-flex items-center gap-2 text-[#888]">
                      <Loader2 className="h-3.5 w-3.5 animate-spin" /> working…
                    </span>
                  ) : (
                    m.content
                  )}
                </div>
              </div>
            ))}
            <div ref={bottomRef} />
          </div>
        </main>

        <footer className="border-t border-[#1a1a1a] px-3 py-3 sm:px-6">
          <div className="mx-auto max-w-3xl">
            {showSlash && (
              <div className="mb-2 max-h-40 overflow-y-auto rounded-xl border border-[#2a2a2a] bg-[#121212] p-1.5">
                {SLASH.filter((s) =>
                  s.cmd.startsWith(input.split(/\s/)[0] || "/")
                ).map((s) => (
                  <button
                    key={s.cmd}
                    type="button"
                    className="flex w-full items-center gap-2 rounded-lg px-2 py-1.5 text-left text-xs hover:bg-[#1c1c1c]"
                    onClick={() => {
                      setInput(
                        s.cmd.includes("<")
                          ? s.cmd.split(" ")[0] + " "
                          : s.cmd + (s.cmd === "/clear" ? "" : " ")
                      );
                      setShowSlash(false);
                      inputRef.current?.focus();
                    }}
                  >
                    <Command className="h-3 w-3 shrink-0 text-violet-400" />
                    <span className="font-mono text-violet-300">{s.cmd}</span>
                    <span className="truncate text-[#666]">{s.desc}</span>
                  </button>
                ))}
              </div>
            )}
            <div className="flex items-end gap-2 rounded-2xl border border-[#2a2a2a] bg-[#121212] px-3 py-2 shadow-inner focus-within:border-violet-600/40">
              <textarea
                ref={inputRef}
                rows={1}
                value={input}
                disabled={busy}
                placeholder="Message REA…  (/clone · / for commands)"
                className="max-h-28 min-h-[42px] flex-1 resize-none bg-transparent py-2.5 font-mono text-sm outline-none placeholder:text-[#555]"
                onChange={(e) => {
                  setInput(e.target.value);
                  setShowSlash(e.target.value.startsWith("/"));
                }}
                onKeyDown={onKeyDown}
              />
              <button
                type="button"
                disabled={busy || !input.trim()}
                onClick={() => runCommand(input)}
                className="mb-1 flex h-9 w-9 items-center justify-center rounded-xl bg-violet-600 text-white hover:bg-violet-500 disabled:opacity-25"
              >
                {busy ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Send className="h-4 w-4" />
                )}
              </button>
            </div>
            <p className="mt-2 text-center text-[10px] text-[#444]">
              Enter send · Shift+Enter newline ·{" "}
              <span className="text-violet-500/80">Powered by AnkitCoder</span>
            </p>
          </div>
        </footer>
      </div>
    </div>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div>
      <div className="mb-1 px-1 text-[10px] font-semibold uppercase tracking-wider text-[#555]">
        {title}
      </div>
      <div className="space-y-0.5">{children}</div>
    </div>
  );
}

function Row({
  icon,
  label,
  value,
}: {
  icon: React.ReactNode;
  label: string;
  value: string;
}) {
  return (
    <div className="flex items-center gap-1.5 px-1 text-[#999]">
      {icon}
      <span>{label}</span>
      <span className="ml-auto font-mono text-[10px] text-[#777]">{value}</span>
    </div>
  );
}

function hostname(url: string) {
  try {
    return new URL(url).hostname;
  } catch {
    return "site";
  }
}

async function post(url: string, body: unknown) {
  const r = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await r.json();
  if (!r.ok) throw new Error(typeof data.detail === "string" ? data.detail : JSON.stringify(data));
  return data;
}
