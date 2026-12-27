import React, { useEffect, useState, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  LayoutDashboard,
  MessageSquareText,
  Files,
  Search,
  ChartNoAxesCombined,
  Settings2,
  Activity,
  PanelLeft,
  ChevronRight,
  ChevronsUpDown,
  Upload,
  ArrowRight,
  BookOpen,
  Timer,
  MessagesSquare,
  ScanText,
  ShieldCheck,
  Plus,
  Copy,
  Download,
  Trash2,
  RotateCw,
  LogOut,
  X,
  Sparkles,
  History,
  Building2,
  CloudOff,
  FileUp,
} from "lucide-react";
import { api, ask, Doc, Stats, Turn, Passage, View, User } from "./api";
import {
  Logo,
  Theme,
  Prompt,
  Busy,
  Documents,
  Breakdown,
  Table,
  Modal,
  examples,
  Waves,
  FileIcon,
} from "./ui";
import "@fontsource-variable/inter/index.css";
import "./style.css";
const pages = [
  "Dashboard",
  "AI Assistant",
  "Document Library",
  "Knowledge Search",
  "Analytics",
  "Settings",
  "System Status",
  "Document Viewer",
];
const icons = [
  LayoutDashboard,
  MessageSquareText,
  Files,
  Search,
  ChartNoAxesCombined,
  Settings2,
  Activity,
];
const cats = [
  "People",
  "IT & Security",
  "Product",
  "Finance",
  "Operations",
  "Other",
];
const strategies = ["hybrid", "semantic", "keyword"];
if (localStorage.theme === "dark")
  document.documentElement.classList.add("dark");
function Login({ enter, demo }: { demo: boolean; enter: (u: User) => void }) {
  const [error, set] = useState("");
  return (
    <div className="login">
      <form
        className="card stack"
        onSubmit={async (e) => {
          e.preventDefault();
          try {
            enter(
              await api(
                "login",
                Object.fromEntries(new FormData(e.currentTarget)),
              ),
            );
          } catch (e) {
            set(String(e));
          }
        }}
      >
        <Logo />
        <h2>Sign in to your workspace</h2>
        <label>
          Email
          <input required name="email" type="email" />
        </label>
        <label>
          Password
          <input name="password" type="password" required />
        </label>
        {error && <p role="alert">{error}</p>}
        <button className="primary">Sign in</button>
        {demo && (
          <button
            type="button"
            className="outline"
            onClick={() =>
              api<User>("demo", {})
                .then(enter)
                .catch(() => set("Demo access is disabled on this server."))
            }
          >
            Open demo workspace
          </button>
        )}
      </form>
    </div>
  );
}
function Root() {
  const [demo, enableDemo] = useState(false);
  const [user, set] = useState<User | null>(),
    [err, fail] = useState(false);
  function login(u: User) {
    sessionStorage.removeItem("signedOut");
    set(u);
  }
  function logout() {
    sessionStorage.signedOut = "1";
    set(null);
  }
  useEffect(() => {
    window.addEventListener("expired", logout);
    Promise.all([api<User | null>("me"), api<{ demo: boolean }>("config")])
      .then(async ([u, config]) => {
        enableDemo(config.demo);
        if (u || !config.demo || sessionStorage.signedOut) set(u);
        else set(await api<User | null>("demo", {}).catch(() => null));
      })
      .catch(() => fail(true));
  }, []);
  return err ? (
    <div className="empty">
      Cannot connect to KnowledgeOS. Check the API and reload.
    </div>
  ) : user === undefined ? (
    <Busy />
  ) : user ? (
    <App user={user} setUser={set} logout={logout} />
  ) : (
    <Login enter={login} demo={demo} />
  );
}
function App({
  user,
  setUser,
  logout,
}: {
  user: User;
  setUser: (u: User) => void;
  logout: () => void;
}) {
  const [p, page] = useState(0),
    [small, collapse] = useState(false),
    [mobile, menu] = useState(false);
  const [docs, setDocs] = useState<Doc[]>([]),
    [stats, setStats] = useState<Stats>(),
    [turns, history] = useState<Turn[]>([]),
    [thread, choose] = useState(""),
    [strategy, change] = useState(localStorage.strategy || "hybrid");
  const [query, setQuery] = useState(""),
    [category, filter] = useState(""),
    [docId, scope] = useState(""),
    [results, show] = useState<Passage[]>(),
    [view, setView] = useState<View>(),
    [ref, focus] = useState(""),
    [back, origin] = useState(2);
  const [dialog, modal] = useState(""),
    [busy, wait] = useState(""),
    [message, notify] = useState(""),
    [status, health] = useState<Record<string, string>>({});
  const end = useRef<HTMLDivElement>(null);
  const write = user.role === "admin";
  function go(i: number) {
    menu(false);
    page(i);
    notify("");
    filter("");
    scope("");
    setQuery("");
    show(undefined);
    window.scrollTo(0, 0);
  }
  async function refresh() {
    const [d, s, t] = await Promise.all([
      api<Doc[]>("docs"),
      api<Stats>("metrics"),
      api<Turn[]>("history"),
    ]);
    setDocs(d);
    setStats(s);
    history(t);
  }
  async function run(fn: () => Promise<void>, label = "Working…") {
    wait(label);
    notify("");
    try {
      await fn();
    } catch (e) {
      notify(
        e instanceof Error ? e.message : "Request failed. Please try again.",
      );
    } finally {
      wait("");
    }
  }
  useEffect(() => {
    run(refresh);
    const key = (e: KeyboardEvent) => {
      if (
        (e.ctrlKey || e.metaKey) &&
        e.key === "k" &&
        !document.querySelector("dialog")
      ) {
        e.preventDefault();
        go(3);
      }
      if (e.key === "Escape") menu(false);
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, []);
  useEffect(() => {
    document.title = pages[p] + " · KnowledgeOS";
    if (p === 6) run(async () => health(await api("status")));
    if (p === 3)
      document.querySelector<HTMLInputElement>(".inputbar input")?.focus();
  }, [p]);
  useEffect(() => {
    if (p === 1) end.current?.scrollIntoView({ block: "nearest" });
    if (p === 7)
      document.getElementById("active")?.scrollIntoView({ block: "center" });
  }, [p, view, thread, turns, busy]);
  const open = (d: { id: string; version?: number; ref?: string }) =>
    run(async () => {
      const doc = await api<View>(
        "docs/" + d.id + (d.version ? "?version=" + d.version : ""),
      );
      if (p !== 7) origin(p);
      setView(doc);
      focus(d.ref || "");
      go(7);
    });
  function send(q: string) {
    if (busy) return;
    const id = p === 1 ? thread : "";
    if (!id) choose("");
    go(1);
    run(async () => {
      try {
        const t = await ask(q, id, strategy, wait);
        choose(t.thread);
      } finally {
        await refresh();
      }
    }, "Searching authorized passages…");
  }
  function search(q: string) {
    setQuery(q);
    show(undefined);
    run(async () =>
      show(
        await api("search", { question: q, category, doc_id: docId, strategy }),
      ),
    );
  }
  const convo = turns.filter((t) => t.thread === thread);
  const strategyBox = (
    <select
      aria-label="Retrieval strategy"
      value={strategy}
      onChange={(e) => {
        change(e.target.value);
        localStorage.strategy = e.target.value;
        show(undefined);
      }}
    >
      {strategies.map((s) => (
        <option key={s} value={s}>
          {s[0].toUpperCase() + s.slice(1)}
        </option>
      ))}
    </select>
  );
  const suggestions = (
    <div className="suggestions">
      {examples.map((q) => (
        <button disabled={!!busy} key={q} onClick={() => send(q)}>
          {q}
        </button>
      ))}
    </div>
  );
  const filters = (
    <select
      aria-label="Category filter"
      value={category}
      onChange={(e) => {
        filter(e.target.value);
        show(undefined);
      }}
    >
      <option value="">All categories</option>
      {cats.map((c) => (
        <option key={c}>{c}</option>
      ))}
    </select>
  );
  const notice = message && (
    <div className="notice between" role="alert">
      {message}
      <button aria-label="Dismiss" onClick={() => notify("")}>
        <X />
      </button>
    </div>
  );
  const nav = (i: number) => {
    const Icon = icons[i];
    return (
      <button
        key={i}
        title={pages[i]}
        aria-current={(p === 7 ? 2 : p) === i ? "page" : undefined}
        onClick={() => go(i)}
      >
        <Icon />
        <span>{pages[i]}</span>
        {i === 6 && status.Database === "Connected" && <i className="dot" />}
      </button>
    );
  };
  const cards = (
    data: [string, number | string | null | undefined, typeof Files][],
  ) => (
    <div className="metrics">
      {data.map(([title, value, Icon], i) => (
        <section key={title} className={"card metric m" + (i % 4)}>
          <div className="badge">
            <Icon />
          </div>
          <div>
            <p>{title}</p>
            <strong>{value ?? "—"}</strong>
          </div>
        </section>
      ))}
    </div>
  );
  const passages = (items: Passage[]) =>
    items.map((r, i) => (
      <button key={i} className="passage" onClick={() => open(r)}>
        <span>
          <BookOpen />
          {r.name} · {r.ref} · v{r.version}
        </span>
        {r.text}
      </button>
    ));
  return (
    <div
      className={"app " + (small ? "small " : "") + (mobile ? "mobile" : "")}
    >
      {mobile && (
        <button
          className="shade"
          aria-label="Close navigation"
          onClick={() => menu(false)}
        />
      )}
      <aside>
        <Logo />
        <button className="workspace" onClick={() => go(5)}>
          <span className="building">
            <Building2 />
          </span>
          <div>
            <b>{user.workspace}</b>
            <small>{user.demo ? "Demo workspace" : "Workspace"}</small>
          </div>
          <ChevronsUpDown />
        </button>
        <nav>
          <label>Workspace</label>
          {[0, 1, 2, 3, 4].map(nav)}
          <label>Manage</label>
          {[5, 6].map(nav)}
        </nav>
        <div className="foot">
          <button onClick={() => go(6)} className="offline">
            {user.mode === "Offline" ? <CloudOff /> : <Sparkles />}
            <span>
              {user.mode === "Offline" ? "Offline" : "LLM"}{" "}
              {user.demo ? "demo" : "mode"}
            </span>
          </button>
          <button className="profile" onClick={() => go(5)}>
            <span className="avatar">
              {user.name
                .split(" ")
                .map((w) => w[0])
                .join("")
                .slice(0, 2)}
            </span>
            <div>
              <b>{user.name}</b>
              <small>{write ? "Administrator" : "Reader"}</small>
            </div>
            <ChevronRight />
          </button>
        </div>
      </aside>
      <div className="body">
        <header>
          <div className="flex items-center gap-3">
            <button
              aria-label="Toggle navigation"
              className="icon"
              onClick={() =>
                window.innerWidth <= 900 ? menu(!mobile) : collapse(!small)
              }
            >
              <PanelLeft />
            </button>
            <span className="crumb">
              Workspace <ChevronRight />
            </span>
            <b>{pages[p]}</b>
          </div>
          <div className="flex gap-3 items-center">
            <button
              className="shortcut"
              onClick={() => go(3)}
              aria-label="Open knowledge search"
            >
              <Search />
              <span>Search workspace</span>
              <kbd>Ctrl K</kbd>
            </button>
            <Theme />
          </div>
        </header>
        <main>
          <div className="between heading">
            <h1>{pages[p]}</h1>
            {write && [0, 2].includes(p) && (
              <button
                className="primary"
                onClick={() => modal("Upload document")}
              >
                <Upload />
                Upload<span className="wide"> document</span>
              </button>
            )}
            {p === 1 && (
              <div className="actions">
                {strategyBox}
                <button
                  className="outline"
                  onClick={() => modal("Conversation history")}
                >
                  <History />
                  History
                </button>
                <button className="primary" onClick={() => choose("")}>
                  <Plus />
                  New chat
                </button>
              </div>
            )}
            {p === 7 && (
              <button className="outline" onClick={() => go(back)}>
                Back to {pages[back]}
              </button>
            )}
          </div>
          {!dialog && notice}
          {busy && !dialog && p !== 1 && <Busy text={busy} />}
          {p === 0 && (
            <>
              <section className="hero">
                <Waves />
                <div className="relative">
                  <h2>Ask your knowledge base</h2>
                  <p>Get answers grounded in your workspace documents.</p>
                  <Prompt submit={send} disabled={!!busy} />
                  {user.demo && suggestions}
                </div>
              </section>
              {cards([
                ["Indexed documents", stats?.indexed, Files],
                ["Knowledge chunks", stats?.chunks, ScanText],
                ["Questions asked", stats?.queries, MessagesSquare],
                [
                  "Avg. response",
                  stats?.ms == null ? null : stats.ms + " ms",
                  Timer,
                ],
              ])}
              <div className="split">
                <section className="card overflow-hidden">
                  <div className="between padded">
                    <h3>Recent documents</h3>
                    <button className="link" onClick={() => go(2)}>
                      View all <ArrowRight />
                    </button>
                  </div>
                  <Documents docs={docs.slice(0, 5)} open={open} />
                </section>
                <Breakdown docs={docs} />
              </div>
            </>
          )}
          {p === 1 && (
            <div className="chat stack">
              {!convo.length && !busy && (
                <div className="welcome">
                  <Sparkles />
                  <h2>What would you like to know?</h2>
                  <p>
                    {user.mode === "Offline"
                      ? "Offline mode selects exact passages with a local embedding model."
                      : "The connected model selects exact quotes from your documents."}
                  </p>
                  {user.demo && suggestions}
                </div>
              )}
              {convo.map((t, i) => (
                <section key={i} className="stack">
                  <div className="bubble">{t.question}</div>
                  <div className="card padded stack">
                    <b className="flex items-center gap-2">
                      <Sparkles className="blue" /> KnowledgeOS{" "}
                      <small>
                        {t.mode} · {t.ms} ms
                      </small>
                    </b>
                    <div className="answer">{t.answer}</div>
                    <div className="actions">
                      {t.sources.map((s, j) => (
                        <button
                          className="source"
                          key={j}
                          onClick={() => open(s)}
                        >
                          [{j + 1}] {s.name} · {s.ref}
                        </button>
                      ))}
                    </div>
                    <div className="between">
                      <details>
                        <summary>
                          Retrieved passages ({t.passages.length})
                        </summary>
                        {passages(t.passages)}
                      </details>
                      <div className="actions">
                        <button
                          className="icon"
                          aria-label="Copy answer"
                          onClick={() =>
                            navigator.clipboard
                              ?.writeText(t.answer)
                              .then(() => notify("Answer copied."))
                              .catch(() =>
                                notify("Clipboard unavailable. Use export."),
                              ) ?? notify("Clipboard unavailable. Use export.")
                          }
                        >
                          <Copy />
                        </button>
                        <button
                          aria-label="Export answer"
                          className="icon"
                          onClick={() => {
                            const a = document.createElement("a");
                            a.href = URL.createObjectURL(
                              new Blob(
                                [
                                  [
                                    t.question,
                                    t.answer,
                                    ...t.sources.map(
                                      (s, j) =>
                                        "[" +
                                        (j + 1) +
                                        "] " +
                                        s.name +
                                        " v" +
                                        s.version +
                                        " " +
                                        s.ref +
                                        "\n" +
                                        s.text,
                                    ),
                                  ].join("\n\n"),
                                ],
                                { type: "text/plain" },
                              ),
                            );
                            a.download = "KnowledgeOS.txt";
                            a.click();
                            setTimeout(() => URL.revokeObjectURL(a.href), 500);
                          }}
                        >
                          <Download />
                        </button>
                      </div>
                    </div>
                  </div>
                </section>
              ))}
              {busy && <Busy text={busy} />}
              <div ref={end} />
              <div className="composer">
                <Prompt disabled={!!busy} submit={send} />
                <small>
                  Ask a complete question each time. Check the cited text before
                  relying on an answer.
                </small>
              </div>
            </div>
          )}
          {p === 2 && (
            <section className="card overflow-hidden">
              <div className="actions padded">
                <input
                  aria-label="Filter by name"
                  placeholder="Filter by name…"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                />
                {filters}
              </div>
              <Documents
                full
                docs={docs.filter(
                  (d) =>
                    (!category || category === d.category) &&
                    d.name.toLowerCase().includes(query.toLowerCase()),
                )}
                open={open}
              />
            </section>
          )}
          {p === 3 && (
            <section className="card padded stack">
              <Prompt submit={search} search disabled={!!busy} />
              <div className="actions">
                {strategyBox}
                {filters}
                <select
                  aria-label="Document filter"
                  value={docId}
                  onChange={(e) => {
                    scope(e.target.value);
                    show(undefined);
                  }}
                >
                  <option value="">All documents</option>
                  {docs.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.name}
                    </option>
                  ))}
                </select>
              </div>
              {results?.length ? (
                <div>
                  <h3>Top passages for “{query}”</h3>
                  {passages(results)}
                </div>
              ) : (
                <p className="empty">
                  {results
                    ? "No relevant passages found. Try changing the filters."
                    : "Enter a phrase to search your documents."}
                </p>
              )}
            </section>
          )}
          {p === 7 && view && (
            <section className="card stack padded">
              <h2 className="flex items-center gap-3">
                <FileIcon name={view.name} />
                {view.name}
              </h2>
              <p>
                {view.category} ·{" "}
                {view.restricted ? "Admins only" : "All members"} ·{" "}
                {view.size.toLocaleString()} bytes ·{" "}
                {new Date(view.created * 1000).toLocaleString()}
              </p>
              <div className="actions">
                <select
                  aria-label="Version history"
                  value={view.version}
                  onChange={(e) =>
                    open({ id: view.id, version: +e.target.value })
                  }
                >
                  {view.versions.map((v) => (
                    <option key={v} value={v}>
                      Version {v}
                      {v === view.versions[0] ? " (current)" : ""}
                    </option>
                  ))}
                </select>
                {write && (
                  <>
                    <button
                      className="outline"
                      onClick={() => modal("New version")}
                    >
                      <FileUp />
                      New version
                    </button>
                    <button
                      className="outline"
                      disabled={!!busy}
                      onClick={() =>
                        run(async () => {
                          await api("docs/" + view.id + "/reindex", {});
                          await refresh();
                          notify("Current version reindexed.");
                        }, "Reindexing…")
                      }
                    >
                      <RotateCw />
                      Reindex current
                    </button>
                    <button
                      className="outline danger"
                      onClick={() => modal("Delete document")}
                    >
                      <Trash2 />
                      Delete
                    </button>
                  </>
                )}
              </div>
              {view.parts.map((part, i) => (
                <article id={ref === part.ref ? "active" : undefined} key={i}>
                  <b>{part.ref}</b>
                  <p>{part.text}</p>
                </article>
              ))}
            </section>
          )}
          {p === 4 && stats && (
            <>
              {cards([
                ["Queries", stats.queries, MessagesSquare],
                [
                  "Mean retrieval",
                  stats.retrieval == null ? null : stats.retrieval + " ms",
                  Search,
                ],
                [
                  "Mean response",
                  stats.ms == null ? null : stats.ms + " ms",
                  Timer,
                ],
                [
                  "Citation validity",
                  stats.valid == null ? null : stats.valid + "%",
                  ShieldCheck,
                ],
                ["Failed queries", stats.failed, Activity],
                ["Abstentions", stats.abstained, MessageSquareText],
                ["LLM tokens", stats.tokens, ScanText],
                ["Est. cost (USD)", stats.cost, ChartNoAxesCombined],
              ])}
              <section className="card padded stack">
                <h3>Workspace queries by strategy</h3>
                <Table rows={stats.comparisons} />
                <small>
                  Dash indicates no measurements. Token and cost totals cover
                  reported model usage only.
                </small>
              </section>
              <section className="card padded stack">
                <h3>Offline evaluation · Fictional dataset</h3>
                <Table rows={stats.evaluation} />
                <p>
                  Bundled regression suites. Recall measures relevant sources in
                  the top five. Answer checks use expected phrases on answerable
                  cases. Both suites informed tuning.
                </p>
              </section>
            </>
          )}
          {p === 5 && (
            <>
              <section className="card padded stack">
                <h3>
                  {user.email} · {user.role}
                </h3>
                <form
                  className="stack"
                  onSubmit={(e) => {
                    e.preventDefault();
                    const data = Object.fromEntries(
                      new FormData(e.currentTarget),
                    );
                    run(async () => {
                      setUser(await api("profile", data));
                      notify("Changes saved.");
                    });
                  }}
                >
                  <label>
                    Display name
                    <input
                      name="name"
                      defaultValue={user.name}
                      required
                      maxLength={60}
                    />
                  </label>
                  <label>
                    Workspace
                    <input
                      name="workspace"
                      readOnly={!write}
                      defaultValue={user.workspace}
                      maxLength={60}
                      required
                    />
                  </label>
                  <div className="actions">
                    <button className="primary">Save changes</button>
                    <button
                      className="outline"
                      type="button"
                      onClick={() =>
                        run(async () => {
                          await api("logout", {});
                          logout();
                        })
                      }
                    >
                      <LogOut />
                      Sign out
                    </button>
                  </div>
                </form>
              </section>
              {write && (
                <section className="card padded stack">
                  <h3>Add a workspace member</h3>
                  <form
                    className="stack"
                    onSubmit={(e) => {
                      e.preventDefault();
                      const form = e.currentTarget;
                      run(async () => {
                        await api(
                          "members",
                          Object.fromEntries(new FormData(form)),
                        );
                        form.reset();
                        notify("Member added.");
                      });
                    }}
                  >
                    <input
                      name="name"
                      aria-label="Member name"
                      placeholder="Full name"
                      required
                    />
                    <input
                      name="email"
                      type="email"
                      placeholder="Email"
                      aria-label="Member email"
                      required
                    />
                    <input
                      name="password"
                      placeholder="Password (12+ characters)"
                      aria-label="Member password"
                      required
                      type="password"
                      minLength={12}
                    />
                    <select aria-label="Member role" name="role">
                      <option value="reader">Reader</option>
                      <option value="admin">Administrator</option>
                    </select>
                    <button className="outline">Add member</button>
                  </form>
                </section>
              )}
            </>
          )}
          {p === 6 && (
            <section className="card padded stack">
              <h3>Service checks</h3>
              {Object.entries(status).map(([k, v]) => (
                <div className="between check" key={k}>
                  <b>{k}</b>
                  {v}
                </div>
              ))}
              <button
                className="outline"
                onClick={() => run(async () => health(await api("status")))}
              >
                <RotateCw />
                Refresh checks
              </button>
            </section>
          )}
        </main>
      </div>
      {dialog && (
        <Modal title={dialog} close={() => !busy && modal("")}>
          {notice}
          {busy ? (
            <Busy text={busy} />
          ) : dialog === "Conversation history" ? (
            <div>
              {!turns.length && <p>No conversations yet.</p>}
              {turns
                .filter(
                  (t, i) => turns.findIndex((x) => x.thread === t.thread) === i,
                )
                .reverse()
                .map((t) => (
                  <button
                    key={t.thread}
                    className="passage"
                    onClick={() => {
                      choose(t.thread);
                      modal("");
                    }}
                  >
                    {t.question}
                  </button>
                ))}
            </div>
          ) : dialog === "Delete document" ? (
            <div className="stack">
              <p>
                Delete all versions of {view?.name} and any history entries
                using it? This cannot be undone.
              </p>
              <button
                className="primary red"
                onClick={() =>
                  run(async () => {
                    await api("docs/" + view!.id, undefined, "DELETE");
                    await refresh();
                    modal("");
                    go(2);
                  })
                }
              >
                Delete permanently
              </button>
            </div>
          ) : (
            <form
              className="stack"
              onSubmit={(e) => {
                e.preventDefault();
                const data = new FormData(e.currentTarget);
                if (dialog === "New version") data.set("parent", view!.id);
                run(async () => {
                  await api("docs", data);
                  await refresh();
                  modal("");
                  go(2);
                  notify("Document indexed.");
                }, "Extracting text and building the index…");
              }}
            >
              {" "}
              {user.demo && (
                <p>
                  This demo shares an administrator account. Use fictional files
                  only.
                </p>
              )}
              <label>
                {dialog === "New version"
                  ? "Replace " + view?.name + " with the same filename"
                  : "PDF, DOCX, CSV or TXT · up to 10 MB"}
                <input
                  type="file"
                  name="file"
                  accept=".pdf,.docx,.csv,.txt"
                  required
                />
              </label>
              <label>
                Category
                <select
                  name="category"
                  defaultValue={
                    dialog === "New version" ? view?.category : "Operations"
                  }
                >
                  {cats.map((c) => (
                    <option key={c}>{c}</option>
                  ))}
                </select>
              </label>
              {dialog !== "New version" && (
                <label className="flex gap-2">
                  <input type="checkbox" name="restricted" />
                  Only administrators can access this file
                </label>
              )}
              <button className="primary">Upload and index</button>
            </form>
          )}
        </Modal>
      )}
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<Root />);
