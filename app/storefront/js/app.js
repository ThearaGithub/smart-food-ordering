/* Storefront - app shell, router, state and views. */

(() => {
  "use strict";

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
  const view = $("#view");
  const sheet = $("#sheet");
  const backdrop = $("#backdrop");
  const toasts = $("#toasts");

  const KEY = "smart-food-storefront-v1";
  const ICON = (name, cls = "ico") => `<svg class="${cls}" aria-hidden="true"><use href="#i-${name}"/></svg>`;
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));

  const imgUrl = (src) => /^(?:https?:)?\/\//.test(String(src || "")) ? src : IMG + (src || "");
  const usd = (cents) => "$" + (cents / 100).toFixed(2);
  const khr = (cents) => "KHR " + Math.round((cents / 100) * KHR_RATE).toLocaleString("en-US");
  const kcal = (n) => Math.round(Number(n) || 0).toLocaleString("en-US") + " kcal";

  /* ---------------- state ---------------- */
  const defaults = {
    region: "Phnom Penh",
    lang: "en",
    cart: [],
    favorites: [],
    user: null,
    orders: [],
    addresses: [],
    recent: [],
    voucher: "",
    promo: true,
    calorieGoal: 2000,
    theme: null,
  };

  let state = load();
  let pendingScreenshot = null;

  function load() {
    try {
      return { ...defaults, ...JSON.parse(localStorage.getItem(KEY) || "{}") };
    } catch {
      return { ...defaults };
    }
  }
  function save() {
    localStorage.setItem(KEY, JSON.stringify(state));
    paintChrome();
  }

  function effectiveTheme() {
    return state.theme === "dark" ? "dark" : "light";
  }

  function applyTheme() {
    const theme = effectiveTheme();
    document.documentElement.dataset.theme = theme;
    const btn = $("#themeBtn");
    if (btn) {
      btn.innerHTML = `<svg class="ico"><use href="#i-${theme === "dark" ? "sun" : "moon"}"/></svg>`;
      btn.title = theme === "dark" ? "Switch to light mode" : "Switch to dark mode";
      btn.setAttribute("aria-label", btn.title);
    }
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.content = theme === "dark" ? "#0f1115" : "#fc2040";
  }

  function storeById(id) { return STORES.find((s) => s.id === id); }
  function itemById(storeId, itemId) {
    const s = storeById(storeId);
    return s && s.items.find((i) => i.id === itemId);
  }
  function itemCalories(item) { return Math.max(0, Number(item && item.calories) || 0); }
  function kcalLabel(item) { return itemCalories(item) ? kcal(itemCalories(item)) : "Non-food"; }
  function lineCalories(line) {
    const item = itemById(line.storeId, line.itemId);
    return item ? itemCalories(item) * line.qty : 0;
  }
  function cartCalories() { return state.cart.reduce((n, l) => n + lineCalories(l), 0); }
  function mealTip(total, goal) {
    const left = goal - total;
    if (!total) return "Add dishes to see how the order fits your daily goal.";
    if (left < 0) return "This order goes over your daily goal. Share a dish or swap a drink for water.";
    if (left > goal * 0.5) return "Light so far. Add fruit or a main if you are still hungry.";
    return "Balanced choice. Pair it with water and a short walk after eating.";
  }
  function orderCalories(order) {
    if (order.totalCalories != null) return order.totalCalories;
    return order.items.reduce((n, i) => {
      if (i.calories != null) return n + i.calories * i.qty;
      const s = storeById(i.storeId);
      const it = s && s.items.find((x) => x.name === i.name);
      return n + itemCalories(it) * i.qty;
    }, 0);
  }

  /* ---------------- cart ---------------- */
  function choiceList(item, choices) {
    const out = [];
    (item.options || []).forEach((g) => {
      const cid = choices && choices[g.id];
      const c = g.choices.find((ch) => ch.id === cid);
      if (c) out.push({ group: g.name, name: c.name, price: c.price });
    });
    return out;
  }

  function unitPrice(item, choices) {
    return (item.price || 0) + choiceList(item, choices).reduce((n, c) => n + c.price, 0);
  }

  function cartCount() { return state.cart.reduce((n, l) => n + l.qty, 0); }

  function cartSubtotal() {
    return state.cart.reduce((n, l) => {
      const item = itemById(l.storeId, l.itemId);
      return item ? n + unitPrice(item, l.choices) * l.qty : n;
    }, 0);
  }

  function deliveryFee() {
    const ids = [...new Set(state.cart.map((l) => l.storeId))];
    return ids.reduce((n, id) => {
      const s = storeById(id);
      return n + (s ? s.fee : 0);
    }, 0);
  }

  function discount() {
    const code = state.voucher.toUpperCase();
    return Math.min(PROMOS[code] || 0, cartSubtotal());
  }

  function cartTotal() {
    return Math.max(0, cartSubtotal() + deliveryFee() - discount());
  }

  function addLine(storeId, itemId, qty, choices) {
    const key = itemId + "|" + JSON.stringify(choices || {});
    const found = state.cart.find((l) => l.key === key);
    if (found) found.qty += qty;
    else state.cart.push({ key, storeId, itemId, qty, choices: choices || {} });
    save();
  }

  /* ---------------- chrome ---------------- */
  function paintChrome() {
    applyTheme();
    const n = cartCount();
    const badge = $("#cartBadge");
    if (badge) { badge.textContent = n; badge.hidden = n === 0; }
    const dot = $("#favDot");
    if (dot) dot.hidden = state.favorites.length === 0;
    const loc = $("#locLabel");
    if (loc) loc.textContent = state.region === "Phnom Penh" ? "Saint 310" : state.region;
    const acc = $("#accountLink");
    if (acc) acc.textContent = state.user ? state.user.name.split(" ")[0] : "Log in";
    const lang = $("#langBtn");
    if (lang) lang.innerHTML = `<span class="lang-flag">${state.lang === "en" ? "EN" : "ខ្មែរ"}</span>`;
    $("#searchInput").placeholder = state.lang === "en"
      ? "e.g.Khmer, Pizza..."
      : "ឧ. ខ្មែរ, ភីហ្សា...";
    $$(".tabbar span").forEach((s, i) => {
      const words = state.lang === "en" ? ["Home", "Order", "Mine"] : ["ទំព័រ", "ការកម្ម៉ង់", "ខ្ញុំ"];
      if (s) s.textContent = words[i];
    });
    const promo = $(".app-promo p");
    if (promo) promo.textContent = "New here? Grab your $5 food delivery deal - just tap to start!";
    paintActiveTab();
  }

  function paintActiveTab() {
    const route = location.hash || "#/home";
    const tab = route.startsWith("#/orders") || route.startsWith("#/order/") ? "orders"
      : route.startsWith("#/profile") ? "profile"
      : "home";
    $$(".tabbar a").forEach((a) => a.classList.toggle("active", a.dataset.tab === tab));
    const promo = $("#appPromo");
    if (promo) promo.hidden = !state.promo || !(route === "#/home" || route === "");
  }

  /* ---------------- sheet + toast ---------------- */
  function openSheet(html, onMount) {
    sheet.innerHTML = html;
    backdrop.hidden = false;
    sheet.hidden = false;
    document.body.style.overflow = "hidden";
    if (onMount) onMount(sheet);
    const focusable = sheet.querySelector("button, input, a, [tabindex]");
    if (focusable) focusable.focus({ preventScroll: true });
  }
  function closeSheet() {
    sheet.hidden = true;
    backdrop.hidden = true;
    sheet.innerHTML = "";
    document.body.style.overflow = "";
  }
  backdrop.addEventListener("click", closeSheet);
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !sheet.hidden) closeSheet(); });

  function toast(msg) {
    const t = document.createElement("div");
    t.className = "toast";
    t.innerHTML = `${ICON("check")}<span>${esc(msg)}</span>`;
    toasts.appendChild(t);
    setTimeout(() => t.remove(), 2600);
  }

  /* ---------------- router ---------------- */
  const routes = [
    [/^#\/home$/, homeView],
    [/^#\/search(?:\?(.*))?$/, searchView],
    [/^#\/store\/([^/?]+)/, storeView],
    [/^#\/product\/([^/]+)\/([^/?]+)/, productView],
    [/^#\/cart$/, cartView],
    [/^#\/checkout$/, checkoutView],
    [/^#\/orders$/, ordersView],
    [/^#\/order\/([^/?]+)/, orderDetailView],
    [/^#\/profile$/, profileView],
    [/^#\/favorites$/, favoritesView],
  ];

  let timer = null;

  function render() {
    const hash = location.hash || "#/home";
    if (timer) { clearInterval(timer); timer = null; }
    let match = null;
    for (const [re, fn] of routes) {
      const m = hash.match(re);
      if (m) { match = fn(...m.slice(1)); break; }
    }
    view.innerHTML = match || notFoundView();
    const page = $("[data-page]");
    if (page) page.setAttribute("data-rendered", "1");
    paintChrome();
    window.scrollTo({ top: 0, behavior: "instant" in window ? "instant" : "auto" });
    bindView();
    updateToTop();
    if ($('[data-page="home"]')) startCarousel();
  }

  window.addEventListener("hashchange", render);

  function bindView() {
    $$("[data-fav]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.preventDefault();
        e.stopPropagation();
        toggleFav(btn.dataset.fav);
        btn.classList.toggle("on");
      });
    });
    $$("[data-reorder]").forEach((btn) => {
      btn.addEventListener("click", () => reorder(btn.dataset.reorder));
    });
  }

  function toggleFav(id) {
    const i = state.favorites.indexOf(id);
    if (i >= 0) { state.favorites.splice(i, 1); toast("Removed from favourites"); }
    else { state.favorites.push(id); toast("Saved to favourites"); }
    save();
  }

  /* ---------------- shared partials ---------------- */
  function storeCard(store) {
    const fav = state.favorites.includes(store.id);
    return `
      <article class="store-card">
        <a class="cover" href="#/store/${store.id}" aria-label="${esc(store.name)}">
          <img src="${imgUrl(store.cover)}" alt="${esc(store.name)}" loading="lazy">
        </a>
        <div class="store-body">
          <h3><a href="#/store/${store.id}">${esc(store.name)}</a></h3>
          <div class="store-meta">
            <span class="rating">${ICON("star")}${store.rating} <em>(${store.reviews})</em></span>
            <span>${store.km} km</span>
            <span>${store.minutes} min</span>
          </div>
          <div class="store-tags">
            <span class="tag">${esc(store.promo)}</span>
            <span class="tag grey">${esc(store.tag)}</span>
          </div>
          ${store.deal ? `<div class="store-deal"><span class="deal-badge">DEAL</span><span>Mega deal: ${esc(store.deal)}</span></div>` : ""}
          <div class="store-foot">
            <span>Delivery</span>
            <span class="fee ${store.fee === 0 ? "free" : ""}">${store.fee === 0 ? "Free" : usd(store.fee)}</span>
            <span class="spacer"></span>
          </div>
        </div>
        <button class="fav-btn ${fav ? "on" : ""}" data-fav="${store.id}" aria-label="Favourite ${esc(store.name)}">
          ${ICON("heart")}
        </button>
      </article>`;
  }

  function bannerHTML(b) {
    return `<a class="banner" href="#/store/${b.store}"><img src="${imgUrl(b.img)}" alt="${esc(b.title)}"></a>`;
  }

  /* ---------------- views ---------------- */
  function homeView() {
    const categories = CATEGORY_SHORTCUTS.map((c) => `
      <button class="cat-tile" data-q="${esc(c.name)}">
        <img src="${imgUrl(c.img)}" alt="" loading="lazy">
        <span>${esc(c.name)}</span>
      </button>`).join("");

    const brands = BRANDS.map((b) => `
      <a class="brand-card" href="#/store/${b.store}">
        <img src="${imgUrl(b.img)}" alt="" loading="lazy">
        <strong>${esc(b.name)}</strong>
      </a>`).join("");

    const railItems = LIVE_RAIL.items
      .map((id) => itemById(LIVE_RAIL.store, id))
      .filter(Boolean);
    const rail = `
      <section class="rail-section" aria-label="${esc(LIVE_RAIL.title)}">
        <div class="rail-head">
          <h2>${esc(LIVE_RAIL.title)}</h2>
          <a href="#/store/${LIVE_RAIL.store}">More ${ICON("chevron")}</a>
        </div>
        <div class="rail-row">${railItems.map((it) => `
          <a class="rail-card" href="#/product/${LIVE_RAIL.store}/${it.id}">
            <img src="${imgUrl(it.img)}" alt="${esc(it.name)}" loading="lazy">
            <span class="rail-name">${esc(it.name)}</span>
            <span class="rail-price"><strong>${usd(it.price)}</strong>${it.original ? `<s>${usd(it.original)}</s>` : ""}</span>
          </a>`).join("")}</div>
      </section>`;

    const banners = BANNERS.map((b) => `
      <a class="banner-card" href="#/store/${b.store}">
        <img src="${imgUrl(b.img)}" alt="${esc(b.title)}" loading="lazy">
        <span class="banner-copy"><strong>${esc(b.title)}</strong><small>${esc(b.sub)}</small></span>
      </a>`).join("");

    return `
      <div class="wrap" data-page="home">
        <section class="hero-row" aria-label="Featured deals">${banners}</section>

        <div class="trust-strip">
          <span>${ICON("flame")}Calorie counter on every dish</span>
          <span>${ICON("bike")}Free delivery deals</span>
          <span>${ICON("clock")}Fast local delivery</span>
        </div>

        <section aria-label="Categories">
          <div class="cat-row">${categories}</div>
        </section>

        <section aria-label="Popular brands">
          <div class="brand-grid">${brands}</div>
        </section>

        ${rail}

        <section>
          <div class="tab-line" role="tablist" id="homeTabs">
            <button class="active" data-filter="all" role="tab">Recommend</button>
            <button data-filter="brand" role="tab">Brand</button>
            <button data-filter="new" role="tab">New Store</button>
            <button data-filter="free" role="tab">Free Delivery</button>
            <button data-filter="dishes" role="tab">New</button>
          </div>
          <div class="section-bar">
            <button data-scroll="cats">Categories <svg class="ico"><use href="#i-chevron"/></svg></button>
            <button data-scroll="picked">Picked for you <svg class="ico"><use href="#i-chevron"/></svg></button>
            <button data-scroll="more">Find more <svg class="ico"><use href="#i-chevron"/></svg></button>
          </div>
          <div class="store-grid" id="homeStores"></div>
        </section>
      </div>`;
  }

  function newDishCards() {
    const cards = [];
    STORES.forEach((store) => store.items.forEach((item) => {
      if (item.isNew) cards.push({ store, item });
    }));
    if (!cards.length) {
      return `<p class="mini-note">No new dishes yet. The admin can add one from the dashboard.</p>`;
    }
    return cards.map(({ store, item }) => `
      <a class="new-dish-card" href="#/product/${store.id}/${item.id}">
        <span class="new-dish-img">
          <img src="${imgUrl(item.img)}" alt="${esc(item.name)}" loading="lazy">
          <em class="new-flag">New</em>
        </span>
        <strong>${esc(item.name)}</strong>
        <small>${esc(store.name)}</small>
        <span class="new-dish-meta"><b>${usd(item.price)}</b><span>${kcalLabel(item)}</span></span>
      </a>`).join("");
  }

  function startCarousel() {
    const paint = (filter) => {
      const grid = $("#homeStores");
      if (!grid) return;
      if (filter === "dishes") {
        grid.className = "dish-grid";
        grid.innerHTML = newDishCards();
        bindView();
        return;
      }
      grid.className = "store-grid";
      const list = filter === "free" ? STORES.filter((s) => s.freeDelivery)
        : filter === "brand" ? STORES.filter((s) => BRANDS.some((b) => b.store === s.id))
        : filter === "new" ? STORES.slice(-3)
        : STORES;
      grid.innerHTML = list.map(storeCard).join("");
      bindView();
    };
    paint("all");
    $$("#homeTabs button").forEach((b) => b.addEventListener("click", () => {
      $$("#homeTabs button").forEach((x) => x.classList.remove("active"));
      b.classList.add("active");
      paint(b.dataset.filter);
    }));
    $$(".cat-tile").forEach((b) => b.addEventListener("click", () => {
      location.hash = "#/search?q=" + encodeURIComponent(b.dataset.q);
    }));
    $$("[data-scroll]").forEach((b) => b.addEventListener("click", () => {
      if (b.dataset.scroll === "cats") $(".cat-row").scrollIntoView({ behavior: "smooth", block: "start" });
      else if (b.dataset.scroll === "picked") paint("all");
      else paint("brand");
    }));
  }

  function searchView(qs) {
    const params = new URLSearchParams(qs || "");
    const q = (params.get("q") || "").trim();
    const sort = params.get("sort") || "relevance";
    const needle = q.toLowerCase();
    const matches = (text) => String(text || "").toLowerCase().includes(needle);
    const storeMatch = (s) => matches(s.name) || matches(s.tag) || (s.cats || []).some(matches)
      || s.items.some((i) => matches(i.name + " " + i.desc));
    let stores = needle ? STORES.filter(storeMatch) : [];
    let dishes = needle ? STORES.flatMap((s) => s.items
      .filter((i) => matches(i.name + " " + i.desc) || (s.cats || []).some(matches))
      .map((i) => ({ store: s, item: i }))) : [];
    const sorters = {
      rating: (a, b) => b.rating - a.rating,
      fast: (a, b) => a.minutes - b.minutes,
      near: (a, b) => a.km - b.km,
      cheap: (a, b) => Math.min(...a.items.map((i) => i.price)) - Math.min(...b.items.map((i) => i.price)),
    };
    if (sorters[sort]) {
      stores = stores.slice().sort(sorters[sort]);
      dishes = dishes.slice().sort((a, b) => sort === "rating" ? b.store.rating - a.store.rating
        : sort === "fast" ? a.store.minutes - b.store.minutes
        : sort === "near" ? a.store.km - b.store.km
        : a.item.price - b.item.price);
    }
    const catChips = CATEGORY_SHORTCUTS.map((c) => `
      <a class="chip ${c.name.toLowerCase() === needle ? "active" : ""}" href="#/search?q=${encodeURIComponent(c.name)}">${esc(c.name)}</a>`).join("");

    setTimeout(() => {
      $$("[data-recent]").forEach((b) => b.addEventListener("click", () => {
        location.hash = "#/search?q=" + encodeURIComponent(b.dataset.recent);
      }));
      const sel = $("#sortSel");
      if (sel) sel.addEventListener("change", () => {
        const next = new URLSearchParams();
        if (q) next.set("q", q);
        if (sel.value !== "relevance") next.set("sort", sel.value);
        const qsNext = next.toString();
        location.hash = "#/search" + (qsNext ? "?" + qsNext : "");
      });
    });

    const results = q ? `
      <div class="result-tools">
        <div class="chip-row">${catChips}</div>
        <label class="sort-wrap">Sort
          <select id="sortSel" class="sort-select" aria-label="Sort results">
            <option value="relevance"${sort === "relevance" ? " selected" : ""}>Relevance</option>
            <option value="rating"${sort === "rating" ? " selected" : ""}>Top rated</option>
            <option value="fast"${sort === "fast" ? " selected" : ""}>Fastest</option>
            <option value="near"${sort === "near" ? " selected" : ""}>Nearest</option>
            <option value="cheap"${sort === "cheap" ? " selected" : ""}>Lowest price</option>
          </select>
        </label>
      </div>
      ${dishes.length ? `<section class="section"><div class="section-head"><h2>Dishes</h2><span class="chip" style="cursor:default">${dishes.length}</span></div>
        <div class="suggest">${dishes.map(({ store, item }) => `
          <a href="#/product/${store.id}/${item.id}">
            <img src="${imgUrl(item.img)}" alt="">
            <div class="s-copy"><strong>${esc(item.name)}</strong><small>${esc(store.name)} · ${kcalLabel(item)}</small></div>
            <span class="price">${usd(item.price)}</span>
          </a>`).join("")}</div></section>` : ""}
      <section class="section">
        <div class="section-head"><h2>Stores</h2><span class="chip" style="cursor:default">${stores.length} found</span></div>
        ${stores.length ? `<div class="store-grid">${stores.map(storeCard).join("")}</div>`
          : `<div class="empty-state">${ICON("search")}<h2>No stores match "${esc(q)}"</h2><p>Try a dish name like "noodles", "pizza" or "coffee", or pick a category above.</p><a class="btn btn-primary" href="#/home">Back to home</a></div>`}
      </section>` : `
      <section class="section">
        <div class="section-head"><h2>Recent searches</h2></div>
        <div class="chip-row">${(state.recent.length ? state.recent : ["noodles", "pizza", "coffee"]).map((r) => `<button class="chip" data-recent="${esc(r)}">${esc(r)}</button>`).join("")}</div>
        <div class="section-head" style="margin-top:1.2rem"><h2>Browse by category</h2></div>
        <div class="chip-row">${CATEGORY_SHORTCUTS.map((c) => {
          const count = STORES.filter((store) => (store.cats || []).includes(c.name)).length;
          return `<a class="chip" href="#/search?q=${encodeURIComponent(c.name)}">${esc(c.name)} <b>${count}</b></a>`;
        }).join("")}</div>
        <div class="section-head" style="margin-top:1.2rem"><h2>Popular stores</h2></div>
        <div class="store-grid">${STORES.slice().sort((a, b) => b.rating - a.rating).slice(0, 6).map(storeCard).join("")}</div>
      </section>`;

    return `
      <div class="wrap" data-page="search">
        <div class="crumbs"><a href="#/home">Home</a>${ICON("chevron")}<span>Search</span></div>
        <h1 style="font-size:1.5rem;letter-spacing:-.03em;margin-bottom:.4rem">${q ? `Results for "${esc(q)}"` : "Search"}</h1>
        <p style="color:var(--muted);font-size:.88rem;margin-bottom:.6rem">${q ? "Dishes and stores that match your search." : "Find a dish, a cuisine or a store."}</p>
        ${results}
      </div>`;
  }

  function groupItems(store) {
    const names = store.sectionNames || ["Bestsellers", "Mains", "Sides", "Drinks"];
    return [
      { id: "best", name: names[0], items: [store.items[0]] },
      { id: "mains", name: names[1], items: store.items.slice(1, 3) },
      { id: "sides", name: names[2], items: [store.items[3]] },
      { id: "drinks", name: names[3], items: [store.items[4]] },
    ];
  }

  function storeView(id) {
    const store = storeById(id);
    if (!store) return notFoundView("Store not found");

    const groups = store.groups
      ? store.groups.map((g) => ({ ...g, items: g.items.map((id) => store.items.find((i) => i.id === id)).filter(Boolean) }))
      : groupItems(store);
    const itemsHTML = (items) => items.filter(Boolean).map((item) => `
      <article class="item-card">
        <a class="item-open" href="#/product/${store.id}/${item.id}" aria-label="View ${esc(item.name)} details">
          <img class="thumb" src="${imgUrl(item.img)}" alt="" loading="lazy">
          <div class="body">
            <h3>${esc(item.name)}</h3>
            <p class="desc">${esc(item.desc)}</p>
            <div class="item-meta">
              <span class="sold">${item.sold == null ? "" : item.sold + "+ sold"}</span>
              <span class="kcal-tag">${ICON("flame")}${kcalLabel(item)}</span>
            </div>
            <div class="priceline">
              <span class="price">${usd(item.price)}</span>
              ${item.original ? `<span class="price-old">${usd(item.original)}</span>` : ""}
              <span class="khr">${khr(item.price)}</span>
            </div>
          </div>
        </a>
        ${item.options && item.options.length
          ? `<button type="button" class="btn btn-primary custom-btn" data-custom="${item.id}">Customize</button>`
          : `<button type="button" class="add-btn" data-add="${item.id}" aria-label="Add ${esc(item.name)}">${ICON("plus")}</button>`}
      </article>`).join("");

    setTimeout(() => {
      $$("[data-add]").forEach((b) => b.addEventListener("click", () => {
        const item = store.items.find((i) => i.id === b.dataset.add);
        addLine(store.id, item.id, 1, {});
        toast(`${item.name} added`);
        paintCartBar(store);
      }));
      $$("[data-custom]").forEach((b) => b.addEventListener("click", () => {
        location.hash = `#/product/${store.id}/${b.dataset.custom}`;
      }));
      paintCartBar(store);
      const rail = $$(".menu-rail a, .menu-cats a");
      rail.forEach((a) => a.addEventListener("click", () => {
        rail.forEach((x) => x.classList.remove("active"));
        a.classList.add("active");
      }));
    });

    return `
      <div class="wrap" data-page="store">
        <section class="store-hero">
          <img class="cover" src="${imgUrl(store.cover)}" alt="">
          <button class="hero-back" onclick="history.back()" aria-label="Back">${ICON("back")}</button>
          <button class="hero-back hero-fav" data-fav="${store.id}" aria-label="Favourite">${ICON("heart")}</button>
        </section>

        <section class="store-info">
          <div class="info-body">
            <h1>${esc(store.name)}</h1>
            <div class="hero-meta">
              <span class="rating">${ICON("star")}${store.rating} <em>(${store.reviews} Reviews)</em></span>
              <span>${ICON("pin")}${store.km} km</span>
              <span>${ICON("clock")}${store.minutes} min</span>
            </div>
            <div class="tags-line">
              <span class="tag">${esc(store.promo)}</span>
              <span class="tag grey">${esc(store.tag)}</span>
            </div>
          </div>
          <img class="store-avatar" src="${imgUrl(store.logo)}" alt="">
        </section>

        <div class="coupon-strip">
          ${store.coupons.map((c) => `<span class="coupon">${ICON("ticket")}${esc(c)}</span>`).join("")}
          <span class="coupon">${ICON("bike")}${store.fee === 0 ? "Free delivery" : usd(store.fee) + " delivery"}</span>
        </div>

        <div class="welcome-line">${ICON("ticket")}Welcome coupon: spend ${usd(800)} get ${usd(100)} off - auto applied in checkout</div>

        <div class="menu-cats">
          ${groups.map((g, i) => `<a href="#sec-${g.id}" class="${i === 0 ? "active" : ""}">${esc(g.name)}</a>`).join("")}
        </div>

        <div class="menu-layout">
          <nav class="menu-rail" aria-label="Menu categories">
            ${groups.map((g, i) => `<a href="#sec-${g.id}" class="${i === 0 ? "active" : ""}">${esc(g.name)}</a>`).join("")}
          </nav>
          <div>
            ${groups.map((g) => `
              <section class="menu-section" id="sec-${g.id}">
                <h2>${esc(g.name)}</h2>
                ${itemsHTML(g.items)}
              </section>`).join("")}
            <section class="section">
              <div class="section-head"><h2>What people say</h2><span class="chip" style="cursor:default">${store.rating} / 5</span></div>
              ${REVIEWS.slice(0, 2).map(reviewCard).join("")}
            </section>
          </div>
        </div>
        <div id="cartBarSlot"></div>
      </div>`;
  }

  function paintCartBar(store) {
    const slot = $("#cartBarSlot");
    if (!slot) return;
    const mine = state.cart.filter((l) => l.storeId === store.id);
    const count = mine.reduce((n, l) => n + l.qty, 0);
    const total = mine.reduce((n, l) => {
      const it = itemById(l.storeId, l.itemId);
      return it ? n + unitPrice(it, l.choices) * l.qty : n;
    }, 0);
    slot.innerHTML = count ? `
      <div class="cart-bar">
        <span class="cart-ico">${ICON("cart")}<span class="badge">${count}</span></span>
        <div class="total"><strong>${usd(total)}</strong><small>${kcal(mine.reduce((n, l) => {
          const it = itemById(l.storeId, l.itemId);
          return n + (it ? itemCalories(it) * l.qty : 0);
        }, 0))} · ${khr(total)}</small></div>
        <a class="btn btn-primary" href="#/cart">View cart</a>
      </div>` : "";
  }

  function reviewCard(r) {
    return `
      <article class="review-card">
        <div class="review-head">
          <span class="avatar">${esc(r.user.slice(0, 1))}</span>
          <strong>${esc(r.user)}</strong>
          <span class="stars">${Array.from({ length: r.rating }, () => ICON("star")).join("")}</span>
          <time>${esc(r.date)}</time>
        </div>
        <p>${esc(r.text)}</p>
      </article>`;
  }

  let productSel = {};

  function productView(storeId, itemId) {
    const store = storeById(storeId);
    const item = itemById(storeId, itemId);
    if (!store || !item) return notFoundView("Dish not found");
    productSel = {};
    (item.options || []).forEach((g) => { if (g.required) productSel[g.id] = g.choices[0].id; });

    const optionsHTML = (item.options || []).map((g) => `
      <div class="option-block" data-group="${g.id}">
        <h3>${esc(g.name)} <small>${g.required ? "Required" : "Select up to " + g.max}</small></h3>
        <div class="option-list">
          ${g.choices.map((c) => `
            <label class="option">
              <input type="radio" name="opt-${g.id}" value="${c.id}" ${productSel[g.id] === c.id ? "checked" : ""}>
              <span class="radio"></span>
              <span class="opt-name">${esc(c.name)}</span>
              <span class="opt-price">${c.price ? "+" + usd(c.price) : "+$0.00"}</span>
            </label>`).join("")}
        </div>
      </div>`).join("");

    setTimeout(() => {
      $$('#sheet, [data-page="product"] input[type="radio"]').forEach(() => {});
      $$('[data-page="product"] input[type="radio"]').forEach((input) => {
        input.addEventListener("change", () => {
          productSel[input.name.replace("opt-", "")] = input.value;
          paintProductPrice(item);
        });
      });
      const stepper = $("#prodQty");
      $("#prodMinus").addEventListener("click", () => {
        stepper.value = Math.max(1, Number(stepper.value) - 1);
        paintProductPrice(item);
      });
      $("#prodPlus").addEventListener("click", () => {
        stepper.value = Math.min(20, Number(stepper.value) + 1);
        paintProductPrice(item);
      });
      $("#prodAdd").addEventListener("click", () => {
        addLine(store.id, item.id, Number(stepper.value), { ...productSel });
        toast(`${item.name} added to cart`);
        location.hash = "#/store/" + store.id;
      });
      paintProductPrice(item);
    });

    return `
      <div class="wrap" data-page="product">
        <div class="product-layout">
          <div class="product-media">
            <img src="${imgUrl(item.img)}" alt="${esc(item.name)}">
            <button class="hero-back" onclick="history.back()" aria-label="Back">${ICON("back")}</button>
          </div>

          <aside class="product-panel">
            <h1>${esc(item.name)}</h1>
            <div class="meta-line">
              <span class="tag">${esc(item.badge || "Popular")}</span>
              ${item.sold == null ? "" : `<span>${item.sold}+ sold</span>`}
              <span>${esc(store.name)}</span>
            </div>
            <div class="kcal-banner">${ICON("flame")}<strong id="prodKcal">${kcalLabel(item)}</strong><span>per serving</span></div>
            <div class="priceline" style="margin-top:.7rem;display:flex;align-items:baseline;gap:.5rem;flex-wrap:wrap">
              <span class="price" id="prodPrice">${usd(unitPrice(item, productSel))}</span>
              ${item.original ? `<span class="price-old">${usd(item.original)}</span>` : ""}
              <span class="khr" id="prodKhr">${khr(unitPrice(item, productSel))}</span>
            </div>
            <p style="color:var(--muted);font-size:.84rem;margin-top:.5rem">${esc(item.desc)}</p>

            ${optionsHTML}

            <div class="qty-row">
              <span style="font-weight:800;font-size:.9rem">Quantity</span>
              <div class="stepper">
                <button id="prodMinus" aria-label="Decrease">${ICON("minus")}</button>
                <output id="prodQty">1</output>
                <button id="prodPlus" aria-label="Increase">${ICON("plus")}</button>
              </div>
            </div>

            <div class="product-cta">
              <div class="price-block">
                <span class="price" id="prodTotal">${usd(unitPrice(item, productSel))}</span>
                <div class="khr" id="prodTotalKhr">${khr(unitPrice(item, productSel))}</div>
                <div class="khr" id="prodTotalKcal">${kcal(itemCalories(item))}</div>
              </div>
              <button class="btn btn-primary btn-lg" id="prodAdd">Add to cart</button>
            </div>
          </aside>
        </div>

        <section class="section">
          <div class="rating-summary">
            <div class="big">${store.rating}</div>
            <div>
              <div class="stars">${Array.from({ length: 5 }, () => ICON("star")).join("")}</div>
              <div class="sub">${store.reviews} store reviews${item.sold == null ? "" : ` · ${item.sold}+ sold`}</div>
            </div>
          </div>
          <div class="section-head"><h2>Item reviews</h2><a href="#/store/${store.id}">See all reviews</a></div>
          <div class="review-grid">${REVIEWS.map(reviewCard).join("")}</div>
        </section>
      </div>`;
  }

  function paintProductPrice(item) {
    const qty = Number($("#prodQty").value) || 1;
    const unit = unitPrice(item, productSel);
    $("#prodPrice").textContent = usd(unit);
    $("#prodKhr").textContent = khr(unit);
    $("#prodTotal").textContent = usd(unit * qty);
    $("#prodTotalKhr").textContent = khr(unit * qty);
    const per = itemCalories(item);
    $("#prodKcal").textContent = per ? kcal(per) : "Non-food";
    $("#prodTotalKcal").textContent = per ? kcal(per * qty) : "Non-food";
  }

  function cartLinesHTML() {
    return state.cart.map((line, index) => {
      const item = itemById(line.storeId, line.itemId);
      if (!item) return "";
      const store = storeById(line.storeId);
      const unit = unitPrice(item, line.choices);
      const opts = choiceList(item, line.choices).map((c) => c.name).join(" · ");
      return `
        <div class="cart-line" data-line="${index}">
          <img src="${imgUrl(item.img)}" alt="">
          <div>
            <h3>${esc(item.name)}</h3>
            <div class="opts">${esc(store.name)}${opts ? " · " + esc(opts) : ""}</div>
            <div class="line-kcal">${ICON("flame")}${kcal(lineCalories(line))}</div>
            <div class="line-foot">
              <div class="stepper">
                <button data-cart-minus="${index}" aria-label="Decrease">${ICON("minus")}</button>
                <output>${line.qty}</output>
                <button data-cart-plus="${index}" aria-label="Increase">${ICON("plus")}</button>
              </div>
              <button class="remove" data-cart-remove="${index}">Remove</button>
            </div>
          </div>
          <div class="line-price" style="text-align:right">
            <div class="price">${usd(unit * line.qty)}</div>
            <div class="khr">${khr(unit * line.qty)}</div>
          </div>
        </div>`;
    }).join("");
  }

  function bindCart() {
    $$("[data-cart-plus]").forEach((b) => b.addEventListener("click", () => {
      const line = state.cart[Number(b.dataset.cartPlus)];
      line.qty = Math.min(20, line.qty + 1);
      save(); render();
    }));
    $$("[data-cart-minus]").forEach((b) => b.addEventListener("click", () => {
      const i = Number(b.dataset.cartMinus);
      state.cart[i].qty -= 1;
      if (state.cart[i].qty <= 0) state.cart.splice(i, 1);
      save(); render();
    }));
    $$("[data-cart-remove]").forEach((b) => b.addEventListener("click", () => {
      state.cart.splice(Number(b.dataset.cartRemove), 1);
      save(); render();
    }));
    const setGoal = (value) => {
      const g = Math.round(Number(value) || 2000);
      state.calorieGoal = Math.max(500, Math.min(6000, g));
      save(); render(); toast(`Daily goal set to ${state.calorieGoal} kcal`);
    };
    $$("[data-goal]").forEach((b) => b.addEventListener("click", () => setGoal(b.dataset.goal)));
    const applyGoal = $("#goalApply");
    if (applyGoal) applyGoal.addEventListener("click", () => setGoal($("#goalInput").value));
  }

  function calorieCardHTML() {
    const total = cartCalories();
    const goal = Math.max(500, Math.min(6000, Number(state.calorieGoal) || 2000));
    const left = goal - total;
    const pct = Math.min(100, Math.round((total / goal) * 100));
    return `
      <section class="calorie-card${left < 0 ? " over" : ""}" aria-label="Calorie counter">
        <div class="calorie-head">
          <h2>${ICON("flame")}Calorie counter</h2>
          <strong>${kcal(total)}</strong>
        </div>
        <div class="calorie-bar" role="progressbar" aria-valuemin="0" aria-valuemax="${goal}" aria-valuenow="${total}" aria-label="Calories in cart"><i style="width:${pct}%"></i></div>
        <div class="calorie-scale"><span>0</span><span>Goal ${kcal(goal)}</span></div>
        <p class="calorie-status">${left >= 0 ? `${kcal(left)} left today` : `${kcal(-left)} over your daily goal`}</p>
        <div class="goal-row">
          <button type="button" class="chip${goal === 1500 ? " active" : ""}" data-goal="1500">Light 1500</button>
          <button type="button" class="chip${goal === 2000 ? " active" : ""}" data-goal="2000">Normal 2000</button>
          <button type="button" class="chip${goal === 2500 ? " active" : ""}" data-goal="2500">High 2500</button>
        </div>
        <div class="goal-custom">
          <label for="goalInput">Daily target</label>
          <input id="goalInput" type="number" min="500" max="6000" step="50" value="${goal}">
          <button class="btn btn-ghost btn-sm" id="goalApply" type="button">Apply</button>
        </div>
        <p class="meal-tip">${esc(mealTip(total, goal))}</p>
      </section>`;
  }

  async function loadRecommendations() {
    const host = $("#cartRecs");
    if (!host || !state.cart.length) return;
    const ids = state.cart
      .map((line) => {
        const item = itemById(line.storeId, line.itemId);
        return item && item.dbId ? item.dbId : null;
      })
      .filter(Boolean);
    try {
      const res = await fetch(
        "/api/storefront/recommendations?limit=4&items=" + encodeURIComponent(ids.join(","))
      );
      if (!res.ok) return;
      const data = await res.json();
      const picks = (data.items || [])
        .map((pick) => {
          const store = storeById(pick.storeId);
          const item = store && store.items.find((i) => i.id === pick.itemId);
          return item ? { store, item, reason: pick.reason } : null;
        })
        .filter(Boolean);
      if (!picks.length) return;
      host.innerHTML = `
        <div class="section-head"><h2>Recommended for you</h2><span class="chip" style="cursor:default">Why these?</span></div>
        <div class="suggest">${picks.map(({ store, item, reason }) => `
          <a href="#/product/${store.id}/${item.id}">
            <img src="${imgUrl(item.img)}" alt="">
            <div class="s-copy"><strong>${esc(item.name)}</strong><small>${esc(store.name)} · ${esc(reason)}</small></div>
            <span class="price">${usd(item.price)}</span>
          </a>`).join("")}</div>`;
      host.hidden = false;
    } catch {
      /* recommendations are optional */
    }
  }

  function cartView() {
    if (!state.cart.length) {
      return `
        <div class="wrap wrap-narrow" data-page="cart">
          <div class="empty-state">
            ${ICON("cart")}
            <h2>Your cart is empty</h2>
            <p>Add a dish from any store and it will appear here.</p>
            <a class="btn btn-primary" href="#/home">Browse the menu</a>
          </div>
        </div>`;
    }
    setTimeout(bindCart);
    setTimeout(loadRecommendations);
    const fee = deliveryFee();
    return `
      <div class="wrap" data-page="cart">
        <div class="crumbs"><a href="#/home">Home</a>${ICON("chevron")}<span>Cart</span></div>
        <h1 style="font-size:1.5rem;letter-spacing:-.03em;margin-bottom:.8rem">Your cart <span style="color:var(--muted);font-size:.9rem;font-weight:600">(${cartCount()} item${cartCount() === 1 ? "" : "s"})</span></h1>
        <div class="cart-layout">
          <div class="cart-list">${cartLinesHTML()}</div>
          <aside class="cart-side">
            ${calorieCardHTML()}
            <div class="summary">
              <h2>Order summary</h2>
              <div class="sum-row"><span>Subtotal</span><span>${usd(cartSubtotal())}</span></div>
              <div class="sum-row"><span>Delivery fee</span><span>${fee === 0 ? '<span class="free">Free</span>' : usd(fee)}</span></div>
              ${discount() ? `<div class="sum-row"><span>Voucher ${esc(state.voucher)}</span><span class="free">-${usd(discount())}</span></div>` : ""}
              <div class="sum-row total"><span>Total</span><span>${usd(cartTotal())}</span></div>
              <div class="sum-row" style="padding-top:.1rem"><span class="khr">${khr(cartTotal())}</span><span class="khr">1 USD = ${KHR_RATE} KHR</span></div>
              <a class="btn btn-primary btn-block btn-lg" href="#/checkout">Checkout</a>
              <p class="mini-note">Totals are checked on the server when you place the order.</p>
            </div>
          </aside>
        </div>
        <section class="section" id="cartRecs" hidden></section>
      </div>`;
  }

  function checkoutRowsHTML() {
    const fee = deliveryFee();
    return `
      ${state.cart.map((line) => {
        const item = itemById(line.storeId, line.itemId);
        if (!item) return "";
        return `<div class="sum-row"><span>${line.qty} × ${esc(item.name)}</span><span>${usd(unitPrice(item, line.choices) * line.qty)}</span></div>`;
      }).join("")}
      <div class="sum-row" style="border-top:1px dashed var(--line);margin-top:.4rem;padding-top:.5rem"><span>Delivery</span><span>${fee === 0 ? '<span class="free">Free</span>' : usd(fee)}</span></div>
      <div class="sum-row kcal-row"><span>Calories</span><span>${kcal(cartCalories())} of ${kcal(state.calorieGoal)}</span></div>
      ${discount() ? `<div class="sum-row"><span>Voucher ${esc(state.voucher)}</span><span class="free">-${usd(discount())}</span></div>` : ""}
      <div class="sum-row total"><span>Total</span><span>${usd(cartTotal())}</span></div>
      <div class="sum-row"><span class="khr">${khr(cartTotal())}</span><span></span></div>`;
  }

  function checkoutView() {
    if (!state.cart.length) return cartView();
    const user = state.user || {};
    setTimeout(() => {
      $("#voucherBtn").addEventListener("click", () => {
        const code = $("#voucherInput").value.trim().toUpperCase();
        if (PROMOS[code]) {
          state.voucher = code;
          save();
          toast("Voucher applied");
          const rows = $("#checkoutRows");
          if (rows) rows.innerHTML = checkoutRowsHTML();
        } else {
          toast("That code is not valid");
        }
      });
      $("#placeOrder").addEventListener("click", placeOrder);
      $("#voucherInput").value = state.voucher;
      const shotInput = $("#payScreenshot");
      if (shotInput) shotInput.addEventListener("change", () => {
        const file = shotInput.files[0];
        const preview = $("#payShotPreview");
        const nameEl = $("#payShotName");
        const setChosen = (text) => { if (nameEl) nameEl.textContent = text; };
        if (!file) { pendingScreenshot = null; preview.hidden = true; preview.removeAttribute("src"); setChosen("Tap to upload your payment screenshot"); return; }
        if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) {
          toast("Upload a JPG, PNG or WEBP image"); shotInput.value = ""; pendingScreenshot = null; preview.hidden = true; setChosen("Tap to upload your payment screenshot"); return;
        }
        if (file.size > 5 * 1024 * 1024) {
          toast("The screenshot must be 5 MB or smaller"); shotInput.value = ""; pendingScreenshot = null; preview.hidden = true; setChosen("Tap to upload your payment screenshot"); return;
        }
        setChosen(file.name + " - tap to change");
        const reader = new FileReader();
        reader.onload = () => { pendingScreenshot = reader.result; preview.src = reader.result; preview.hidden = false; };
        reader.readAsDataURL(file);
      });
    });
    const fee = deliveryFee();
    return `
      <div class="wrap" data-page="checkout">
        <div class="crumbs"><a href="#/cart">Cart</a>${ICON("chevron")}<span>Checkout</span></div>
        <h1 style="font-size:1.5rem;letter-spacing:-.03em;margin-bottom:.8rem">Checkout</h1>
        <div class="checkout-layout">
          <div>
            <section class="panel">
              <h2>Delivery details</h2>
              <div class="field-row">
                <div class="field"><label for="coName">Name <span class="req" aria-hidden="true">*</span></label><input id="coName" value="${esc(user.name || "")}" placeholder="Your name" autocomplete="name" required></div>
                <div class="field"><label for="coPhone">Phone <span class="req" aria-hidden="true">*</span></label><input id="coPhone" value="${esc(user.phone || "")}" placeholder="012 345 678" inputmode="tel" autocomplete="tel" required></div>
              </div>
              <div class="field"><label for="coAddress">Address <span class="req" aria-hidden="true">*</span></label><textarea id="coAddress" rows="2" placeholder="Street, building, floor, room" required>${esc(user.address || "")}</textarea></div>
              <div class="field-row">
                <div class="field"><label for="coTime">Delivery time</label>
                  <select id="coTime"><option>As soon as possible</option><option>Within 30 minutes</option><option>Within 1 hour</option><option>Schedule for later</option></select>
                </div>
                <div class="field"><label for="coNote">Note for the store</label><input id="coNote" placeholder="e.g. no cutlery"></div>
              </div>
            </section>

            <section class="panel">
              <h2>Payment</h2>
              <div class="pay-grid">
                ${PAYMENTS.map((p, i) => `
                  <div class="pay-tile">
                    <input type="radio" name="pay" id="pay-${p.id}" value="${p.id}" ${i === 0 ? "checked" : ""}>
                    <label for="pay-${p.id}">
                      ${p.icon ? `<img class="pay-tile-icon" src="${p.icon}" alt="${esc(p.name)}">` : ""}
                      <span>${esc(p.name)}<small>${esc(p.note)}</small></span>
                    </label>
                  </div>`).join("")}
              </div>
              <div class="qr-pay">
                <span class="qr-box">
                  <img src="${imgUrl("pay-qr.png")}" alt="Payment QR code" width="148" height="148">
                </span>
                <div>
                  <strong>Scan to pay</strong>
                  <p>Scan the QR with your banking app, then upload your payment screenshot below.</p>
                </div>
              </div>
              <div class="field upload-field" style="margin-top:1rem">
                <label for="payScreenshot">Payment screenshot <span class="req" aria-hidden="true">*</span></label>
                <input id="payScreenshot" class="upload-input" type="file" accept="image/jpeg,image/png,image/webp" required>
                <label class="upload-box" for="payScreenshot">
                  <span class="upload-icon">${ICON("receipt")}</span>
                  <span class="upload-copy">
                    <strong id="payShotName">Tap to upload your payment screenshot</strong>
                    <small>JPG, PNG or WEBP, up to 5 MB. Required to place the order.</small>
                  </span>
                  <span class="upload-cta">Choose file</span>
                </label>
                <img id="payShotPreview" class="upload-preview" alt="Payment screenshot preview" hidden>
              </div>
            </section>

            <section class="panel">
              <h2>Voucher</h2>
              <div style="display:flex;gap:.5rem">
                <input id="voucherInput" placeholder="SAVE5 or FREESHIP" style="flex:1;min-width:0;border:1px solid var(--line);border-radius:10px;padding:.6rem .7rem">
                <button class="btn btn-ghost" id="voucherBtn">Apply</button>
              </div>
            </section>
          </div>

          <aside class="summary">
            <h2>Your order</h2>
            <div id="checkoutRows">${checkoutRowsHTML()}</div>
            <button class="btn btn-primary btn-block btn-lg" id="placeOrder">Continue and place order</button>
          </aside>
        </div>
      </div>`;
  }

  async function placeOrder() {
    const name = $("#coName").value.trim();
    const phone = $("#coPhone").value.trim();
    const address = $("#coAddress").value.trim();
    if (!name || phone.replace(/\D/g, "").length < 8 || !address) {
      toast("Add a name, phone and address");
      return;
    }
    const shotInput = $("#payScreenshot");
    const shotFile = shotInput && shotInput.files[0];
    if (!shotFile) { toast("Upload your payment screenshot to place the order"); return; }
    if (!["image/jpeg", "image/png", "image/webp"].includes(shotFile.type)) {
      toast("Upload a JPG, PNG or WEBP image"); return;
    }
    if (shotFile.size > 5 * 1024 * 1024) { toast("The screenshot must be 5 MB or smaller"); return; }
    let screenshotUrl = pendingScreenshot || "";
    try {
      const form = new FormData();
      form.append("file", shotFile);
      const res = await fetch("/api/payment-screenshots", { method: "POST", body: form });
      const payload = await res.json();
      if (!res.ok) { toast(payload.error || "Could not upload the screenshot"); return; }
      screenshotUrl = payload.url;
    } catch {
      if (!screenshotUrl) { toast("Could not upload the screenshot"); return; }
    }
    const payment = ($$('input[name="pay"]').find((i) => i.checked) || {}).value || "cash";
    const note = $("#coNote").value.trim();
    const when = $("#coTime").value;
    const lines = state.cart
      .map((line) => {
        const item = itemById(line.storeId, line.itemId);
        return item && item.dbId ? { dbId: item.dbId, qty: line.qty, choices: line.choices || {} } : null;
      })
      .filter(Boolean);
    let dbOrderId = null;
    if (lines.length) {
      try {
        const res = await fetch("/api/storefront/orders", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            name, phone, address, payment, lines,
            discount_cents: discount(),
            promo_code: state.voucher || "",
          }),
        });
        if (res.ok) dbOrderId = (await res.json()).id;
      } catch {
        /* the order still shows on this device */
      }
    }
    const totalCalories = cartCalories();
    const calorieGoal = state.calorieGoal;
    const items = state.cart.map((line) => {
      const item = itemById(line.storeId, line.itemId);
      return {
        name: item.name, img: item.img, qty: line.qty,
        unit: unitPrice(item, line.choices),
        calories: itemCalories(item),
        options: choiceList(item, line.choices).map((c) => c.name),
        storeId: line.storeId,
      };
    });
    const order = {
      id: "SF" + Date.now().toString(36).toUpperCase().slice(-6),
      createdAt: Date.now(),
      items,
      subtotal: cartSubtotal(),
      fee: deliveryFee(),
      discount: discount(),
      total: cartTotal(),
      totalCalories, calorieGoal,
      name, phone, address, payment, note, when,
      paymentScreenshot: screenshotUrl,
      dbId: dbOrderId,
      status: "preparing",
    };
    state.orders.unshift(order);
    state.user = { ...(state.user || {}), name, phone, address };
    state.cart = [];
    state.voucher = "";
    pendingScreenshot = null;
    save();
    location.hash = "#/order/" + order.id;
  }

  function orderStatus(order) {
    const mins = (Date.now() - order.createdAt) / 60000;
    if (mins < 2) return { key: "preparing", label: "Preparing" };
    if (mins < 10) return { key: "delivering", label: "Delivering" };
    return { key: "arrived", label: "Arrived" };
  }

  function ordersView() {
    if (!state.orders.length) {
      return `
        <div class="wrap wrap-narrow" data-page="orders">
          <div class="empty-state">
            ${ICON("receipt")}
            <h2>No orders yet</h2>
            <p>Your first order will show its status and receipt here.</p>
            <a class="btn btn-primary" href="#/home">Start an order</a>
          </div>
        </div>`;
    }
    return `
      <div class="wrap" data-page="orders">
        <div class="crumbs"><a href="#/home">Home</a>${ICON("chevron")}<span>Orders</span></div>
        <h1 style="font-size:1.5rem;letter-spacing:-.03em;margin-bottom:.8rem">Your orders</h1>
        ${state.orders.map((o) => {
          const st = orderStatus(o);
          return `
            <article class="order-card">
              <div class="order-top">
                <div>
                  <h3><a href="#/order/${o.id}">${o.id}</a></h3>
                  <div class="muted">${new Date(o.createdAt).toLocaleString()} · ${o.items.length} line(s)</div>
                </div>
                <span class="status ${st.key}">${st.label}</span>
              </div>
              <div class="order-lines">
                ${o.items.slice(0, 4).map((i) => `<span class="order-line"><img src="${imgUrl(i.img)}" alt="">${i.qty} × ${esc(i.name)}</span>`).join("")}
              </div>
              <div class="order-foot">
                <span class="price">${usd(o.total)}</span>
                <span class="order-kcal">${ICON("flame")}${kcal(orderCalories(o))}</span>
                <div style="display:flex;gap:.5rem">
                  <a class="btn btn-ghost btn-sm" href="#/order/${o.id}">View</a>
                  <button class="btn btn-soft btn-sm" data-reorder="${o.id}">Reorder</button>
                </div>
              </div>
            </article>`;
        }).join("")}
      </div>`;
  }

  function orderDetailView(id) {
    const order = state.orders.find((o) => o.id === id);
    if (!order) return notFoundView("Order not found");
    const st = orderStatus(order);
    const steps = [
      { key: "placed", label: "Order placed", note: new Date(order.createdAt).toLocaleTimeString() },
      { key: "preparing", label: "Preparing", note: "About 10 minutes" },
      { key: "delivering", label: "Delivering", note: order.address },
      { key: "arrived", label: "Arrived", note: "Enjoy your meal" },
    ];
    const current = st.key === "preparing" ? 1 : st.key === "delivering" ? 2 : 3;

    setTimeout(() => {
      $$("[data-reorder]").forEach((b) => b.addEventListener("click", () => reorder(b.dataset.reorder)));
    });

    return `
      <div class="wrap wrap-narrow" data-page="order">
        <div class="crumbs"><a href="#/orders">Orders</a>${ICON("chevron")}<span>${order.id}</span></div>
        <div class="panel">
          <div class="order-top">
            <div><h1 style="font-size:1.3rem">${order.id}</h1><div class="muted">${new Date(order.createdAt).toLocaleString()}</div></div>
            <span class="status ${st.key}">${st.label}</span>
          </div>
          <div class="timeline" style="margin-top:1rem">
            ${steps.map((s, i) => `
              <div class="step ${i <= current ? "done" : ""}">
                <div class="node"><i></i>${i < steps.length - 1 ? '<span class="bar"></span>' : ""}</div>
                <div class="step-copy"><strong>${s.label}</strong><small>${esc(s.note)}</small></div>
              </div>`).join("")}
          </div>
        </div>

        <div class="panel">
          <h2>Items</h2>
          ${order.items.map((i) => `
            <div class="sum-row" style="align-items:center">
              <span style="display:flex;gap:.6rem;align-items:center"><img src="${imgUrl(i.img)}" alt="" style="width:44px;height:44px;border-radius:8px;object-fit:cover"> <span>${i.qty} × ${esc(i.name)}${i.options.length ? `<small style="display:block;color:var(--muted)">${esc(i.options.join(" · "))}</small>` : ""}</span></span>
              <span>${usd(i.unit * i.qty)} · ${kcal(i.calories != null ? i.calories * i.qty : itemCalories((storeById(i.storeId) || { items: [] }).items.find((x) => x.name === i.name)) * i.qty)}</span>
            </div>`).join("")}
          <div class="sum-row"><span>Subtotal</span><span>${usd(order.subtotal)}</span></div>
          <div class="sum-row"><span>Delivery</span><span>${order.fee === 0 ? '<span class="free">Free</span>' : usd(order.fee)}</span></div>
          <div class="sum-row kcal-row"><span>Total calories</span><span>${kcal(orderCalories(order))}${order.calorieGoal ? ` of ${kcal(order.calorieGoal)} goal` : ""}</span></div>
          ${order.discount ? `<div class="sum-row"><span>Voucher</span><span class="free">-${usd(order.discount)}</span></div>` : ""}
          <div class="sum-row total"><span>Total paid</span><span>${usd(order.total)}</span></div>
        </div>

        <div class="panel">
          <h2>Delivery</h2>
          <p style="font-size:.9rem">${esc(order.name)} · ${esc(order.phone)}</p>
          <p style="font-size:.9rem;color:var(--muted)">${esc(order.address)}</p>
          <p style="font-size:.85rem;margin-top:.4rem">Payment: <strong>${esc((PAYMENTS.find((p) => p.id === order.payment) || {}).name || order.payment)}</strong></p>
          ${order.paymentScreenshot ? `<div style="margin-top:.6rem"><p style="font-size:.85rem;color:var(--muted);margin-bottom:.3rem">Payment screenshot</p><a href="${esc(order.paymentScreenshot)}" target="_blank" rel="noopener"><img src="${esc(order.paymentScreenshot)}" alt="Payment screenshot" style="max-width:100%;max-height:260px;border-radius:10px;border:1px solid var(--line)"></a></div>` : ""}
          ${order.note ? `<p style="font-size:.85rem;color:var(--muted)">Note: ${esc(order.note)}</p>` : ""}
          <div style="display:flex;gap:.6rem;margin-top:.9rem;flex-wrap:wrap">
            <button class="btn btn-primary" data-reorder="${order.id}">Reorder</button>
            <a class="btn btn-ghost" href="#/orders">All orders</a>
          </div>
        </div>
      </div>`;
  }

  function reorder(id) {
    const order = state.orders.find((o) => o.id === id);
    if (!order) return;
    order.items.forEach((it) => {
      const store = storeById(it.storeId);
      const item = store && store.items.find((x) => x.name === it.name);
      if (item) addLine(store.id, item.id, it.qty, {});
    });
    toast("Added to cart");
    location.hash = "#/cart";
  }

  function profileView() {
    if (!state.user) {
      setTimeout(() => {
        const tabs = $$(".auth-tabs button");
        tabs.forEach((t) => t.addEventListener("click", () => {
          tabs.forEach((x) => x.classList.toggle("active", x === t));
          $("#authMode").value = t.dataset.mode;
          $("#authTitle").textContent = t.dataset.mode === "signup" ? "Create an account" : "Welcome back";
          $("#authNameField").hidden = t.dataset.mode !== "signup";
          $("#authSubmit").textContent = t.dataset.mode === "signup" ? "Sign up" : "Log in";
        }));
        $("#authForm").addEventListener("submit", async (e) => {
          e.preventDefault();
          const username = $("#authUser").value.trim();
          const password = $("#authPass").value;
          const nameEl = $("#authName");
          const displayName = (nameEl && !$("#authNameField").hidden ? nameEl.value.trim() : "") || username;
          if (username.length < 3) { toast("Enter a username or email (at least 3 characters)"); return; }
          if (password.length < 6) { toast("Password must be at least 6 characters"); return; }
          try {
            const res = await fetch("/api/login", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ username, password }),
            });
            const data = await res.json();
            if (!res.ok) { toast(data.error || "Could not log in"); return; }
            state.user = {
              name: data.role === "customer" ? displayName : data.username,
              username: data.username,
              role: data.role,
              phone: state.user?.phone || "",
              address: "",
            };
            save();
            toast(data.role === "admin" ? "Signed in as administrator" : "Signed in");
            render();
          } catch {
            toast("Could not reach the server");
          }
        });
      });
      return `
        <div class="wrap" data-page="profile">
          <div class="auth-wrap">
            <div class="auth-card">
              <h1 id="authTitle">Welcome back</h1>
              <p class="lead">Sign in to see orders, save favourites and check out faster.</p>
              <div class="auth-tabs" role="tablist">
                <button class="active" data-mode="login" role="tab">Log in</button>
                <button data-mode="signup" role="tab">Sign up</button>
              </div>
              <form id="authForm">
                <input type="hidden" id="authMode" value="login">
                <div class="field" id="authNameField" hidden><label for="authName">Name</label><input id="authName" placeholder="Your name"></div>
                <div class="field"><label for="authUser">Username or email</label><input id="authUser" autocomplete="username" autocapitalize="none" placeholder="username or name@example.com"></div>
                <div class="field"><label for="authPass">Password</label><input id="authPass" type="password" autocomplete="current-password" placeholder="At least 6 characters"></div>
                <button class="btn btn-primary btn-block btn-lg" id="authSubmit" type="submit">Log in</button>
              </form>
              <p class="auth-alt">Use your account username/email and password. Demo accounts: admin / admin123, owner / owner123, delivery / delivery123. <button type="button" onclick="location.hash='#/orders'">Continue as guest</button></p>
            </div>
          </div>
        </div>`;
    }

    const orders = state.orders.length;
    const spend = state.orders.reduce((n, o) => n + o.total, 0);
    setTimeout(() => {
      $$("[data-action]").forEach((b) => b.addEventListener("click", () => {
        const a = b.dataset.action;
        if (a === "logout") { state.user = null; save(); toast("Logged out"); render(); }
        if (a === "lang") { state.lang = state.lang === "en" ? "km" : "en"; save(); render(); }
        if (a === "address") toast("Address editing is part of the original account settings");
      }));
    });

    return `
      <div class="wrap" data-page="profile">
        <div class="profile-head">
          <span class="avatar">${esc(state.user.name.slice(0, 1).toUpperCase())}</span>
          <div>
            <h1>${esc(state.user.name)} <small class="status">${esc(state.user.role || "customer")}</small></h1>
            <p>${esc(state.user.username || state.user.phone || "")} · ${state.region}</p>
          </div>
        </div>
        ${state.user.role === "admin" ? `<div class="panel" style="margin-bottom:1rem"><h2>Administrator</h2><p class="muted" style="margin-bottom:.6rem">You are signed in as an administrator.</p><a class="btn btn-primary" href="/admin">Open admin dashboard</a></div>` : ""}
        ${state.user.role === "owner" ? `<div class="panel" style="margin-bottom:1rem"><h2>Restaurant owner</h2><a class="btn btn-primary" href="/owner">Open owner page</a></div>` : ""}
        ${state.user.role === "delivery" ? `<div class="panel" style="margin-bottom:1rem"><h2>Delivery account</h2><a class="btn btn-primary" href="/delivery">Open delivery page</a></div>` : ""}
        <div class="stat-grid">
          <div class="stat"><strong>${orders}</strong><span>Orders</span></div>
          <div class="stat"><strong>${usd(spend)}</strong><span>Lifetime spend</span></div>
          <div class="stat"><strong>${state.favorites.length}</strong><span>Favourites</span></div>
        </div>
        <div class="menu-list">
          <a href="#/orders">${ICON("receipt")}<span class="grow">My orders</span>${ICON("chevron", "ico chev")}</a>
          <a href="#/favorites">${ICON("heart")}<span class="grow">Favourites</span>${ICON("chevron", "ico chev")}</a>
          <a href="#/cart">${ICON("cart")}<span class="grow">Cart</span>${ICON("chevron", "ico chev")}</a>
          <button data-action="address">${ICON("pin")}<span class="grow">Saved address</span><span style="color:var(--muted);font-size:.8rem">${esc(state.user.address || "Add")}</span></button>
          <button data-action="lang">${ICON("search")}<span class="grow">Language</span><span style="color:var(--muted);font-size:.8rem">${state.lang === "en" ? "English" : "ខ្មែរ"}</span></button>
          <button data-action="logout">${ICON("close")}<span class="grow">Log out</span></button>
        </div>
      </div>`;
  }

  function favoritesView() {
    const stores = state.favorites.map(storeById).filter(Boolean);
    return `
      <div class="wrap" data-page="favorites">
        <div class="crumbs"><a href="#/home">Home</a>${ICON("chevron")}<span>Favourites</span></div>
        <h1 style="font-size:1.5rem;letter-spacing:-.03em;margin-bottom:.8rem">Favourites</h1>
        ${stores.length
          ? `<div class="store-grid">${stores.map(storeCard).join("")}</div>`
          : `<div class="empty-state">${ICON("heart")}<h2>No favourites yet</h2><p>Tap the heart on a store to save it here.</p><a class="btn btn-primary" href="#/home">Browse stores</a></div>`}
      </div>`;
  }

  function notFoundView(msg = "Page not found") {
    return `
      <div class="wrap wrap-narrow" data-page="404">
        <div class="empty-state">
          ${ICON("search")}
          <h2>${esc(msg)}</h2>
          <p>The page you asked for does not exist in this rebuild.</p>
          <a class="btn btn-primary" href="#/home">Back to home</a>
        </div>
      </div>`;
  }

  /* ---------------- global events ---------------- */
  $("#searchForm").addEventListener("submit", (e) => {
    e.preventDefault();
    const q = $("#searchInput").value.trim();
    if (q) {
      state.recent = [q, ...state.recent.filter((r) => r !== q)].slice(0, 6);
      save();
      location.hash = "#/search?q=" + encodeURIComponent(q);
    }
  });

  $("#locBtn").addEventListener("click", () => {
    openSheet(`
      <div class="grab"></div>
      <div class="sheet-head"><h2>Please select the region</h2><button class="icon-btn" data-close>${ICON("close")}</button></div>
      <div class="region-list">
        ${REGIONS.map((r) => `<button data-region="${esc(r)}" class="${r === state.region ? "active" : ""}">${ICON("pin")}${esc(r)}${ICON("check", "ico check")}</button>`).join("")}
      </div>`, (root) => {
      root.querySelector("[data-close]").addEventListener("click", closeSheet);
      root.querySelectorAll("[data-region]").forEach((b) => b.addEventListener("click", () => {
        state.region = b.dataset.region; save(); closeSheet(); toast("Region set to " + b.dataset.region); render();
      }));
    });
  });

  $("#langBtn").addEventListener("click", () => {
    state.lang = state.lang === "en" ? "km" : "en";
    save();
    toast(state.lang === "en" ? "Language: English" : "Language: ខ្មែរ");
    render();
  });

  $("#themeBtn").addEventListener("click", () => {
    state.theme = effectiveTheme() === "dark" ? "light" : "dark";
    save();
    toast(state.theme === "dark" ? "Dark mode on" : "Light mode on");
  });

  const toTop = $("#toTop");
  function updateToTop() {
    if (toTop) toTop.classList.toggle("show", window.scrollY > 320);
  }
  window.addEventListener("scroll", updateToTop, { passive: true });
  if (toTop) toTop.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));

  $("#promoClose").addEventListener("click", () => {
    state.promo = false;
    save();
    toast("Promotion dismissed");
  });

  /* boot */
  if (!location.hash) location.hash = "#/home";
  paintChrome();
  render();
  fetch("/api/storefront/catalogue")
    .then((res) => (res.ok ? res.json() : null))
    .then((data) => {
      if (!data || !Array.isArray(data.stores) || !data.stores.length) return;
      STORES.splice(0, STORES.length, ...data.stores);
      render();
    })
    .catch(() => {});
})();
