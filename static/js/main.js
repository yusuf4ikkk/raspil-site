/* Мастерская распила — интерактивность сайта (без зависимостей) */
(function () {
  "use strict";

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const body = document.body;

  /* Переведённые строки приходят из шаблона (тег js_messages) */
  let T = {};
  try { T = JSON.parse(document.getElementById("i18n-messages").textContent); } catch (_) { /* нет строк */ }
  const t = (key, fallback) => T[key] || fallback;

  /* ---------- Аналитика: цели whatsapp, phone, order ---------- */
  function track(goal) {
    try {
      if (window.ym && window.RASPIL_YM) window.ym(window.RASPIL_YM, "reachGoal", goal);
      if (window.gtag) window.gtag("event", goal);
    } catch (_) { /* счётчик не загрузился */ }
  }
  window.raspilTrack = track;

  document.addEventListener("click", (e) => {
    const el = e.target.closest("[data-track]");
    if (el) track(el.dataset.track);
  });

  /* ---------- Hero: плавное появление ---------- */
  function initHero() {
    requestAnimationFrame(() => requestAnimationFrame(() => document.documentElement.classList.add("is-loaded")));
  }

  function escapeHtml(s) {
    return s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  /* ---------- Шапка: фон при прокрутке, скрытие при движении вниз ---------- */
  function initHeader() {
    const header = $("[data-header]");
    const quick = $("[data-quick-contact]");
    if (!header) return;
    let lastY = window.scrollY;
    let ticking = false;
    const update = () => {
      const y = window.scrollY;
      header.classList.toggle("is-scrolled", y > 20);
      const goingDown = y > lastY && y > 400;
      header.classList.toggle("is-hidden", goingDown && !body.classList.contains("menu-open"));
      if (quick) quick.classList.toggle("is-visible", y > 500 || !body.classList.contains("page-home"));
      lastY = y;
      ticking = false;
    };
    window.addEventListener("scroll", () => {
      if (!ticking) { requestAnimationFrame(update); ticking = true; }
    }, { passive: true });
    update();
  }

  /* ---------- Мобильное меню ---------- */
  function initMenu() {
    const toggle = $("[data-menu-toggle]");
    const menu = $("[data-menu]");
    if (!toggle || !menu) return;
    const setOpen = (open) => {
      body.classList.toggle("menu-open", open);
      toggle.setAttribute("aria-expanded", String(open));
      toggle.setAttribute("aria-label", open ? t("menuClose", "Закрыть меню") : t("menuOpen", "Открыть меню"));
      menu.setAttribute("aria-hidden", String(!open));
      if (open) $("[data-header]").classList.remove("is-hidden");
    };
    toggle.addEventListener("click", () => setOpen(!body.classList.contains("menu-open")));
    $$("[data-menu-link]", menu).forEach((a) => a.addEventListener("click", () => setOpen(false)));
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") setOpen(false); });
    window.addEventListener("resize", () => { if (window.innerWidth > 1180) setOpen(false); });
  }

  /* ---------- Плавная прокрутка к якорям на текущей странице ---------- */
  function initSmoothScroll() {
    document.addEventListener("click", (e) => {
      const link = e.target.closest("a[href*='#']");
      if (!link || e.defaultPrevented || e.metaKey || e.ctrlKey) return;
      const url = new URL(link.href, location.href);
      if (url.pathname !== location.pathname || !url.hash || url.hash === "#") return;
      const target = document.getElementById(decodeURIComponent(url.hash.slice(1)));
      if (!target) return;
      e.preventDefault();
      target.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "start" });
      history.pushState(null, "", url.hash);
    });
  }

  /* ---------- Подсветка активного пункта меню ---------- */
  function initActiveNav() {
    const links = $$(".nav a[href*='#']").filter((a) => new URL(a.href).pathname === location.pathname);
    const pairs = links
      .map((a) => [document.getElementById(new URL(a.href).hash.slice(1)), a])
      .filter(([sec]) => sec);
    if (!pairs.length) return;
    let ticking = false;
    const update = () => {
      const line = window.innerHeight * 0.45;
      let current = null;
      pairs.forEach(([sec, a]) => {
        const r = sec.getBoundingClientRect();
        if (r.top <= line && r.bottom > line) current = a;
      });
      links.forEach((l) => l.classList.toggle("is-active", l === current));
      ticking = false;
    };
    window.addEventListener("scroll", () => { if (!ticking) { requestAnimationFrame(update); ticking = true; } }, { passive: true });
    update();
  }

  /* ---------- Появление блоков при прокрутке ---------- */
  function initReveal() {
    const items = $$(".reveal");
    if (!("IntersectionObserver" in window) || reduceMotion) {
      items.forEach((el) => el.classList.add("is-visible"));
      return;
    }
    const io = new IntersectionObserver((entries) => {
      entries.forEach((en) => {
        if (en.isIntersecting) {
          en.target.classList.add("is-visible");
          io.unobserve(en.target);
        }
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.08 });
    items.forEach((el) => io.observe(el));
  }

  /* ---------- FAQ: плавное открытие ---------- */
  function initFaq() {
    $$(".faq-item").forEach((item) => {
      const summary = $("summary", item);
      const panel = $(".faq-item__a", item);
      summary.addEventListener("click", (e) => {
        if (reduceMotion) return;
        e.preventDefault();
        if (item.open) {
          item.classList.add("is-closing");
          const done = () => { item.open = false; item.classList.remove("is-closing"); };
          onTransitionEnd(panel, done);
        } else {
          item.classList.add("is-opening");
          item.open = true;
          panel.getBoundingClientRect(); // reflow
          item.classList.remove("is-opening");
        }
      });
    });
  }

  function onTransitionEnd(el, cb) {
    let called = false;
    const fire = () => { if (!called) { called = true; cb(); } };
    el.addEventListener("transitionend", fire, { once: true });
    setTimeout(fire, 650);
  }

  /* ---------- Галерея: фильтр и лайтбокс ---------- */
  function initGalleryFilter() {
    const bar = $("[data-filters]");
    if (!bar) return;
    bar.addEventListener("click", (e) => {
      const btn = e.target.closest("[data-filter]");
      if (!btn) return;
      const f = btn.dataset.filter;
      $$("[data-filter]", bar).forEach((b) => {
        b.classList.toggle("is-active", b === btn);
        b.setAttribute("aria-pressed", String(b === btn));
      });
      $$("[data-lb-item]").forEach((it) => {
        it.classList.toggle("is-hidden", f !== "all" && it.dataset.category !== f);
        it.classList.add("is-visible");
      });
    });
  }

  function initLightbox() {
    const lb = $("[data-lightbox]");
    if (!lb) return;
    const img = $("[data-lb-img]", lb);
    const cap = $("[data-lb-caption]", lb);
    const count = $("[data-lb-count]", lb);
    let items = [];
    let index = 0;
    let lastFocus = null;

    const visibleItems = () => $$("[data-lb-item]").filter((i) => !i.classList.contains("is-hidden"));

    const show = (i) => {
      index = (i + items.length) % items.length;
      const it = items[index];
      img.classList.add("is-switching");
      const next = new Image();
      next.onload = next.onerror = () => {
        img.src = it.getAttribute("href");
        img.alt = $("img", it)?.alt || "";
        img.classList.remove("is-switching");
      };
      next.src = it.getAttribute("href");
      cap.textContent = it.dataset.caption || "";
      count.textContent = `${index + 1} / ${items.length}`;
      const multi = items.length > 1;
      $("[data-lb-prev]", lb).hidden = !multi;
      $("[data-lb-next]", lb).hidden = !multi;
    };

    const open = (item) => {
      items = visibleItems();
      lastFocus = document.activeElement;
      lb.hidden = false;
      body.classList.add("lb-open");
      requestAnimationFrame(() => lb.classList.add("is-open"));
      show(items.indexOf(item));
      $("[data-lb-close]", lb).focus();
    };

    const close = () => {
      lb.classList.remove("is-open");
      body.classList.remove("lb-open");
      setTimeout(() => { lb.hidden = true; img.src = ""; }, 300);
      if (lastFocus) lastFocus.focus();
    };

    document.addEventListener("click", (e) => {
      const item = e.target.closest("[data-lb-item]");
      if (!item) return;
      e.preventDefault();
      open(item);
    });
    $("[data-lb-close]", lb).addEventListener("click", close);
    $("[data-lb-prev]", lb).addEventListener("click", () => show(index - 1));
    $("[data-lb-next]", lb).addEventListener("click", () => show(index + 1));
    lb.addEventListener("click", (e) => { if (e.target === lb || e.target.classList.contains("lightbox__figure")) close(); });
    document.addEventListener("keydown", (e) => {
      if (lb.hidden) return;
      if (e.key === "Escape") close();
      if (e.key === "ArrowLeft") show(index - 1);
      if (e.key === "ArrowRight") show(index + 1);
      if (e.key === "Tab") { // удерживаем фокус внутри окна
        const f = $$("button:not([hidden])", lb);
        const first = f[0], last = f[f.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    });
    // Свайпы на телефоне
    let x0 = null;
    lb.addEventListener("touchstart", (e) => { x0 = e.touches[0].clientX; }, { passive: true });
    lb.addEventListener("touchend", (e) => {
      if (x0 === null) return;
      const dx = e.changedTouches[0].clientX - x0;
      if (Math.abs(dx) > 50) show(index + (dx < 0 ? 1 : -1));
      x0 = null;
    });
  }

  /* ---------- Форма заявки ---------- */
  function initOrderForms() {
    $$("[data-order-form]").forEach(setupForm);

    // Кнопки «Заказать услугу» — подставляем материал и услугу в форму
    document.addEventListener("click", (e) => {
      const btn = e.target.closest("[data-order-service]");
      if (!btn) return;
      const form = $("[data-order-form]");
      if (!form) return;
      e.preventDefault();
      preselect(form, btn.dataset.orderService);
      const section = form.closest("section") || form;
      section.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "start" });
      setTimeout(() => $("input[name=name]", form)?.focus({ preventScroll: true }), reduceMotion ? 0 : 700);
    });

    // Переход по ссылке вида /?service=slug#order
    const slug = new URLSearchParams(location.search).get("service");
    const form = $("[data-order-form]");
    if (slug && form) preselect(form, slug);
  }

  function preselect(form, slug) {
    const hidden = $("input[name=service]", form);
    if (hidden) hidden.value = slug || "";
    const select = $("select[name=material]", form);
    if (!select || !slug) return;
    // data-keys: {"ldsp": "1", "mdf": "2", "plit": "3"} — не зависит от языка сайта
    let keys = {};
    try { keys = JSON.parse(select.dataset.keys || "{}"); } catch (_) { /* пусто */ }
    for (const [key, value] of Object.entries(keys)) {
      if (slug.toLowerCase().includes(key)) {
        select.value = value;
        clearError(form, "material");
        break;
      }
    }
  }

  function setError(form, name, message) {
    const field = $(`[data-field="${name}"]`, form);
    const holder = $(`[data-error-for="${name}"]`, form);
    if (field) field.classList.add("has-error");
    if (holder) holder.textContent = message;
  }

  function clearError(form, name) {
    const field = $(`[data-field="${name}"]`, form);
    const holder = $(`[data-error-for="${name}"]`, form);
    if (field) field.classList.remove("has-error");
    if (holder) holder.textContent = "";
  }

  function validate(form) {
    const errors = {};
    const val = (n) => (form.elements[n]?.value || "").trim();
    const name = val("name");
    if (!name) errors.name = t("nameRequired", "Укажите, как к вам обращаться.");
    else if ((name.match(/\p{L}/gu) || []).length < 2) errors.name = t("nameLetters", "Имя должно содержать хотя бы две буквы.");
    const phone = val("phone");
    const digits = phone.replace(/\D/g, "");
    if (!phone) errors.phone = t("phoneRequired", "Укажите номер телефона для связи.");
    else if (!/^[+\d\s()\-.]+$/.test(phone) || digits.length < 9 || digits.length > 15)
      errors.phone = t("phoneInvalid", "Проверьте номер телефона: в нём должно быть от 9 до 15 цифр.");
    if (!val("material")) errors.material = t("materialRequired", "Выберите тип материала.");
    const qty = val("quantity");
    if (qty && (!/^\d+$/.test(qty) || +qty < 1 || +qty > 100000)) errors.quantity = t("qtyInvalid", "Укажите количество от 1 до 100 000.");
    if (!form.elements.consent?.checked) errors.consent = t("consentRequired", "Нужно согласие на обработку данных, чтобы мы могли связаться с вами.");
    const file = form.elements.attachment?.files?.[0];
    const maxMb = +(form.dataset.maxMb || 15);
    if (file && file.size > maxMb * 1024 * 1024) errors.attachment = t("fileTooBig", "Файл слишком большой. Максимальный размер — %(mb)s МБ.").replace("%(mb)s", maxMb);
    return errors;
  }

  function setupForm(form) {
    const alertBox = $("[data-form-alert]", form);
    const submit = $("[data-submit]", form);
    const wrap = form.parentElement;
    const success = $("[data-order-success]", wrap);
    // Чистим ошибку поля при вводе
    form.addEventListener("input", (e) => { if (e.target.name) clearError(form, e.target.name); });
    form.addEventListener("change", (e) => {
      if (e.target.name) clearError(form, e.target.name === "quantity_unit" ? "quantity" : e.target.name);
    });

    // Телефон: оставляем только допустимые символы
    const phone = form.elements.phone;
    if (phone) phone.addEventListener("input", () => {
      const cleaned = phone.value.replace(/[^\d+\s()\-.]/g, "");
      if (cleaned !== phone.value) phone.value = cleaned;
    });

    setupDropzone(form);

    form.addEventListener("submit", async (e) => {
      if (!window.fetch || !window.FormData) return; // обычная отправка
      e.preventDefault();
      ["name", "phone", "material", "quantity", "comment", "attachment", "consent"].forEach((n) => clearError(form, n));
      alertBox.hidden = true;

      const errors = validate(form);
      if (Object.keys(errors).length) {
        Object.entries(errors).forEach(([k, v]) => setError(form, k, v));
        focusFirstError(form);
        return;
      }

      submit.classList.add("is-loading");
      submit.disabled = true;
      try {
        const resp = await fetch(form.action, {
          method: "POST",
          body: new FormData(form),
          headers: { "X-Requested-With": "XMLHttpRequest", Accept: "application/json" },
          credentials: "same-origin",
        });
        let data = {};
        try { data = await resp.json(); } catch (_) { /* не JSON */ }

        if (resp.ok && data.ok) {
          track("order");
          const num = $("[data-order-number]", success);
          if (num) num.textContent = `${t("numberSign", "№")}${data.order_id}`;
          if (data.message) $("[data-success-text]", success).textContent = data.message;
          if (data.whatsapp_url) $("[data-success-whatsapp]", success).href = data.whatsapp_url;
          form.hidden = true;
          success.hidden = false;
          success.focus({ preventScroll: true });
          success.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "center" });
          form.reset();
          resetDropzone(form);
        } else {
          const errs = data.errors || {};
          Object.entries(errs).forEach(([k, v]) => {
            if (k === "__all__" || k === "website") return;
            setError(form, k === "quantity_unit" ? "quantity" : k, v[0]);
          });
          const general = (errs.__all__ && errs.__all__[0]) || data.message ||
            (resp.status === 403 ? t("sessionExpired", "Сессия устарела. Обновите страницу и отправьте заявку ещё раз.") :
              t("sendFailed", "Не удалось отправить заявку. Попробуйте ещё раз или напишите нам в WhatsApp."));
          alertBox.textContent = general;
          alertBox.hidden = false;
          focusFirstError(form);
        }
      } catch (_) {
        alertBox.textContent = t("noConnection", "Нет связи с сервером. Проверьте интернет или напишите нам в WhatsApp.");
        alertBox.hidden = false;
      } finally {
        submit.classList.remove("is-loading");
        submit.disabled = false;
      }
    });

    const again = $("[data-order-again]", wrap);
    if (again) again.addEventListener("click", () => {
      success.hidden = true;
      form.hidden = false;
      $("input[name=name]", form)?.focus();
    });
  }

  function focusFirstError(form) {
    const first = $(".has-error input:not([type=hidden]), .has-error select, .has-error textarea", form);
    if (first) {
      first.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "center" });
      first.focus({ preventScroll: true });
    } else {
      $("[data-form-alert]", form)?.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }

  /* ---------- Загрузка файла (drag & drop) ---------- */
  function setupDropzone(form) {
    const zone = $("[data-dropzone]", form);
    if (!zone) return;
    const input = $("input[type=file]", zone);
    const text = $("[data-dropzone-text]", zone);
    const clear = $("[data-dropzone-clear]", zone);
    zone.dataset.initial = text.innerHTML;

    const render = () => {
      const f = input.files && input.files[0];
      if (f) {
        const size = f.size > 1048576 ? (f.size / 1048576).toFixed(1) + " " + t("mb", "МБ") : Math.max(1, Math.round(f.size / 1024)) + " " + t("kb", "КБ");
        text.innerHTML = `<strong>${escapeHtml(f.name)}</strong><small>${size} · ${escapeHtml(t("replaceFile", "нажмите, чтобы заменить"))}</small>`;
        zone.classList.add("has-file");
        clear.hidden = false;
      } else {
        text.innerHTML = zone.dataset.initial;
        zone.classList.remove("has-file");
        clear.hidden = true;
      }
    };
    input.addEventListener("change", render);
    clear.addEventListener("click", (e) => {
      e.preventDefault();
      e.stopPropagation();
      input.value = "";
      render();
      clearError(form, "attachment");
    });
    ["dragenter", "dragover"].forEach((ev) => zone.addEventListener(ev, (e) => { e.preventDefault(); zone.classList.add("is-dragover"); }));
    ["dragleave", "drop"].forEach((ev) => zone.addEventListener(ev, (e) => { e.preventDefault(); zone.classList.remove("is-dragover"); }));
    zone.addEventListener("drop", (e) => {
      const files = e.dataTransfer && e.dataTransfer.files;
      if (!files || !files.length) return;
      try {
        const dt = new DataTransfer();
        dt.items.add(files[0]);
        input.files = dt.files;
      } catch (_) { input.files = files; }
      clearError(form, "attachment");
      render();
    });
    form._renderDropzone = render;
  }

  function resetDropzone(form) {
    if (form._renderDropzone) form._renderDropzone();
  }

  /* ---------- Запуск ---------- */
  initHero();
  initHeader();
  initMenu();
  initSmoothScroll();
  initActiveNav();
  initReveal();
  initFaq();
  initGalleryFilter();
  initLightbox();
  initOrderForms();
})();
