"use strict";

const TEXT = {
  en: {
    kobo_on: "Kobo connected · {root} · {free} free",
    kobo_off: "Kobo not connected",
    total: "{n} books in Play Books",
    s_kobo: "<b>{n}</b> on the Kobo", s_queued: "<b>{n}</b> to send", s_playbooks: "<b>{n}</b> only in Play Books",
    s_excluded: "<b>{n}</b> not to send", s_duplicate: "<b>{n}</b> duplicates", s_duplicate_1: "<b>1</b> duplicate",
    total_1: "1 book in Play Books",
    send: "Send to the Kobo", check: "Look for new books",
    last: "Last time: {when}",
    hint_off: "Plug in the Kobo to copy the books. Without it, they are downloaded and wait.",
    hint_on: "Afterwards, eject the Kobo so it imports the books.",
    phase_google: "Reading your Play Books library…", phase_download: "Downloading", phase_copy: "Copying to the Kobo",
    of: "{i} of {n}",
    library: "Library", categories: "Categories", col_kobo: "Kobo",
    v_all: "All books", v_kobo: "On the Kobo", v_queued: "To send", v_playbooks: "Only in Play Books",
    v_excluded: "Not to send", v_duplicate: "Duplicates", v_failed: "Failed", v_drm: "DRM",
    b_kobo: "On the Kobo", b_queued: "To send", b_playbooks: "Only in Play Books",
    b_excluded: "Not to send", b_duplicate: "Duplicate", b_failed: "Failed", b_drm: "DRM",
    a_send: "Send", a_resend: "Send again", a_exclude: "Don't send",
    blocked: "Category {names} is switched off",
    search: "Search title or author",
    empty: "No books here.",
    new_cat: "New category", cat_name: "Category name", rename: "Rename", delete: "Delete the category (its books stay in your library)",
    delete_q: "Delete “{name}”? The books stay in your library.", yes_delete: "Delete", cancel: "Cancel",
    switch_on: "Its books go to the Kobo", switch_off: "Its books do not go to the Kobo",
    cats_empty: "Make categories to sort your books. Switch one off and its books never go to the Kobo.",
    selected_1: "1 selected", selected_n: "{n} selected",
    put_in: "Add to category…", new_with: "New category…", remove_from: "Remove from this category",
    sel_exclude: "Don't send", sel_send: "Send", clear: "Clear selection",
    secret_title: "The Google credential is missing",
    secret_body: "Create it as the README explains in step 2, and save it as {path}. This window updates by itself.",
    token_title: "Connect your Google account",
    token_body: "The program needs your permission to read your Play Books library.",
    token_btn: "Authorize in the browser",
    authorizing: "Waiting for your authorization in the browser…",
    first_title: "How do you want to start?", first_body: "You are asked this only once.",
    first_new: "Only new books", first_new_hint: "Sends nothing now. From now on, sends the books you add to Play Books.",
    first_all: "Also the missing ones", first_all_hint: "Sends now the Play Books books that are not on the Kobo. Plug in the Kobo first.",
    renew_title: "Renew access to Google",
    renew_body: "While the app is in testing mode, Google asks for this every 7 days. The browser opens and you click Continue twice.",
    renew_ok: "Renew", renew_no: "Not now",
    offline: "The connection to the program was lost. Close this window and open the shortcut again.",
    busy: "Wait until the copy finishes, then try again.",
    failed: "That did not work. Try again; if it fails again, close this window and open it again.",
    sent_on: "Sent on {when}",
  },
  pt: {
    kobo_on: "Kobo ligado · {root} · {free} livres",
    kobo_off: "Kobo desligado",
    total: "{n} livros no Play Books",
    s_kobo: "<b>{n}</b> no Kobo", s_queued: "<b>{n}</b> por enviar", s_playbooks: "<b>{n}</b> só no Play Books",
    s_excluded: "<b>{n}</b> a não enviar", s_duplicate: "<b>{n}</b> repetidos", s_duplicate_1: "<b>1</b> repetido",
    total_1: "1 livro no Play Books",
    send: "Enviar para o Kobo", check: "Procurar livros novos",
    last: "Última vez: {when}",
    hint_off: "Liga o Kobo para os livros serem copiados. Sem ele, ficam descarregados à espera.",
    hint_on: "No fim, ejecta o Kobo para ele importar os livros.",
    phase_google: "A ler a tua biblioteca do Play Books…", phase_download: "A descarregar", phase_copy: "A copiar para o Kobo",
    of: "{i} de {n}",
    library: "Biblioteca", categories: "Categorias", col_kobo: "Kobo",
    v_all: "Todos os livros", v_kobo: "No Kobo", v_queued: "Por enviar", v_playbooks: "Só no Play Books",
    v_excluded: "Não enviar", v_duplicate: "Repetidos", v_failed: "Falharam", v_drm: "Com DRM",
    b_kobo: "No Kobo", b_queued: "Por enviar", b_playbooks: "Só no Play Books",
    b_excluded: "Não enviar", b_duplicate: "Repetido", b_failed: "Falhou", b_drm: "Com DRM",
    a_send: "Enviar", a_resend: "Enviar outra vez", a_exclude: "Não enviar",
    blocked: "A categoria {names} está desligada",
    search: "Procurar título ou autor",
    empty: "Nenhum livro aqui.",
    new_cat: "Nova categoria", cat_name: "Nome da categoria", rename: "Mudar o nome", delete: "Apagar a categoria (os livros ficam na biblioteca)",
    delete_q: "Apagar «{name}»? Os livros ficam na biblioteca.", yes_delete: "Apagar", cancel: "Cancelar",
    switch_on: "Os livros desta categoria vão para o Kobo", switch_off: "Os livros desta categoria não vão para o Kobo",
    cats_empty: "Cria categorias para arrumar os livros. Se desligares uma, os livros dela nunca vão para o Kobo.",
    selected_1: "1 seleccionado", selected_n: "{n} seleccionados",
    put_in: "Pôr na categoria…", new_with: "Nova categoria…", remove_from: "Tirar desta categoria",
    sel_exclude: "Não enviar", sel_send: "Enviar", clear: "Limpar a selecção",
    secret_title: "Falta a credencial do Google",
    secret_body: "Cria-a como explica o README no passo 2 e guarda-a como {path}. Esta janela actualiza-se sozinha.",
    token_title: "Liga a tua conta Google",
    token_body: "O programa precisa da tua autorização para ler a tua biblioteca do Play Books.",
    token_btn: "Autorizar no browser",
    authorizing: "À espera da tua autorização no browser…",
    first_title: "Como queres começar?", first_body: "Isto só se pergunta uma vez.",
    first_new: "Só os livros novos", first_new_hint: "Não envia nada agora. Daqui para a frente, envia os livros que juntares ao Play Books.",
    first_all: "Também os que faltam", first_all_hint: "Envia já os livros do Play Books que não estão no Kobo. Liga o Kobo primeiro.",
    renew_title: "Renovar o acesso ao Google",
    renew_body: "Enquanto a app está em modo de teste, o Google pede isto de 7 em 7 dias. O browser abre e carregas duas vezes em Continuar.",
    renew_ok: "Renovar", renew_no: "Agora não",
    offline: "Perdeu-se a ligação ao programa. Fecha esta janela e abre o atalho outra vez.",
    busy: "Espera que a cópia acabe e tenta outra vez.",
    failed: "Não resultou. Tenta outra vez; se voltar a falhar, fecha esta janela e abre-a de novo.",
    sent_on: "Enviado a {when}",
  },
};

const VIEWS = ["all", "queued", "kobo", "playbooks", "excluded", "duplicate", "failed", "drm"];
const ALWAYS = new Set(["all", "queued", "kobo", "excluded"]);
const token = new URLSearchParams(location.search).get("t") || "";

let lang = "en";
let snap = null;
let books = [];
let cats = [];
let version = null;
let current = { kind: "view", id: "all" };
let query = "";
let shown = [];
let selected = new Set();
let anchorId = null;       // the book ticked last: Shift-click selects from it
let problem = null;
let noticeTimer = null;
let editing = null;        // {id} for rename, {id: "new", ids: [...]} for a new category
let confirming = null;     // category id waiting for delete confirmation
let failures = 0;
let heroKey = "";

const $ = (id) => document.getElementById(id);
const locale = () => (lang === "pt" ? "pt-PT" : "en-GB");
const fmt = (n) => new Intl.NumberFormat(locale()).format(n);
const when = (iso) => (iso ? new Date(iso).toLocaleString(locale(), { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : "");
const gb = (mb) => (mb / 1024).toLocaleString(locale(), { maximumFractionDigits: 1 }) + " GB";
const fold = (s) => String(s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

function tr(key, values = {}) {
  let text = (TEXT[lang] && TEXT[lang][key]) || TEXT.en[key] || key;
  for (const [k, v] of Object.entries(values)) text = text.split("{" + k + "}").join(String(v));
  return text;
}

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

async function api(path, body) {
  const options = { headers: { "X-Token": token } };
  if (body !== undefined) {
    options.method = "POST";
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  const response = await fetch(path, options);
  if (!response.ok) {
    const info = await response.json().catch(() => ({}));
    const err = new Error(info.message || info.error || String(response.status));
    err.kind = info.error;
    err.text = info.message;
    throw err;
  }
  return response.json();
}

function notify(text) {
  const el = $("notice");
  el.textContent = text;
  el.hidden = false;
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => { el.hidden = true; }, 7000);
}

async function guarded(handler, arg) {
  try {
    await handler(arg);
  } catch (err) {
    notify(err.kind === "busy" ? tr("busy") : err.text || tr("failed"));
    try {
      await refresh();
    } catch {
      // the polling loop reports a lost connection
    }
  }
}

function view(book) {
  switch (book.status) {
    case "delivered": case "on_kobo": return "kobo";
    case "to_download": case "pending": return "queued";
    case "excluded": return "excluded";
    case "duplicate": return "duplicate";
    case "failed": return "failed";
    case "drm": return "drm";
    default: return "playbooks";
  }
}

function action(book) {
  const v = view(book);
  if (v === "queued" || v === "failed") return ["exclude", tr("a_exclude")];
  if (!book.can_send || book.blocked_by.length) return null;
  return v === "kobo" ? ["send", tr("a_resend")] : ["send", tr("a_send")];
}

function counts() {
  const c = { all: books.length };
  for (const b of books) c[view(b)] = (c[view(b)] || 0) + 1;
  return c;
}

async function loadLibrary() {
  const data = await api("/api/books");
  books = data.books;
  cats = data.categories;
  problem = data.problem || null;
  const ids = new Set(books.map((b) => b.id));
  selected = new Set([...selected].filter((id) => ids.has(id)));
  if (current.kind === "cat" && !cats.some((c) => c.id === current.id)) current = { kind: "view", id: "all" };
}

/* ---------------------------------------------------------------- top and hero */

function renderKobo() {
  const el = $("kobo");
  el.className = snap.kobo ? "kobo on" : "kobo";
  el.innerHTML = '<span class="dot"></span>' + esc(snap.kobo ? tr("kobo_on", { root: snap.kobo.root, free: gb(snap.kobo.free_mb) }) : tr("kobo_off"));
}

function resultLine() {
  const r = snap.result;
  if (!r || !r.lines || !r.lines.length) return "";
  const lines = r.lines.filter((l) => !/^\s/.test(l)).slice(-2);
  return `<p class="result ${r.code === 0 ? "ok" : "bad"}">${lines.map(esc).join("<br>")}</p>`;
}

function renderHero() {
  const c = counts();
  const key = JSON.stringify([lang, snap.setup, snap.running, snap.authorizing, snap.progress, !!snap.kobo, snap.last_sync, snap.result, c]);
  if (key === heroKey) return;
  heroKey = key;
  const el = $("hero");
  if (snap.setup === "no_secret") {
    el.innerHTML = `<div><h1>${esc(tr("secret_title"))}</h1><p>${esc(tr("secret_body", { path: snap.secret_path }))}</p></div>`;
    return;
  }
  if (snap.setup === "no_token") {
    el.innerHTML = `<div><h1>${esc(tr("token_title"))}</h1><p>${esc(tr("token_body"))}</p>${resultLine()}</div>
      <div class="act">${snap.authorizing ? `<p class="hint">${esc(tr("authorizing"))}</p>`
        : `<button class="btn" data-do="authorize">${esc(tr("token_btn"))}</button>`}</div>`;
    return;
  }
  if (snap.running || snap.authorizing) {
    const p = snap.progress;
    const label = snap.authorizing ? tr("authorizing") : p ? tr(p.phase === "copy" ? "phase_copy" : "phase_download") : tr("phase_google");
    const width = p ? Math.round((p.i / p.n) * 100) : 30;
    el.innerHTML = `<div class="progress">
        <div class="label"><span>${esc(label)}</span><span>${p ? esc(tr("of", { i: fmt(p.i), n: fmt(p.n) })) : ""}</span></div>
        <div class="bar ${p ? "" : "wait"}"><i style="width:${width}%"></i></div>
        <div class="title">${esc(p ? p.title : "")}</div></div>`;
    return;
  }
  if (snap.setup === "first_run") {
    el.innerHTML = `<div><h1>${esc(tr("first_title"))}</h1><p>${esc(tr("first_body"))}</p>${resultLine()}</div>
      <div class="choices">
        <div class="choice"><button class="btn ghost" data-do="start-new">${esc(tr("first_new"))}</button><span>${esc(tr("first_new_hint"))}</span></div>
        <div class="choice"><button class="btn" data-do="start-all" ${snap.kobo ? "" : "disabled"}>${esc(tr("first_all"))}</button><span>${esc(tr("first_all_hint"))}</span></div>
      </div>`;
    return;
  }
  const queued = c.queued || 0;
  const stats = ["kobo", "queued", "playbooks", "excluded", "duplicate"]
    .filter((k) => c[k] || k === "kobo" || k === "queued")
    .map((k) => `<span>${tr((c[k] === 1 && TEXT.en["s_" + k + "_1"]) ? "s_" + k + "_1" : "s_" + k, { n: fmt(c[k] || 0) })}</span>`).join("");
  const label = queued ? tr("send") : tr("check");
  el.innerHTML = `<div><h1>${esc(c.all === 1 ? tr("total_1") : tr("total", { n: fmt(c.all) }))}</h1><div class="stats">${stats}</div>${resultLine()}</div>
    <div class="act">
      <button class="btn" data-do="sync">${esc(label)}</button>
      ${snap.last_sync ? `<span class="hint">${esc(tr("last", { when: when(snap.last_sync) }))}</span>` : ""}
      <span class="hint">${esc(snap.kobo ? tr("hint_on") : tr("hint_off"))}</span>
    </div>`;
}

/* ---------------------------------------------------------------- sidebar */

function renderSide() {
  const c = counts();
  $("side").hidden = books.length === 0;
  $("label-library").textContent = tr("library");
  $("label-cats").textContent = tr("categories");
  $("label-kobo").textContent = cats.length ? tr("col_kobo") : "";
  $("new-cat").title = tr("new_cat");
  $("views").innerHTML = VIEWS.filter((v) => ALWAYS.has(v) || c[v]).map((v) => {
    const active = current.kind === "view" && current.id === v;
    return `<button class="nav-item ${active ? "active" : ""}" data-view="${v}"><span class="name">${esc(tr("v_" + v))}</span><span class="n">${fmt(c[v] || 0)}</span></button>`;
  }).join("");

  const rows = cats.map((cat) => {
    if (editing && editing.id === cat.id) return editRow(cat.name);
    if (confirming === cat.id) {
      return `<div class="cat-confirm">${esc(tr("delete_q", { name: cat.name }))}
        <div><button class="danger" data-confirm-delete="${cat.id}">${esc(tr("yes_delete"))}</button><button data-cancel>${esc(tr("cancel"))}</button></div></div>`;
    }
    const active = current.kind === "cat" && current.id === cat.id;
    return `<div class="cat-row ${cat.send ? "" : "off"}">
      <button class="nav-item ${active ? "active" : ""}" data-cat="${cat.id}"><span class="name">${esc(cat.name)}</span><span class="n">${fmt(cat.count)}</span></button>
      <span class="tools"><button class="icon-btn" data-rename="${cat.id}" title="${esc(tr("rename"))}">✎</button><button class="icon-btn" data-delete="${cat.id}" title="${esc(tr("delete"))}">×</button></span>
      <label class="switch" title="${esc(tr(cat.send ? "switch_on" : "switch_off"))}"><input type="checkbox" data-switch="${cat.id}" ${cat.send ? "checked" : ""} aria-label="${esc(tr("col_kobo"))}: ${esc(cat.name)}"><span></span></label>
    </div>`;
  });
  if (editing && editing.id === "new") rows.push(editRow(""));
  $("cats").innerHTML = rows.join("");
  $("cats-empty").hidden = cats.length > 0 || !!editing;
  $("cats-empty").textContent = tr("cats_empty");
  const input = $("cats").querySelector("input[data-edit]");
  if (input && document.activeElement !== input) {
    input.focus();
    input.select();
  }
}

function editRow(value) {
  return `<div class="cat-edit"><input data-edit value="${esc(value)}" placeholder="${esc(tr("cat_name"))}" maxlength="40"></div>`;
}

/* ---------------------------------------------------------------- grid */

function inCurrent(book) {
  if (current.kind === "cat") return book.cats.includes(current.id);
  return current.id === "all" || view(book) === current.id;
}

function renderGrid() {
  const q = fold(query);
  shown = books.filter((b) => inCurrent(b) && (!q || fold(b.title + " " + b.authors.join(" ")).includes(q)));
  const title = current.kind === "cat" ? (cats.find((c) => c.id === current.id) || {}).name : tr("v_" + current.id);
  $("view-title").innerHTML = `${esc(title)}<span class="n">${fmt(shown.length)}</span>`;
  const catName = Object.fromEntries(cats.map((c) => [c.id, c.name]));
  $("grid").className = "grid" + (selected.size ? " selecting" : "");
  $("grid").innerHTML = shown.map((b) => {
    const v = view(b);
    const act = action(b);
    const tip = b.blocked_by.length ? tr("blocked", { names: b.blocked_by.join(", ") }) : b.delivered ? tr("sent_on", { when: when(b.delivered) }) : "";
    const tags = b.cats.map((id) => catName[id]).filter(Boolean).join(" · ");
    return `<article class="book ${v === "excluded" || v === "duplicate" ? "dim" : ""} ${selected.has(b.id) ? "selected" : ""}" data-id="${esc(b.id)}">
      <div class="cover">
        <label class="pick"><input type="checkbox" data-pick ${selected.has(b.id) ? "checked" : ""} aria-label="${esc(b.title)}"><span></span></label>
        <img loading="lazy" alt="" src="/api/cover/${encodeURIComponent(b.id)}?t=${encodeURIComponent(token)}">
        <span class="initials">${esc(b.title || "?")}</span>
      </div>
      <h3 title="${esc(b.title)}">${esc(b.title)}</h3>
      <div class="author">${esc(b.authors.join(", "))}</div>
      ${tags ? `<div class="tags" title="${esc(tags)}">${esc(tags)}</div>` : ""}
      <div class="foot"><span class="badge ${v}" ${tip ? `title="${esc(tip)}"` : ""}>${esc(tr("b_" + v))}</span>${act
        ? `<button class="action" data-action="${act[0]}" ${snap && snap.running ? "disabled" : ""}>${esc(act[1])}</button>` : ""}</div>
    </article>`;
  }).join("");
  $("empty").hidden = shown.length > 0;
  $("empty").textContent = tr("empty");
  renderSelbar();
}

function renderSelbar() {
  const bar = $("selbar");
  if (!selected.size) {
    bar.hidden = true;
    return;
  }
  const options = cats.map((c) => `<option value="${c.id}">${esc(c.name)}</option>`).join("");
  const picked = books.filter((b) => selected.has(b.id));
  const sendable = picked.some((b) => b.can_send && !b.blocked_by.length && view(b) !== "queued");
  bar.innerHTML = `<span class="count">${esc(selected.size === 1 ? tr("selected_1") : tr("selected_n", { n: fmt(selected.size) }))}</span>
    <select data-put><option value="">${esc(tr("put_in"))}</option>${options}<option value="__new">${esc(tr("new_with"))}</option></select>
    ${current.kind === "cat" ? `<button data-sel="remove">${esc(tr("remove_from"))}</button>` : ""}
    <button data-sel="exclude">${esc(tr("sel_exclude"))}</button>
    ${sendable ? `<button data-sel="send">${esc(tr("sel_send"))}</button>` : ""}
    <button class="close" data-sel="clear" title="${esc(tr("clear"))}">×</button>`;
  bar.hidden = false;
}

function renderModal() {
  const el = $("modal");
  if (!snap.renew) {
    el.hidden = true;
    el.innerHTML = "";
    return;
  }
  if (!el.hidden) return;
  el.innerHTML = `<div class="dialog" role="dialog" aria-modal="true"><h2>${esc(tr("renew_title"))}</h2><p>${esc(tr("renew_body"))}</p>
    <div class="row"><button class="btn ghost" data-renew="no">${esc(tr("renew_no"))}</button><button class="btn" data-renew="ok">${esc(tr("renew_ok"))}</button></div></div>`;
  el.hidden = false;
}

function renderAll() {
  document.documentElement.lang = lang;
  for (const b of document.querySelectorAll("[data-lang]")) b.setAttribute("aria-pressed", String(b.dataset.lang === lang));
  $("search").placeholder = tr("search");
  $("problem").hidden = !problem;
  $("problem").textContent = problem || "";
  renderKobo();
  renderHero();
  renderModal();
  $("library").hidden = books.length === 0;
}

async function refresh() {
  await loadLibrary();
  heroKey = "";
  renderSide();
  renderGrid();
  renderAll();
}

/* ---------------------------------------------------------------- polling */

async function poll() {
  let wait = 2500;
  try {
    snap = await api("/api/state");
    failures = 0;
    const languageChanged = lang !== snap.lang;
    lang = snap.lang;
    if (snap.version !== version || languageChanged) {
      await loadLibrary();
      version = snap.version;
      if (!editing) renderSide();
      renderGrid();
    }
    renderAll();
    document.querySelector(".offline")?.remove();
    if (snap.running || snap.authorizing || snap.renew) wait = 600;
  } catch (err) {
    failures += 1;
    if (failures >= 3 && !document.querySelector(".offline")) {
      const toast = document.createElement("div");
      toast.className = "offline";
      toast.textContent = tr("offline");
      document.body.appendChild(toast);
    }
  }
  setTimeout(poll, wait);
}

/* ---------------------------------------------------------------- actions */

async function categoryOp(body) {
  try {
    const result = await api("/api/category", body);
    return result;
  } finally {
    await refresh();
  }
}

async function saveEdit(input) {
  const name = input.value.trim();
  const edit = editing;
  editing = null;
  if (!name) return refresh();
  if (edit.id === "new") {
    const result = await categoryOp({ op: "create", name, ids: edit.ids || [] });
    if (edit.ids && edit.ids.length) {
      selected.clear();
      current = { kind: "cat", id: result.id };
      await refresh();
    }
  } else {
    await categoryOp({ op: "rename", id: edit.id, name });
  }
}

async function onClick(event) {
  const el = event.target.closest("button, input[data-pick]");
  if (!el) return;
  const d = el.dataset;

  if (d.lang) {
    if (d.lang !== lang) {
      await api("/api/settings", { language: d.lang });
      lang = d.lang;
      await refresh();
    }
    return;
  }
  if (d.pick !== undefined) {
    const id = el.closest(".book").dataset.id;
    const index = shown.findIndex((b) => b.id === id);
    const anchor = shown.findIndex((b) => b.id === anchorId);
    if (event.shiftKey && anchor >= 0) {
      const [from, to] = [Math.min(anchor, index), Math.max(anchor, index)];
      for (let i = from; i <= to; i++) selected.add(shown[i].id);
    } else if (el.checked) {
      selected.add(id);
    } else {
      selected.delete(id);
    }
    anchorId = id;
    renderGrid();
    $("grid").querySelector(`.book[data-id="${CSS.escape(id)}"] input[data-pick]`)?.focus();
    return;
  }
  if (d.view) {
    current = { kind: "view", id: d.view };
    renderSide();
    renderGrid();
    return;
  }
  if (d.cat) {
    current = { kind: "cat", id: d.cat };
    renderSide();
    renderGrid();
    return;
  }
  if (el.id === "new-cat") {
    editing = { id: "new", ids: [] };
    confirming = null;
    renderSide();
    return;
  }
  if (d.rename) {
    editing = { id: d.rename };
    confirming = null;
    renderSide();
    return;
  }
  if (d.delete) {
    confirming = d.delete;
    editing = null;
    renderSide();
    return;
  }
  if (d.confirmDelete) {
    confirming = null;
    await categoryOp({ op: "delete", id: d.confirmDelete });
    return;
  }
  if (d.cancel !== undefined) {
    confirming = null;
    renderSide();
    return;
  }
  if (d.renew) {
    await api("/api/renew", { ok: d.renew === "ok" });
    $("modal").hidden = true;
    return;
  }
  if (d.sel) {
    const ids = [...selected];
    if (d.sel === "clear") {
      selected.clear();
      renderGrid();
      return;
    }
    if (d.sel === "remove") await categoryOp({ op: "remove", id: current.id, ids });
    if (d.sel === "exclude" || d.sel === "send") {
      await api("/api/book", { ids, action: d.sel });
      await refresh();
    }
    selected.clear();
    renderGrid();
    return;
  }
  if (d.do) {
    el.disabled = true;
    if (d.do === "authorize") await api("/api/authorize", {});
    if (d.do === "sync") await api("/api/sync", {});
    if (d.do === "start-new") await api("/api/sync", { start: "new" });
    if (d.do === "start-all") await api("/api/sync", { start: "all" });
    heroKey = "";
    return;
  }
  if (d.action) {
    el.disabled = true;
    await api("/api/book", { id: el.closest(".book").dataset.id, action: d.action });
    await refresh();
  }
}

async function onChange(event) {
  const el = event.target;
  if (el.dataset.switch) {
    await categoryOp({ op: "switch", id: el.dataset.switch, send: el.checked });
  }
  if (el.dataset.put !== undefined && el.value) {
    const ids = [...selected];
    if (el.value === "__new") {
      editing = { id: "new", ids };
      renderSide();
      return;
    }
    await categoryOp({ op: "add", id: el.value, ids });
    selected.clear();
    renderGrid();
  }
}

async function onKey(event) {
  const input = event.target.closest("input[data-edit]");
  if (input && event.key === "Enter") await saveEdit(input);
  if (input && event.key === "Escape") {
    editing = null;
    renderSide();
  }
  if (!input && event.key === "Escape" && selected.size) {
    selected.clear();
    renderGrid();
  }
}

document.addEventListener("click", (event) => guarded(onClick, event));
document.addEventListener("change", (event) => guarded(onChange, event));
document.addEventListener("keydown", (event) => guarded(onKey, event));

document.addEventListener("focusout", (event) => {
  const input = event.target.closest && event.target.closest("input[data-edit]");
  if (input && editing) setTimeout(() => { if (editing && document.activeElement !== input) guarded(saveEdit, input); }, 150);
});

document.addEventListener("error", (event) => {
  if (event.target.tagName === "IMG" && event.target.closest(".cover")) event.target.closest(".cover").classList.add("nocover");
}, true);

$("search").addEventListener("input", (event) => {
  query = event.target.value.trim();
  renderGrid();
});

poll();
