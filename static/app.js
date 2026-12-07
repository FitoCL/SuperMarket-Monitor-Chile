(() => {
  "use strict";

  const STORE_COLORS = {
    unimarc: "#ef4444",
    tottus: "#84cc16",
    jumbo: "#22c55e",
    lider: "#3b82f6",
    acuenta: "#f97316",
  };

  const STORE_NAMES = {
    unimarc: "Unimarc",
    tottus: "Tottus",
    jumbo: "Jumbo",
    lider: "Lider",
    acuenta: "aCuenta",
  };

  const state = {
    activeTab: "gondola",
    activeCategory: "",
    lastQuery: "",
    vitrinas: null,
    canasta: null,
    config: null,
  };

  const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute("content") || "";

  // --- Helpers seguros (sin innerHTML con datos externos) ---
  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function clearEl(node) {
    while (node.firstChild) node.removeChild(node.firstChild);
  }

  function fmtCLP(num) {
    const val = Number(num || 0);
    return "$" + Math.round(val).toLocaleString("es-CL");
  }

  function fmtDateCL(dateInput) {
    const d = dateInput ? new Date(dateInput) : new Date();
    const parts = new Intl.DateTimeFormat("es-CL", {
      timeZone: "America/Santiago",
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      hour12: false,
    }).formatToParts(d);
    const map = {};
    for (const p of parts) map[p.type] = p.value;
    return `${map.day}/${map.month}/${map.year} ${map.hour}:${map.minute}:${map.second}`;
  }

  function playChime() {
    try {
      const Ctx = window.AudioContext || window.webkitAudioContext;
      if (!Ctx) return;
      const ctx = new Ctx();
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = "sine";
      osc.frequency.setValueAtTime(587.33, ctx.currentTime);
      osc.frequency.exponentialRampToValueAtTime(880, ctx.currentTime + 0.09);
      gain.gain.setValueAtTime(0.06, ctx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.18);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start();
      osc.stop(ctx.currentTime + 0.19);
    } catch (_) {
      // Ignorar si el navegador bloquea audio antes de interacción
    }
  }

  function showToast(msg) {
    const container = document.getElementById("toastContainer");
    const toast = el("div", "toast", msg);
    container.appendChild(toast);
    setTimeout(() => {
      if (toast.parentNode) toast.parentNode.removeChild(toast);
    }, 3000);
  }

  async function apiFetch(url, options = {}) {
    const opts = { ...options };
    const headers = { ...(opts.headers || {}) };
    const method = (opts.method || "GET").toUpperCase();
    if (["POST", "PUT", "DELETE", "PATCH"].includes(method)) {
      headers["X-CSRF-Token"] = csrfToken;
      if (!headers["Content-Type"] && opts.body) {
        headers["Content-Type"] = "application/json";
      }
    }
    opts.headers = headers;
    const res = await fetch(url, opts);
    if (!res.ok) {
      let detail = `HTTP ${res.status}`;
      try {
        const err = await res.json();
        if (err && err.detail) detail = err.detail;
      } catch (_) {}
      throw new Error(detail);
    }
    return res.json();
  }

  function createProductImg(src, altText) {
    const img = document.createElement("img");
    img.alt = altText || "Producto";
    img.loading = "lazy";
    img.referrerPolicy = "no-referrer";
    img.src = src || "/api/v1/art/oferta.svg";
    img.addEventListener("error", () => {
      if (!img.dataset.fallbackApplied) {
        img.dataset.fallbackApplied = "1";
        img.src = "/api/v1/art/oferta.svg";
      }
    });
    return img;
  }

  // --- Reloj en vivo Chile ---
  function startClock() {
    const clockEl = document.getElementById("chileClock");
    const tick = () => {
      clockEl.textContent = fmtDateCL(new Date());
    };
    tick();
    setInterval(tick, 1000);
  }

  // --- Navegación por pestañas ---
  function switchTab(tabName) {
    state.activeTab = tabName;
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.tab === tabName);
    });
    document.querySelectorAll(".tab-panel").forEach((panel) => {
      panel.classList.toggle("active", panel.id === `tab-${tabName}`);
    });
  }

  // --- Render KPIs y Canasta ---
  function renderCanasta(data) {
    state.canasta = data;
    document.getElementById("navBasketCount").textContent = String(data.total_unidades || 0);

    document.getElementById("kpiMixtaTotal").textContent = fmtCLP(data.total_compra_mixta);
    const extraDiff = data.ahorro_mixta_vs_unico || 0;
    document.getElementById("kpiMixtaSub").textContent =
      extraDiff > 0
        ? `Ahorras ${fmtCLP(extraDiff)} extra vs comprar en 1 solo súper`
        : "Compra óptima seleccionada por producto";

    if (data.ganador_unico) {
      document.getElementById("kpiGanadorUnico").textContent =
        `${data.ganador_unico.tienda_nombre} · ${fmtCLP(data.ganador_unico.total_clp)}`;
      document.getElementById("kpiGanadorSub").textContent =
        `Cubre ${data.ganador_unico.items_encontrados}/${data.total_items_distintos} productos`;
    } else {
      document.getElementById("kpiGanadorUnico").textContent = "Sin productos";
      document.getElementById("kpiGanadorSub").textContent = "Agrega artículos desde la góndola";
    }

    document.getElementById("kpiAhorro").textContent = fmtCLP(data.ahorro_mixta_vs_caro);
    document.getElementById("kpiAhorroSub").textContent = data.mas_caro
      ? `Vs ${data.mas_caro.tienda_nombre} (${fmtCLP(data.mas_caro.total_clp)})`
      : "Agrega productos para comparar";

    const pres = data.presupuesto_objetivo || 45000;
    document.getElementById("kpiPresupuesto").textContent = fmtCLP(pres);
    document.getElementById("budgetInput").value = String(pres);

    const pct = pres > 0 ? Math.min(100, Math.round((data.total_compra_mixta / pres) * 100)) : 0;
    const bar = document.getElementById("kpiBudgetBar");
    bar.style.width = `${pct}%`;
    bar.classList.toggle("over", !data.bajo_presupuesto_mixto);

    const diff = pres - data.total_compra_mixta;
    document.getElementById("kpiBudgetStatus").textContent = data.bajo_presupuesto_mixto
      ? `✅ Bajo presupuesto por ${fmtCLP(diff)}`
      : `⚠️ Te pasas por ${fmtCLP(Math.abs(diff))}`;

    renderBasketList(data);
    renderStoreRanking(data);
    renderSplitPlan(data);
  }

  function renderBasketList(data) {
    const container = document.getElementById("basketItemsList");
    clearEl(container);

    const advice = document.getElementById("budgetAdvice");
    if (data.total_items_distintos === 0) {
      advice.className = "budget-advice";
      advice.textContent = "Tu canasta está vacía. Agrega productos desde la Góndola o carga una Canasta Propuesta.";
      container.appendChild(el("p", "muted", "No hay productos en tu canasta todavía."));
      return;
    }

    if (data.bajo_presupuesto_mixto) {
      advice.className = "budget-advice";
      advice.textContent = `Excelente decisión: con la compra inteligente ahorras ${fmtCLP(data.ahorro_mixta_vs_caro)} y cumples tu presupuesto de ${fmtCLP(data.presupuesto_objetivo)}.`;
    } else {
      const exceso = data.total_compra_mixta - data.presupuesto_objetivo;
      advice.className = "budget-advice over";
      advice.textContent = `Estás ${fmtCLP(exceso)} sobre tu tope. Revisa los productos con mayor subtotal o cambia marcas/cantidades.`;
    }

    for (const item of data.items) {
      const row = el("div", "basket-item-row");
      const info = el("div", "basket-item-info");
      const img = createProductImg(item.imagen_url, item.nombre);
      img.className = "basket-thumb";
      info.appendChild(img);

      const textBox = el("div");
      textBox.appendChild(el("div", "", item.nombre));
      const subText = el(
        "div",
        "muted small-text",
        `Más barato en ${item.mejor_tienda_nombre} (${fmtCLP(item.mejor_precio_unit)} c/u)` +
          (item.ahorro_item > 0 ? ` · Ahorras ${fmtCLP(item.ahorro_item)}` : "")
      );
      textBox.appendChild(subText);
      info.appendChild(textBox);

      const controls = el("div", "basket-item-controls");
      const stepper = el("div", "qty-stepper");
      const btnMinus = el("button", "", "−");
      btnMinus.type = "button";
      btnMinus.addEventListener("click", () => updateQty(item.id, item.cantidad - 1));
      const qtySpan = el("span", "", String(item.cantidad));
      const btnPlus = el("button", "", "+");
      btnPlus.type = "button";
      btnPlus.addEventListener("click", () => updateQty(item.id, item.cantidad + 1));
      stepper.appendChild(btnMinus);
      stepper.appendChild(qtySpan);
      stepper.appendChild(btnPlus);

      const subTotalEl = el("strong", "", fmtCLP(item.subtotal_mejor));
      const btnDel = el("button", "btn btn-danger-ghost btn-sm", "✕");
      btnDel.type = "button";
      btnDel.addEventListener("click", () => deleteItem(item.id));

      controls.appendChild(stepper);
      controls.appendChild(subTotalEl);
      controls.appendChild(btnDel);

      row.appendChild(info);
      row.appendChild(controls);
      container.appendChild(row);
    }
  }

  function renderStoreRanking(data) {
    const list = document.getElementById("storeRankingList");
    clearEl(list);
    if (!data.ranking_tiendas || data.ranking_tiendas.length === 0) {
      list.appendChild(el("p", "muted", "Sin datos comparativos."));
      return;
    }
    const maxTotal = Math.max(...data.ranking_tiendas.map((t) => t.total_clp), 1);
    data.ranking_tiendas.forEach((t, idx) => {
      const row = el("div", `rank-row${idx === 0 ? " winner" : ""}`);
      const top = el("div", "rank-top");
      top.appendChild(
        el("span", "", `${idx === 0 ? "🏆 " : `${idx + 1}. `}${t.tienda_nombre} (${t.items_encontrados} ítems)`)
      );
      top.appendChild(el("span", "", fmtCLP(t.total_clp)));

      const barBg = el("div", "rank-bar-bg");
      const fill = el("div", "rank-bar-fill");
      fill.style.width = `${Math.round((t.total_clp / maxTotal) * 100)}%`;
      fill.style.background = t.color || "#38bdf8";
      barBg.appendChild(fill);

      row.appendChild(top);
      row.appendChild(barBg);
      list.appendChild(row);
    });
  }

  function renderSplitPlan(data) {
    const list = document.getElementById("splitPlanList");
    clearEl(list);
    if (!data.plan_compra_mixta || data.plan_compra_mixta.length === 0) {
      list.appendChild(el("p", "muted", "Agrega productos para generar tu ruta de ahorro."));
      return;
    }
    for (const block of data.plan_compra_mixta) {
      const card = el("div", "split-store-card");
      const head = el("div", "split-store-head");
      const storeLabel = el("span", "", `🛍️ ${block.tienda_nombre}`);
      storeLabel.style.color = block.color || "#34d399";
      head.appendChild(storeLabel);
      head.appendChild(el("span", "", fmtCLP(block.subtotal_tienda)));

      const ul = el("ul", "split-store-items");
      for (const p of block.productos) {
        ul.appendChild(el("li", "", `${p.cantidad}x ${p.nombre} — ${fmtCLP(p.subtotal)}`));
      }
      card.appendChild(head);
      card.appendChild(ul);
      list.appendChild(card);
    }
  }

  // --- Vitrinas & Productos ---
  function renderShowcaseCards(items) {
    const grid = document.getElementById("productsGrid");
    clearEl(grid);

    const filtered = items.filter((it) => {
      if (state.activeCategory && it.categoria.toLowerCase() !== state.activeCategory.toLowerCase()) {
        return false;
      }
      if (document.getElementById("chkSoloOfertas").checked && it.descuento_pct <= 0) {
        return false;
      }
      return true;
    });

    document.getElementById("resultsCountBadge").textContent = `${filtered.length} productos comparados`;

    if (filtered.length === 0) {
      grid.appendChild(el("p", "muted", "No se encontraron productos con ese filtro."));
      return;
    }

    for (const item of filtered) {
      const card = el("article", "product-card is-winner");

      const media = el("div", "product-media");
      media.appendChild(createProductImg(item.imagen_url, item.nombre));
      media.appendChild(
        el("span", `ribbon-store ribbon-${item.mejor_tienda}`, `Más barato en ${item.mejor_tienda_nombre}`)
      );
      if (item.descuento_pct > 0) {
        media.appendChild(el("span", "discount-badge", `-${item.descuento_pct}%`));
      }

      const body = el("div", "product-body");
      const metaRow = el("div", "product-meta-row");
      metaRow.appendChild(el("span", "", `${item.marca} · ${item.categoria}`));
      if (item.precio_unidad) {
        metaRow.appendChild(el("span", "unit-pill", item.precio_unidad));
      }

      const title = el("h3", "product-title", item.nombre);

      const priceBlock = el("div", "price-block");
      priceBlock.appendChild(el("span", "price-main", fmtCLP(item.mejor_precio)));
      if (item.precio_normal_ganador > item.mejor_precio) {
        priceBlock.appendChild(el("span", "price-old", fmtCLP(item.precio_normal_ganador)));
      }
      if (item.etiqueta_oferta) {
        priceBlock.appendChild(el("span", "offer-tag", item.etiqueta_oferta));
      }

      const miniComp = el("div", "mini-compare");
      for (const ofr of item.ofertas_tiendas.slice(0, 4)) {
        const row = el("div", `mini-compare-row${ofr.es_ganador ? " win" : ""}`);
        row.appendChild(el("span", "", `${ofr.es_ganador ? "✓ " : ""}${ofr.tienda_nombre}`));
        row.appendChild(el("span", "", fmtCLP(ofr.precio_efectivo)));
        miniComp.appendChild(row);
      }

      const actions = el("div", "product-actions");
      const btnAdd = el("button", "btn btn-primary btn-sm", "+ Canasta");
      btnAdd.type = "button";
      btnAdd.addEventListener("click", () =>
        addToBasket({
          item_key: item.item_key,
          nombre: item.nombre,
          query_busqueda: item.nombre,
          categoria: item.categoria,
          cantidad: 1,
          imagen_url: item.imagen_url,
          unidad_referencia: item.precio_unidad,
        })
      );

      const btnHist = el("button", "btn btn-ghost btn-sm", "📈 Historial");
      btnHist.type = "button";
      btnHist.addEventListener("click", () => openHistoryModal({ nombre: item.nombre }));

      actions.appendChild(btnAdd);
      actions.appendChild(btnHist);

      body.appendChild(metaRow);
      body.appendChild(title);
      body.appendChild(priceBlock);
      body.appendChild(miniComp);
      body.appendChild(actions);

      card.appendChild(media);
      card.appendChild(body);
      grid.appendChild(card);
    }
  }

  function renderLiveSearchCards(payload) {
    const grid = document.getElementById("productsGrid");
    clearEl(grid);

    renderAdapterBadges(payload.adapters || []);
    const productos = payload.productos || [];
    document.getElementById("resultsCountBadge").textContent = `${productos.length} resultados`;
    document.getElementById("gondolaTitle").textContent = `🔎 Resultados para "${payload.query}"`;
    document.getElementById("gondolaSubtitle").textContent = `Comuna: ${payload.comuna} · Ordenados del más barato al más caro`;

    if (productos.length === 0) {
      grid.appendChild(el("p", "muted", "No hubo coincidencias en esta búsqueda. Prueba otro término."));
      return;
    }

    for (const p of productos) {
      const card = el("article", `product-card${p.es_mas_barato ? " is-winner" : ""}`);
      const media = el("div", "product-media");
      media.appendChild(createProductImg(p.imagen_url, p.nombre));
      media.appendChild(
        el(
          "span",
          `ribbon-store ribbon-${p.tienda}`,
          `${p.es_mas_barato ? "🏆 " : ""}${p.tienda_nombre}`
        )
      );
      if (p.descuento_pct > 0) {
        media.appendChild(el("span", "discount-badge", `-${p.descuento_pct}%`));
      }

      const body = el("div", "product-body");
      const metaRow = el("div", "product-meta-row");
      metaRow.appendChild(el("span", "", `${p.marca || p.tienda_nombre} · ${p.origen === "live" ? "En vivo" : "Catálogo"}`));
      if (p.precio_unidad) {
        metaRow.appendChild(el("span", "unit-pill", p.precio_unidad));
      }

      const title = el("h3", "product-title", p.nombre);
      const priceBlock = el("div", "price-block");
      priceBlock.appendChild(el("span", "price-main", fmtCLP(p.precio_efectivo)));
      if (p.precio_normal > p.precio_efectivo) {
        priceBlock.appendChild(el("span", "price-old", fmtCLP(p.precio_normal)));
      }
      if (p.etiqueta_oferta) {
        priceBlock.appendChild(el("span", "offer-tag", p.etiqueta_oferta));
      }

      const actions = el("div", "product-actions");
      const btnAdd = el("button", "btn btn-primary btn-sm", "+ Canasta");
      btnAdd.type = "button";
      btnAdd.addEventListener("click", () =>
        addToBasket({
          item_key: p.item_key || `${p.tienda}-${p.sku}`,
          nombre: p.nombre,
          query_busqueda: payload.query || p.nombre,
          categoria: p.categoria || "Despensa",
          cantidad: 1,
          imagen_url: p.imagen_url,
          unidad_referencia: p.precio_unidad,
        })
      );

      const btnHist = el("button", "btn btn-ghost btn-sm", "📈 Historial");
      btnHist.type = "button";
      btnHist.addEventListener("click", () => openHistoryModal({ tienda: p.tienda, sku: p.sku, nombre: p.nombre }));

      actions.appendChild(btnAdd);
      actions.appendChild(btnHist);

      body.appendChild(metaRow);
      body.appendChild(title);
      body.appendChild(priceBlock);
      body.appendChild(actions);

      card.appendChild(media);
      card.appendChild(body);
      grid.appendChild(card);
    }
  }

  function renderAdapterBadges(adapters) {
    const strip = document.getElementById("adaptersStrip");
    clearEl(strip);
    for (const a of adapters) {
      const pill = el("span", "adapter-pill");
      const dotClass = a.ok ? (a.origen === "live" ? "dot-live" : "dot-cat") : "dot-warn";
      pill.appendChild(el("span", `dot ${dotClass}`));
      pill.appendChild(el("span", "", `${STORE_NAMES[a.tienda] || a.tienda}: ${a.detalle || "Listo"}`));
      strip.appendChild(pill);
    }
  }

  function renderSuggestedBaskets(vitrinas) {
    const grid = document.getElementById("suggestedBasketsGrid");
    clearEl(grid);
    const catalogMap = new Map((vitrinas.destacados || []).map((d) => [d.item_key, d]));

    for (const sug of vitrinas.canastas_sugeridas || []) {
      const card = el("article", "suggested-card");
      const head = el("div", "suggested-head");
      head.appendChild(el("div", "suggested-icon", sug.icono));
      const headInfo = el("div");
      headInfo.appendChild(el("h3", "", sug.titulo));
      headInfo.appendChild(el("p", "muted", sug.descripcion));
      head.appendChild(headInfo);

      const pills = el("div", "suggested-pills");
      let estTotal = 0;
      for (const it of sug.items) {
        const ref = catalogMap.get(it.item_key);
        const label = ref ? `${it.cantidad}x ${ref.nombre}` : `${it.cantidad}x ${it.item_key}`;
        if (ref) estTotal += ref.mejor_precio * it.cantidad;
        pills.appendChild(el("span", "item-chip", label));
      }

      const footer = el("div", "modal-footer");
      footer.appendChild(el("strong", "", `Desde ${fmtCLP(estTotal)} (Compra Mixta)`));
      const btnLoad = el("button", "btn btn-primary", "🛒 Cargar y Comparar");
      btnLoad.type = "button";
      btnLoad.addEventListener("click", async () => {
        try {
          const res = await apiFetch(`/api/v1/canasta/sugerida/${encodeURIComponent(sug.id)}?reemplazar=true`, {
            method: "POST",
          });
          renderCanasta(res);
          playChime();
          showToast(`Canasta "${sug.titulo}" cargada en Mi Canasta`);
          switchTab("canasta");
        } catch (err) {
          showToast(`Error: ${err.message}`);
        }
      });
      footer.appendChild(btnLoad);

      card.appendChild(head);
      card.appendChild(pills);
      card.appendChild(footer);
      grid.appendChild(card);
    }
  }

  // --- Acciones Canasta ---
  async function addToBasket(payload) {
    try {
      const res = await apiFetch("/api/v1/canasta/items", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      renderCanasta(res);
      playChime();
      showToast(`Agregado a tu canasta: ${payload.nombre}`);
    } catch (err) {
      showToast(`No se pudo agregar: ${err.message}`);
    }
  }

  async function updateQty(itemId, qty) {
    try {
      const res = await apiFetch(`/api/v1/canasta/items/${itemId}`, {
        method: "PUT",
        body: JSON.stringify({ cantidad: Math.max(0, qty) }),
      });
      renderCanasta(res);
    } catch (err) {
      showToast(`Error actualizando cantidad: ${err.message}`);
    }
  }

  async function deleteItem(itemId) {
    try {
      const res = await apiFetch(`/api/v1/canasta/items/${itemId}`, {
        method: "DELETE",
      });
      renderCanasta(res);
    } catch (err) {
      showToast(`Error al quitar ítem: ${err.message}`);
    }
  }

  // --- Modal Historial de Precios (SVG puro sin librerías externas) ---
  async function openHistoryModal({ tienda, sku, nombre }) {
    const modal = document.getElementById("historyModal");
    modal.classList.remove("hidden");
    document.getElementById("historyModalTitle").textContent = `📈 Historial: ${nombre || sku}`;
    document.getElementById("historyModalSub").textContent = "Cargando serie de tiempo desde SQLite...";

    const params = new URLSearchParams();
    if (nombre) params.set("nombre", nombre.split(" ").slice(0, 3).join(" "));
    else {
      if (tienda) params.set("tienda", tienda);
      if (sku) params.set("sku", sku);
    }

    try {
      const data = await apiFetch(`/api/v1/historial?${params.toString()}`);
      renderHistoryChartAndTable(data.series || []);
    } catch (err) {
      document.getElementById("historyModalSub").textContent = `Error: ${err.message}`;
    }
  }

  function renderHistoryChartAndTable(series) {
    const statsRow = document.getElementById("historyStatsRow");
    const chartWrap = document.getElementById("historyChartWrap");
    const tableWrap = document.getElementById("historyTableWrap");
    clearEl(statsRow);
    clearEl(chartWrap);
    clearEl(tableWrap);

    if (!series.length) {
      document.getElementById("historyModalSub").textContent = "Aún no hay snapshots suficientes para este producto.";
      return;
    }

    document.getElementById("historyModalSub").textContent = `${series.length} registros históricos en SQLite WAL`;

    const prices = series.map((s) => s.precio_efectivo);
    const minP = Math.min(...prices);
    const maxP = Math.max(...prices);
    const lastP = prices[prices.length - 1];

    [
      ["Mínimo Histórico", fmtCLP(minP)],
      ["Máximo Registrado", fmtCLP(maxP)],
      ["Último Precio", fmtCLP(lastP)],
    ].forEach(([lbl, val]) => {
      const box = el("div", "history-stat-box");
      box.appendChild(el("div", "muted small-text", lbl));
      box.appendChild(el("strong", "", val));
      statsRow.appendChild(box);
    });

    // Agrupar por tienda para trazar líneas SVG
    const byStore = new Map();
    for (const row of series) {
      if (!byStore.has(row.tienda)) byStore.set(row.tienda, []);
      byStore.get(row.tienda).push(row);
    }

    const svgNS = "http://www.w3.org/2000/svg";
    const W = 720;
    const H = 220;
    const padL = 62;
    const padR = 20;
    const padT = 16;
    const padB = 28;
    const svg = document.createElementNS(svgNS, "svg");
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.style.width = "100%";
    svg.style.height = "auto";

    const yMin = Math.floor(minP * 0.94);
    const yMax = Math.ceil(maxP * 1.04) || yMin + 100;

    // Líneas guía horizontales
    for (let i = 0; i <= 3; i++) {
      const ratio = i / 3;
      const y = padT + (H - padT - padB) * (1 - ratio);
      const val = Math.round(yMin + (yMax - yMin) * ratio);
      const line = document.createElementNS(svgNS, "line");
      line.setAttribute("x1", String(padL));
      line.setAttribute("x2", String(W - padR));
      line.setAttribute("y1", String(y));
      line.setAttribute("y2", String(y));
      line.setAttribute("stroke", "rgba(148,163,184,0.18)");
      svg.appendChild(line);

      const txt = document.createElementNS(svgNS, "text");
      txt.setAttribute("x", String(padL - 8));
      txt.setAttribute("y", String(y + 4));
      txt.setAttribute("text-anchor", "end");
      txt.setAttribute("fill", "#94a3b8");
      txt.setAttribute("font-size", "11");
      txt.textContent = fmtCLP(val);
      svg.appendChild(txt);
    }

    byStore.forEach((pts, tienda) => {
      const color = STORE_COLORS[tienda] || "#22d3ee";
      const n = Math.max(pts.length - 1, 1);
      const coords = pts.map((pt, idx) => {
        const x = padL + ((W - padL - padR) * idx) / n;
        const y = padT + (H - padT - padB) * (1 - (pt.precio_efectivo - yMin) / Math.max(yMax - yMin, 1));
        return `${x.toFixed(1)},${y.toFixed(1)}`;
      });

      const poly = document.createElementNS(svgNS, "polyline");
      poly.setAttribute("fill", "none");
      poly.setAttribute("stroke", color);
      poly.setAttribute("stroke-width", "2.4");
      poly.setAttribute("points", coords.join(" "));
      svg.appendChild(poly);
    });

    chartWrap.appendChild(svg);

    // Leyenda por tienda
    const legend = el("div", "adapters-strip");
    legend.style.marginTop = "8px";
    byStore.forEach((pts, tienda) => {
      const last = pts[pts.length - 1];
      const pill = el("span", "adapter-pill");
      const dot = el("span", "dot");
      dot.style.background = STORE_COLORS[tienda] || "#22d3ee";
      pill.appendChild(dot);
      pill.appendChild(el("span", "", `${STORE_NAMES[tienda] || tienda}: ${fmtCLP(last.precio_efectivo)}`));
      legend.appendChild(pill);
    });
    chartWrap.appendChild(legend);

    // Tabla últimas observaciones (DD/MM/YYYY HH:MM:SS)
    const table = el("table", "history-table");
    const thead = el("thead");
    const htr = el("tr");
    ["Fecha (Chile)", "Supermercado", "Normal", "Efectivo"].forEach((h) => htr.appendChild(el("th", "", h)));
    thead.appendChild(htr);
    table.appendChild(thead);

    const tbody = el("tbody");
    series.slice(-12).reverse().forEach((r) => {
      const tr = el("tr");
      tr.appendChild(el("td", "", r.fecha_cl || fmtDateCL(r.fecha_consulta)));
      tr.appendChild(el("td", "", STORE_NAMES[r.tienda] || r.tienda));
      tr.appendChild(el("td", "", fmtCLP(r.precio_normal)));
      tr.appendChild(el("td", "", fmtCLP(r.precio_efectivo)));
      tbody.appendChild(tr);
    });
    table.appendChild(tbody);
    tableWrap.appendChild(table);
  }

  // --- Configuración & Carga Inicial ---
  async function loadInitialData() {
    try {
      const [health, vitrinas, canasta] = await Promise.all([
        apiFetch("/api/health"),
        apiFetch("/api/v1/vitrinas"),
        apiFetch("/api/v1/canasta"),
      ]);
      state.vitrinas = vitrinas;
      document.getElementById("comunaBadge").textContent = `📍 ${health.comuna || "Santiago"}`;
      renderCanasta(canasta);
      renderShowcaseCards(vitrinas.destacados || []);
      renderSuggestedBaskets(vitrinas);
      renderAdapterBadges(
        (vitrinas.tiendas || []).map((t) => ({
          tienda: t.id,
          ok: true,
          origen: health.keys_configuradas?.[t.id] ? "live" : "catalogo",
          detalle: health.keys_configuradas?.[t.id] ? "Conectado" : "Catálogo base",
        }))
      );
    } catch (err) {
      showToast(`Error cargando datos iniciales: ${err.message}`);
    }
  }

  async function runSearch(query) {
    const q = (query || "").trim();
    if (!q) {
      if (state.vitrinas) {
        document.getElementById("gondolaTitle").textContent = "🏷️ Top Ofertas y Dónde Conviene Comprar Hoy";
        document.getElementById("gondolaSubtitle").textContent =
          "Comparamos precio efectivo, descuento tarjeta/club y valor por kg o litro.";
        renderShowcaseCards(state.vitrinas.destacados || []);
      }
      return;
    }

    state.lastQuery = q;
    const soloOfertas = document.getElementById("chkSoloOfertas").checked;
    const btn = document.getElementById("btnBuscar");
    btn.disabled = true;
    btn.textContent = "Consultando...";
    try {
      const params = new URLSearchParams({
        q,
        categoria: state.activeCategory,
        solo_ofertas: String(soloOfertas),
        guardar: "true",
      });
      const payload = await apiFetch(`/api/v1/buscar?${params.toString()}`);
      renderLiveSearchCards(payload);
    } catch (err) {
      showToast(`Error en búsqueda: ${err.message}`);
    } finally {
      btn.disabled = false;
      btn.textContent = "Comparar en 5 Súper";
    }
  }

  function wireEvents() {
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });

    document.getElementById("searchForm").addEventListener("submit", (e) => {
      e.preventDefault();
      runSearch(document.getElementById("searchInput").value);
    });

    document.getElementById("btnResetVitrina").addEventListener("click", () => {
      document.getElementById("searchInput").value = "";
      state.lastQuery = "";
      state.activeCategory = "";
      document.querySelectorAll(".cat-chip").forEach((c) => c.classList.toggle("active", c.dataset.cat === ""));
      runSearch("");
    });

    document.querySelectorAll(".cat-chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        state.activeCategory = chip.dataset.cat || "";
        document.querySelectorAll(".cat-chip").forEach((c) => c.classList.toggle("active", c === chip));
        if (state.lastQuery) {
          runSearch(state.lastQuery);
        } else if (state.vitrinas) {
          renderShowcaseCards(state.vitrinas.destacados || []);
        }
      });
    });

    document.getElementById("chkSoloOfertas").addEventListener("change", () => {
      if (state.lastQuery) runSearch(state.lastQuery);
      else if (state.vitrinas) renderShowcaseCards(state.vitrinas.destacados || []);
    });

    document.getElementById("budgetForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const val = parseInt(document.getElementById("budgetInput").value, 10) || 45000;
      try {
        const res = await apiFetch("/api/v1/canasta/presupuesto", {
          method: "POST",
          body: JSON.stringify({ presupuesto_objetivo: val }),
        });
        renderCanasta(res);
        showToast(`Presupuesto objetivo fijado en ${fmtCLP(val)}`);
      } catch (err) {
        showToast(`Error: ${err.message}`);
      }
    });

    document.getElementById("btnVaciarCanasta").addEventListener("click", async () => {
      try {
        const res = await apiFetch("/api/v1/canasta/limpiar", { method: "POST" });
        renderCanasta(res);
        showToast("Canasta vaciada");
      } catch (err) {
        showToast(`Error: ${err.message}`);
      }
    });

    // Modales
    document.getElementById("btnCloseHistory").addEventListener("click", () => {
      document.getElementById("historyModal").classList.add("hidden");
    });

    document.getElementById("btnOpenConfig").addEventListener("click", async () => {
      document.getElementById("configModal").classList.remove("hidden");
      try {
        const cfg = await apiFetch("/api/v1/config");
        document.getElementById("cfgComuna").value = cfg.comuna || "Santiago";
        document.getElementById("cfgModo").value = cfg.modo_busqueda || "hibrido";
        document.getElementById("cfgStatusMsg").textContent =
          `Jumbo Key: ${cfg.jumbo_api_key_set ? "✅" : "Sin configurar"} · Lider: ${cfg.lider_cookie_set ? "✅" : "Base"} · aCuenta: ${cfg.acuenta_cookie_set ? "✅" : "Base"}`;
      } catch (_) {}
    });

    document.getElementById("btnCloseConfig").addEventListener("click", () => {
      document.getElementById("configModal").classList.add("hidden");
    });

    document.getElementById("configForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const payload = {
        comuna: document.getElementById("cfgComuna").value,
        modo_busqueda: document.getElementById("cfgModo").value,
      };
      const jk = document.getElementById("cfgJumboKey").value.trim();
      const lc = document.getElementById("cfgLiderCookie").value.trim();
      const ac = document.getElementById("cfgAcuentaCookie").value.trim();
      if (jk) payload.jumbo_api_key = jk;
      if (lc) payload.lider_cookie = lc;
      if (ac) payload.acuenta_cookie = ac;

      try {
        const res = await apiFetch("/api/v1/config", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        document.getElementById("comunaBadge").textContent = `📍 ${res.comuna}`;
        document.getElementById("configModal").classList.add("hidden");
        showToast("Configuración guardada correctamente");
        loadInitialData();
      } catch (err) {
        showToast(`Error guardando configuración: ${err.message}`);
      }
    });
  }

  startClock();
  wireEvents();
  loadInitialData();
})();
