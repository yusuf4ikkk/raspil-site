/* ==========================================================================
   Калькулятор раскроя и ИИ-консультант
   ========================================================================== */
(function () {
  "use strict";

  const root = document.querySelector("[data-assistant]");
  if (!root) return;

  const T = (() => {
    try { return JSON.parse(document.getElementById("assistant-i18n").textContent); } catch (e) { return {}; }
  })();
  const LANG = root.dataset.lang || "ru";
  const isDrawer = root.classList.contains("asst--drawer");
  const STORE_CHAT = "raspil-chat-v1";
  const STORE_ORDER = "raspil-calc-order";
  const COLORS = ["#E8B98A", "#9DC3B5", "#C9B6E4", "#F1D27A", "#A9C4E8", "#E7A3A0", "#B9D38E", "#D9C3A5"];

  const $ = (sel, el = root) => el.querySelector(sel);
  const $$ = (sel, el = root) => Array.from(el.querySelectorAll(sel));
  const fmt = (n, digits = 0) => Number(n).toLocaleString(LANG === "ky" ? "ru" : LANG, { maximumFractionDigits: digits });
  const plural = (n, forms) => {
    const rule = new Intl.PluralRules(LANG === "ky" ? "ru" : LANG).select(n);
    return forms[rule === "one" ? 0 : rule === "few" ? 1 : 2];
  };
  const csrf = () => (document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/) || [])[1] || "";
  const track = (goal) => { if (window.raspilTrack) window.raspilTrack(goal); };

  async function postJSON(url, body) {
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrf() },
      body: JSON.stringify(body),
      credentials: "same-origin",
    });
    let data = {};
    try { data = await res.json(); } catch (e) { /* пустой ответ */ }
    return { ok: res.ok, status: res.status, data };
  }

  /* ---------- Панель (открыть / закрыть / вкладки) ---------- */
  let lastFocus = null;
  function open(tab) {
    if (!isDrawer) {
      root.scrollIntoView({ behavior: "smooth", block: "start" });
      if (tab) switchTab(tab);
      return;
    }
    lastFocus = document.activeElement;
    root.hidden = false;
    document.body.classList.add("asst-open");
    requestAnimationFrame(() => root.classList.add("is-open"));
    if (tab) switchTab(tab);
    const target = currentTab() === "chat" ? $("[data-chat-input]") : $("[data-calc-list] input");
    setTimeout(() => target && target.focus({ preventScroll: true }), 260);
    track("assistant_open");
  }
  function close() {
    if (!isDrawer || root.hidden) return;
    root.classList.remove("is-open");
    document.body.classList.remove("asst-open");
    setTimeout(() => { root.hidden = true; }, 280);
    if (lastFocus) lastFocus.focus({ preventScroll: true });
  }
  function currentTab() {
    const active = $(".asst__tab[aria-selected='true']");
    return active ? active.dataset.tab : "calc";
  }
  function switchTab(name) {
    if (!$(`[data-pane="${name}"]`)) name = "calc";
    $$(".asst__tab").forEach((t) => t.setAttribute("aria-selected", String(t.dataset.tab === name)));
    $$("[data-pane]").forEach((p) => { p.hidden = p.dataset.pane !== name; });
    if (name === "chat") scrollChat();
  }

  document.addEventListener("click", (e) => {
    const opener = e.target.closest("[data-asst-open]");
    if (opener) { e.preventDefault(); open(opener.dataset.asstOpen || null); return; }
    if (e.target.closest("[data-asst-close]")) close();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && root.classList.contains("is-open")) close();
    if (e.key === "Tab" && root.classList.contains("is-open")) {
      const items = $$("button, [href], input, select, textarea").filter((el) => !el.disabled && el.offsetParent !== null);
      if (!items.length) return;
      const first = items[0], last = items[items.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    }
  });
  $$(".asst__tab").forEach((t) => t.addEventListener("click", () => switchTab(t.dataset.tab)));
  if (location.hash === "#raschet") open("calc");

  /* ---------- Калькулятор ---------- */
  const form = $("[data-calc-form]");
  const list = $("[data-calc-list]");
  const rowTpl = $("template[data-calc-row]");
  const resultBox = $("[data-calc-result]");
  const errorBox = $("[data-calc-error]");
  const formatSel = $("[data-calc-format]");
  const customBox = $("[data-calc-custom]");
  let lastResult = null;

  function addRow(values = {}) {
    const node = rowTpl.content.firstElementChild.cloneNode(true);
    if (values.length) node.querySelector("[data-f=length]").value = values.length;
    if (values.width) node.querySelector("[data-f=width]").value = values.width;
    if (values.qty) node.querySelector("[data-f=qty]").value = values.qty;
    if (values.grain) node.querySelector("[data-f=grain]").checked = true;
    list.appendChild(node);
    return node;
  }
  function rows() { return $$(".calc__part", list); }
  function readParts() {
    return rows().map((row) => ({
      length: parseInt(row.querySelector("[data-f=length]").value, 10),
      width: parseInt(row.querySelector("[data-f=width]").value, 10),
      qty: parseInt(row.querySelector("[data-f=qty]").value, 10) || 1,
      grain: row.querySelector("[data-f=grain]").checked,
    })).filter((p) => p.length || p.width);
  }
  function clearRows() { list.innerHTML = ""; }

  addRow(); addRow();
  $("[data-calc-add]").addEventListener("click", () => addRow().querySelector("input").focus());
  list.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-calc-remove]");
    if (!btn) return;
    btn.closest(".calc__part").remove();
    if (!rows().length) addRow();
  });
  // Enter в последнем поле добавляет новую строку — быстрый ввод с клавиатуры.
  list.addEventListener("keydown", (e) => {
    if (e.key !== "Enter") return;
    const row = e.target.closest(".calc__part");
    if (!row) return;
    e.preventDefault();
    const inputs = $$("input[type=number]", row);
    const i = inputs.indexOf(e.target);
    if (i >= 0 && i < inputs.length - 1) inputs[i + 1].focus();
    else if (row === rows().at(-1)) addRow().querySelector("input").focus();
    else form.requestSubmit();
  });

  formatSel.addEventListener("change", () => {
    customBox.hidden = formatSel.value !== "custom";
    if (!customBox.hidden) $("[data-calc-sheet-l]").focus();
  });

  // «Вставить списком»: 720 x 560 - 4 / 720х560 4 / 764*100*12
  const pasteToggle = $("[data-calc-paste-toggle]");
  const pasteBox = $("[data-calc-paste]");
  pasteToggle.addEventListener("click", () => {
    pasteBox.hidden = !pasteBox.hidden;
    pasteToggle.setAttribute("aria-expanded", String(!pasteBox.hidden));
    if (!pasteBox.hidden) pasteBox.querySelector("textarea").focus();
  });
  function parseList(text) {
    const out = [];
    text.split(/\n+/).forEach((line) => {
      const nums = (line.replace(/(\d),(\d)/g, "$1.$2").match(/\d+(?:\.\d+)?/g) || []).map(Number);
      if (nums.length < 2) return;
      const [a, b, c] = nums;
      out.push({ length: Math.round(a), width: Math.round(b), qty: c ? Math.max(1, Math.round(c)) : 1 });
    });
    return out;
  }
  $("[data-calc-paste-apply]").addEventListener("click", () => {
    const area = pasteBox.querySelector("textarea");
    const parsed = parseList(area.value);
    if (!parsed.length) { showError(T.pasteNone); return; }
    rows().filter((r) => !$$("input[type=number]", r).slice(0, 2).some((i) => i.value)).forEach((r) => r.remove());
    parsed.forEach((p) => addRow(p));
    area.value = "";
    pasteBox.hidden = true;
    pasteToggle.setAttribute("aria-expanded", "false");
    showError("");
  });

  function showError(text) {
    errorBox.textContent = text || "";
    errorBox.hidden = !text;
  }

  function sheetSize() {
    if (formatSel.value === "custom") {
      return [parseInt($("[data-calc-sheet-l]").value, 10), parseInt($("[data-calc-sheet-w]").value, 10)];
    }
    return formatSel.value.split("x").map(Number);
  }

  /* Тот же алгоритм, что в assistant/cutting.py — для статической версии сайта без сервера. */
  function localCalc(rawParts, sheetL, sheetW) {
    const kerf = parseInt(root.dataset.kerf || "4", 10), trim = parseInt(root.dataset.trim || "10", 10);
    if (sheetW > sheetL) [sheetL, sheetW] = [sheetW, sheetL];
    const parts = rawParts.map((r, index) => {
      let length = r.length, width = r.width;
      if (width > length) [length, width] = [width, length];
      return { index, length, width, qty: r.qty, canRotate: r.can_rotate !== false };
    });
    const usableL = sheetL - 2 * trim, usableW = sheetW - 2 * trim;
    const unfit = [], queue = [];
    parts.forEach((p) => {
      const fits = (p.length <= usableL && p.width <= usableW) || (p.canRotate && p.length <= usableW && p.width <= usableL);
      if (!fits) { unfit.push({ index: p.index, length: p.length, width: p.width, qty: p.qty }); return; }
      for (let i = 0; i < p.qty; i++) queue.push(p);
    });
    queue.sort((a, b) => (b.length * b.width - a.length * a.width) || (b.length - a.length));
    const cmp = (a, b) => (a[0] - b[0]) || (a[1] - b[1]);
    const place = (sheet, w, h, allowRotate) => {
      let best = null;
      sheet.free.forEach((r, i) => {
        (allowRotate && w !== h ? [false, true] : [false]).forEach((rotated) => {
          const pw = rotated ? h : w, ph = rotated ? w : h;
          if (pw <= r.w && ph <= r.h) {
            const score = [Math.min(r.w - pw, r.h - ph), Math.max(r.w - pw, r.h - ph)];
            if (!best || cmp(score, best[0]) < 0) best = [score, i, rotated];
          }
        });
      });
      return best;
    };
    const split = (sheet, i, pw, ph) => {
      const r = sheet.free.splice(i, 1)[0];
      const rightW = r.w - pw, topH = r.h - ph;
      if (rightW < topH) {
        if (topH > 0) { sheet.free.push({ x: r.x, y: r.y + ph, w: r.w, h: topH }); sheet.cut += r.w; }
        if (rightW > 0) { sheet.free.push({ x: r.x + pw, y: r.y, w: rightW, h: ph }); sheet.cut += ph; }
      } else {
        if (rightW > 0) { sheet.free.push({ x: r.x + pw, y: r.y, w: rightW, h: r.h }); sheet.cut += r.h; }
        if (topH > 0) { sheet.free.push({ x: r.x, y: r.y + ph, w: pw, h: topH }); sheet.cut += pw; }
      }
      return [r.x, r.y];
    };
    const sheets = [];
    queue.forEach((p) => {
      const w = p.length + kerf, h = p.width + kerf;
      let choice = null;
      sheets.forEach((sheet) => {
        const f = place(sheet, w, h, p.canRotate);
        if (f && (!choice || cmp(f[0], choice[0]) < 0)) choice = [f[0], sheet, f[1], f[2]];
      });
      if (!choice) {
        const sheet = { free: [{ x: 0, y: 0, w: usableL + kerf, h: usableW + kerf }], placed: [], cut: 0 };
        sheets.push(sheet);
        const f = place(sheet, w, h, p.canRotate);
        choice = [f[0], sheet, f[1], f[2]];
      }
      const [, sheet, i, rotated] = choice;
      const pw = rotated ? h : w, ph = rotated ? w : h;
      const [x, y] = split(sheet, i, pw, ph);
      sheet.placed.push({ x: x + trim, y: y + trim, w: pw - kerf, h: ph - kerf, part: p.index, rotated });
    });
    const unfitIdx = new Set(unfit.map((u) => u.index));
    const partsArea = parts.filter((p) => !unfitIdx.has(p.index)).reduce((s, p) => s + p.length * p.width * p.qty, 0);
    const sheetArea = sheetL * sheetW, n = sheets.length;
    const cut = sheets.reduce((s, sh) => s + sh.cut, 0) + n * (trim ? 2 * sheetL + 2 * sheetW : 0);
    return {
      sheet: { length: sheetL, width: sheetW, kerf, trim },
      sheets_needed: n,
      parts_total: sheets.reduce((s, sh) => s + sh.placed.length, 0),
      utilization_percent: n ? Math.round(1000 * partsArea / (sheetArea * n)) / 10 : 0,
      cut_length_m: Math.round(cut / 100) / 10,
      unfit_parts: unfit,
      parts: parts.map((p) => ({ index: p.index, length: p.length, width: p.width, qty: p.qty })),
      layout: sheets.slice(0, 40).map((sh) => ({ parts: sh.placed })),
    };
  }

  async function runCalc(parts, sheet) {
    if (!root.dataset.calcUrl) {
      return localCalc(parts.map((p) => ({ length: p.length, width: p.width, qty: p.qty, can_rotate: !p.grain })), sheet[0], sheet[1]);
    }
    const { ok, data } = await postJSON(root.dataset.calcUrl, {
      lang: LANG,
      sheet_length: sheet[0], sheet_width: sheet[1],
      parts: parts.map((p) => ({ length: p.length, width: p.width, qty: p.qty, can_rotate: !p.grain })),
    });
    if (!ok) throw new Error([data.error, data.detail].filter(Boolean).join(" ") || T.calcFailed);
    return data;
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const parts = readParts();
    if (!parts.length) { showError(T.needParts); return; }
    if (parts.some((p) => !(p.length >= 20 && p.length <= 6000 && p.width >= 20 && p.width <= 6000 && p.qty >= 1 && p.qty <= 1000))) {
      showError(T.badSize); return;
    }
    const sheet = sheetSize();
    if (!(sheet[0] >= 300 && sheet[1] >= 300)) { showError(T.badSize); return; }
    showError("");
    const btn = form.querySelector("[type=submit]");
    btn.classList.add("is-loading");
    try {
      const data = await runCalc(parts, sheet);
      data.inputParts = parts;
      lastResult = data;
      renderResult(data);
      track("calculator");
    } catch (err) {
      showError(err.message === "Failed to fetch" ? T.noConnection : err.message);
    } finally {
      btn.classList.remove("is-loading");
    }
  });

  /* ---------- Отрисовка результата ---------- */
  function svgEl(tag, attrs) {
    const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
    Object.entries(attrs).forEach(([k, v]) => el.setAttribute(k, v));
    return el;
  }

  function sheetSVG(data, sheet, n) {
    const L = data.sheet.length, W = data.sheet.width;
    // u — «пиксель» схемы: лист рисуется так, будто его ширина 280 единиц.
    const u = L / 280;
    const pad = 24 * u;
    const svg = svgEl("svg", { viewBox: `${-pad} ${-pad} ${L + pad + 6 * u} ${W + pad + 6 * u}`, class: "sheet-map", role: "img" });
    svg.setAttribute("aria-label", `${T.sheet} ${n}: ${L} × ${W} ${T.mm}`);
    const defs = svgEl("defs", {});
    const pat = svgEl("pattern", { id: `hatch-${n}-${Math.random().toString(36).slice(2, 7)}`, width: 6 * u, height: 6 * u, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" });
    pat.appendChild(svgEl("line", { x1: 0, y1: 0, x2: 0, y2: 6 * u, stroke: "currentColor", "stroke-width": u, "stroke-opacity": ".18" }));
    defs.appendChild(pat);
    svg.appendChild(defs);
    // Лист: свободная часть заштрихована — это отход или деловой остаток.
    svg.appendChild(svgEl("rect", { x: 0, y: 0, width: L, height: W, fill: `url(#${pat.id})`, stroke: "currentColor", "stroke-width": 1.4 * u }));
    const fs = 10 * u;
    sheet.parts.forEach((p) => {
      const g = svgEl("g", {});
      g.appendChild(svgEl("rect", { x: p.x, y: p.y, width: p.w, height: p.h, fill: COLORS[p.part % COLORS.length], stroke: "#15171A", "stroke-width": 0.7 * u }));
      const realL = p.rotated ? p.h : p.w, realW = p.rotated ? p.w : p.h;
      const label = `${Math.max(realL, realW)}×${Math.min(realL, realW)}`;
      const horizontal = p.w >= p.h;
      const long = horizontal ? p.w : p.h, short = horizontal ? p.h : p.w;
      if (long > label.length * fs * 0.62 + 4 * u && short > fs * 1.5) {
        const cx = p.x + p.w / 2, cy = p.y + p.h / 2;
        const t = svgEl("text", { x: cx, y: cy, "font-size": fs, "text-anchor": "middle", "dominant-baseline": "central", class: "sheet-map__label" });
        if (!horizontal) t.setAttribute("transform", `rotate(-90 ${cx} ${cy})`);
        t.textContent = label;
        g.appendChild(t);
      }
      const title = svgEl("title", {});
      title.textContent = `${realL} × ${realW} ${T.mm}`;
      g.appendChild(title);
      svg.appendChild(g);
    });
    // Размерные линии: длина сверху, ширина слева
    const off = 10 * u, tick = 4 * u, dfs = 10 * u;
    const dim = (x1, y1, x2, y2, label, vertical) => {
      const g = svgEl("g", { class: "sheet-map__dim", "stroke-width": 0.8 * u });
      g.appendChild(svgEl("line", { x1, y1, x2, y2 }));
      if (vertical) {
        g.appendChild(svgEl("line", { x1: x1 - tick, y1, x2: x1 + tick, y2: y1 }));
        g.appendChild(svgEl("line", { x1: x2 - tick, y1: y2, x2: x2 + tick, y2 }));
      } else {
        g.appendChild(svgEl("line", { x1, y1: y1 - tick, x2: x1, y2: y1 + tick }));
        g.appendChild(svgEl("line", { x1: x2, y1: y2 - tick, x2, y2: y2 + tick }));
      }
      const tx = vertical ? x1 - 3 * u : (x1 + x2) / 2;
      const ty = vertical ? (y1 + y2) / 2 : y1 - 3 * u;
      const t = svgEl("text", { x: tx, y: ty, "text-anchor": "middle", "font-size": dfs, stroke: "none" });
      if (vertical) t.setAttribute("transform", `rotate(-90 ${tx} ${ty})`);
      t.textContent = label;
      g.appendChild(t);
      svg.appendChild(g);
    };
    dim(0, -off, L, -off, `${L}`, false);
    dim(-off, 0, -off, W, `${W}`, true);
    return svg;
  }

  function statHTML(label, value, unit) {
    return `<div class="calc-stat"><dt>${label}</dt><dd>${value}${unit ? `<small>${unit}</small>` : ""}</dd></div>`;
  }

  function summaryText(data, title) {
    const lines = [title];
    (data.inputParts || data.parts).forEach((p) => {
      lines.push(`- ${p.length}×${p.width} ${T.mm} — ${p.qty} ${T.pcs}${p.grain ? ` (${T.grain})` : ""}`);
    });
    lines.push(`${T.format}: ${data.sheet.length}×${data.sheet.width}`);
    lines.push(`${T.sheetsNeeded}: ${data.sheets_needed} (${T.estimate})`);
    return lines.join("\n");
  }

  function renderMaps(data, container, limit) {
    const grid = document.createElement("div");
    grid.className = "sheet-maps";
    data.layout.slice(0, limit).forEach((sheet, i) => {
      const fig = document.createElement("figure");
      fig.className = "sheet-maps__item";
      fig.appendChild(sheetSVG(data, sheet, i + 1));
      const cap = document.createElement("figcaption");
      const area = sheet.parts.reduce((s, p) => s + p.w * p.h, 0);
      cap.innerHTML = `<span>${T.sheet} ${i + 1}</span><span>${sheet.parts.length} ${T.pcs} · ${fmt(100 * area / (data.sheet.length * data.sheet.width), 0)}%</span>`;
      fig.appendChild(cap);
      grid.appendChild(fig);
    });
    container.appendChild(grid);
    const extra = data.sheets_needed - Math.min(limit, data.layout.length);
    if (extra > 0) {
      const p = document.createElement("p");
      p.className = "calc-result__more";
      p.textContent = (T.moreSheets || "").replace("%(n)s", extra);
      container.appendChild(p);
    }
  }

  function renderResult(data) {
    const n = data.sheets_needed;
    resultBox.innerHTML = `
      <div class="calc-result__head">
        <p class="calc-result__big"><strong>${fmt(n)}</strong> <span>${plural(n, T.sheets)}</span></p>
        <p class="calc-result__fmt">${T.format} ${data.sheet.length} × ${data.sheet.width} ${T.mm}</p>
      </div>
      <dl class="calc-stats">
        ${statHTML(T.utilization, fmt(data.utilization_percent, 1), "%")}
        ${statHTML(T.parts, fmt(data.parts_total), T.pcs)}
        ${statHTML(T.cuts, fmt(data.cut_length_m, 1), T.m)}
      </dl>`;
    if (data.unfit_parts.length) {
      const warn = document.createElement("p");
      warn.className = "calc-result__warn";
      warn.textContent = `${T.unfit} ${data.unfit_parts.map((p) => `${p.length}×${p.width}`).join(", ")}`;
      resultBox.appendChild(warn);
    }
    renderMaps(data, resultBox, 12);
    const actions = document.createElement("div");
    actions.className = "calc-result__actions";
    const wa = root.dataset.wa;
    const waText = summaryText(data, T.waSummaryTitle);
    const waUrl = wa ? wa.replace(/([?&])text=[^&]*/, "").replace(/[?&]$/, "") + (wa.includes("?") ? "&" : "?") + "text=" + encodeURIComponent(waText) : "";
    actions.innerHTML = `
      ${root.dataset.orderUrl ? `<a class="btn btn--primary" href="${root.dataset.orderUrl}" data-calc-to-order>${T.toOrder}</a>` : ""}
      ${waUrl ? `<a class="btn btn--whatsapp" href="${waUrl}" target="_blank" rel="noopener" data-track="whatsapp">${T.toWhatsapp}</a>` : ""}
      ${$("[data-pane=chat]") ? `<button class="btn btn--ghost" type="button" data-calc-to-ai>${T.askAi}</button>` : ""}`;
    resultBox.appendChild(actions);
    resultBox.hidden = false;
    if (!root.classList.contains("asst--inline") || window.innerWidth < 1024) {
      resultBox.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }

  resultBox.addEventListener("click", (e) => {
    if (!lastResult) return;
    if (e.target.closest("[data-calc-to-order]")) {
      try {
        sessionStorage.setItem(STORE_ORDER, JSON.stringify({ comment: summaryText(lastResult, T.orderSummaryTitle), sheets: lastResult.sheets_needed }));
      } catch (err) { /* приватный режим */ }
      const orderBlock = document.getElementById("order");
      if (orderBlock && document.querySelector("[data-order-form]")) {
        e.preventDefault();
        close();
        fillOrder();
        orderBlock.scrollIntoView({ behavior: "smooth" });
      }
    }
    if (e.target.closest("[data-calc-to-ai]")) {
      switchTab("chat");
      const input = $("[data-chat-input]");
      input.value = summaryText(lastResult, T.aiAsk);
      autosize(input);
      input.focus();
    }
  });

  // Перенос расчёта в форму заявки (на этой или следующей странице).
  function fillOrder() {
    let saved = null;
    try { saved = JSON.parse(sessionStorage.getItem(STORE_ORDER) || "null"); } catch (e) { saved = null; }
    const orderForm = document.querySelector("[data-order-form]");
    if (!saved || !orderForm) return;
    const comment = orderForm.querySelector("[name=comment]");
    if (comment && !comment.value.trim()) comment.value = saved.comment;
    const qty = orderForm.querySelector("[name=quantity]");
    if (qty && !qty.value) qty.value = saved.sheets;
    const unit = orderForm.querySelector("[name=quantity_unit][value=sheets]");
    if (unit) unit.checked = true;
    try { sessionStorage.removeItem(STORE_ORDER); } catch (e) { /* ничего */ }
  }
  fillOrder();

  /* ---------- Консультант ---------- */
  const chatPane = $("[data-pane=chat]");
  if (!chatPane) return;
  const log = $("[data-chat-log]");
  const chatForm = $("[data-chat-form]");
  const input = $("[data-chat-input]");
  const chips = $("[data-chat-chips]");
  let history = [];
  let busy = false;

  function autosize(el) {
    el.style.height = "auto";
    el.style.height = Math.min(el.scrollHeight, 160) + "px";
  }
  function scrollChat() { log.scrollTop = log.scrollHeight; }

  // Безопасная разметка: экранируем всё, затем **жирный** и списки «- ».
  function richText(text) {
    const esc = text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    const blocks = esc.split(/\n{2,}/);
    return blocks.map((block) => {
      const lines = block.split("\n");
      if (lines.every((l) => /^\s*[-•*]\s+/.test(l))) {
        return "<ul>" + lines.map((l) => `<li>${l.replace(/^\s*[-•*]\s+/, "")}</li>`).join("") + "</ul>";
      }
      return `<p>${lines.join("<br>")}</p>`;
    }).join("").replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  }

  function addMessage(role, text, cutting) {
    const msg = document.createElement("div");
    msg.className = `msg msg--${role === "user" ? "user" : "bot"}`;
    msg.innerHTML = richText(text);
    if (cutting && cutting.layout && cutting.layout.length) {
      const box = document.createElement("div");
      box.className = "msg__calc";
      renderMaps(cutting, box, 2);
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn-text";
      btn.textContent = T.openCalc;
      btn.addEventListener("click", () => loadIntoCalc(cutting));
      box.appendChild(btn);
      msg.appendChild(box);
    }
    log.appendChild(msg);
    scrollChat();
    return msg;
  }

  function loadIntoCalc(cutting) {
    clearRows();
    cutting.parts.forEach((p) => addRow({ length: p.length, width: p.width, qty: p.qty }));
    const key = `${cutting.sheet.length}x${cutting.sheet.width}`;
    const opt = Array.from(formatSel.options).find((o) => o.value === key);
    if (opt) { formatSel.value = key; customBox.hidden = true; }
    else {
      formatSel.value = "custom"; customBox.hidden = false;
      $("[data-calc-sheet-l]").value = cutting.sheet.length;
      $("[data-calc-sheet-w]").value = cutting.sheet.width;
    }
    switchTab("calc");
    form.requestSubmit();
  }

  function save() {
    try { sessionStorage.setItem(STORE_CHAT, JSON.stringify(history.slice(-16))); } catch (e) { /* ничего */ }
  }
  try {
    history = JSON.parse(sessionStorage.getItem(STORE_CHAT) || "[]");
    if (!Array.isArray(history)) history = [];
  } catch (e) { history = []; }
  history.forEach((m) => addMessage(m.role, m.content));
  if (history.length) chips.hidden = true;

  async function send(text) {
    text = text.trim();
    if (!text || busy) return;
    busy = true;
    chips.hidden = true;
    history.push({ role: "user", content: text });
    addMessage("user", text);
    input.value = "";
    autosize(input);
    const typing = document.createElement("div");
    typing.className = "msg msg--bot msg--typing";
    typing.innerHTML = `<span class="dots" aria-hidden="true"><i></i><i></i><i></i></span><span class="sr-only">${T.thinking}</span>`;
    log.appendChild(typing);
    scrollChat();
    chatForm.classList.add("is-busy");
    try {
      const { ok, data } = await postJSON(root.dataset.chatUrl, { lang: LANG, messages: history });
      typing.remove();
      if (ok && data.reply) {
        history.push({ role: "assistant", content: data.reply });
        addMessage("assistant", data.reply, data.cutting);
        track("assistant_message");
      } else {
        history.pop();
        const msg = addMessage("assistant", data.error || T.calcFailed);
        msg.classList.add("msg--error");
        if (root.dataset.wa) {
          const a = document.createElement("a");
          a.className = "btn btn--whatsapp btn--sm";
          a.href = root.dataset.wa; a.target = "_blank"; a.rel = "noopener";
          a.textContent = T.waFallback;
          a.dataset.track = "whatsapp";
          msg.appendChild(a);
        }
      }
    } catch (err) {
      typing.remove();
      history.pop();
      addMessage("assistant", T.noConnection).classList.add("msg--error");
    } finally {
      busy = false;
      chatForm.classList.remove("is-busy");
      save();
    }
  }

  chatForm.addEventListener("submit", (e) => { e.preventDefault(); send(input.value); });
  input.addEventListener("input", () => autosize(input));
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); send(input.value); }
  });
  chips.addEventListener("click", (e) => {
    const chip = e.target.closest("[data-chat-suggest]");
    if (chip) send(chip.textContent);
  });
})();
