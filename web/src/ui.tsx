import React, { useState } from "react";
import {
  ArrowUp,
  FileText,
  FileSpreadsheet,
  Search,
  Sparkles,
  X,
  Moon,
  Sun,
  ArrowRight,
  LoaderCircle,
} from "lucide-react";
import { Doc, Stats } from "./api";
export function Logo() {
  return (
    <div className="logo">
      <svg width="33" height="35" viewBox="0 0 36 38" aria-hidden>
        <path fill="#2459fa" d="M2 9 18 0 34 9 18 18Z" />
        <path fill="#789fff" d="M2 14 18 23 34 14V21L18 30 2 21Z" />
        <path fill="#2459fa" d="M2 24 18 33 34 24V29L18 38 2 29Z" />
      </svg>
      <b>
        Knowledge<span>OS</span>
      </b>
    </div>
  );
}
export function Theme() {
  const [dark, set] = useState(
    document.documentElement.classList.contains("dark"),
  );
  return (
    <button
      className="icon"
      aria-label="Toggle color theme"
      onClick={() => {
        localStorage.theme = dark ? "light" : "dark";
        document.documentElement.classList.toggle("dark");
        set(!dark);
      }}
    >
      {dark ? <Sun /> : <Moon />}
    </button>
  );
}
export function Busy({ text = "Loading…" }: { text?: string }) {
  return (
    <div
      role="status"
      className="flex items-center justify-center gap-2 p-6 muted"
    >
      <LoaderCircle className="animate-spin" />
      {text}
    </div>
  );
}
export const examples = [
  "What’s our remote work policy?",
  "How do I reset my VPN?",
  "What’s the learning budget?",
];
export function Prompt({
  submit,
  search = false,
  initial = "",
  disabled = false,
}: {
  submit: (q: string) => void;
  search?: boolean;
  initial?: string;
  disabled?: boolean;
}) {
  const [q, set] = useState(initial);
  return (
    <form
      className="inputbar"
      onSubmit={(e) => {
        e.preventDefault();
        if (q.trim()) {
          submit(q.trim());
          if (!search) set("");
        }
      }}
    >
      {search ? <Search /> : <Sparkles className="blue" />}
      <input
        type="text"
        maxLength={800}
        aria-label={search ? "Search query" : "Question"}
        value={q}
        onChange={(e) => set(e.target.value)}
        placeholder={
          search
            ? "Search your workspace…"
            : "Ask anything about your documents…"
        }
      />
      <button
        aria-label={search ? "Run search" : "Send question"}
        className="primary square"
        disabled={disabled || !q.trim()}
      >
        {search ? <ArrowRight /> : <ArrowUp />}
      </button>
    </form>
  );
}
export function Waves() {
  return (
    <svg
      className="waves"
      preserveAspectRatio="none"
      viewBox="0 0 780 220"
      aria-hidden
    >
      <defs>
        <linearGradient id="wave">
          <stop stopColor="#879dff" stopOpacity="0" />
          <stop offset=".5" stopColor="#799dff" stopOpacity=".49" />
          <stop offset="1" stopColor="#215dff" stopOpacity=".96" />
        </linearGradient>
      </defs>
      {Array.from({ length: 48 }, (_, i) => (
        <path
          key={i}
          d={`M0 ${100 + i * 2} C220 ${230 - i * 4} 290 ${-35 + i * 5} 462 ${72 + i * 1.5} S670 ${155 - i * 4} 810 ${i * 2 - 20}`}
          fill="none"
          stroke="url(#wave)"
          strokeWidth=".95"
        />
      ))}
    </svg>
  );
}
export function FileIcon({ name }: { name: string }) {
  const ext = name.split(".").pop()?.toLowerCase();
  return (
    <span className={"file " + ext}>
      {ext === "csv" ? <FileSpreadsheet /> : <FileText />}
      <small>{ext === "docx" ? "DOC" : ext}</small>
    </span>
  );
}
export function Documents({
  docs,
  open,
  full = false,
}: {
  docs: Doc[];
  open: (d: Doc) => void;
  full?: boolean;
}) {
  return docs.length ? (
    <div className="overflow-auto">
      <table className="files">
        <thead>
          <tr>
            <th>Document name</th>
            <th>Category</th>
            {full && (
              <>
                <th>Version</th>
                <th>Access</th>
              </>
            )}
            <th>Status</th>
            <th>{full ? "Indexed" : "Added"}</th>
          </tr>
        </thead>
        <tbody>
          {docs.map((d) => (
            <tr key={d.id} onClick={() => open(d)}>
              <td>
                <button className="left">
                  <FileIcon name={d.name} />
                  <span>{d.name}</span>
                </button>
              </td>
              <td>{d.category}</td>
              {full && (
                <>
                  <td>v{d.version}</td>
                  <td>{d.restricted ? "Admins" : "Everyone"}</td>
                </>
              )}
              <td>
                <span className="pill ok">Indexed</span>
              </td>
              <td>
                {new Date(d.created * 1000).toLocaleDateString("en-US", {
                  month: "short",
                  day: "numeric",
                  ...(full ? { year: "numeric" } : {}),
                })}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  ) : (
    <p className="empty">
      No matching documents. Try another filter or add a file.
    </p>
  );
}
export function Breakdown({ docs }: { docs: Doc[] }) {
  const counts: Record<string, number> = {};
  for (const d of docs) counts[d.category] = (counts[d.category] || 0) + 1;
  let start = 0;
  const colors = [
    "#3265f6",
    "#8b68ee",
    "#22b9ac",
    "#f6ad46",
    "#70bafb",
    "#ed7994",
    "#8493aa",
  ];
  const list = Object.entries(counts).sort((a, b) => b[1] - a[1]);
  const stops = list
    .map(([, n], i) => {
      const at = start;
      start += (100 * n) / docs.length;
      return (
        colors[i % 7] +
        " " +
        at +
        "% " +
        (start - 0.45) +
        "%, var(--card) " +
        (start - 0.45) +
        "% " +
        start +
        "%"
      );
    })
    .join(",");
  return (
    <section className="card breakdown">
      <h3>Documents by category</h3>
      <div className="chartwrap">
        <div
          className="ring"
          style={{
            background: stops ? "conic-gradient(" + stops + ")" : "var(--line)",
          }}
        >
          <div>
            <b>{docs.length}</b>Documents
          </div>
        </div>
        <div className="legend">
          {list.map(([c, n], i) => (
            <div key={c}>
              <i style={{ background: colors[i % 7] }} />
              {c}
              <b>{n}</b>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
export function Table({ rows }: { rows: Stats["comparisons"] }) {
  return rows.length ? (
    <div className="overflow-auto">
      <table>
        <thead>
          <tr>
            {Object.keys(rows[0]).map((k) => (
              <th key={k}>{k}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              {Object.values(r).map((v, j) => (
                <td key={j}>{v ?? "—"}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  ) : (
    <p className="empty">No results yet.</p>
  );
}
export function Modal({
  children,
  close,
  title,
}: {
  children: React.ReactNode;
  close: () => void;
  title: string;
}) {
  return (
    <dialog
      ref={(d) => {
        if (d && !d.open) d.showModal();
      }}
      onCancel={close}
    >
      <div className="between mb-5">
        <h2>{title}</h2>
        <button aria-label="Close dialog" className="icon" onClick={close}>
          <X />
        </button>
      </div>
      {children}
    </dialog>
  );
}
