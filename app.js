/* ============================================================================
   BELLESAVON - aplicație Android (PWA) pentru rețete, inventar și costuri
   Oglindește logica aplicației desktop (Python/Tkinter/SQLite):
   - Materiale & Inventar (CRUD, alertă stoc minim)
   - Rețete & Calculator (SAP NaOH/KOH, superfat, apă, puritate alcalin, adaos comercial)
   - Producție (înregistrare lot -> scade stoc, anulare lot -> restaurează stoc)
   - Rapoarte (stoc sub minim, valoare inventar, cost/preț per rețetă)

   Persistență: localStorage, cheia "bellesavon_db_v1".
   NOTĂ: dacă rulezi acest fișier direct în browser (deschis de pe telefon sau
   instalat ca aplicație/PWA), localStorage funcționează normal și păstrează
   datele între sesiuni. Dacă doar previzualizezi fișierul în interfața Claude,
   preview-ul poate rula într-un mod izolat unde stocarea nu persistă -
   descarcă și deschide fișierul direct în Chrome pentru comportamentul real.
   ============================================================================ */

const STORAGE_KEY = "bellesavon_db_v1";

/* ---------------------------------------------------------------------------
   SEED: aceeași listă de materiale ca în aplicația desktop (SAP NaOH/KOH)
   --------------------------------------------------------------------------- */
const SEED_MATERIALE = [
  // nume, categorie, unitate, cost, stoc, stoc_minim, sap_naoh, sap_koh
  ["Unt de Aloe Vera", "ulei", "g", 0, 0, 0, 0.1788, 0.2518],
  ["Ulei de Aloe Vera", "ulei", "g", 0, 0, 0, 0.1421, 0.2001],
  ["Ulei de migdale", "ulei", "g", 0, 0, 0, 0.1367, 0.1925],
  ["Ulei de caise (sâmburi)", "ulei", "g", 0, 0, 0, 0.1378, 0.1941],
  ["Unt de avocado", "ulei", "g", 0, 0, 0, 0.1339, 0.1886],
  ["Ulei de avocado", "ulei", "g", 0, 0, 0, 0.1337, 0.1883],
  ["Ulei de babassu", "ulei", "g", 0, 0, 0, 0.1749, 0.2463],
  ["Ceară de albine", "ulei", "g", 0, 0, 0, 0.0689, 0.0970],
  ["Ulei de limba-mielului (borage)", "ulei", "g", 0, 0, 0, 0.1339, 0.1886],
  ["Ceară de candelilla", "ulei", "g", 0, 0, 0, 0.0322, 0.0454],
  ["Ulei de canola", "ulei", "g", 0, 0, 0, 0.1328, 0.1870],
  ["Ulei de ricin", "ulei", "g", 0, 0, 0, 0.1286, 0.1811],
  ["Ulei de sâmburi de cireșe", "ulei", "g", 0, 0, 0, 0.1389, 0.1956],
  ["Grăsime de pui", "ulei", "g", 0, 0, 0, 0.1356, 0.1910],
  ["Unt de cacao", "ulei", "g", 0, 0, 0, 0.1378, 0.1941],
  ["Ulei de cocos (rafinat)", "ulei", "g", 0, 0, 0, 0.1910, 0.2690],
  ["Ulei de cocos fracționat (100% saturat)", "ulei", "g", 0, 0, 0, 0.2321, 0.3269],
  ["Ulei de porumb", "ulei", "g", 0, 0, 0, 0.1368, 0.1927],
  ["Ulei de bumbac", "ulei", "g", 0, 0, 0, 0.1387, 0.1954],
  ["Ulei de emu", "ulei", "g", 0, 0, 0, 0.1377, 0.1939],
  ["Ulei de luminiță (evening primrose)", "ulei", "g", 0, 0, 0, 0.1362, 0.1918],
  ["Ulei de in (flaxseed)", "ulei", "g", 0, 0, 0, 0.1358, 0.1913],
  ["Grăsime de capră", "ulei", "g", 0, 0, 0, 0.1382, 0.1946],
  ["Grăsime de gâscă", "ulei", "g", 0, 0, 0, 0.1349, 0.1900],
  ["Ulei din sâmburi de struguri", "ulei", "g", 0, 0, 0, 0.1321, 0.1861],
  ["Ulei de alune (hazelnut)", "ulei", "g", 0, 0, 0, 0.1369, 0.1928],
  ["Ulei de cânepă", "ulei", "g", 0, 0, 0, 0.1359, 0.1914],
  ["Ulei de jojoba", "ulei", "g", 0, 0, 0, 0.0695, 0.0979],
  ["Unt de shea (Karite)", "ulei", "g", 0, 0, 0, 0.1296, 0.1825],
  ["Ulei de nuci de macadamia", "ulei", "g", 0, 0, 0, 0.1391, 0.1959],
  ["Lanolină", "ulei", "g", 0, 0, 0, 0.0748, 0.1054],
  ["Untură de porc (lard)", "ulei", "g", 0, 0, 0, 0.1399, 0.1970],
  ["Grăsime din lapte", "ulei", "g", 0, 0, 0, 0.1599, 0.2252],
  ["Ulei de nucă tahitiană (monoï)", "ulei", "g", 0, 0, 0, 0.1796, 0.2530],
  ["Ulei de neem", "ulei", "g", 0, 0, 0, 0.1372, 0.1932],
  ["Ulei de măsline", "ulei", "g", 0, 0, 0, 0.1353, 0.1906],
  ["Ulei de palmiste (palm kernel)", "ulei", "g", 0, 0, 0, 0.1777, 0.2503],
  ["Ulei de palmier", "ulei", "g", 0, 0, 0, 0.1420, 0.2000],
  ["Ulei din sâmburi de piersici", "ulei", "g", 0, 0, 0, 0.1361, 0.1917],
  ["Ulei de arahide", "ulei", "g", 0, 0, 0, 0.1367, 0.1925],
  ["Ulei din semințe de dovleac", "ulei", "g", 0, 0, 0, 0.1389, 0.1956],
  ["Ulei de tărâțe de orez", "ulei", "g", 0, 0, 0, 0.1284, 0.1808],
  ["Ulei de șofrănel (safflower)", "ulei", "g", 0, 0, 0, 0.1374, 0.1935],
  ["Ulei de susan", "ulei", "g", 0, 0, 0, 0.1336, 0.1882],
  ["Ulei de soia", "ulei", "g", 0, 0, 0, 0.1359, 0.1914],
  ["Ulei de floarea-soarelui", "ulei", "g", 0, 0, 0, 0.1358, 0.1913],
  ["Seu de vită (tallow)", "ulei", "g", 0, 0, 0, 0.1419, 0.1999],
  ["Seu de oaie", "ulei", "g", 0, 0, 0, 0.1384, 0.1949],
  ["Ulei de tamanu", "ulei", "g", 0, 0, 0, 0.1437, 0.2024],
  ["Ulei de nucă (walnut)", "ulei", "g", 0, 0, 0, 0.1349, 0.1900],
  ["Ulei din germeni de grâu", "ulei", "g", 0, 0, 0, 0.1319, 0.1858],
  ["Acid stearic (sursă vegetală)", "ulei", "g", 0, 0, 0, 0.1411, 0.1987],
  ["Acid stearic (sursă animală)", "ulei", "g", 0, 0, 0, 0.1413, 0.1990],
  ["Acid citric", "acid", "g", 0, 0, 0, 0.6246, 0.8761],
  ["Acid lactic (100%)", "acid", "g", 0, 0, 0, 0.4441, 0.6228],
  ["Sodă caustică (NaOH)", "alcalin", "g", 0, 0, 0, 0, 0],
  ["Hidroxid de potasiu (KOH)", "alcalin", "g", 0, 0, 0, 0, 0],
  ["Glicerină", "aditiv", "g", 0, 0, 0, 0, 0],
  ["Ulei esențial lavandă", "aditiv", "ml", 0, 0, 0, 0, 0],
];

function seedMateriale() {
  return SEED_MATERIALE.map((m, i) => ({
    id: i + 1,
    nume: m[0], categorie: m[1], unitate: m[2],
    cost: m[3], stoc: m[4], stoc_minim: m[5],
    sap_naoh: m[6], sap_koh: m[7],
  }));
}

function defaultDB() {
  return {
    nextId: { materiale: SEED_MATERIALE.length + 1, retete: 1, productie: 1 },
    materiale: seedMateriale(),
    retete: [],
    productie: [],
  };
}

/* ---------------------------------------------------------------------------
   PERSISTENȚĂ
   --------------------------------------------------------------------------- */
let DB;
function loadDB() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      // migrare simplă: dacă lipsesc chei noi, le completăm fără să pierdem date
      if (!parsed.nextId) parsed.nextId = { materiale: 1, retete: 1, productie: 1 };
      if (!parsed.materiale) parsed.materiale = seedMateriale();
      if (!parsed.retete) parsed.retete = [];
      if (!parsed.productie) parsed.productie = [];
      return parsed;
    }
  } catch (e) {
    console.warn("Nu am putut citi datele salvate, pornesc cu bază nouă.", e);
  }
  return defaultDB();
}

function saveDB() {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(DB));
  } catch (e) {
    toast("Eroare la salvare locală: " + e.message);
  }
}

function nextId(kind) {
  const id = DB.nextId[kind]++;
  return id;
}

/* ---------------------------------------------------------------------------
   HELPERI UI
   --------------------------------------------------------------------------- */
function $(sel, root) { return (root || document).querySelector(sel); }
function $all(sel, root) { return Array.from((root || document).querySelectorAll(sel)); }
function h(html) { const t = document.createElement("template"); t.innerHTML = html.trim(); return t.content.firstElementChild; }
function fmt(n, d) { d = d === undefined ? 2 : d; return (Number(n) || 0).toFixed(d); }

let toastTimer = null;
function toast(msg) {
  const el = $("#toast");
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove("show"), 2200);
}

function openModal(innerHtml) {
  const root = $("#modal-root");
  root.innerHTML = "";
  const bg = h(`<div class="modal-bg"><div class="modal">${innerHtml}</div></div>`);
  root.appendChild(bg);
  bg.addEventListener("click", (e) => { if (e.target === bg) closeModal(); });
  return bg;
}
function closeModal() { $("#modal-root").innerHTML = ""; }

function materialById(id) { return DB.materiale.find((m) => m.id === id); }
function retetaById(id) { return DB.retete.find((r) => r.id === id); }

/* ---------------------------------------------------------------------------
   CALCULATOR DE SAPONIFICARE & COST
   Oglindește exact formula din TabRetete.recalculate() din aplicația desktop:
   - superfat se aplică DOAR pe leșia pentru uleiuri
   - acizii (citric/lactic) consumă leșie separat, neafectați de superfat
   - alcalinul comercial ține cont de puritate (90-99%)
   - preț vânzare recomandat = cost/bucată * (1 + adaos/100)
   --------------------------------------------------------------------------- */
function calcReteta(reteta) {
  let total_ulei = 0, naoh_pur = 0, koh_pur = 0;
  let naoh_acizi = 0, koh_acizi = 0;
  let cost_total = 0, cantitate_totala_ingrediente = 0;
  const consum = [];

  for (const ing of reteta.ingrediente) {
    const m = materialById(ing.material_id);
    if (!m) continue;
    const cant = ing.cantitate;
    cost_total += cant * m.cost;
    if (m.unitate !== "buc" && m.unitate !== "ore") cantitate_totala_ingrediente += cant;
    consum.push({ material_id: m.id, cantitate: cant });
    if (m.categorie === "ulei") {
      total_ulei += cant;
      naoh_pur += cant * m.sap_naoh;
      koh_pur += cant * m.sap_koh;
    } else if (m.categorie === "acid") {
      naoh_acizi += cant * m.sap_naoh;
      koh_acizi += cant * m.sap_koh;
    }
  }

  const factor_superfat = 1 - reteta.superfat / 100;
  const naoh_necesar = naoh_pur * factor_superfat + naoh_acizi;
  const koh_necesar = koh_pur * factor_superfat + koh_acizi;
  const apa_necesara = total_ulei * (reteta.apa_procent / 100);

  const alcalin_nume = reteta.tip === "sapun" ? "Sodă caustică (NaOH)" : "Hidroxid de potasiu (KOH)";
  const alcalin_mat = DB.materiale.find((m) => m.nume === alcalin_nume);
  const cost_alcalin_unit = alcalin_mat ? alcalin_mat.cost : 0;
  const necesar_alcalin_pur = reteta.tip === "sapun" ? naoh_necesar : koh_necesar;
  const puritate = reteta.puritate || 99;
  const necesar_alcalin_comercial = puritate > 0 ? necesar_alcalin_pur / (puritate / 100) : necesar_alcalin_pur;
  cost_total += necesar_alcalin_comercial * cost_alcalin_unit;

  const bucati = reteta.bucati || 1;
  const cost_buc = cost_total / bucati;
  const adaos = reteta.adaos || 200;
  const pret_vanzare_buc = cost_buc * (1 + adaos / 100);

  const cantitate_totala = cantitate_totala_ingrediente + apa_necesara + necesar_alcalin_comercial;
  const cantitate_totala_buc = bucati ? cantitate_totala / bucati : cantitate_totala;

  return {
    naoh_necesar, koh_necesar, apa_necesara,
    alcalin_nume, necesar_alcalin_pur, necesar_alcalin_comercial, puritate,
    cost_total, cost_buc, adaos, pret_vanzare_buc,
    cantitate_totala, cantitate_totala_buc, bucati,
    naoh_acizi, koh_acizi,
    consum,
  };
}

/* ============================================================================
   TAB 1: MATERIALE & INVENTAR
   ============================================================================ */
const ui = { tab: "materiale", searchMat: "", filterCat: "toate", openRetetaId: null, ingSearch: "" };

const CAT_LABEL = { ulei: "Ulei/Unt", acid: "Acid", alcalin: "Alcalin", aditiv: "Aditiv" };

function renderMateriale() {
  const cats = ["toate", "ulei", "acid", "alcalin", "aditiv"];
  const q = ui.searchMat.trim().toLowerCase();
  let list = DB.materiale.filter((m) => m.nume.toLowerCase().includes(q));
  if (ui.filterCat !== "toate") list = list.filter((m) => m.categorie === ui.filterCat);
  list = list.slice().sort((a, b) => a.nume.localeCompare(b.nume));

  const chips = cats.map((c) =>
    `<button class="btn small ${ui.filterCat === c ? "" : "secondary"}" data-catfilter="${c}"
       style="margin:0 6px 6px 0;display:inline-block;width:auto;">${c === "toate" ? "Toate" : CAT_LABEL[c]}</button>`
  ).join("");

  const rows = list.map((m) => {
    const low = m.stoc < m.stoc_minim;
    return `
      <div class="list-item" data-editmat="${m.id}">
        <div class="row">
          <div>
            <div style="font-weight:600;${low ? "color:var(--red);" : ""}">${m.nume}</div>
            <div class="muted">
              <span class="badge ${m.categorie}">${CAT_LABEL[m.categorie]}</span>
              &nbsp;stoc: <span class="${low ? "low-stock" : ""}">${fmt(m.stoc, 1)} ${m.unitate}</span>
              (min ${fmt(m.stoc_minim, 1)})
            </div>
          </div>
          <div style="text-align:right;">
            <div class="muted">${fmt(m.cost, 3)} RON/${m.unitate}</div>
            ${m.categorie === "ulei" ? `<div class="muted">SAP ${m.sap_naoh}/${m.sap_koh}</div>` : ""}
          </div>
        </div>
      </div>`;
  }).join("") || `<div class="empty">Niciun material găsit.</div>`;

  $("#main").innerHTML = `
    <input class="search" id="mat-search" placeholder="Caută material..." value="${ui.searchMat}">
    <div>${chips}</div>
    <div class="card" style="padding:4px 12px;">${rows}</div>
  `;

  $("#mat-search").addEventListener("input", (e) => { ui.searchMat = e.target.value; renderMateriale(); });
  $all("[data-catfilter]").forEach((b) => b.addEventListener("click", () => {
    ui.filterCat = b.dataset.catfilter; renderMateriale();
  }));
  $all("[data-editmat]").forEach((el) => el.addEventListener("click", () => {
    openMaterialModal(Number(el.dataset.editmat));
  }));

  const fab = $("#fab");
  fab.style.display = "block";
  fab.onclick = () => openMaterialModal(null);
}

function openMaterialModal(id) {
  const editing = id ? materialById(id) : null;
  const m = editing || { nume: "", categorie: "ulei", unitate: "g", cost: 0, stoc: 0, stoc_minim: 0, sap_naoh: 0, sap_koh: 0 };
  const modal = openModal(`
    <h3>${editing ? "Editează material" : "Material nou"}</h3>
    <label>Nume</label><input id="f-nume" value="${m.nume}">
    <div class="grid2">
      <div><label>Categorie</label>
        <select id="f-cat">
          ${["ulei", "acid", "alcalin", "aditiv"].map((c) =>
            `<option value="${c}" ${m.categorie === c ? "selected" : ""}>${CAT_LABEL[c]}</option>`).join("")}
        </select>
      </div>
      <div><label>Unitate</label>
        <select id="f-um">
          ${["g", "ml", "buc", "ore"].map((u) => `<option value="${u}" ${m.unitate === u ? "selected" : ""}>${u}</option>`).join("")}
        </select>
      </div>
    </div>
    <div class="grid2">
      <div><label>Cost per unitate (RON)</label><input id="f-cost" type="number" step="0.001" value="${m.cost}"></div>
      <div><label>Stoc curent</label><input id="f-stoc" type="number" step="0.01" value="${m.stoc}"></div>
    </div>
    <div class="grid2">
      <div><label>Stoc minim (alertă)</label><input id="f-stocmin" type="number" step="0.01" value="${m.stoc_minim}"></div>
      <div></div>
    </div>
    <div class="grid2">
      <div><label>SAP NaOH (doar uleiuri/acizi)</label><input id="f-sapnaoh" type="number" step="0.0001" value="${m.sap_naoh}"></div>
      <div><label>SAP KOH (doar uleiuri/acizi)</label><input id="f-sapkoh" type="number" step="0.0001" value="${m.sap_koh}"></div>
    </div>
    <div class="warn">Pentru categoria „Acid” (citric/lactic), valorile SAP reprezintă leșia CONSUMATĂ per gram (neutralizare), nu leșie de saponificare.</div>
    <div style="display:flex;gap:8px;margin-top:14px;">
      <button class="btn secondary" id="f-cancel">Anulează</button>
      <button class="btn" id="f-save">Salvează</button>
    </div>
    ${editing ? `<button class="btn danger" id="f-delete" style="margin-top:8px;">Șterge material</button>` : ""}
  `);

  $("#f-cancel", modal).addEventListener("click", closeModal);
  $("#f-save", modal).addEventListener("click", () => {
    const nume = $("#f-nume", modal).value.trim();
    if (!nume) { toast("Numele este obligatoriu."); return; }
    const dupe = DB.materiale.find((x) => x.nume.toLowerCase() === nume.toLowerCase() && x.id !== id);
    if (dupe) { toast("Există deja un material cu acest nume."); return; }
    const data = {
      nume,
      categorie: $("#f-cat", modal).value,
      unitate: $("#f-um", modal).value,
      cost: parseFloat($("#f-cost", modal).value) || 0,
      stoc: parseFloat($("#f-stoc", modal).value) || 0,
      stoc_minim: parseFloat($("#f-stocmin", modal).value) || 0,
      sap_naoh: parseFloat($("#f-sapnaoh", modal).value) || 0,
      sap_koh: parseFloat($("#f-sapkoh", modal).value) || 0,
    };
    if (editing) {
      Object.assign(editing, data);
    } else {
      DB.materiale.push({ id: nextId("materiale"), ...data });
    }
    saveDB();
    closeModal();
    renderMateriale();
    toast("Material salvat.");
  });

  if (editing) {
    $("#f-delete", modal).addEventListener("click", () => {
      const usedIn = DB.retete.filter((r) => r.ingrediente.some((i) => i.material_id === id));
      if (usedIn.length) {
        toast("Materialul este folosit în rețeta „" + usedIn[0].nume + "” și nu poate fi șters.");
        return;
      }
      if (confirm("Ștergi acest material?")) {
        DB.materiale = DB.materiale.filter((x) => x.id !== id);
        saveDB();
        closeModal();
        renderMateriale();
      }
    });
  }
}

/* ============================================================================
   TAB 2: REȚETE & CALCULATOR
   ============================================================================ */
function blankReteta() {
  return { id: null, nume: "Rețetă nouă", tip: "sapun", superfat: 5, apa_procent: 38,
    bucati: 1, puritate: 99, adaos: 200, ingrediente: [] };
}

function renderRetete() {
  if (!ui.currentReteta) { renderReteteList(); return; }
  renderReteteEditor();
}

function renderReteteList() {
  const list = DB.retete.slice().sort((a, b) => a.nume.localeCompare(b.nume));
  const rows = list.map((r) => `
    <div class="list-item" data-openreteta="${r.id}">
      <div class="row">
        <div>
          <div style="font-weight:600;">${r.nume}</div>
          <div class="muted">${r.tip === "sapun" ? "Săpun" : "Șampon"} · ${r.ingrediente.length} ingrediente</div>
        </div>
        <div class="muted">›</div>
      </div>
    </div>`).join("") || `<div class="empty">Nu ai nicio rețetă încă. Apasă „+” pentru a crea prima.</div>`;

  $("#main").innerHTML = `<div class="card" style="padding:4px 12px;">${rows}</div>`;
  $all("[data-openreteta]").forEach((el) => el.addEventListener("click", () => {
    ui.currentReteta = retetaById(Number(el.dataset.openreteta));
    renderRetete();
  }));
  const fab = $("#fab");
  fab.style.display = "block";
  fab.onclick = () => { ui.currentReteta = blankReteta(); renderRetete(); };
}

function renderReteteEditor() {
  const r = ui.currentReteta;
  const saved = r.id !== null;

  $("#main").innerHTML = `
    <div class="topline">
      <button class="backbtn" id="r-back">‹ Rețete</button>
      ${saved ? `<button class="btn danger small" id="r-delete">Șterge rețeta</button>` : ""}
    </div>
    <div class="card">
      <label>Nume rețetă</label><input id="r-nume" value="${r.nume}">
      <div class="grid2">
        <div><label>Tip</label>
          <select id="r-tip">
            <option value="sapun" ${r.tip === "sapun" ? "selected" : ""}>Săpun (NaOH)</option>
            <option value="sampon" ${r.tip === "sampon" ? "selected" : ""}>Șampon (KOH)</option>
          </select>
        </div>
        <div><label>Bucăți rezultate</label><input id="r-bucati" type="number" step="1" value="${r.bucati}"></div>
      </div>
      <div class="grid2">
        <div><label>Superfat %</label><input id="r-superfat" type="number" step="1" value="${r.superfat}"></div>
        <div><label>Apă % din uleiuri</label><input id="r-apa" type="number" step="1" value="${r.apa_procent}"></div>
      </div>
      <div class="grid2">
        <div><label>Puritate alcalin (%)</label>
          <select id="r-puritate">
            ${Array.from({ length: 10 }, (_, i) => 90 + i).map((v) =>
              `<option value="${v}" ${r.puritate == v ? "selected" : ""}>${v}%</option>`).join("")}
          </select>
        </div>
        <div><label>Adaos comercial (%)</label>
          <input id="r-adaos" type="number" step="5" min="50" max="200" value="${r.adaos}">
        </div>
      </div>
      <div class="warn">NaOH/KOH din comerț au de obicei 90-99% puritate (restul e apă/impurități) — cantitatea comercială necesară e ajustată automat.</div>
      <button class="btn" id="r-save" style="margin-top:12px;">Salvează rețeta</button>
    </div>

    ${saved ? `
    <div class="card">
      <h2 class="section" style="margin-top:0;">Ingrediente</h2>
      <input class="search" id="ing-search" placeholder="Caută material (min. 3 litere)...">
      <div id="ing-suggest"></div>
      <div class="grid2" style="align-items:end;">
        <div id="ing-selected" class="muted">Niciun material selectat</div>
        <div><input id="ing-cant" type="number" step="0.1" placeholder="Cantitate"></div>
      </div>
      <button class="btn secondary" id="ing-add" style="margin-top:8px;">Adaugă în rețetă</button>
      <div id="ing-list" style="margin-top:10px;"></div>
    </div>
    <div class="card">
      <h2 class="section" style="margin-top:0;">Calculator saponificare &amp; cost</h2>
      <div id="calc-results"></div>
    </div>
    ` : `<div class="warn">Salvează rețeta pentru a putea adăuga ingrediente și a vedea calculul.</div>`}
  `;

  $("#fab").style.display = "none";
  $("#r-back").addEventListener("click", () => { ui.currentReteta = null; renderRetete(); });

  $("#r-save").addEventListener("click", () => {
    const nume = $("#r-nume").value.trim();
    if (!nume) { toast("Numele rețetei este obligatoriu."); return; }
    const dupe = DB.retete.find((x) => x.nume.toLowerCase() === nume.toLowerCase() && x.id !== r.id);
    if (dupe) { toast("Există deja o rețetă cu acest nume."); return; }
    r.nume = nume;
    r.tip = $("#r-tip").value;
    r.bucati = parseFloat($("#r-bucati").value) || 1;
    r.superfat = parseFloat($("#r-superfat").value) || 0;
    r.apa_procent = parseFloat($("#r-apa").value) || 0;
    r.puritate = parseFloat($("#r-puritate").value) || 99;
    r.adaos = Math.min(Math.max(parseFloat($("#r-adaos").value) || 200, 50), 200);
    if (r.id === null) { r.id = nextId("retete"); DB.retete.push(r); }
    saveDB();
    toast("Rețetă salvată.");
    renderRetete();
  });

  if (saved) {
    $("#r-delete").addEventListener("click", () => {
      const used = DB.productie.some((p) => p.reteta_id === r.id);
      const msg = used
        ? "Această rețetă are loturi de producție înregistrate. Ștergerea rețetei NU șterge istoricul de producție. Continui?"
        : "Ștergi această rețetă și ingredientele ei?";
      if (confirm(msg)) {
        DB.retete = DB.retete.filter((x) => x.id !== r.id);
        saveDB();
        ui.currentReteta = null;
        renderRetete();
      }
    });

    let selectedMatId = null;
    const searchInput = $("#ing-search");
    searchInput.addEventListener("input", () => {
      const q = searchInput.value.trim().toLowerCase();
      const box = $("#ing-suggest");
      if (q.length < 3) { box.innerHTML = ""; return; }
      const matches = DB.materiale.filter((m) => m.nume.toLowerCase().includes(q)).slice(0, 8);
      box.innerHTML = matches.map((m) =>
        `<div class="list-item" data-pick="${m.id}" style="cursor:pointer;">
           <span class="badge ${m.categorie}">${CAT_LABEL[m.categorie]}</span> ${m.nume}
         </div>`).join("") || `<div class="muted" style="padding:6px 0;">Niciun rezultat.</div>`;
      $all("[data-pick]", box).forEach((el) => el.addEventListener("click", () => {
        selectedMatId = Number(el.dataset.pick);
        const m = materialById(selectedMatId);
        $("#ing-selected").textContent = "Selectat: " + m.nume + " (" + m.unitate + ")";
        box.innerHTML = "";
        searchInput.value = m.nume;
      }));
    });

    $("#ing-add").addEventListener("click", () => {
      if (!selectedMatId) { toast("Selectează un material din listă (tastează min. 3 litere)."); return; }
      const cant = parseFloat($("#ing-cant").value);
      if (!cant || cant <= 0) { toast("Introdu o cantitate validă."); return; }
      r.ingrediente.push({ material_id: selectedMatId, cantitate: cant });
      saveDB();
      selectedMatId = null;
      searchInput.value = "";
      $("#ing-cant").value = "";
      $("#ing-selected").textContent = "Niciun material selectat";
      renderIngList();
      updateCalcResults();
    });

    renderIngList();
    updateCalcResults();
  }

  function renderIngList() {
    const box = $("#ing-list");
    if (!box) return;
    box.innerHTML = r.ingrediente.map((ing, idx) => {
      const m = materialById(ing.material_id);
      if (!m) return "";
      const cost = ing.cantitate * m.cost;
      return `<div class="ing-row">
        <span>${m.nume} — ${fmt(ing.cantitate, 1)} ${m.unitate}</span>
        <span>${fmt(cost, 2)} RON <button class="del-x" data-delidx="${idx}">✕</button></span>
      </div>`;
    }).join("") || `<div class="empty">Niciun ingredient adăugat.</div>`;
    $all("[data-delidx]", box).forEach((btn) => btn.addEventListener("click", () => {
      r.ingrediente.splice(Number(btn.dataset.delidx), 1);
      saveDB();
      renderIngList();
      updateCalcResults();
    }));
  }

  function updateCalcResults() {
    const box = $("#calc-results");
    if (!box) return;
    const c = calcReteta(r);
    const label = r.tip === "sapun" ? "NaOH" : "KOH";
    const necesarPur = r.tip === "sapun" ? c.naoh_necesar : c.koh_necesar;
    box.innerHTML = `
      <div class="calc-box">
        <div class="line"><span>${label} necesar (pur)</span><span>${fmt(necesarPur)} g</span></div>
        <div class="line"><span>Apă necesară</span><span>${fmt(c.apa_necesara)} g</span></div>
        <div class="line"><span>${c.alcalin_nume} comercial (puritate ${c.puritate}%)</span><span>${fmt(c.necesar_alcalin_comercial)} g</span></div>
        <div class="line total"><span>Cost total lot</span><span>${fmt(c.cost_total)} RON</span></div>
        <div class="line"><span>Cost per bucată</span><span>${fmt(c.cost_buc)} RON</span></div>
        <div class="line"><span>Preț vânzare recomandat (adaos ${fmt(c.adaos, 0)}%)</span><span>${fmt(c.pret_vanzare_buc)} RON</span></div>
        <div class="line"><span>Cantitate totală lot</span><span>${fmt(c.cantitate_totala)} g (${fmt(c.cantitate_totala_buc)} g/buc)</span></div>
      </div>`;
  }

  // recalculează live când se schimbă parametrii (fără a necesita "Salvează")
  ["r-tip", "r-superfat", "r-apa", "r-puritate", "r-adaos", "r-bucati"].forEach((id) => {
    const el = $("#" + id);
    if (!el) return;
    el.addEventListener("input", () => {
      r.tip = $("#r-tip").value;
      r.superfat = parseFloat($("#r-superfat").value) || 0;
      r.apa_procent = parseFloat($("#r-apa").value) || 0;
      r.puritate = parseFloat($("#r-puritate").value) || 99;
      r.adaos = parseFloat($("#r-adaos").value) || 200;
      r.bucati = parseFloat($("#r-bucati").value) || 1;
      if (saved) updateCalcResults();
    });
  });
}

/* ============================================================================
   TAB 3: PRODUCȚIE
   ============================================================================ */
function renderProductie() {
  const options = DB.retete.slice().sort((a, b) => a.nume.localeCompare(b.nume))
    .map((r) => `<option value="${r.id}">${r.nume}</option>`).join("");

  const history = DB.productie.slice().sort((a, b) => (a.data < b.data ? 1 : -1));
  const rows = history.map((p) => {
    const r = retetaById(p.reteta_id);
    return `<div class="list-item" data-lot="${p.id}">
      <div class="row">
        <div>
          <div style="font-weight:600;">${r ? r.nume : "(rețetă ștearsă)"}</div>
          <div class="muted">${p.data} · ${fmt(p.bucati, 0)} buc.</div>
        </div>
        <div style="text-align:right;">
          <div class="muted">cost/buc ${fmt(p.cost_buc)} RON</div>
          <div class="muted">preț ${fmt(p.pret_vanzare_buc)} RON</div>
        </div>
      </div>
    </div>`;
  }).join("") || `<div class="empty">Niciun lot înregistrat încă.</div>`;

  $("#main").innerHTML = `
    <div class="card">
      <label>Rețetă</label>
      <select id="p-reteta">${options || "<option>—</option>"}</select>
      <button class="btn" id="p-produce" style="margin-top:10px;">Înregistrează lot produs (scade stocul)</button>
    </div>
    <h2 class="section">Istoric loturi</h2>
    <div class="card" style="padding:4px 12px;">${rows}</div>
  `;
  $("#fab").style.display = "none";

  $("#p-produce").addEventListener("click", () => {
    const rid = Number($("#p-reteta").value);
    const r = retetaById(rid);
    if (!r) { toast("Alege o rețetă."); return; }
    if (!r.ingrediente.length) { toast("Rețeta nu are ingrediente adăugate."); return; }

    const c = calcReteta(r);
    const insuf = c.consum
      .map((i) => ({ m: materialById(i.material_id), cant: i.cantitate }))
      .filter((x) => x.m && x.m.stoc < x.cant);
    if (insuf.length) {
      const names = insuf.map((x) => x.m.nume).join(", ");
      if (!confirm("Stoc insuficient pentru: " + names + ".\nContinui oricum (stocul poate deveni negativ)?")) return;
    }

    c.consum.forEach((i) => { const m = materialById(i.material_id); if (m) m.stoc -= i.cantitate; });

    const now = new Date();
    const dataStr = now.toISOString().slice(0, 16).replace("T", " ");
    DB.productie.push({
      id: nextId("productie"), reteta_id: rid, data: dataStr,
      bucati: c.bucati, cost_total: c.cost_total, cost_buc: c.cost_buc,
      adaos: c.adaos, pret_vanzare_buc: c.pret_vanzare_buc,
      cantitate_totala: c.cantitate_totala, consum: c.consum,
    });
    saveDB();
    toast(`Lot înregistrat. Cost/bucată: ${fmt(c.cost_buc)} RON — Preț recomandat: ${fmt(c.pret_vanzare_buc)} RON`);
    renderProductie();
  });

  $all("[data-lot]").forEach((el) => el.addEventListener("click", () => openLotModal(Number(el.dataset.lot))));
}

function openLotModal(pid) {
  const p = DB.productie.find((x) => x.id === pid);
  if (!p) return;
  const r = retetaById(p.reteta_id);
  const detalii = p.consum.map((c) => {
    const m = materialById(c.material_id);
    return `<div class="row"><span>${m ? m.nume : "(material șters)"}</span><span>+${fmt(c.cantitate, 1)}</span></div>`;
  }).join("") || `<div class="muted">Nu există instantaneu de consum pentru acest lot — stocul nu va fi restaurat automat.</div>`;

  const modal = openModal(`
    <h3>${r ? r.nume : "(rețetă ștearsă)"}</h3>
    <div class="muted">${p.data} · ${fmt(p.bucati, 0)} bucăți</div>
    <div class="calc-box" style="margin-top:10px;">
      <div class="line"><span>Cost total</span><span>${fmt(p.cost_total)} RON</span></div>
      <div class="line"><span>Cost/bucată</span><span>${fmt(p.cost_buc)} RON</span></div>
      <div class="line"><span>Preț vânzare (adaos ${fmt(p.adaos, 0)}%)</span><span>${fmt(p.pret_vanzare_buc)} RON</span></div>
    </div>
    <h2 class="section">Va reveni în stoc la anulare</h2>
    ${detalii}
    <button class="btn danger" id="lot-cancel" style="margin-top:14px;">Anulează lotul</button>
    <button class="btn secondary" id="lot-close" style="margin-top:8px;">Închide</button>
  `);
  $("#lot-close", modal).addEventListener("click", closeModal);
  $("#lot-cancel", modal).addEventListener("click", () => {
    if (!confirm("Anulezi acest lot? Stocul va fi restaurat. Acțiunea nu poate fi anulată.")) return;
    p.consum.forEach((c) => { const m = materialById(c.material_id); if (m) m.stoc += c.cantitate; });
    DB.productie = DB.productie.filter((x) => x.id !== pid);
    saveDB();
    closeModal();
    toast("Lot anulat, stocul a fost restaurat.");
    renderProductie();
  });
}

/* ============================================================================
   TAB 4: RAPOARTE
   ============================================================================ */
function renderRapoarte() {
  const low = DB.materiale.filter((m) => m.stoc < m.stoc_minim);
  const lowRows = low.map((m) =>
    `<div class="row"><span>${m.nume}</span><span class="low-stock">${fmt(m.stoc, 1)} / ${fmt(m.stoc_minim, 1)}</span></div>`
  ).join("") || `<div class="empty">Niciun material sub stocul minim.</div>`;

  const valoare = DB.materiale.reduce((s, m) => s + m.stoc * m.cost, 0);

  const perReteta = {};
  DB.productie.forEach((p) => {
    if (!perReteta[p.reteta_id] || p.data > perReteta[p.reteta_id].data) perReteta[p.reteta_id] = p;
  });
  const retetaRows = Object.values(perReteta)
    .sort((a, b) => {
      const ra = retetaById(a.reteta_id), rb = retetaById(b.reteta_id);
      return (ra ? ra.nume : "").localeCompare(rb ? rb.nume : "");
    })
    .map((p) => {
      const r = retetaById(p.reteta_id);
      return `<div class="row"><span>${r ? r.nume : "(ștearsă)"}</span>
        <span>${fmt(p.cost_buc)} RON → ${fmt(p.pret_vanzare_buc)} RON</span></div>`;
    }).join("") || `<div class="empty">Niciun lot produs încă.</div>`;

  $("#main").innerHTML = `
    <h2 class="section" style="margin-top:0;">Materiale sub stocul minim</h2>
    <div class="card">${lowRows}</div>
    <h2 class="section">Valoare totală inventar</h2>
    <div class="card"><div class="row"><span>Stoc × cost</span><span style="font-weight:700;">${fmt(valoare)} RON</span></div></div>
    <h2 class="section">Cost / preț recomandat — ultimul lot per rețetă</h2>
    <div class="card">${retetaRows}</div>
  `;
  $("#fab").style.display = "none";
}

/* ============================================================================
   TAB 5: SINCRONIZARE CU APLICAȚIA DESKTOP
   Comunică cu serverul HTTP local pornit din tabul "Sincronizare telefon"
   al aplicației desktop (același WiFi). Potrivirea materialelor/rețetelor
   se face după NUME (nu după id local), pentru că id-urile telefonului și
   ale bazei SQLite de pe desktop nu au cum să coincidă.
   Sincronizarea este COMPLETĂ (suprascrie), nu combină cele două părți.
   ============================================================================ */
const SYNC_URL_KEY = "bellesavon_sync_url";
function getSyncUrl() { return localStorage.getItem(SYNC_URL_KEY) || ""; }
function setSyncUrl(u) { localStorage.setItem(SYNC_URL_KEY, u); }

const CLOUD_URL_KEY = "bellesavon_cloud_url";
const CLOUD_KEY_KEY = "bellesavon_cloud_key";
function getCloudUrl() { return localStorage.getItem(CLOUD_URL_KEY) || ""; }
function setCloudUrl(u) { localStorage.setItem(CLOUD_URL_KEY, u); }
function getCloudKey() { return localStorage.getItem(CLOUD_KEY_KEY) || ""; }
function setCloudKey(k) { localStorage.setItem(CLOUD_KEY_KEY, k); }

/** Convertește baza de date locală (id-uri) în formatul portabil (nume),
 * identic cu cel produs de db_export_json() din aplicația desktop. */
function exportForDesktop() {
  const idToNume = {};
  DB.materiale.forEach((m) => { idToNume[m.id] = m.nume; });

  const materiale = DB.materiale.map((m) => ({
    nume: m.nume, categorie: m.categorie, unitate: m.unitate,
    cost_per_unitate: m.cost || 0, stoc: m.stoc || 0, stoc_minim: m.stoc_minim || 0,
    sap_naoh: m.sap_naoh || 0, sap_koh: m.sap_koh || 0, inci: m.inci || "",
  }));

  const retetaIdToNume = {};
  DB.retete.forEach((r) => { retetaIdToNume[r.id] = r.nume; });

  const retete = DB.retete.map((r) => ({
    nume: r.nume, tip: r.tip, superfat: r.superfat, apa_procent: r.apa_procent,
    bucati_rezultate: r.bucati, puritate_alcalin: r.puritate, adaos_procent: r.adaos,
    note: "",
    ingrediente: (r.ingrediente || [])
      .map((i) => ({ material: idToNume[i.material_id], cantitate: i.cantitate }))
      .filter((i) => i.material),
  }));

  const productie = DB.productie.map((p) => ({
    reteta: retetaIdToNume[p.reteta_id] || "(rețetă ștearsă)",
    data: p.data, bucati: p.bucati, cost_total: p.cost_total, cost_pe_bucata: p.cost_buc,
    adaos_procent: p.adaos, pret_vanzare_buc: p.pret_vanzare_buc, cantitate_totala: p.cantitate_totala,
    consum: (p.consum || [])
      .map((c) => ({ material: idToNume[c.material_id], cantitate: c.cantitate }))
      .filter((c) => c.material),
  }));

  return {
    aplicatie: "BELLESAVON", versiune_schema: 1, exportat_la: new Date().toISOString(),
    materiale, retete, productie,
  };
}

/** Înlocuiește COMPLET baza de date locală cu datele primite de la desktop
 * (formatul cu nume), reasignând id-uri locale noi și salvând în localStorage. */
function importFromDesktop(data) {
  const newDB = { nextId: { materiale: 1, retete: 1, productie: 1 }, materiale: [], retete: [], productie: [] };

  const numeToId = {};
  (data.materiale || []).forEach((m) => {
    const id = nextIdIn(newDB, "materiale");
    numeToId[m.nume] = id;
    newDB.materiale.push({
      id, nume: m.nume, categorie: m.categorie, unitate: m.unitate,
      cost: m.cost_per_unitate || 0, stoc: m.stoc || 0, stoc_minim: m.stoc_minim || 0,
      sap_naoh: m.sap_naoh || 0, sap_koh: m.sap_koh || 0, inci: m.inci || "",
    });
  });

  const retetaNumeToId = {};
  (data.retete || []).forEach((r) => {
    const id = nextIdIn(newDB, "retete");
    retetaNumeToId[r.nume] = id;
    const ingrediente = (r.ingrediente || [])
      .map((i) => ({ material_id: numeToId[i.material], cantitate: i.cantitate }))
      .filter((i) => i.material_id);
    newDB.retete.push({
      id, nume: r.nume, tip: r.tip, superfat: r.superfat, apa_procent: r.apa_procent,
      bucati: r.bucati_rezultate, puritate: r.puritate_alcalin, adaos: r.adaos_procent, ingrediente,
    });
  });

  (data.productie || []).forEach((p) => {
    const rid = retetaNumeToId[p.reteta];
    if (!rid) return;
    const id = nextIdIn(newDB, "productie");
    const consum = (p.consum || [])
      .map((c) => ({ material_id: numeToId[c.material], cantitate: c.cantitate }))
      .filter((c) => c.material_id);
    newDB.productie.push({
      id, reteta_id: rid, data: p.data, bucati: p.bucati, cost_total: p.cost_total,
      cost_buc: p.cost_pe_bucata, adaos: p.adaos_procent, pret_vanzare_buc: p.pret_vanzare_buc,
      cantitate_totala: p.cantitate_totala, consum,
    });
  });

  DB = newDB;
  saveDB();
}

function nextIdIn(dbObj, kind) { const id = dbObj.nextId[kind]++; return id; }

/** Deschide camera și scanează un cod QR folosind API-ul nativ BarcodeDetector
 * (disponibil în Chrome pe Android, fără nicio librărie externă). Dacă
 * browserul nu suportă, sau accesul la cameră eșuează (ex: pagina nu e
 * încărcată printr-un context sigur — https sau localhost), arată un mesaj
 * clar și lasă introducerea manuală a adresei ca alternativă. */
async function scanQrCode(log) {
  if (!("BarcodeDetector" in window)) {
    toast("Scanarea QR nu e suportată de acest browser. Introdu adresa manual.");
    if (log) log("BarcodeDetector indisponibil — scanare neposibilă în acest browser.");
    return;
  }

  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
  } catch (e) {
    toast("Nu am acces la cameră: " + e.message);
    if (log) log(
      "Eroare acces cameră: " + e.message +
      " (necesită conexiune https sau accesare de pe localhost)."
    );
    return;
  }

  const video = document.createElement("video");
  video.srcObject = stream;
  video.setAttribute("playsinline", "");
  video.style.width = "100%";
  video.style.borderRadius = "10px";
  video.style.display = "block";

  const modal = openModal(`
    <h3>Scanează codul QR</h3>
    <div class="muted">Îndreaptă camera spre codul QR afișat în tabul „Sincronizare telefon” din aplicația desktop.</div>
    <div id="qr-video-wrap" style="margin-top:10px;"></div>
    <button class="btn secondary" id="qr-scan-cancel" style="margin-top:12px;">Anulează</button>
  `);
  $("#qr-video-wrap", modal).appendChild(video);
  try { await video.play(); } catch (e) { /* unele browsere pornesc automat */ }

  let stopped = false;
  function stopScan() {
    stopped = true;
    stream.getTracks().forEach((t) => t.stop());
  }
  $("#qr-scan-cancel", modal).addEventListener("click", () => { stopScan(); closeModal(); });

  const detector = new BarcodeDetector({ formats: ["qr_code"] });

  async function tick() {
    if (stopped) return;
    try {
      const codes = await detector.detect(video);
      if (codes.length > 0 && codes[0].rawValue) {
        const text = codes[0].rawValue.trim();
        stopScan();
        closeModal();
        const input = $("#sync-url");
        if (input) input.value = text;
        setSyncUrl(text.replace(/\/+$/, ""));
        toast("Adresă preluată din codul QR.");
        if (log) log("Adresă preluată prin scanare QR: " + text);
        return;
      }
    } catch (e) {
      // erori tranzitorii de detecție (cadru neclar etc.) — se ignoră, se continuă
    }
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
}

function renderSync() {
  const url = getSyncUrl();
  const cloudUrl = getCloudUrl();
  const cloudKey = getCloudKey();
  $("#main").innerHTML = `
    <div class="card">
      <h2 class="section" style="margin-top:0;">☁ Sincronizare prin Cloud (Google Drive)</h2>
      <div class="muted">Funcționează oricând, oriunde — telefonul și desktopul NU trebuie să fie
        pornite în același timp sau pe aceeași rețea. Necesită configurare o singură dată
        (vezi SINCRONIZARE_CLOUD.md).</div>
      <label style="margin-top:10px;">URL Apps Script (ex: https://script.google.com/macros/s/AKfycb.../exec)</label>
      <input id="cloud-url" value="${cloudUrl}" placeholder="https://script.google.com/macros/s/.../exec">
      <label>Cheie secretă</label>
      <input id="cloud-key" type="password" value="${cloudKey}" placeholder="cheia ta">
      <button class="btn secondary" id="cloud-test" style="margin-top:8px;">Testează conexiunea</button>
      <div id="cloud-status" class="muted" style="margin-top:6px;"></div>
      <div class="grid2" style="margin-top:10px;">
        <button class="btn" id="cloud-push">⬆ Trimite → cloud</button>
        <button class="btn danger" id="cloud-pull">⬇ Adu ← cloud</button>
      </div>
    </div>

    <div class="card">
      <h2 class="section" style="margin-top:0;">📶 Sincronizare directă prin WiFi (alternativă)</h2>
      <div class="warn">
        Sincronizarea SUPRASCRIE complet una din cele două părți — nu combină datele.
        Alege direcția cu grijă. Telefonul și calculatorul trebuie să fie pe aceeași
        rețea WiFi, iar în aplicația desktop trebuie pornit serverul din tabul
        „📱 Sincronizare telefon”.
      </div>
      <label>Adresa serverului desktop (ex: http://192.168.1.23:8765)</label>
      <input id="sync-url" value="${url}" placeholder="http://192.168.1.23:8765">
      <div class="grid2" style="margin-top:8px;">
        <button class="btn secondary" id="sync-test">Testează conexiunea</button>
        <button class="btn secondary" id="sync-scan">📷 Scanează cod QR</button>
      </div>
      <div id="sync-status" class="muted" style="margin-top:6px;"></div>
      <div class="grid2" style="margin-top:10px;">
        <button class="btn" id="sync-push">⬆ Trimite → desktop</button>
        <button class="btn danger" id="sync-pull">⬇ Adu ← desktop</button>
      </div>
    </div>

    <div class="card">
      <h2 class="section" style="margin-top:0;">Jurnal</h2>
      <div id="sync-log" class="muted" style="white-space:pre-wrap;font-size:12px;"></div>
    </div>
  `;
  $("#fab").style.display = "none";

  const logBox = $("#sync-log");
  function log(msg) {
    const time = new Date().toLocaleTimeString();
    logBox.textContent = `[${time}] ${msg}\n` + logBox.textContent;
  }

  function cloudUrlWithParams(base, params) {
    const sep = base.includes("?") ? "&" : "?";
    const qs = Object.entries(params).map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(v)}`).join("&");
    return base + sep + qs;
  }

  function currentCloud() {
    const u = $("#cloud-url").value.trim();
    const k = $("#cloud-key").value.trim();
    setCloudUrl(u);
    setCloudKey(k);
    return { u, k };
  }

  $("#cloud-test").addEventListener("click", async () => {
    const { u, k } = currentCloud();
    if (!u) { toast("Introdu adresa Apps Script."); return; }
    $("#cloud-status").textContent = "Se testează...";
    try {
      const res = await fetch(cloudUrlWithParams(u, { action: "ping", cheie: k }));
      const data = await res.json();
      if (data.ok) {
        $("#cloud-status").textContent = "✓ Conectat: " + (data.nume || "cloud");
        log("Conexiune cloud reușită.");
      } else {
        $("#cloud-status").textContent = "✗ " + (data.error || "eroare necunoscută");
        log("Eroare cloud: " + (data.error || ""));
      }
    } catch (e) {
      $("#cloud-status").textContent = "✗ Nu s-a putut conecta.";
      log("Eroare rețea cloud: " + e.message);
    }
  });

  $("#cloud-push").addEventListener("click", async () => {
    const { u, k } = currentCloud();
    if (!u) { toast("Introdu adresa Apps Script."); return; }
    if (!confirm("Sigur trimiți datele telefonului în cloud?\n\nDatele existente în CLOUD vor fi ÎNLOCUITE complet.")) return;
    try {
      const payload = exportForDesktop(); // același format, portabil, potrivire după nume
      const res = await fetch(cloudUrlWithParams(u, { cheie: k }), {
        method: "POST",
        body: JSON.stringify(payload), // fără header Content-Type explicit -> evită preflight CORS
      });
      const data = await res.json();
      if (data.ok) { toast("Trimis în cloud cu succes."); log("Date trimise în cloud cu succes."); }
      else { toast("Eroare la trimitere."); log("Eroare cloud: " + (data.error || "necunoscută")); }
    } catch (e) {
      toast("Eroare de rețea.");
      log("Eroare rețea cloud: " + e.message);
    }
  });

  $("#cloud-pull").addEventListener("click", async () => {
    const { u, k } = currentCloud();
    if (!u) { toast("Introdu adresa Apps Script."); return; }
    if (!confirm("Sigur aduci datele din cloud?\n\nDatele existente din TELEFON vor fi ÎNLOCUITE complet.")) return;
    try {
      const res = await fetch(cloudUrlWithParams(u, { cheie: k }));
      const data = await res.json();
      if (data.ok === false) {
        toast("Eroare: " + data.error);
        log("Eroare cloud: " + data.error);
        return;
      }
      importFromDesktop(data);
      toast("Date aduse din cloud cu succes.");
      log(
        "Date aduse din cloud (" + (data.materiale || []).length + " materiale, " +
        (data.retete || []).length + " rețete, " + (data.productie || []).length + " loturi)."
      );
    } catch (e) {
      toast("Eroare de rețea.");
      log("Eroare rețea cloud: " + e.message);
    }
  });

  function currentUrl() {
    const u = $("#sync-url").value.trim().replace(/\/+$/, "");
    setSyncUrl(u);
    return u;
  }

  $("#sync-test").addEventListener("click", async () => {
    const u = currentUrl();
    if (!u) { toast("Introdu adresa serverului."); return; }
    $("#sync-status").textContent = "Se testează...";
    try {
      const res = await fetch(u + "/api/ping");
      const data = await res.json();
      $("#sync-status").textContent = "✓ Conectat: " + (data.nume || "server");
      log("Conexiune reușită la " + u + ".");
    } catch (e) {
      $("#sync-status").textContent = "✗ Nu s-a putut conecta.";
      log("Eroare conexiune: " + e.message);
    }
  });

  $("#sync-scan").addEventListener("click", () => scanQrCode(log));

  $("#sync-push").addEventListener("click", async () => {
    const u = currentUrl();
    if (!u) { toast("Introdu adresa serverului."); return; }
    if (!confirm("Sigur trimiți datele telefonului către desktop?\n\nDatele existente de pe DESKTOP vor fi ÎNLOCUITE complet.")) return;
    try {
      const payload = exportForDesktop();
      const res = await fetch(u + "/api/data", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (data.ok) { toast("Trimis cu succes."); log("Trimis cu succes către desktop."); }
      else { toast("Eroare la trimitere."); log("Eroare: " + (data.error || "necunoscută")); }
    } catch (e) {
      toast("Eroare de rețea.");
      log("Eroare rețea: " + e.message);
    }
  });

  $("#sync-pull").addEventListener("click", async () => {
    const u = currentUrl();
    if (!u) { toast("Introdu adresa serverului."); return; }
    if (!confirm("Sigur aduci datele de pe desktop?\n\nDatele existente din TELEFON vor fi ÎNLOCUITE complet.")) return;
    try {
      const res = await fetch(u + "/api/data");
      const data = await res.json();
      importFromDesktop(data);
      toast("Date aduse cu succes de pe desktop.");
      log(
        "Date aduse cu succes (" + (data.materiale || []).length + " materiale, " +
        (data.retete || []).length + " rețete, " + (data.productie || []).length + " loturi)."
      );
    } catch (e) {
      toast("Eroare de rețea.");
      log("Eroare rețea: " + e.message);
    }
  });
}

/* ============================================================================
   NAVIGARE & INIT
   ============================================================================ */
function render() {
  if (ui.tab === "materiale") renderMateriale();
  else if (ui.tab === "retete") renderRetete();
  else if (ui.tab === "productie") renderProductie();
  else if (ui.tab === "rapoarte") renderRapoarte();
  else if (ui.tab === "sync") renderSync();
}

function initTabs() {
  $all("nav.tabbar button").forEach((btn) => {
    btn.addEventListener("click", () => {
      ui.tab = btn.dataset.tab;
      if (ui.tab === "retete") ui.currentReteta = null;
      $all("nav.tabbar button").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      render();
    });
  });
}

function init() {
  DB = loadDB();
  initTabs();
  render();
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("sw.js").catch(() => {});
  }
}

document.addEventListener("DOMContentLoaded", init);
