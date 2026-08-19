// Gaurya Farm Dashboard — renders /api/data into KPI cards, charts & tables.

(function () {
  const openBtn = document.getElementById("openUpload");
  const closeBtn = document.getElementById("closeUpload");
  const panel = document.getElementById("uploadPanel");
  if (openBtn) openBtn.addEventListener("click", () => panel.classList.toggle("hidden"));
  if (closeBtn) closeBtn.addEventListener("click", () => panel.classList.add("hidden"));

  const hasData = JSON.parse(document.getElementById("hasDataFlag").textContent);
  if (!hasData) return;

  const PALETTE = {
    gold: "#cf9a3d",
    teal: "#5f8f7f",
    blue: "#4d7791",
    rust: "#af5030",
    ink: "#262b20",
    inkSoft: "#5c6350",
    grid: "rgba(38,43,32,0.08)",
  };

  Chart.defaults.font.family = "'Inter', sans-serif";
  Chart.defaults.color = PALETTE.inkSoft;
  Chart.defaults.font.size = 11.5;

  fetch("/api/data")
    .then((r) => r.json())
    .then((data) => {
      if (data.empty) return;
      render(data);
    })
    .catch((err) => {
      const root = document.getElementById("dataRoot");
      root.innerHTML = `<p style="color:#f5efdd">Could not load dashboard data: ${err}</p>`;
    });

  function el(tag, cls, html) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (html !== undefined) e.innerHTML = html;
    return e;
  }

  function fmtNum(n) {
    if (n === null || n === undefined) return "—";
    return Number(n).toLocaleString("en-IN", { maximumFractionDigits: 1 });
  }

  function render(data) {
    const root = document.getElementById("dataRoot");
    root.innerHTML = "";

    // ---------- KPI row ----------
    const kpis = data.kpis || {};
    const kpiDefs = [
      { label: "Total cattle", value: fmtNum(kpis.total_cattle), accent: "teal" },
      { label: "Avg milk / day (7d)", value: fmtNum(kpis.avg_milk_last7), unit: "L", accent: "blue" },
      { label: `Latest milk${kpis.latest_milk_date ? " · " + kpis.latest_milk_date : ""}`, value: fmtNum(kpis.latest_milk_total), unit: "L", accent: "gold" },
      { label: "Dues outstanding", value: "₹" + fmtNum(kpis.total_due), accent: "rust" },
      { label: "Dues collected", value: "₹" + fmtNum(kpis.total_collected), accent: "teal" },
      { label: "Feed items low", value: fmtNum(kpis.feed_items_low), accent: "rust" },
    ];
    const kpiGrid = el("div", "kpi-grid");
    kpiDefs.forEach((k) => {
      const card = el("div", "kpi-card ledger-surface");
      card.appendChild(el("div", `kpi-accent ${k.accent}`));
      card.appendChild(el("p", "kpi-label", k.label));
      card.appendChild(el("p", "kpi-value", `${k.value}${k.unit ? `<span class="unit">${k.unit}</span>` : ""}`));
      kpiGrid.appendChild(card);
    });
    root.appendChild(kpiGrid);

    // ---------- Milk & Sales ----------
    root.appendChild(el("div", "section-title", "Milk Production &amp; Sales"));
    const grid1 = el("div", "card-grid");
    grid1.appendChild(chartCard(
      "Daily milk production", "Morning vs. evening yield, litres",
      "milkTrendChart", true
    ));
    grid1.appendChild(chartCard(
      "Milk sales vs. self-use", "Litres sold to market vs. kept for farm/home use",
      "salesChart", false
    ));
    root.appendChild(grid1);

    // ---------- Dairy products ----------
    root.appendChild(el("div", "section-title", "Buttermilk &amp; Ghee"));
    const grid2 = el("div", "card-grid");
    grid2.appendChild(chartCard("Buttermilk production", "Loose vs. pouch, litres/day", "buttermilkChart", false));
    grid2.appendChild(chartCard("Ghee output", "Kilograms produced per day", "gheeChart", false));
    root.appendChild(grid2);

    // ---------- Herd ----------
    root.appendChild(el("div", "section-title", "Herd Composition"));
    const grid3 = el("div", "card-grid");
    grid3.appendChild(chartCard("Breed mix", "Share of herd by breed", "breedChart", false));
    grid3.appendChild(chartCard("Pregnancy status", "Current herd pregnancy status", "pregChart", false));
    root.appendChild(grid3);

    // ---------- Health ----------
    const hasCowDisease = data.cow_disease_counts && Object.keys(data.cow_disease_counts).length;
    const hasCalfDisease = data.calf_disease_counts && Object.keys(data.calf_disease_counts).length;
    if (hasCowDisease || hasCalfDisease) {
      root.appendChild(el("div", "section-title", "Health &amp; Treatment"));
      const grid4 = el("div", "card-grid");
      if (hasCowDisease) grid4.appendChild(chartCard("Cow disease frequency", "Logged treatment cases by condition", "cowDiseaseChart", false));
      if (hasCalfDisease) grid4.appendChild(chartCard("Calf disease frequency", "Logged treatment cases by condition", "calfDiseaseChart", false));
      root.appendChild(grid4);
    }

    // ---------- Dues table ----------
    root.appendChild(el("div", "section-title", "Vendor Dues"));
    const duesCard = el("div", "chart-card ledger-surface full");
    duesCard.appendChild(el("h3", null, "Top outstanding vendors"));
    duesCard.appendChild(el("p", "chart-note", "Vendors with the largest unpaid balance, from the Payment Due Report."));
    const vendors = (data.dues && data.dues.top_vendors_due) || [];
    if (vendors.length) {
      const table = el("table", "data-table");
      table.innerHTML = `<thead><tr><th>Vendor</th><th class="num">Due (₹)</th></tr></thead>`;
      const tbody = el("tbody");
      vendors.forEach((v) => {
        const tr = el("tr", null, `<td>${v.vendor}</td><td class="num">₹${fmtNum(v.due)}</td>`);
        tbody.appendChild(tr);
      });
      table.appendChild(tbody);
      duesCard.appendChild(table);
    } else {
      duesCard.appendChild(el("p", "chart-note", "No vendor due records found."));
    }
    root.appendChild(duesCard);

    // ---------- Feed inventory table ----------
    root.appendChild(el("div", "section-title", "Feed Inventory"));
    const feedCard = el("div", "chart-card ledger-surface full");
    feedCard.appendChild(el("h3", null, "Stock on hand"));
    feedCard.appendChild(el("p", "chart-note", "Items under 100 kg/units are flagged low."));
    const feed = data.feed || [];
    if (feed.length) {
      const table = el("table", "data-table");
      table.innerHTML = `<thead><tr><th>Feed</th><th class="num">Opening</th><th class="num">Received</th><th class="num">Used</th><th class="num">Balance</th><th>Status</th></tr></thead>`;
      const tbody = el("tbody");
      feed.forEach((f) => {
        const low = (f.balance ?? 0) < 100;
        const tr = el("tr", null,
          `<td>${f.name}</td><td class="num">${fmtNum(f.opening)}</td><td class="num">${fmtNum(f.received)}</td><td class="num">${fmtNum(f.used)}</td><td class="num">${fmtNum(f.balance)}</td>
           <td><span class="tag ${low ? "low" : "ok"}">${low ? "Low" : "OK"}</span></td>`);
        tbody.appendChild(tr);
      });
      table.appendChild(tbody);
      feedCard.appendChild(table);
    } else {
      feedCard.appendChild(el("p", "chart-note", "No feed inventory records found."));
    }
    root.appendChild(feedCard);

    // ---------- Now build the charts ----------
    buildCharts(data);

    // footer timestamp
    const meta = data.meta || {};
    document.getElementById("lastUpdated").textContent = meta.uploaded_at
      ? `Data from "${meta.source_file}" · uploaded ${new Date(meta.uploaded_at).toLocaleString()}`
      : "";
  }

  function chartCard(title, note, canvasId, tall) {
    const card = el("div", "chart-card ledger-surface");
    card.appendChild(el("h3", null, title));
    card.appendChild(el("p", "chart-note", note));
    const wrap = el("div", `chart-wrap${tall ? " tall" : ""}`);
    const canvas = document.createElement("canvas");
    canvas.id = canvasId;
    wrap.appendChild(canvas);
    card.appendChild(wrap);
    return card;
  }

  function buildCharts(data) {
    const milk = data.milk_trend || [];
    mkChart("milkTrendChart", {
      type: "line",
      data: {
        labels: milk.map((r) => r.date),
        datasets: [
          { label: "Morning", data: milk.map((r) => r.morning), borderColor: PALETTE.gold, backgroundColor: PALETTE.gold, tension: 0.3, pointRadius: 0, borderWidth: 2 },
          { label: "Evening", data: milk.map((r) => r.evening), borderColor: PALETTE.blue, backgroundColor: PALETTE.blue, tension: 0.3, pointRadius: 0, borderWidth: 2 },
          { label: "Total", data: milk.map((r) => r.total), borderColor: PALETTE.teal, backgroundColor: PALETTE.teal, tension: 0.3, pointRadius: 0, borderWidth: 2, borderDash: [4, 3] },
        ],
      },
      options: lineOpts(),
    });

    const sales = data.sales_trend || [];
    mkChart("salesChart", {
      type: "bar",
      data: {
        labels: sales.map((r) => r.date),
        datasets: [
          { label: "Sold", data: sales.map((r) => r.sale), backgroundColor: PALETTE.gold },
          { label: "Self-use", data: sales.map((r) => r.self_use), backgroundColor: PALETTE.teal },
        ],
      },
      options: barOpts(true),
    });

    const bm = data.buttermilk_trend || [];
    mkChart("buttermilkChart", {
      type: "bar",
      data: {
        labels: bm.map((r) => r.date),
        datasets: [
          { label: "Loose", data: bm.map((r) => r.loose), backgroundColor: PALETTE.blue },
          { label: "Pouch", data: bm.map((r) => r.pouch), backgroundColor: PALETTE.gold },
        ],
      },
      options: barOpts(true),
    });

    const ghee = data.ghee_trend || [];
    mkChart("gheeChart", {
      type: "line",
      data: {
        labels: ghee.map((r) => r.date),
        datasets: [{ label: "Ghee (kg)", data: ghee.map((r) => r.ghee), borderColor: PALETTE.rust, backgroundColor: "rgba(175,80,48,0.15)", fill: true, tension: 0.3, pointRadius: 0, borderWidth: 2 }],
      },
      options: lineOpts(),
    });

    const herd = data.herd || {};
    const breeds = herd.breed_counts || {};
    mkChart("breedChart", {
      type: "doughnut",
      data: {
        labels: Object.keys(breeds),
        datasets: [{ data: Object.values(breeds), backgroundColor: [PALETTE.gold, PALETTE.teal, PALETTE.blue, PALETTE.rust, "#8a8465"] }],
      },
      options: pieOpts(),
    });

    const preg = data.pregnancy_status || {};
    mkChart("pregChart", {
      type: "doughnut",
      data: {
        labels: Object.keys(preg),
        datasets: [{ data: Object.values(preg), backgroundColor: [PALETTE.teal, PALETTE.gold, PALETTE.rust, PALETTE.blue] }],
      },
      options: pieOpts(),
    });

    const cowD = data.cow_disease_counts || {};
    if (Object.keys(cowD).length) {
      mkChart("cowDiseaseChart", {
        type: "bar",
        data: { labels: Object.keys(cowD), datasets: [{ label: "Cases", data: Object.values(cowD), backgroundColor: PALETTE.rust }] },
        options: { ...barOpts(false), indexAxis: "y" },
      });
    }
    const calfD = data.calf_disease_counts || {};
    if (Object.keys(calfD).length) {
      mkChart("calfDiseaseChart", {
        type: "bar",
        data: { labels: Object.keys(calfD), datasets: [{ label: "Cases", data: Object.values(calfD), backgroundColor: PALETTE.blue }] },
        options: { ...barOpts(false), indexAxis: "y" },
      });
    }
  }

  function mkChart(id, config) {
    const ctx = document.getElementById(id);
    if (!ctx) return;
    new Chart(ctx, config);
  }

  function lineOpts() {
    return {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      plugins: { legend: { position: "bottom", labels: { boxWidth: 10, boxHeight: 10 } } },
      scales: {
        x: { grid: { display: false }, ticks: { maxTicksLimit: 8 } },
        y: { grid: { color: PALETTE.grid }, beginAtZero: true },
      },
    };
  }
  function barOpts(stacked) {
    return {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { position: "bottom", labels: { boxWidth: 10, boxHeight: 10 } } },
      scales: {
        x: { grid: { display: false }, stacked, ticks: { maxTicksLimit: 8 } },
        y: { grid: { color: PALETTE.grid }, stacked, beginAtZero: true },
      },
    };
  }
  function pieOpts() {
    return {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { position: "bottom", labels: { boxWidth: 10, boxHeight: 10 } } },
    };
  }
})();
