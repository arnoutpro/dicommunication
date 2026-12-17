const THEME_STORAGE_KEY = "theme";
const THEME_OPTIONS = ["light", "dark", "system", "professional"];
const THEME_LABELS = {
  light: "Light mode",
  dark: "Dark mode",
  system: "Follows device setting",
  professional: "Professional dark",
  button: {
    light: "Light",
    dark: "Dark",
    system: "Auto",
    professional: "Pro",
  },
};

function storedThemePreference() {
  const stored = localStorage.getItem(THEME_STORAGE_KEY);
  return THEME_OPTIONS.includes(stored) ? stored : "light";
}

function themeButtonLabel(preference) {
  return THEME_LABELS.button[preference] || THEME_LABELS.button.system;
}

function applyThemePreference(preference) {
  const root = document.documentElement;
  const systemLight = window.matchMedia("(prefers-color-scheme: light)").matches;
  const light =
    preference === "light" || ((preference === "system" || !preference) && systemLight);
  root.classList.remove("light-mode", "professional-mode");
  if (preference === "professional") {
    root.classList.add("professional-mode");
  } else if (light) {
    root.classList.add("light-mode");
  }
  const meta = document.querySelector('meta[name="color-scheme"]');
  if (meta) {
    meta.setAttribute("content", light && preference !== "professional" ? "light" : "dark");
  }

  const iconSun = document.getElementById("icon-sun");
  const iconMoon = document.getElementById("icon-moon");
  const iconAuto = document.getElementById("icon-auto");
  const iconPro = document.getElementById("icon-pro");
  iconSun?.classList.toggle("hidden", preference !== "light");
  iconMoon?.classList.toggle("hidden", preference !== "dark");
  iconAuto?.classList.toggle("hidden", preference !== "system");
  iconPro?.classList.toggle("hidden", preference !== "professional");

  const toggle = document.getElementById("theme-toggle");
  const longLabel = THEME_LABELS[preference] || THEME_LABELS.system;
  toggle?.setAttribute("aria-label", longLabel);
  toggle?.setAttribute("title", longLabel);
  const labelEl = document.getElementById("theme-toggle-label");
  if (labelEl) {
    labelEl.textContent = themeButtonLabel(preference);
  }

  document.querySelectorAll("[data-theme-option]").forEach((button) => {
    const selected = button.getAttribute("data-theme-option") === preference;
    button.classList.toggle("is-active", selected);
    button.setAttribute("aria-checked", selected ? "true" : "false");
  });
}

function setThemeMenuOpen(open) {
  const toggle = document.getElementById("theme-toggle");
  const panel = document.getElementById("theme-menu-panel");
  panel?.classList.toggle("is-closed", !open);
  panel?.setAttribute("aria-hidden", open ? "false" : "true");
  toggle?.setAttribute("aria-expanded", open ? "true" : "false");
}

function initThemePreference() {
  const root = document.getElementById("theme-menu");
  const toggle = document.getElementById("theme-toggle");
  const panel = document.getElementById("theme-menu-panel");
  const lightQuery = window.matchMedia("(prefers-color-scheme: light)");

  applyThemePreference(storedThemePreference());

  toggle?.addEventListener("click", (event) => {
    event.stopPropagation();
    const open = toggle.getAttribute("aria-expanded") === "true";
    setThemeMenuOpen(!open);
  });

  document.querySelectorAll("[data-theme-option]").forEach((button) => {
    button.addEventListener("click", () => {
      const next = button.getAttribute("data-theme-option");
      if (!THEME_OPTIONS.includes(next)) {
        return;
      }
      localStorage.setItem(THEME_STORAGE_KEY, next);
      applyThemePreference(next);
      setThemeMenuOpen(false);
    });
  });

  document.addEventListener("click", (event) => {
    if (!panel || panel.classList.contains("is-closed")) {
      return;
    }
    if (root?.contains(event.target)) {
      return;
    }
    setThemeMenuOpen(false);
  });

  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape" || !panel || panel.classList.contains("is-closed")) {
      return;
    }
    setThemeMenuOpen(false);
    toggle?.focus();
  });

  const onSystemChange = () => {
    if (storedThemePreference() === "system") {
      applyThemePreference("system");
    }
  };
  if (typeof lightQuery.addEventListener === "function") {
    lightQuery.addEventListener("change", onSystemChange);
  } else if (typeof lightQuery.addListener === "function") {
    lightQuery.addListener(onSystemChange);
  }
}

const CHEVRON_SVG =
  '<svg class="theme-toggle-chevron" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" d="M19.5 8.25l-7.5 7.5-7.5-7.5" /></svg>';

function selectedOptionLabel(select) {
  const option = select.selectedOptions[0];
  return option ? option.textContent.trim() : "";
}

function closeSelectMenus(except) {
  document.querySelectorAll(".choice-menu").forEach((menu) => {
    if (except && menu === except) {
      return;
    }
    menu.classList.add("is-closed");
    menu.setAttribute("aria-hidden", "true");
    const toggle = menu.parentElement?.querySelector(".choice-toggle");
    toggle?.setAttribute("aria-expanded", "false");
  });
}

function enhanceSelectMenus(root = document) {
  root.querySelectorAll("select").forEach((select) => {
    if (!(select instanceof HTMLSelectElement) || select.multiple || select.size > 1) {
      return;
    }
    if (select.closest(".choice") || select.dataset.choice === "1") {
      return;
    }
    const wrap = document.createElement("div");
    wrap.className = "choice";
    select.parentNode.insertBefore(wrap, select);
    wrap.appendChild(select);
    select.classList.add("choice-native");
    select.dataset.choice = "1";
    select.tabIndex = -1;
    select.setAttribute("aria-hidden", "true");

    const toggle = document.createElement("button");
    toggle.type = "button";
    toggle.className = "choice-toggle";
    toggle.setAttribute("aria-haspopup", "listbox");
    toggle.setAttribute("aria-expanded", "false");
    const label = document.createElement("span");
    label.className = "choice-toggle-label";
    label.textContent = selectedOptionLabel(select);
    toggle.append(label);
    toggle.insertAdjacentHTML("beforeend", CHEVRON_SVG);
    wrap.insertBefore(toggle, select);

    const menu = document.createElement("div");
    menu.className = "choice-menu is-closed";
    menu.setAttribute("role", "listbox");
    menu.setAttribute("aria-hidden", "true");
    const panel = document.createElement("div");
    panel.className = "theme-menu-panel";
    menu.appendChild(panel);
    wrap.appendChild(menu);

    const renderItems = () => {
      panel.replaceChildren();
      let group = null;
      Array.from(select.options).forEach((option, index) => {
        // <optgroup> labels become headings, so grouped choices keep their context.
        const parent = option.parentElement instanceof HTMLOptGroupElement ? option.parentElement : null;
        if (parent && parent !== group) {
          const heading = document.createElement("div");
          heading.className = "theme-menu-group";
          heading.setAttribute("role", "presentation");
          heading.textContent = parent.label;
          panel.appendChild(heading);
        }
        group = parent;
        const item = document.createElement("button");
        item.type = "button";
        item.className = "theme-menu-item";
        item.setAttribute("role", "option");
        item.setAttribute("aria-selected", option.selected ? "true" : "false");
        item.classList.toggle("is-active", option.selected);
        item.textContent = option.textContent.trim();
        item.disabled = option.disabled;
        item.addEventListener("click", () => {
          select.selectedIndex = index;
          select.dispatchEvent(new Event("change", { bubbles: true }));
          label.textContent = selectedOptionLabel(select);
          renderItems();
          closeSelectMenus();
          toggle.focus();
        });
        panel.appendChild(item);
      });
    };
    renderItems();

    toggle.addEventListener("click", (event) => {
      event.stopPropagation();
      const open = toggle.getAttribute("aria-expanded") === "true";
      closeSelectMenus(open ? null : menu);
      if (!open) {
        renderItems();
        menu.classList.remove("is-closed");
        menu.setAttribute("aria-hidden", "false");
        toggle.setAttribute("aria-expanded", "true");
        // Open upwards when the list would not fit below the field but fits above it.
        wrap.classList.remove("opens-up");
        const need = panel.getBoundingClientRect().height + 8;
        const box = toggle.getBoundingClientRect();
        const below = window.innerHeight - box.bottom;
        if (below < need && box.top > below) {
          wrap.classList.add("opens-up");
        }
      }
    });

    // The native <select> is hidden behind this widget, so the browser cannot point at it when a
    // required choice is missing and the form just seems to ignore the button. Say it here instead.
    const missing = document.createElement("span");
    missing.className = "choice-error";
    missing.hidden = true;
    missing.setAttribute("role", "alert");
    missing.textContent = "Choose one";
    wrap.appendChild(missing);
    select.addEventListener("invalid", () => {
      wrap.classList.add("is-invalid");
      missing.hidden = false;
      toggle.focus();
    });

    select.addEventListener("change", () => {
      label.textContent = selectedOptionLabel(select);
      renderItems();
      wrap.classList.remove("is-invalid");
      missing.hidden = true;
    });
  });
}

document.addEventListener("click", (event) => {
  if (event.target instanceof Element && event.target.closest(".choice")) {
    return;
  }
  closeSelectMenus();
});

document.addEventListener("keydown", (event) => {
  if (event.key !== "Escape") {
    return;
  }
  closeSelectMenus();
});

const NAV_TREE_KEY = "nav-tree";

function navTreeState() {
  try {
    const raw = localStorage.getItem(NAV_TREE_KEY);
    const parsed = raw ? JSON.parse(raw) : {};
    return parsed && typeof parsed === "object" ? parsed : {};
  } catch {
    return {};
  }
}

function setNavBranchOpen(branch, open, persist) {
  const input = branch.querySelector(":scope > .nav-fold-check");
  if (input instanceof HTMLInputElement) {
    input.checked = open;
  }
  branch.classList.toggle("is-open", open);
  if (!persist) {
    return;
  }
  const id = branch.getAttribute("data-nav-id");
  if (!id) {
    return;
  }
  const stored = navTreeState();
  stored[id] = open;
  localStorage.setItem(NAV_TREE_KEY, JSON.stringify(stored));
}

function initNavTree() {
  const stored = navTreeState();
  document.querySelectorAll(".nav-branch[data-nav-id]").forEach((branch) => {
    const id = branch.getAttribute("data-nav-id");
    const input = branch.querySelector(":scope > .nav-fold-check");
    const hasActive = Boolean(branch.querySelector("a.active"));
    if (hasActive) {
      setNavBranchOpen(branch, true);
    } else if (id && stored[id] === true) {
      setNavBranchOpen(branch, true);
    } else if (id && stored[id] === false && !hasActive) {
      setNavBranchOpen(branch, false);
    } else if (input instanceof HTMLInputElement) {
      branch.classList.toggle("is-open", input.checked);
    }
    if (!(input instanceof HTMLInputElement) || input.dataset.navReady === "1") {
      return;
    }
    input.dataset.navReady = "1";
    input.addEventListener("change", () => {
      setNavBranchOpen(branch, input.checked, true);
    });
  });
}

function randomPatientToken() {
  try {
    const bytes = new Uint8Array(4);
    crypto.getRandomValues(bytes);
    return Array.from(bytes, (value) => value.toString(16).padStart(2, "0")).join("").toUpperCase();
  } catch {
    return Date.now().toString(16).toUpperCase().slice(-8).padStart(8, "0");
  }
}

function generatedPatientName() {
  return `ARNPRO^PDF${randomPatientToken().slice(0, 4)}`;
}

function generatedPatientId() {
  return `PDF${randomPatientToken()}`;
}

function initPdfStoreForm(scope) {
  const root = scope instanceof Element ? scope : document;
  const form = root.querySelector?.("[data-pdf-store]") || document.querySelector("[data-pdf-store]");
  if (!(form instanceof HTMLFormElement) || form.dataset.pdfReady === "1") {
    return;
  }
  form.dataset.pdfReady = "1";
  const nameInput = form.querySelector('[name="patient_name"]');
  const idInput = form.querySelector('[name="patient_id"]');
  const generateName = form.querySelector("[data-generate-name]");
  const generateId = form.querySelector("[data-generate-id]");
  const uniquePatient = form.querySelector("[data-unique-patient]");
  const sameStudy = form.querySelector("[data-same-study]");
  const directoryInput = form.querySelector("[data-directory-input]");
  const browseBtn = form.querySelector("[data-browse-directory]");
  const scanBtn = form.querySelector("[data-scan-directory]");
  const scanTarget = document.getElementById("pdf-scan");
  const browseStatus = document.getElementById("pdf-browse-status");
  const fileStatus = document.getElementById("pdf-file-status");
  let wasUnique = uniquePatient instanceof HTMLInputElement && uniquePatient.checked;
  let wasGenName = generateName instanceof HTMLInputElement && generateName.checked;
  let wasGenId = generateId instanceof HTMLInputElement && generateId.checked;

  function setBrowseStatus(message) {
    if (!(browseStatus instanceof HTMLElement)) {
      return;
    }
    if (!message) {
      browseStatus.hidden = true;
      browseStatus.innerHTML = "";
      return;
    }
    browseStatus.hidden = false;
    const line = document.createElement("p");
    line.className = "scan-result fail";
    line.textContent = message;
    browseStatus.replaceChildren(line);
  }

  function setFileStatus(message) {
    if (!(fileStatus instanceof HTMLElement)) {
      return;
    }
    if (!message) {
      fileStatus.hidden = true;
      fileStatus.innerHTML = "";
      return;
    }
    fileStatus.hidden = false;
    fileStatus.innerHTML = `<p class="scan-result fail">${message}</p>`;
  }

  function applyPatientMode() {
    const unique = uniquePatient instanceof HTMLInputElement && uniquePatient.checked;
    const wantName = generateName instanceof HTMLInputElement && generateName.checked;
    const wantId = generateId instanceof HTMLInputElement && generateId.checked;
    const genName = unique || wantName;
    const genId = unique || wantId;
    if (unique && generateName instanceof HTMLInputElement) {
      generateName.checked = true;
    }
    if (unique && generateId instanceof HTMLInputElement) {
      generateId.checked = true;
    }
    if (unique && sameStudy instanceof HTMLInputElement) {
      sameStudy.checked = false;
    }
    if (unique && !wasUnique) {
      if (nameInput instanceof HTMLInputElement) {
        nameInput.value = "";
      }
      if (idInput instanceof HTMLInputElement) {
        idInput.value = "";
      }
    }
    const nameLabel = form.querySelector('[data-patient-field="name"]');
    const idLabel = form.querySelector('[data-patient-field="id"]');
    nameLabel?.classList.toggle("is-optional", genName);
    idLabel?.classList.toggle("is-optional", genId);
    if (nameInput instanceof HTMLInputElement) {
      nameInput.required = !genName;
      nameInput.placeholder = unique ? "From each file name" : genName ? "ARNPRO^PDFxxxx" : "DOE^JANE";
    }
    if (idInput instanceof HTMLInputElement) {
      idInput.required = !genId;
      idInput.placeholder = unique ? "From each file name" : genId ? "PDFxxxxxxxx" : "1001";
    }
    if (!unique && nameInput instanceof HTMLInputElement && wantName && (!wasGenName || !nameInput.value.trim())) {
      nameInput.value = generatedPatientName();
    }
    if (!unique && idInput instanceof HTMLInputElement && wantId && (!wasGenId || !idInput.value.trim())) {
      idInput.value = generatedPatientId();
    }
    wasUnique = unique;
    wasGenName = wantName && !unique;
    wasGenId = wantId && !unique;
    syncGenMenus();
  }

  function keepPdfFiles(input) {
    if (!(input instanceof HTMLInputElement) || !input.files || input.files.length === 0) {
      return;
    }
    const kept = [];
    let dropped = 0;
    for (const file of input.files) {
      if ((file.name || "").toLowerCase().endsWith(".pdf")) {
        kept.push(file);
      } else {
        dropped += 1;
      }
    }
    if (!dropped) {
      return;
    }
    try {
      const transfer = new DataTransfer();
      kept.forEach((file) => transfer.items.add(file));
      input.files = transfer.files;
    } catch {
      input.value = "";
      setFileStatus("Only .pdf files are allowed. Choose PDFs again.");
      return;
    }
    setFileStatus(
      dropped === 1
        ? "1 file was not a PDF and was removed. Only .pdf is allowed."
        : `${dropped} files were not PDFs and were removed. Only .pdf is allowed.`
    );
  }

  async function scanDirectory() {
    if (!(directoryInput instanceof HTMLInputElement) || !scanTarget) {
      return;
    }
    const directory = directoryInput.value.trim();
    if (!directory) {
      setBrowseStatus("");
      scanTarget.innerHTML = '<p class="scan-result fail">Type a directory or use … to browse.</p>';
      return;
    }
    setBrowseStatus("");
    scanTarget.innerHTML = '<p class="scan-result">Scanning…</p>';
    const body = new FormData();
    body.set("directory", directory);
    try {
      const response = await fetch("/tools/pdf-store/scan", {
        method: "POST",
        body,
        headers: { "HX-Request": "true" },
      });
      scanTarget.innerHTML = await response.text();
    } catch {
      scanTarget.innerHTML = '<p class="scan-result fail">Scan failed.</p>';
    }
  }

  // One source at a time: the others are disabled so a file picked earlier
  // under another tab isn't quietly sent along.
  function applySource() {
    const source = form.querySelector("[data-pdf-source]:checked")?.value || "files";
    form.querySelectorAll("[data-pdf-source-panel]").forEach((panel) => {
      const active = panel.getAttribute("data-pdf-source-panel") === source;
      panel.hidden = !active;
      panel.querySelectorAll("input").forEach((input) => {
        input.disabled = !active;
      });
    });
    setFileStatus("");
  }

  const sendBox = form.querySelector("[data-pdf-send]");
  const runButton = form.querySelector("[data-pdf-run]");
  function applySend() {
    if (!(sendBox instanceof HTMLInputElement)) {
      return;
    }
    const fields = form.querySelector("[data-pdf-send-fields]");
    if (fields) {
      fields.hidden = !sendBox.checked;
    }
    if (runButton) {
      runButton.textContent = sendBox.checked ? "Encapsulate & send" : "Encapsulate";
    }
  }

  // Accession Number, Study Description and Document Title are generated on
  // the server (per study or per PDF), so a ticked field is switched off and
  // says what it will get instead.
  function applyGenerated(box) {
    const input = form.querySelector(`[name="${box.getAttribute("data-pdf-generate")}"]`);
    if (!(input instanceof HTMLInputElement)) {
      return;
    }
    input.disabled = box.checked;
    input.placeholder = box.checked
      ? input.getAttribute("data-generated-placeholder") || ""
      : input.getAttribute("data-placeholder") || "";
  }
  form.querySelectorAll("[data-pdf-generate]").forEach((box) => {
    box.addEventListener("change", () => applyGenerated(box));
    applyGenerated(box);
  });

  // The "Type a value / Generate" menus drive the hidden Generate checkboxes (which the server and
  // the code above read and write) and mirror them: ticking "One patient per PDF" turns the name
  // and ID checkboxes on by script, so the menus are redrawn after every such change.
  const genMenus = Array.from(form.querySelectorAll("select[data-gen-for]"));
  function genBoxFor(menu) {
    return form.querySelector(`input[type="checkbox"][name="${menu.getAttribute("data-gen-for")}"]`);
  }
  function syncGenMenus() {
    const unique = uniquePatient instanceof HTMLInputElement && uniquePatient.checked;
    genMenus.forEach((menu) => {
      const box = genBoxFor(menu);
      if (!(box instanceof HTMLInputElement)) {
        return;
      }
      setSelectValue(menu, box.checked ? "generate" : "value");
      const forced = unique && (box === generateName || box === generateId);
      menu.disabled = forced;
      menu.closest(".gen")?.classList.toggle("is-locked", forced);
    });
  }
  genMenus.forEach((menu) => {
    menu.addEventListener("change", () => {
      const box = genBoxFor(menu);
      if (!(box instanceof HTMLInputElement)) {
        return;
      }
      box.checked = menu.value === "generate";
      box.dispatchEvent(new Event("change", { bubbles: true }));
      syncGenMenus();
    });
  });

  form.querySelectorAll("[data-pdf-source]").forEach((radio) => radio.addEventListener("change", applySource));
  sendBox?.addEventListener("change", applySend);
  applySource();
  applySend();

  [generateName, generateId, uniquePatient].forEach((node) => {
    node?.addEventListener("change", applyPatientMode);
    node?.addEventListener("click", () => {
      window.setTimeout(applyPatientMode, 0);
    });
  });
  applyPatientMode();

  form.querySelectorAll('input[type="file"][name="pdfs"], input[type="file"][name="folder"]').forEach((input) => {
    input.addEventListener("change", () => keepPdfFiles(input));
  });
  const zipInput = form.querySelector('input[type="file"][name="zip_file"]');
  zipInput?.addEventListener("change", () => {
    const file = zipInput.files?.[0];
    if (!file) {
      return;
    }
    if (!(file.name || "").toLowerCase().endsWith(".zip")) {
      zipInput.value = "";
      setFileStatus("Only a .zip of PDF files is allowed here.");
    }
  });

  browseBtn?.addEventListener("click", async () => {
    browseBtn.disabled = true;
    try {
      const response = await fetch("/api/fs/pick-directory", { method: "POST" });
      const payload = await response.json().catch(() => ({}));
      if (response.ok && payload.path && directoryInput instanceof HTMLInputElement) {
        directoryInput.value = payload.path;
        setBrowseStatus("");
        await scanDirectory();
        return;
      }
      if (response.status === 403) {
        setBrowseStatus("Your account may not use the folder dialog. Type the path instead, or choose Folder.");
      } else if (response.status === 400) {
        setBrowseStatus("No folder was chosen, or this computer could not show a folder dialog. Type the path instead, or choose Folder.");
      } else {
        setBrowseStatus(payload.detail || "The folder dialog is not available. Type the path instead, or choose Folder.");
      }
    } catch {
      setBrowseStatus("The folder dialog is not available. Type the path instead.");
    } finally {
      browseBtn.disabled = false;
    }
  });

  scanBtn?.addEventListener("click", (event) => {
    event.preventDefault();
    scanDirectory();
  });

  directoryInput?.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      scanDirectory();
    }
  });
}

function initAnonymizeForm(scope) {
  const root = scope instanceof Element ? scope : document;
  const form = root.querySelector?.("[data-anon-form]") || document.querySelector("[data-anon-form]");
  if (!(form instanceof HTMLFormElement) || form.dataset.anonReady === "1") {
    return;
  }
  form.dataset.anonReady = "1";

  const removePatientOptions = form.querySelector("[data-anon-remove-patient-options]");
  const customTable = form.querySelector("[data-anon-custom-table]");

  function syncModeVisibility() {
    const checked = form.querySelector('[data-anon-mode-radio]:checked');
    const mode = checked ? checked.value : "";
    if (removePatientOptions instanceof HTMLElement) {
      removePatientOptions.hidden = mode !== "remove_patient";
    }
    if (customTable instanceof HTMLElement) {
      customTable.hidden = mode !== "custom";
    }
  }
  form.querySelectorAll("[data-anon-mode-radio]").forEach((radio) => {
    radio.addEventListener("change", syncModeVisibility);
  });
  syncModeVisibility();

  // The study and series folder names only matter when there are folders.
  const namesRows = form.querySelectorAll("[data-series-names-row]");
  function syncLayout() {
    const flat = form.querySelector('input[name="layout"][value="flat"]')?.checked;
    namesRows.forEach((row) => {
      if (row instanceof HTMLElement) {
        row.hidden = Boolean(flat);
      }
    });
  }
  form.querySelectorAll('input[name="layout"]').forEach((radio) => radio.addEventListener("change", syncLayout));
  syncLayout();

  const browseBtn = form.querySelector("[data-anon-browse]");
  const browseStatus = form.querySelector("[data-anon-browse-status]");
  const directoryInput = form.querySelector("[data-anon-output-dir]");
  browseBtn?.addEventListener("click", async () => {
    browseBtn.disabled = true;
    if (browseStatus instanceof HTMLElement) {
      browseStatus.hidden = true;
    }
    let message = "";
    try {
      const response = await fetch("/api/fs/pick-directory?purpose=dicom", { method: "POST" });
      const payload = await response.json().catch(() => ({}));
      if (response.ok && payload.path && directoryInput instanceof HTMLInputElement) {
        directoryInput.value = payload.path;
      } else if (response.status === 403) {
        message = "Your account may not use the folder dialog. Type the path instead.";
      } else if (response.status === 400) {
        message = "No folder was chosen, or this computer could not show a folder dialog. Type the path instead.";
      } else {
        message = payload.detail || "The folder dialog is not available. Type the path instead.";
      }
    } catch {
      message = "The folder dialog is not available. Type the path instead.";
    } finally {
      browseBtn.disabled = false;
    }
    if (message && browseStatus instanceof HTMLElement) {
      browseStatus.textContent = message;
      browseStatus.hidden = false;
    }
  });
}

// Study table on Dicom Anonymizer / Dicom Pixel Redact: a select-all box, a live
// "N of M selected" line, and a run button that says what it will do
// ("Anonymize 2 studies") and stays disabled until something is checked.
function initStudyPick(scope) {
  const root = scope instanceof Element ? scope : document;
  root.querySelectorAll("[data-study-pick]").forEach((pick) => {
    if (pick.dataset.studyPickReady === "1") {
      return;
    }
    pick.dataset.studyPickReady = "1";
    const form = pick.closest("form");
    const boxes = [...pick.querySelectorAll('input[name="study_uid"]')];
    const all = pick.querySelector("[data-study-pick-all]");
    const count = pick.querySelector("[data-study-pick-count]");
    const run = form?.querySelector("[data-study-pick-run]");
    const noun = (n) => (n === 1 ? "study" : "studies");

    function sync() {
      const checked = boxes.filter((box) => box.checked).length;
      if (all instanceof HTMLInputElement) {
        all.checked = checked > 0 && checked === boxes.length;
        all.indeterminate = checked > 0 && checked < boxes.length;
      }
      if (count) {
        const found = `${boxes.length} ${noun(boxes.length)} found`;
        count.textContent = checked ? `${found} · ${checked} selected` : `${found} · none selected`;
      }
      if (run instanceof HTMLButtonElement) {
        const verb = run.dataset.runVerb || "Run";
        run.disabled = checked === 0;
        run.textContent = checked ? `${verb} ${checked} ${noun(checked)}` : `${verb} selected`;
      }
    }
    all?.addEventListener("change", () => {
      boxes.forEach((box) => {
        box.checked = all.checked;
      });
      sync();
    });
    boxes.forEach((box) => box.addEventListener("change", sync));
    sync();
  });
}

// A choice with one short explanation per option: show only the selected
// option's line ([data-choice-hints] > [data-hint-for="value"]). Without JS
// every line stays visible.
function initChoiceHints(scope) {
  const root = scope instanceof Element ? scope : document;
  root.querySelectorAll("[data-choice-hints]").forEach((group) => {
    if (group.dataset.choiceHintsReady === "1") {
      return;
    }
    group.dataset.choiceHintsReady = "1";
    const radios = [...group.querySelectorAll('input[type="radio"]')];
    function sync() {
      const value = radios.find((radio) => radio.checked)?.value || "";
      group.querySelectorAll("[data-hint-for]").forEach((hint) => {
        hint.hidden = hint.getAttribute("data-hint-for") !== value;
      });
    }
    radios.forEach((radio) => radio.addEventListener("change", sync));
    sync();
  });
}

function initCleanerPreview(scope) {
  const root = scope instanceof Element ? scope : document;
  const canvas = root.matches?.("[data-pixel-redact-preview-canvas]")
    ? root
    : root.querySelector?.("[data-pixel-redact-preview-canvas]");
  if (!(canvas instanceof HTMLCanvasElement) || canvas.dataset.pixel_redactPreviewBound === "1") {
    return;
  }
  canvas.dataset.pixel_redactPreviewBound = "1";

  const form = canvas.closest("form");
  const xInput = form?.querySelector("#pixel-redact-region-x");
  const yInput = form?.querySelector("#pixel-redact-region-y");
  const wInput = form?.querySelector("#pixel-redact-region-width");
  const hInput = form?.querySelector("#pixel-redact-region-height");
  const labelInput = form?.querySelector("#pixel-redact-region-label");
  if (!(xInput instanceof HTMLInputElement) || !(yInput instanceof HTMLInputElement)
      || !(wInput instanceof HTMLInputElement) || !(hInput instanceof HTMLInputElement)) {
    return;
  }

  const ctx = canvas.getContext("2d");
  const origRows = parseFloat(canvas.dataset.origRows || String(canvas.height)) || canvas.height;
  const origCols = parseFloat(canvas.dataset.origCols || String(canvas.width)) || canvas.width;
  const scaleX = origCols / canvas.width;
  const scaleY = origRows / canvas.height;

  const img = new Image();
  let ready = false;

  function drawBase() {
    if (!ready) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
  }

  function drawRect(x0, y0, x1, y1) {
    drawBase();
    const x = Math.min(x0, x1);
    const y = Math.min(y0, y1);
    const w = Math.abs(x1 - x0);
    const h = Math.abs(y1 - y0);
    ctx.fillStyle = "rgba(220, 38, 38, 0.35)";
    ctx.fillRect(x, y, w, h);
    ctx.strokeStyle = "rgba(220, 38, 38, 0.9)";
    ctx.lineWidth = 1;
    ctx.strokeRect(x + 0.5, y + 0.5, w, h);
    const label = (labelInput?.value || "").trim();
    if (label && w > 4 && h > 4) {
      const fontSize = Math.max(8, Math.min(h * 0.6, w / Math.max(1, label.length) / 0.6));
      ctx.save();
      ctx.font = `700 ${fontSize}px monospace`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillStyle = "#ffffff";
      ctx.fillText(label, x + w / 2, y + h / 2, w - 4);
      ctx.restore();
    }
  }

  function drawExistingRegion() {
    const x = (parseFloat(xInput.value) || 0) / scaleX;
    const y = (parseFloat(yInput.value) || 0) / scaleY;
    const w = (parseFloat(wInput.value) || 0) / scaleX;
    const h = (parseFloat(hInput.value) || 0) / scaleY;
    if (w > 0 && h > 0) {
      drawRect(x, y, x + w, y + h);
    }
  }

  img.addEventListener("load", () => {
    ready = true;
    drawBase();
    drawExistingRegion();
  });
  img.src = canvas.dataset.imageSrc || "";

  if (labelInput instanceof HTMLInputElement) {
    labelInput.addEventListener("input", drawExistingRegion);
  }

  function canvasPoint(event) {
    const rect = canvas.getBoundingClientRect();
    const source = event.touches && event.touches.length ? event.touches[0] : event;
    const x = ((source.clientX - rect.left) / rect.width) * canvas.width;
    const y = ((source.clientY - rect.top) / rect.height) * canvas.height;
    return {
      x: Math.max(0, Math.min(canvas.width, x)),
      y: Math.max(0, Math.min(canvas.height, y)),
    };
  }

  function applyRegion(x0, y0, x1, y1) {
    const x = Math.round(Math.min(x0, x1) * scaleX);
    const y = Math.round(Math.min(y0, y1) * scaleY);
    const w = Math.round(Math.abs(x1 - x0) * scaleX);
    const h = Math.round(Math.abs(y1 - y0) * scaleY);
    xInput.value = String(x);
    yInput.value = String(y);
    wInput.value = String(w);
    hInput.value = String(Math.max(1, h));
  }

  let dragging = false;
  let start = { x: 0, y: 0 };

  canvas.addEventListener("mousedown", (event) => {
    dragging = true;
    start = canvasPoint(event);
    event.preventDefault();
  });
  canvas.addEventListener("mousemove", (event) => {
    if (!dragging) return;
    const point = canvasPoint(event);
    drawRect(start.x, start.y, point.x, point.y);
  });
  window.addEventListener("mouseup", (event) => {
    if (!dragging) return;
    dragging = false;
    const point = canvasPoint(event);
    applyRegion(start.x, start.y, point.x, point.y);
  });
  canvas.addEventListener("touchstart", (event) => {
    dragging = true;
    start = canvasPoint(event);
    event.preventDefault();
  }, { passive: false });
  canvas.addEventListener("touchmove", (event) => {
    if (!dragging) return;
    const point = canvasPoint(event);
    drawRect(start.x, start.y, point.x, point.y);
    event.preventDefault();
  }, { passive: false });
  canvas.addEventListener("touchend", (event) => {
    if (!dragging) return;
    dragging = false;
    const point = canvasPoint(event);
    applyRegion(start.x, start.y, point.x, point.y);
  });
}

// Dicom Router rule form: show the daily or the interval schedule fields, and
// fields that only apply to one choice ([data-reveal-when="name=value"]).
function initRouteRuleForm() {
  const form = document.querySelector("#rule-form form");
  if (!form) {
    return;
  }
  function sync() {
    const daily = form.querySelector("[data-schedule-mode]")?.value === "daily";
    form.querySelectorAll("[data-schedule-daily]").forEach((el) => { el.hidden = !daily; });
    form.querySelectorAll("[data-schedule-interval]").forEach((el) => { el.hidden = daily; });
    form.querySelectorAll("[data-required-when-daily]").forEach((el) => { el.required = daily; });
    form.querySelectorAll("[data-reveal-when]").forEach((el) => {
      const [name, value] = el.getAttribute("data-reveal-when").split("=");
      el.hidden = !value.split("|").includes(form.querySelector(`[name="${name}"]`)?.value);
    });
    // A box that is only needed for one kind of rule is required only then: a required box that is
    // hidden can never be filled in, and the browser would refuse the form without a word.
    form.querySelectorAll("[data-required-when]").forEach((el) => {
      const [name, value] = el.getAttribute("data-required-when").split("=");
      el.required = value.split("|").includes(form.querySelector(`[name="${name}"]`)?.value);
    });
  }
  form.addEventListener("change", sync);
  // A required field inside a closed <details> can't be focused, so the
  // browser would refuse to submit without saying why. Open it first.
  form.addEventListener("invalid", (event) => {
    const section = event.target.closest("details");
    if (section) {
      section.open = true;
    }
  }, true);
  sync();
}

// Testbench: show the Q/R, MWL and Study Date fields only for the services
// that use them.
function initTestbenchServiceFields() {
  const service = document.getElementById("service");
  if (!service) {
    return;
  }
  const qr = document.getElementById("qr-fields");
  const mwl = document.getElementById("mwl-fields");
  const studyDate = document.getElementById("study-date-field");
  function sync() {
    const value = service.value;
    if (qr) qr.hidden = !(value === "c-find" || value === "mwl-find");
    if (mwl) mwl.hidden = value !== "mwl-find";
    if (studyDate) studyDate.hidden = value !== "c-find";
  }
  service.addEventListener("change", sync);
  sync();
}

// Send Image to PACS: toggle between the Study Root C-FIND lookup fields
// and the manual-entry fields, for an order whose study has no image yet
// stored (so it can't be found by either Worklist or a PACS query).
function initSendImageForm(scope) {
  const root = scope instanceof Element ? scope : document;
  root.querySelectorAll("[data-send-image-mode]").forEach((fieldset) => {
    const form = fieldset.closest("form");
    if (!form || form.dataset.sendImageReady === "1") {
      return;
    }
    form.dataset.sendImageReady = "1";
    const groups = {
      lookup: form.querySelectorAll("[data-send-image-lookup-fields]"),
      patient: form.querySelectorAll("[data-send-image-patient-fields]"),
      manual: form.querySelectorAll("[data-send-image-manual-fields]"),
    };
    function sync() {
      const checked = form.querySelector("[data-send-image-mode-radio]:checked");
      const mode = checked ? checked.value : "lookup";
      Object.entries(groups).forEach(([name, elements]) => {
        elements.forEach((el) => { el.hidden = name !== mode; });
      });
    }
    form.querySelectorAll("[data-send-image-mode-radio]").forEach((radio) => {
      radio.addEventListener("change", sync);
    });
    sync();
  });
}

// C-ECHO: toggle between a saved remote node and typing AE Title/host/port
// in for a one-off run, so an unknown or not-yet-configured node doesn't
// need to be saved under Configuration → Remote nodes first.
function initToolRemoteModeForm(scope) {
  const root = scope instanceof Element ? scope : document;
  root.querySelectorAll("[data-remote-mode]").forEach((fieldset) => {
    const form = fieldset.closest("form");
    if (!form || form.dataset.remoteModeReady === "1") {
      return;
    }
    form.dataset.remoteModeReady = "1";
    const savedFields = form.querySelectorAll("[data-remote-mode-saved]");
    const manualFields = form.querySelectorAll("[data-remote-mode-manual]");
    const remoteSelect = form.querySelector('[name="remote_id"]');
    // Every required box in the manual group (AE Title and Host). A required box that is hidden can
    // never be filled in, and the browser then refuses to submit the form without saying why.
    const manualRequired = form.querySelectorAll("[data-remote-mode-manual] [required]");
    function sync() {
      const checked = form.querySelector("[data-remote-mode-radio]:checked");
      const manual = checked ? checked.value === "manual" : false;
      savedFields.forEach((el) => { el.hidden = manual; });
      manualFields.forEach((el) => { el.hidden = !manual; });
      if (remoteSelect) remoteSelect.required = !manual;
      manualRequired.forEach((el) => { el.required = manual; });
    }
    form.querySelectorAll("[data-remote-mode-radio]").forEach((radio) => {
      radio.addEventListener("change", sync);
    });
    sync();
  });
}

initNavTree();
initDicomImport();
initRouteRuleForm();

// The Modalities menu on the study-query forms: the closed menu says what is ticked.
function syncModalityMenus(root = document) {
  root.querySelectorAll("[data-modality-menu]").forEach((menu) => {
    const summary = menu.querySelector("[data-modality-summary]");
    const picked = [...menu.querySelectorAll('input[type="checkbox"]:checked')].map((box) => box.value);
    if (summary) {
      summary.textContent = picked.length ? picked.join(", ") : "Any";
    }
  });
}
document.addEventListener("change", (event) => {
  if (event.target instanceof Element && event.target.closest("[data-modality-menu]")) {
    syncModalityMenus();
  }
});
syncModalityMenus();
initTestbenchServiceFields();
initPdfStoreForm(document);
initAnonymizeForm(document);
initSendImageForm(document);
initToolRemoteModeForm(document);
initStudyPick(document);
initChoiceHints(document);
initCleanerPreview(document);
initThemePreference();
enhanceSelectMenus();

document.addEventListener("submit", (event) => {
  const form = event.target;
  if (!(form instanceof HTMLFormElement)) {
    return;
  }
  // A confirmation can sit on the form (every submit) or on one submit button
  // (only that action): data-confirm="…" instead of an inline onclick, so the
  // Content-Security-Policy can stay script-src 'self'.
  const message = event.submitter?.dataset?.confirm || form.dataset.confirm;
  if (message && !window.confirm(message)) {
    event.preventDefault();
    return;
  }
  // Plain (non-htmx) forms navigate the whole page away on submit, which
  // can take a while for a C-FIND/C-MOVE/C-STORE run — disable the button
  // and swap in a busy label so the click has visible feedback instead of
  // looking like nothing happened. htmx forms manage their own
  // hx-indicator, so leave those alone.
  if (form.hasAttribute("hx-post") || form.hasAttribute("hx-get")) {
    return;
  }
  // A form that answers with a file download (data-download) never leaves the
  // page, so nothing would ever clear the busy label. Leave its button alone.
  if (form.hasAttribute("data-download")) {
    return;
  }
  const submitter = event.submitter;
  // Deferred: disabling the submitter synchronously in this handler drops
  // its name=value pair from the submitted form data (the browser decides
  // which fields to include before the submit event finishes), so the
  // button must stay enabled until the browser has already captured it.
  window.setTimeout(() => {
    form.querySelectorAll('button[type="submit"]').forEach((button) => {
      button.disabled = true;
    });
    if (submitter instanceof HTMLButtonElement) {
      submitter.textContent = submitter.dataset.busyText || "Working…";
    }
  }, 0);
});

document.querySelectorAll("[data-autohide]").forEach((node) => {
  window.setTimeout(() => {
    node.style.display = "none";
  }, 3500);
});

// "Present as" can be a typed AE Title: the last option of the dropdown stands for it, and its value follows the box.
function syncIdentityPick(pick) {
  const select = pick.querySelector("select");
  const input = pick.querySelector("[data-identity-ae]");
  const typed = select ? select.querySelector("option[data-typed]") : null;
  if (!select || !(input instanceof HTMLInputElement) || !typed) {
    return;
  }
  const on = select.selectedOptions[0] === typed;
  input.hidden = !on;
  input.required = on; // a hidden box must never be required, or the form refuses to send with no sign
  typed.value = "ae:" + input.value.trim();
}
function syncIdentityPicks() {
  document.querySelectorAll("[data-identity-pick]").forEach(syncIdentityPick);
}
["change", "input"].forEach((type) =>
  document.addEventListener(type, (event) => {
    const pick = event.target instanceof Element ? event.target.closest("[data-identity-pick]") : null;
    if (pick) {
      syncIdentityPick(pick);
    }
  })
);
document.addEventListener("htmx:afterSwap", syncIdentityPicks);
syncIdentityPicks();

document.body.addEventListener("change", (event) => {
  const select = event.target;
  if (!(select instanceof HTMLSelectElement) || select.name !== "identity_id") {
    return;
  }
  const option = select.selectedOptions[0];
  const form = select.form;
  if (!option || !form) {
    return;
  }
  const station = form.querySelector('[name="station_ae_title"]');
  const modality = form.querySelector('[name="modality"]');
  if (station instanceof HTMLInputElement && option.dataset.station !== undefined) {
    station.value = option.dataset.station;
  }
  if (modality instanceof HTMLInputElement && option.dataset.modality) {
    modality.value = option.dataset.modality;
  }
});

function splitHl7Lines(text) {
  const normalized = String(text || "").replace(/\r\n/g, "\n").replace(/\r/g, "\n");
  if (!normalized) {
    return [""];
  }
  return normalized.split("\n");
}

function parseHl7Segment(line) {
  const value = String(line || "").replace(/\r/g, "");
  if (value.length >= 3) {
    return { id: value.slice(0, 3), rest: value.slice(3) };
  }
  return { id: value, rest: "" };
}

function composeHl7Segment(id, rest) {
  const type = String(id || "")
    .replace(/[\r\n]/g, "")
    .slice(0, 3)
    .toUpperCase();
  return type + String(rest || "").replace(/\r/g, "");
}

function resizeHl7Field(node) {
  if (!(node instanceof HTMLTextAreaElement)) {
    return;
  }
  node.style.height = "auto";
  node.style.height = `${Math.max(node.scrollHeight, 42)}px`;
}

// Field names for the HL7 "Fields" view, taken from the HL7 Analyzer's field table.
const HL7_FIELD_NAMES = {"MSH":{"1":"Field Separator","2":"Encoding Characters","3":"Sending Application","4":"Sending Facility","5":"Receiving Application","6":"Receiving Facility","7":"Date/Time of Message","8":"Security","9":"Message Type","10":"Message Control ID","11":"Processing ID","12":"Version ID","13":"Sequence Number","15":"Accept Acknowledgment Type","16":"Application Acknowledgment Type","17":"Country Code","18":"Character Set","19":"Principal Language Of Message","21":"Message Profile Identifier"},"EVN":{"1":"Event Type Code","2":"Recorded Date/Time","3":"Date/Time Planned Event","4":"Event Reason Code","5":"Operator ID","6":"Event Occurred","7":"Event Facility"},"PID":{"1":"Set ID","2":"Patient ID (External)","3":"Patient Identifier List","4":"Alternate Patient ID","5":"Patient Name","6":"Mother’s Maiden Name","7":"Date/Time of Birth","8":"Administrative Sex","10":"Race","11":"Patient Address","13":"Phone Number — Home","14":"Phone Number — Business","15":"Primary Language","16":"Marital Status","18":"Patient Account Number","19":"SSN Number — Patient","20":"Driver’s License Number","22":"Ethnic Group","29":"Patient Death Date and Time","30":"Patient Death Indicator"},"PD1":{"3":"Patient Primary Facility","4":"Patient Primary Care Provider","12":"Protection Indicator"},"PV1":{"1":"Set ID","2":"Patient Class","3":"Assigned Patient Location","4":"Admission Type","6":"Prior Patient Location","7":"Attending Doctor","8":"Referring Doctor","9":"Consulting Doctor","10":"Hospital Service","14":"Admit Source","18":"Patient Type","19":"Visit Number","36":"Discharge Disposition","39":"Servicing Facility","44":"Admit Date/Time","45":"Discharge Date/Time"},"MRG":{"1":"Prior Patient Identifier List","2":"Prior Alternate Patient ID","3":"Prior Patient Account Number","5":"Prior Visit Number","7":"Prior Patient Name"},"ORC":{"1":"Order Control","2":"Placer Order Number","3":"Filler Order Number","4":"Placer Group Number","5":"Order Status","7":"Quantity/Timing","9":"Date/Time of Transaction","10":"Entered By","12":"Ordering Provider","13":"Enterer’s Location","15":"Order Effective Date/Time","16":"Order Control Code Reason","17":"Entering Organization","21":"Ordering Facility Name"},"OBR":{"1":"Set ID","2":"Placer Order Number","3":"Filler Order Number","4":"Universal Service Identifier","5":"Priority","6":"Requested Date/Time","7":"Observation Date/Time","8":"Observation End Date/Time","11":"Specimen Action Code","13":"Relevant Clinical Info","14":"Specimen Received Date/Time","15":"Specimen Source","16":"Ordering Provider","18":"Placer Field 1","19":"Placer Field 2","20":"Filler Field 1","21":"Filler Field 2","22":"Results Rpt/Status Chng Date/Time","24":"Diagnostic Serv Sect ID","25":"Result Status","27":"Quantity/Timing","31":"Reason for Study","32":"Principal Result Interpreter","34":"Technician","36":"Scheduled Date/Time","44":"Procedure Code","45":"Procedure Code Modifier"},"OBX":{"1":"Set ID","2":"Value Type","3":"Observation Identifier","4":"Observation Sub-ID","5":"Observation Value","6":"Units","7":"References Range","8":"Abnormal Flags","11":"Observation Result Status","14":"Date/Time of the Observation","15":"Producer’s ID","16":"Responsible Observer","17":"Observation Method","18":"Equipment Instance Identifier","19":"Date/Time of the Analysis"},"MSA":{"1":"Acknowledgment Code","2":"Message Control ID","3":"Text Message","4":"Expected Sequence Number","6":"Error Condition"},"ERR":{"1":"Error Code and Location","2":"Error Location","3":"HL7 Error Code","4":"Severity","5":"Application Error Code","6":"Application Error Parameter","7":"Diagnostic Information","8":"User Message"},"NTE":{"1":"Set ID","2":"Source of Comment","3":"Comment","4":"Comment Type"},"TQ1":{"1":"Set ID","2":"Quantity","3":"Repeat Pattern","7":"Start Date/Time","8":"End Date/Time","9":"Priority","12":"Conjunction"},"SCH":{"1":"Placer Appointment ID","2":"Filler Appointment ID","6":"Event Reason","7":"Appointment Reason","8":"Appointment Type","11":"Appointment Timing Quantity","16":"Filler Contact Person","19":"Filler Contact Location","20":"Entered By Person","25":"Filler Status Code"},"FT1":{"1":"Set ID","2":"Transaction ID","4":"Transaction Date","6":"Transaction Type","7":"Transaction Code","10":"Transaction Quantity","11":"Transaction Amount — Extended","16":"Assigned Patient Location","20":"Performed By Code","21":"Ordered By Code","25":"Procedure Code"},"DG1":{"1":"Set ID","2":"Diagnosis Coding Method","3":"Diagnosis Code","4":"Diagnosis Description","5":"Diagnosis Date/Time","6":"Diagnosis Type"},"ZDS":{"1":"Study Instance UID"}};
const HL7_SEGMENT_TITLES = {"MSH":"Message Header","EVN":"Event Type","PID":"Patient Identification","PD1":"Patient Additional Demographics","PV1":"Patient Visit","MRG":"Merge Patient Information","ORC":"Common Order","OBR":"Observation Request","OBX":"Observation / Result","MSA":"Message Acknowledgment","ERR":"Error","NTE":"Notes and Comments","TQ1":"Timing / Quantity","SCH":"Scheduling Activity","FT1":"Financial Transaction","DG1":"Diagnosis","ZDS":"Study Instance UID (site segment)"};

// Component names (HL7 2.4 data types) and which data type each named field has; later HL7 versions may add components.
const HL7_DATATYPES = {"CE":["Identifier","Text","Name of Coding System","Alternate Identifier","Alternate Text","Name of Alternate Coding System"],"CWE":["Identifier","Text","Name of Coding System","Alternate Identifier","Alternate Text","Name of Alternate Coding System","Coding System Version ID","Alternate Coding System Version ID","Original Text"],"CX":["ID Number","Check Digit","Check Digit Scheme","Assigning Authority","Identifier Type Code","Assigning Facility","Effective Date","Expiration Date"],"XPN":["Family Name","Given Name","Second and Further Given Names","Suffix","Prefix","Degree","Name Type Code","Name Representation Code"],"XCN":["ID Number","Family Name","Given Name","Second and Further Given Names","Suffix","Prefix","Degree","Source Table","Assigning Authority","Name Type Code","Check Digit","Check Digit Scheme","Identifier Type Code","Assigning Facility","Name Representation Code"],"XAD":["Street Address","Other Designation","City","State or Province","Zip or Postal Code","Country","Address Type","Other Geographic Designation","County/Parish Code"],"XTN":["Telephone Number","Telecommunication Use Code","Telecommunication Equipment Type","Email Address","Country Code","Area/City Code","Local Number","Extension","Any Text"],"XON":["Organization Name","Organization Name Type Code","ID Number","Check Digit","Check Digit Scheme","Assigning Authority","Identifier Type Code","Assigning Facility","Name Representation Code","Organization Identifier"],"EI":["Entity Identifier","Namespace ID","Universal ID","Universal ID Type"],"HD":["Namespace ID","Universal ID","Universal ID Type"],"MSG":["Message Code","Trigger Event","Message Structure"],"PT":["Processing ID","Processing Mode"],"VID":["Version ID","Internationalization Code","International Version ID"],"PL":["Point of Care","Room","Bed","Facility","Location Status","Person Location Type","Building","Floor","Location Description"],"TQ":["Quantity","Interval","Duration","Start Date/Time","End Date/Time","Priority","Condition","Text","Conjunction","Order Sequencing"],"SPS":["Specimen Source Name or Code","Additives","Specimen Collection Method","Body Site","Site Modifier","Collection Method Modifier Code","Specimen Role"],"NDL":["Name","Start Date/Time","End Date/Time","Point of Care","Room","Bed","Facility","Location Status","Patient Location Type","Building","Floor"],"DLN":["License Number","Issuing State, Province or Country","Expiration Date"],"ELD":["Segment ID","Sequence","Field Position","Code Identifying Error"],"ERL":["Segment ID","Segment Sequence","Field Position","Field Repetition","Component Number","Sub-Component Number"],"CQ":["Quantity","Units"],"RP":["Pointer","Application ID","Type of Data","Subtype"]};
const HL7_FIELD_TYPES = {"MSH":{"3":"HD","4":"HD","5":"HD","6":"HD","9":"MSG","11":"PT","12":"VID","19":"CE","21":"EI"},"EVN":{"4":"CE","5":"XCN","7":"HD"},"PID":{"2":"CX","3":"CX","4":"CX","5":"XPN","6":"XPN","10":"CE","11":"XAD","13":"XTN","14":"XTN","15":"CE","16":"CE","18":"CX","20":"DLN","22":"CE"},"PD1":{"3":"XON","4":"XCN"},"PV1":{"3":"PL","6":"PL","7":"XCN","8":"XCN","9":"XCN","19":"CX"},"MRG":{"1":"CX","2":"CX","3":"CX","5":"CX","7":"XPN"},"ORC":{"2":"EI","3":"EI","4":"EI","7":"TQ","10":"XCN","12":"XCN","13":"PL","16":"CE","17":"CE","21":"XON"},"OBR":{"2":"EI","3":"EI","4":"CE","15":"SPS","16":"XCN","27":"TQ","31":"CE","32":"NDL","34":"NDL","44":"CE","45":"CE"},"OBX":{"3":"CE","6":"CE","15":"CE","16":"XCN","17":"CE","18":"EI"},"MSA":{"6":"CE"},"ERR":{"1":"ELD","2":"ERL","3":"CWE","5":"CWE"},"NTE":{"4":"CE"},"TQ1":{"2":"CQ","9":"CWE"},"SCH":{"1":"EI","2":"EI","6":"CE","7":"CE","8":"CE","11":"TQ","16":"XCN","19":"PL","20":"XCN","25":"CE"},"FT1":{"7":"CE","16":"PL","20":"XCN","21":"XCN","25":"CE"},"DG1":{"3":"CE"},"ZDS":{"1":"RP"}};

// HL7-defined tables behind the pick-lists in the Fields view (subset; sites may use more values, so typing stays free).
const HL7_TABLES = {"0119":{"title":"Order control","codes":[["NW","New order (IS Link: add order)"],["SC","Status changed (IS Link: update order)"],["CA","Cancel order request (IS Link: cancel order)"],["XO","Change order request (not in the IS Link table; applied like SC on the system tested)"],["XX","Order changed, unsolicited"],["XR","Changed as requested"],["UX","Unable to change"],["OK","Order accepted and OK"],["UA","Unable to accept order"],["OC","Order canceled"],["CR","Canceled as requested"],["UC","Unable to cancel"],["DC","Discontinue order request"],["OD","Order discontinued"],["DR","Discontinued as requested"],["UD","Unable to discontinue"],["HD","Hold order request"],["OH","Order held"],["UH","Unable to put on hold"],["HR","On hold as requested"],["RL","Release previous hold"],["OE","Order released"],["OR","Released as requested"],["UR","Unable to release"],["RP","Order replace request"],["RQ","Replaced as requested"],["RU","Replaced unsolicited"],["UM","Unable to replace"],["PA","Parent order"],["CH","Child order"],["RO","Replacement order"],["RE","Observations to follow"],["RR","Request received"],["SR","Response to send order status request"],["SS","Send order status request"],["SN","Send order number"],["NA","Number assigned"],["CN","Combined result"],["DE","Data errors"]]},"0038":{"title":"Order status","codes":[["SC","In process, scheduled"],["IP","In process, unspecified"],["A","Some, but not all, results available"],["CM","Order is completed"],["CA","Order was canceled"],["DC","Order was discontinued"],["HD","Order is on hold"],["RP","Order has been replaced"],["ER","Error, order not found"]]},"0123":{"title":"Result status","codes":[["O","Order received"],["I","Procedure incomplete"],["S","Scheduled, not done"],["A","Some results available"],["P","Preliminary"],["R","Results stored, not verified"],["F","Final"],["C","Corrected, final"],["M","Corrected, not final"],["N","Done, results pending"],["X","Order cancelled"],["SC","Not a result status: used in an earlier Vue test"]]},"0027":{"title":"Priority","codes":[["S","Stat (highest priority)"],["A","ASAP"],["R","Routine"],["P","Preop"],["C","Callback"],["T","Timing critical"]]},"0065":{"title":"Specimen action code","codes":[["A","Add ordered tests to the existing specimen"],["G","Generated order; reflex order"],["L","Lab to obtain specimen from patient"],["O","Specimen obtained by service other than lab"],["P","Pending specimen; order sent prior to delivery"],["R","Revised order"],["S","Schedule the tests specified below"]]},"0001":{"title":"Administrative sex","codes":[["F","Female"],["M","Male"],["O","Other"],["U","Unknown"],["A","Ambiguous"],["N","Not applicable"]]},"0002":{"title":"Marital status","codes":[["S","Single"],["M","Married"],["D","Divorced"],["W","Widowed"],["A","Separated"],["E","Legally separated"],["C","Common law"],["G","Living together"],["P","Domestic partner"],["R","Registered domestic partner"],["N","Annulled"],["I","Interlocked"],["B","Unreported"],["T","Unreported"],["O","Other"],["U","Unknown"]]},"0004":{"title":"Patient class","codes":[["I","Inpatient"],["O","Outpatient"],["E","Emergency"],["P","Preadmit"],["R","Recurring patient"],["B","Obstetrics"],["C","Commercial account"],["N","Not applicable"],["U","Unknown"]]},"0103":{"title":"Processing ID","codes":[["P","Production"],["T","Training"],["D","Debugging"]]},"0104":{"title":"Version ID","codes":[["2.3","Release 2.3"],["2.3.1","Release 2.3.1"],["2.4","Release 2.4"],["2.5","Release 2.5"],["2.5.1","Release 2.5.1"],["2.6","Release 2.6"],["2.7","Release 2.7"]]},"0155":{"title":"Acknowledgment condition","codes":[["AL","Always"],["NE","Never"],["ER","Error/reject conditions only"],["SU","Successful completion only"]]},"0211":{"title":"Character set","codes":[["ASCII","7-bit ASCII"],["8859/1","Latin-1, Western European"],["8859/2","Latin-2, Eastern European"],["8859/5","Cyrillic"],["UNICODE UTF-8","UTF-8"]]},"0008":{"title":"Acknowledgment code","codes":[["AA","Application accept"],["AE","Application error"],["AR","Application reject"],["CA","Commit accept"],["CE","Commit error"],["CR","Commit reject"]]},"0125":{"title":"Value type","codes":[["ST","String"],["NM","Numeric"],["TX","Text"],["FT","Formatted text"],["CE","Coded entry"],["DT","Date"],["TM","Time"],["TS","Time stamp"],["SN","Structured numeric"],["ED","Encapsulated data"],["RP","Reference pointer"],["CX","Extended composite ID"],["XCN","Extended composite ID and name"],["XPN","Extended person name"],["XAD","Extended address"],["XTN","Extended telephone number"],["XON","Extended organization name"],["PN","Person name"],["TQ","Timing/quantity"]]},"0085":{"title":"Observation result status","codes":[["F","Final"],["P","Preliminary"],["C","Correction to a final result"],["D","Deletes the OBX record"],["I","Specimen in lab, results pending"],["N","Not asked"],["O","Order detail only, no result"],["R","Results entered, not verified"],["S","Partial results"],["U","Status changed to final without resending"],["W","Post original as wrong"],["X","Results cannot be obtained"]]},"0078":{"title":"Abnormal flags","codes":[["N","Normal"],["L","Below normal"],["H","Above normal"],["LL","Below lower panic limit"],["HH","Above upper panic limit"],["<","Below absolute low"],[">","Above absolute high"],["A","Abnormal"],["AA","Very abnormal"],["S","Susceptible"],["R","Resistant"],["I","Intermediate"],["NEG","Negative"],["POS","Positive"]]},"0136":{"title":"Yes/no","codes":[["Y","Yes"],["N","No"]]},"0076":{"title":"Message type","codes":[["ORM","Order message"],["ORU","Observation result"],["ORR","Order response"],["ACK","General acknowledgment"],["ADT","Admit, discharge, transfer"],["SIU","Scheduling information"],["MDM","Medical document management"],["QRY","Query"],["DFT","Detail financial transaction"],["VXU","Vaccination update"]]},"0003":{"title":"Event type","codes":[["O01","Order message"],["R01","Unsolicited observation message"],["A01","Admit / visit notification"],["A02","Transfer a patient"],["A03","Discharge / end visit"],["A04","Register a patient"],["A05","Pre-admit a patient"],["A08","Update patient information"],["A11","Cancel admit"],["A13","Cancel discharge"],["A28","Add person information"],["A31","Update person information"],["A40","Merge patient"],["S12","Notification of new appointment booking"],["S13","Notification of appointment rescheduling"],["S15","Notification of appointment cancellation"],["S26","Notification that patient did not show up"],["T02","Original document notification and content"]]}};
const HL7_TABLE_FIELDS = {"ORC-1":"0119","ORC-5":"0038","OBR-25":"0123","OBR-5":"0027","OBR-11":"0065","PID-8":"0001","PID-16":"0002","PV1-2":"0004","MSH-11.1":"0103","MSH-12.1":"0104","MSH-15":"0155","MSH-16":"0155","MSH-18":"0211","MSA-1":"0008","OBX-2":"0125","OBX-11":"0085","OBX-8":"0078","PID-30":"0136","PD1-12":"0136","MSH-9.1":"0076","MSH-9.2":"0003"};

// The delimiters a message declares in MSH (defaults when there is no MSH).
function hl7Delimiters(text) {
  const msh = splitHl7Lines(text).find((line) => line.startsWith("MSH")) || "";
  const field = msh[3] || "|";
  const end = msh.indexOf(field, 4);
  const encoding = end > 4 ? msh.slice(4, end) : "^~\\&";
  return { field, comp: encoding[0] || "^", rep: encoding[1] || "~" };
}

// One segment line as numbered fields. MSH-1 is the separator itself, so its numbering is shifted.
function hl7SegmentModel(line, delims) {
  const parts = String(line || "").replace(/\r/g, "").split(delims.field);
  const id = parts[0] || "";
  if (!/^[A-Z][A-Z0-9]{2}$/.test(id)) {
    return { id: "", line: parts.join(delims.field), fields: [] };
  }
  const fields =
    id === "MSH"
      ? [{ n: 1, value: delims.field, fixed: true }, { n: 2, value: parts[1] || "", fixed: true }].concat(
          parts.slice(2).map((value, i) => ({ n: i + 3, value }))
        )
      : parts.slice(1).map((value, i) => ({ n: i + 1, value }));
  return { id, line: "", fields };
}

function hl7SegmentLine(segment, delims) {
  if (!segment.id) {
    return segment.line;
  }
  const values = segment.fields.map((f) => f.value);
  if (segment.id === "MSH") {
    return ["MSH", values[1] || "", ...values.slice(2)].join(delims.field);
  }
  return [segment.id, ...values].join(delims.field);
}

function initHl7Editor(root) {
  if (!(root instanceof HTMLElement) || root.dataset.hl7Ready === "1") {
    return;
  }
  const raw = root.querySelector(".hl7-body");
  const segments = root.querySelector("[data-hl7-segments]");
  const addBtn = root.querySelector("[data-hl7-add-segment]");
  const form = root.closest("form");
  if (!(raw instanceof HTMLTextAreaElement) || !(segments instanceof HTMLElement)) {
    return;
  }
  root.dataset.hl7Ready = "1";
  root.classList.add("is-ready");
  let view = "segments";

  // "Fields" view: one box per field (and per component), named, with what you changed marked.
  const fieldsBox = root.querySelector("[data-hl7-fields]");
  let fieldModel = [];
  let fieldOriginal = [];
  let fieldDelims = hl7Delimiters("");
  let showEmpty = false;
  let suggestBox = null;
  const ignoredSuggestions = new Set();
  const openSegments = new Set(); // segments the user has opened; the rest stay folded
  const appliedSuggestions = new Set(); // kept across views, forgotten when the message is sent

  function fieldValueOriginal(segIndex, n) {
    const seg = fieldOriginal[segIndex];
    const same = seg && fieldModel[segIndex] && seg.id === fieldModel[segIndex].id;
    return same ? seg.fields.find((f) => f.n === n)?.value || "" : null;
  }

  function commitFields() {
    raw.value = fieldModel.map((segment) => hl7SegmentLine(segment, fieldDelims)).join("\n");
    fieldsBox?.querySelectorAll("[data-fld]").forEach((box) => {
      const [segIndex, n] = box.getAttribute("data-fld").split(":").map(Number);
      const current = fieldModel[segIndex]?.fields.find((f) => f.n === n)?.value || "";
      const was = fieldValueOriginal(segIndex, n);
      box.classList.toggle("is-changed", was !== null && was !== current);
    });
    updateSegmentCounts();
    updateSuggestions();
  }

  // The folded segment still says how many fields it has, how many hold a value and how many you changed.
  function updateSegmentCounts() {
    fieldsBox?.querySelectorAll("[data-seg]").forEach((card) => {
      const segIndex = Number(card.getAttribute("data-seg"));
      const fields = (fieldModel[segIndex]?.fields || []).filter((f) => !f.fixed);
      const filled = fields.filter((f) => f.value !== "").length;
      const changed = fields.filter((f) => {
        const was = fieldValueOriginal(segIndex, f.n);
        return was !== null && was !== f.value;
      }).length;
      const node = card.querySelector("[data-seg-count]");
      if (node) {
        node.textContent = ` · ${fields.length} field${fields.length === 1 ? "" : "s"} · ${filled} filled${changed ? ` · ${changed} changed` : ""}`;
      }
      card.classList.toggle("has-changes", changed > 0);
    });
  }

  function setFieldValue(segIndex, n, value) {
    const fields = fieldModel[segIndex].fields;
    let field = fields.find((f) => f.n === n);
    if (!field) {
      while (fields.length < n - 1) {
        fields.push({ n: fields.length + 1, value: "" });
      }
      field = { n, value: "" };
      fields.push(field);
    }
    field.value = value;
    commitFields();
  }

  // Suggestions and warnings. Nothing is changed unless you press Apply.
  const DATE_FIELDS = { MSH: [7], ORC: [9, 15], OBR: [6, 7, 8, 14, 22, 36], PID: [7], PV1: [44, 45], EVN: [2, 3, 6] };
  const HL7_TIME = /^\d{4}(\d{2}(\d{2}(\d{2}(\d{2}(\d{2}(\.\d+)?)?)?)?)?)?([+-]\d{4})?$/;

  function utcStamp() {
    return new Date().toISOString().replace(/[-:T]/g, "").slice(0, 14);
  }

  function firstSegment(model, id) {
    const index = model.findIndex((segment) => segment.id === id);
    return index < 0 ? null : { index, segment: model[index] };
  }

  function valueIn(model, id, n) {
    const found = firstSegment(model, id);
    return found ? found.segment.fields.find((f) => f.n === n)?.value || "" : "";
  }

  function changedField(id, n) {
    return valueIn(fieldModel, id, n) !== valueIn(fieldOriginal, id, n);
  }

  function setNamedField(id, n, value) {
    const found = firstSegment(fieldModel, id);
    if (found) {
      setFieldValue(found.index, n, value);
    }
  }

  function adjustOn(name) {
    const box = form?.elements.namedItem(name);
    return box instanceof HTMLInputElement && box.checked;
  }

  // 1. A value you changed that is also somewhere else in the message.
  function sameValueSuggestions() {
    const out = [];
    const d = fieldDelims;
    fieldModel.forEach((segment, si) => {
      if (!segment.id) {
        return;
      }
      segment.fields.forEach((field) => {
        const was = fieldValueOriginal(si, field.n);
        if (field.fixed || was === null || was === "" || was === field.value) {
          return;
        }
        if ((DATE_FIELDS[segment.id] || []).includes(field.n) || (segment.id === "MSH" && field.n === 10)) {
          return;
        }
        const oldParts = was.split(d.comp);
        const newParts = field.value.split(d.comp);
        oldParts.forEach((oldPart, ci) => {
          const newPart = newParts[ci] || "";
          if (oldPart === newPart || oldPart.length < 4 || newPart === "") {
            return;
          }
          const hits = [];
          fieldModel.forEach((other, sj) => {
            if (!other.id) {
              return;
            }
            other.fields.forEach((g) => {
              const gWas = fieldValueOriginal(sj, g.n);
              const edited = gWas !== null && gWas !== g.value;
              const skipTarget = other.id === "MSH" && (g.n === 10 || g.n === 7);
              if (g.fixed || skipTarget || (sj === si && g.n === field.n) || edited || !g.value.includes(oldPart)) {
                return;
              }
              hits.push({ sj, n: g.n, label: `${other.id}-${g.n}` });
            });
          });
          if (hits.length) {
            const where = `${segment.id}-${field.n}${oldParts.length > 1 ? `.${ci + 1}` : ""}`;
            out.push({
              key: `same:${si}:${field.n}:${ci}:${oldPart}:${newPart}`,
              kind: "suggest",
              text: `${where} changed from ${oldPart} to ${newPart}. The old value is also in ${hits.map((h) => h.label).join(", ")}. Change it there too?`,
              note: "A mismatch between these fields is a common reason an order is ignored.",
              apply: () => hits.forEach((h) => {
                const current = fieldModel[h.sj].fields.find((f) => f.n === h.n)?.value || "";
                setFieldValue(h.sj, h.n, current.split(oldPart).join(newPart));
              }),
            });
          }
        });
      });
    });
    return out;
  }

  // 2. The order control and the statuses that go with it.
  function orderStatusSuggestions() {
    const out = [];
    if (!firstSegment(fieldModel, "ORC") || !(changedField("ORC", 1) || changedField("ORC", 5) || changedField("OBR", 25))) {
      return out;
    }
    const control = valueIn(fieldModel, "ORC", 1).split(fieldDelims.comp)[0].toUpperCase();
    const orderStatus = valueIn(fieldModel, "ORC", 5);
    const resultStatus = valueIn(fieldModel, "OBR", 25);
    const hasObr = Boolean(firstSegment(fieldModel, "OBR"));
    if (control === "CA") {
      if (orderStatus !== "CA") {
        out.push({
          key: "ca-orc5",
          kind: "suggest",
          text: `ORC-1 is CA (cancel) but ORC-5 is ${orderStatus || "empty"}. Set ORC-5 to CA?`,
          note: "Not tested yet on IS Link: the one CA test kept ORC-5 IP and the later updates were still applied.",
          apply: () => setNamedField("ORC", 5, "CA"),
        });
      }
      if (hasObr && resultStatus !== "X") {
        out.push({
          key: "ca-obr25",
          kind: "suggest",
          text: `ORC-1 is CA (cancel) but OBR-25 is ${resultStatus || "empty"}. Set OBR-25 to X (order cancelled)?`,
          note: "Standard HL7. OBR-25 had no visible effect on the IS Link we tested.",
          apply: () => setNamedField("OBR", 25, "X"),
        });
      }
    }
    if (control === "NW" && hasObr && resultStatus === "") {
      out.push({
        key: "nw-obr25",
        kind: "suggest",
        text: "ORC-1 is NW (new order) and OBR-25 is empty. Set OBR-25 to O (order received)?",
        note: "Standard HL7. OBR-25 had no visible effect on the IS Link we tested.",
        apply: () => setNamedField("OBR", 25, "O"),
      });
    }
    if ((control === "SC" || control === "XO") && ["F", "C", "X"].includes(resultStatus.toUpperCase())) {
      out.push({
        key: "update-final",
        kind: "warn",
        text: `ORC-1 is ${control} (update) but OBR-25 is ${resultStatus} (${{ F: "final", C: "corrected", X: "cancelled" }[resultStatus.toUpperCase()]}). An update to a finished or cancelled exam may be skipped.`,
        note: "Standard HL7; not tested on IS Link.",
      });
    }
    return out;
  }

  // ORU (result) messages: one OBR and a number of OBX lines.
  function segmentsOf(id) {
    return fieldModel.map((segment, index) => ({ index, segment })).filter((item) => item.segment.id === id);
  }

  function resultSuggestions() {
    const out = [];
    const type = valueIn(fieldModel, "MSH", 9).split(fieldDelims.comp)[0].toUpperCase();
    if (type !== "ORU") {
      return out;
    }
    const observations = segmentsOf("OBX");
    const obrStatus = valueIn(fieldModel, "OBR", 25).split(fieldDelims.comp)[0].toUpperCase();
    const fieldOf = (item, n) => item.segment.fields.find((f) => f.n === n)?.value || "";
    if (!firstSegment(fieldModel, "OBR")) {
      out.push({ key: "oru-obr", kind: "warn", text: "MSH-9 says ORU (a result) but the message has no OBR segment.", note: "" });
    }
    if (observations.length === 0) {
      out.push({ key: "oru-obx", kind: "warn", text: "MSH-9 says ORU (a result) but the message has no OBX line. The report text goes in OBX-5.", note: "" });
    }
    // OBR-25 and OBX-11 should tell the same story (F final, P preliminary, C corrected, X cancelled).
    const same = ["F", "P", "C", "X"];
    const mismatched = observations.filter((item) => {
      const status = fieldOf(item, 11).toUpperCase();
      return status !== "" && obrStatus !== "" && same.includes(obrStatus) && status !== obrStatus;
    });
    if (mismatched.length && (changedField("OBR", 25) || changedField("OBX", 11))) {
      out.push({
        key: `obx11-${obrStatus}`,
        kind: "suggest",
        text: `OBR-25 is ${obrStatus} but ${mismatched.length} OBX line${mismatched.length === 1 ? " has" : "s have"} a different OBX-11. Set OBX-11 to ${obrStatus} on all OBX lines?`,
        note: "Standard HL7. A viewer often shows the OBX status, not the OBR one.",
        apply: () => observations.forEach((item) => setFieldValue(item.index, 11, obrStatus)),
      });
    }
    if (obrStatus === "" && observations.length) {
      out.push({ key: "oru-obr25", kind: "warn", text: "OBR-25 (result status) is empty on an ORU. Most systems expect F, P or C there.", note: "" });
    }
    const numbers = observations.map((item) => fieldOf(item, 1));
    const wanted = observations.map((_, i) => String(i + 1));
    if (observations.length && numbers.join("|") !== wanted.join("|")) {
      out.push({
        key: `obx1-${numbers.join(",")}`,
        kind: "suggest",
        text: `The OBX Set IDs (OBX-1) are ${numbers.map((n) => n || "empty").join(", ")}; they normally count 1, 2, 3 ...`,
        note: "",
        apply: () => observations.forEach((item, i) => setFieldValue(item.index, 1, String(i + 1))),
      });
    }
    observations.forEach((item, i) => {
      const valueType = fieldOf(item, 2).split(fieldDelims.comp)[0].toUpperCase();
      const result = fieldOf(item, 5);
      if (valueType === "NM" && result !== "" && !result.includes("{") && Number.isNaN(Number(result))) {
        out.push({ key: `obx-nm-${i}-${result}`, kind: "warn", text: `OBX ${i + 1} has value type NM (numeric) but OBX-5 is "${result.slice(0, 30)}". Use ST or TX for text.`, note: "" });
      }
      if (valueType === "" && result !== "") {
        out.push({ key: `obx-type-${i}`, kind: "warn", text: `OBX ${i + 1} has a result in OBX-5 but no value type in OBX-2 (TX for report text, NM for a number).`, note: "" });
      }
    });
    return out;
  }

  // Adds an OBX line after the last one, so a report with several lines can be extended here.
  function addObxLine() {
    const observations = segmentsOf("OBX");
    const at = observations.length ? observations[observations.length - 1].index + 1 : fieldModel.length;
    // Same result status as the other OBX lines (or as OBR-25) and an empty text result.
    const status = (observations.length ? valueIn(fieldModel, "OBX", 11) : valueIn(fieldModel, "OBR", 25)).split(fieldDelims.comp)[0];
    const cells = ["OBX", String(observations.length + 1), "TX", "", "", "", "", "", "", "", status];
    const segment = hl7SegmentModel(cells.join(fieldDelims.field), fieldDelims);
    fieldModel.splice(at, 0, segment);
    fieldOriginal.splice(at, 0, JSON.parse(JSON.stringify(segment)));
    openSegments.clear();
    openSegments.add(at);
    commitFields();
    renderFields();
  }

  // 3. A resend that still looks like the old message.
  function resendSuggestions() {
    const out = [];
    const edited = fieldModel.some((segment, si) => segment.fields.some((f) => {
      const was = fieldValueOriginal(si, f.n);
      return was !== null && was !== f.value;
    }));
    if (!edited) {
      return out;
    }
    const controlId = valueIn(fieldModel, "MSH", 10);
    if (controlId && !controlId.includes("{") && !changedField("MSH", 10) && !adjustOn("new_control_id")) {
      out.push({
        key: "new-control-id",
        kind: "suggest",
        text: `MSH-10 is still ${controlId}. Give this message a new control ID and time?`,
        note: "A repeated message is often ACKed and then ignored as a duplicate. Adjust before sending has a switch for this too.",
        apply: () => {
          const stamp = utcStamp();
          setNamedField("MSH", 10, `D${stamp}${Math.floor(Math.random() * 4096).toString(16).padStart(3, "0")}`);
          setNamedField("MSH", 7, stamp);
        },
      });
    }
    const txn = valueIn(fieldModel, "ORC", 9);
    if (txn && !txn.includes("{") && changedField("ORC", 1) && !changedField("ORC", 9) && !adjustOn("change_order")) {
      out.push({
        key: "txn-time",
        kind: "suggest",
        text: `ORC-1 changed, but ORC-9 (transaction time) is still ${txn}. Set it to now?`,
        note: "Adjust before sending sets it automatically when Change existing order is on.",
        apply: () => setNamedField("ORC", 9, utcStamp()),
      });
    }
    return out;
  }

  // 4. Things that look wrong. Only a warning.
  function warnings() {
    const out = [];
    const type = valueIn(fieldModel, "MSH", 9).split(fieldDelims.comp)[0].toUpperCase();
    if (type === "ORM" && (!firstSegment(fieldModel, "ORC") || !firstSegment(fieldModel, "OBR"))) {
      out.push({ key: "orm-segments", kind: "warn", text: "MSH-9 says ORM (an order) but the message has no ORC or no OBR segment.", note: "" });
    }
    if (firstSegment(fieldModel, "PID") && valueIn(fieldModel, "PID", 3).split(fieldDelims.comp)[0] === "") {
      out.push({ key: "pid3-empty", kind: "warn", text: "PID-3 (patient identifier) is empty.", note: "" });
    }
    Object.entries(DATE_FIELDS).forEach(([id, numbers]) => {
      numbers.forEach((n) => {
        const value = valueIn(fieldModel, id, n).split(fieldDelims.comp)[0];
        if (value && !value.includes("{") && !HL7_TIME.test(value)) {
          out.push({ key: `time:${id}-${n}:${value}`, kind: "warn", text: `${id}-${n} is ${value}, which is not an HL7 date/time (YYYYMMDD or YYYYMMDDHHMMSS).`, note: "" });
        }
      });
    });
    return out;
  }

  function updateSuggestions() {
    if (!(suggestBox instanceof HTMLElement) || !suggestBox.isConnected) {
      return;
    }
    const items = [...sameValueSuggestions(), ...orderStatusSuggestions(), ...resultSuggestions(), ...resendSuggestions(), ...warnings()].filter(
      (item) => !ignoredSuggestions.has(item.key) && !appliedSuggestions.has(item.key)
    );
    suggestBox.replaceChildren();
    suggestBox.hidden = items.length === 0;
    items.forEach((item) => {
      const row = document.createElement("div");
      row.className = `hl7-sug ${item.kind === "warn" ? "is-warn" : "is-suggest"}`;
      const body = document.createElement("div");
      body.className = "hl7-sug-body";
      const text = document.createElement("span");
      text.textContent = `${item.kind === "warn" ? "Check: " : "Suggestion: "}${item.text}`;
      body.append(text);
      if (item.note) {
        const note = document.createElement("small");
        note.className = "hint";
        note.textContent = item.note;
        body.append(note);
      }
      const actions = document.createElement("div");
      actions.className = "hl7-sug-actions";
      if (item.apply) {
        const apply = document.createElement("button");
        apply.type = "button";
        apply.className = "button compact";
        apply.textContent = "Apply";
        apply.addEventListener("click", () => {
          item.apply();
          if (item.key === "new-control-id" || item.key === "txn-time") {
            appliedSuggestions.add(item.key);
          }
          renderFields();
        });
        actions.append(apply);
      }
      const ignore = document.createElement("button");
      ignore.type = "button";
      ignore.className = "link-button";
      ignore.textContent = "Ignore";
      ignore.addEventListener("click", () => {
        ignoredSuggestions.add(item.key);
        updateSuggestions();
      });
      actions.append(ignore);
      row.append(body, actions);
      suggestBox.append(row);
    });
  }

  function buildFields() {
    if (!(fieldsBox instanceof HTMLElement)) {
      return;
    }
    fieldDelims = hl7Delimiters(raw.value);
    fieldModel = splitHl7Lines(raw.value)
      .filter((line) => line.trim() !== "")
      .map((line) => hl7SegmentModel(line, fieldDelims));
    fieldOriginal = JSON.parse(JSON.stringify(fieldModel));
    ignoredSuggestions.clear();
    renderFields();
  }

  function renderFields() {
    fieldsBox.replaceChildren();
    const bar = document.createElement("div");
    bar.className = "hl7-fields-bar";
    const showLabel = document.createElement("label");
    const toggle = document.createElement("input");
    toggle.type = "checkbox";
    toggle.checked = showEmpty;
    toggle.setAttribute("data-hl7-show-empty", "");
    toggle.addEventListener("change", () => {
      showEmpty = toggle.checked;
      renderFields();
    });
    showLabel.append(toggle, " Show empty fields");
    const setAll = (open) => {
      fieldModel.forEach((segment, index) => {
        if (segment.id) {
          if (open) {
            openSegments.add(index);
          } else {
            openSegments.delete(index);
          }
        }
      });
      fieldsBox.querySelectorAll("[data-seg]").forEach((node) => {
        node.open = open;
      });
    };
    const expand = document.createElement("button");
    expand.type = "button";
    expand.className = "link-button";
    expand.textContent = "Expand all";
    expand.addEventListener("click", () => setAll(true));
    const collapse = document.createElement("button");
    collapse.type = "button";
    collapse.className = "link-button";
    collapse.textContent = "Collapse all";
    collapse.addEventListener("click", () => setAll(false));
    const hint = document.createElement("span");
    hint.className = "hint";
    hint.textContent = "Changed fields are marked; the arrow puts the value back to what it was when you opened Fields.";
    const addObx = document.createElement("button");
    addObx.type = "button";
    addObx.className = "link-button";
    addObx.textContent = "Add OBX line";
    addObx.title = "Add one more result line (OBX) after the last one";
    addObx.hidden = !firstSegment(fieldModel, "OBR");
    addObx.setAttribute("data-hl7-add-obx", "");
    addObx.addEventListener("click", addObxLine);
    bar.append(showLabel, expand, collapse, addObx, hint);
    fieldsBox.append(bar);
    suggestBox = document.createElement("div");
    suggestBox.className = "hl7-suggest";
    suggestBox.setAttribute("aria-live", "polite");
    fieldsBox.append(suggestBox);

    fieldModel.forEach((segment, segIndex) => {
      if (!segment.id) {
        const note = document.createElement("p");
        note.className = "hint";
        note.textContent = `Not a segment (kept as it is): ${segment.line.slice(0, 60)}`;
        fieldsBox.append(note);
        return;
      }
      const card = document.createElement("details");
      card.className = "hl7-fseg";
      card.setAttribute("data-seg", String(segIndex));
      card.open = openSegments.has(segIndex);
      card.addEventListener("toggle", () => {
        if (card.open) {
          openSegments.add(segIndex);
        } else {
          openSegments.delete(segIndex);
        }
      });
      const head = document.createElement("summary");
      const name = document.createElement("span");
      name.className = "hl7-fseg-name";
      const title = HL7_SEGMENT_TITLES[segment.id];
      name.textContent = title ? `${segment.id} · ${title}` : segment.id;
      const count = document.createElement("span");
      count.className = "hl7-fseg-count";
      count.setAttribute("data-seg-count", "");
      head.append(name, count);
      card.append(head);
      const header = document.createElement("div");
      header.className = "hl7-fields-header";
      header.setAttribute("aria-hidden", "true");
      ["Field", "Component", "Value", "Meaning"].forEach((text) => {
        const cellNode = document.createElement("span");
        cellNode.textContent = text;
        header.append(cellNode);
      });
      card.append(header);
      const dict = HL7_FIELD_NAMES[segment.id] || {};
      const known = Object.keys(dict).map(Number);
      const lastShown = showEmpty ? Math.max(segment.fields.length, ...known, 0) : segment.fields.length;
      for (let n = 1; n <= lastShown; n += 1) {
        const field = segment.fields.find((f) => f.n === n);
        const value = field ? field.value : "";
        const was = fieldValueOriginal(segIndex, n);
        const named = dict[n];
        const present =
          value !== "" || (was !== null && was !== "") || (showEmpty && (field !== undefined || Boolean(named)));
        if (!present) {
          continue;
        }
        card.append(fieldControl(segment, segIndex, n, value, named));
      }
      fieldsBox.append(card);
    });
    commitFields();
  }

  // A pick-list next to a coded field, and what the current value means. Typing any other value stays possible.
  function attachTable(input, key, meaning, prefix = "") {
    const table = HL7_TABLES[HL7_TABLE_FIELDS[key]];
    if (!table) {
      return;
    }
    const number = HL7_TABLE_FIELDS[key];
    const pick = document.createElement("select");
    pick.className = "hl7-pick";
    pick.setAttribute("aria-label", `Pick a value for ${key} (HL7 table ${number}, ${table.title})`);
    pick.title = `HL7 table ${number}: ${table.title}`;
    const first = document.createElement("option");
    first.value = "";
    first.textContent = "Pick…";
    pick.append(first);
    table.codes.forEach(([code, text]) => {
      const option = document.createElement("option");
      option.value = code;
      option.textContent = `${code} · ${text}`;
      pick.append(option);
    });
    function describe() {
      const value = input.value.trim();
      if (!value || value.includes("{") || value.includes(fieldDelims.rep)) {
        meaning.textContent = "";
        return;
      }
      const hit = table.codes.find(([code]) => code === value) || table.codes.find(([code]) => code.toUpperCase() === value.toUpperCase());
      meaning.textContent = prefix + (hit ? hit[1] : `Not in HL7 table ${number} (${table.title}); sent as it is.`);
    }
    pick.addEventListener("change", () => {
      if (pick.value) {
        input.value = pick.value;
        input.dispatchEvent(new Event("input", { bubbles: true }));
        pick.value = "";
      }
    });
    input.addEventListener("input", describe);
    // Input and pick-list share one row; the meaning goes underneath.
    const row = document.createElement("span");
    row.className = "hl7-pickrow";
    input.before(row);
    row.append(input, pick);
    describe();
  }

  function fieldControl(segment, segIndex, n, value, named) {
    const box = document.createElement("div");
    box.className = "hl7-fld";
    box.setAttribute("data-fld", `${segIndex}:${n}`);
    const label = document.createElement("div");
    label.className = "hl7-fld-label";
    const code = document.createElement("code");
    code.textContent = `${segment.id}-${n}`;
    label.append(code, named ? ` ${named}` : "");
    const reset = document.createElement("button");
    reset.type = "button";
    reset.className = "link-button hl7-fld-reset";
    reset.title = "Put back the original value";
    reset.setAttribute("aria-label", `Put back ${segment.id}-${n}`);
    reset.textContent = "↶";
    reset.addEventListener("click", () => {
      const was = fieldValueOriginal(segIndex, n);
      setFieldValue(segIndex, n, was === null ? "" : was);
      renderFields();
    });
    label.append(reset);
    box.append(label);

    const fixed = segment.fields.find((f) => f.n === n)?.fixed === true;
    const d = fieldDelims;
    const inputsRow = document.createElement("div");
    inputsRow.className = "hl7-fld-inputs";
    // One row per component: its name, the value (with a pick-list for coded values) and what the value means.
    const cell = (tag, cls) => {
      const node = document.createElement(tag);
      node.className = cls;
      return node;
    };
    const typeName = HL7_FIELD_TYPES[segment.id]?.[n];
    const names = typeName ? HL7_DATATYPES[typeName] : null;
    if (typeName) {
      box.title = `${typeName} (HL7 2.4)`;
    }
    const hasComponents = !fixed && !value.includes(d.rep) && (value.includes(d.comp) || Boolean(names));
    if (hasComponents) {
      const parts = value.split(d.comp);
      const count = names && showEmpty ? Math.max(names.length, parts.length) : parts.length;
      while (parts.length < count) {
        parts.push("");
      }
      if (parts.length > 1) {
        box.classList.add("is-wide");
      }
      const inputs = parts.map((part, i) => {
        const compName = names && names[i] ? names[i] : "";
        const tag = cell("span", "hl7-comp");
        tag.textContent = compName ? `${i + 1} · ${compName}` : String(i + 1);
        const input = document.createElement("input");
        input.type = "text";
        input.value = part;
        input.spellcheck = false;
        input.setAttribute("aria-label", `${segment.id}-${n}.${i + 1}${compName ? ` ${compName}` : ""}`);
        const meaning = cell("small", "hl7-meaning");
        inputsRow.append(tag, input, meaning);
        attachTable(input, `${segment.id}-${n}.${i + 1}`, meaning);
        return input;
      });
      inputs.forEach((input) =>
        input.addEventListener("input", () => {
          const clean = (text) => text.split(d.field).join(" ").split(d.comp).join(" ").replace(/[\r\n]/g, " ");
          const values = inputs.map((i) => clean(i.value));
          while (values.length && values[values.length - 1] === "") {
            values.pop();
          }
          setFieldValue(segIndex, n, values.join(d.comp));
        })
      );
    } else {
      const input = document.createElement("input");
      input.type = "text";
      input.value = value;
      input.spellcheck = false;
      input.disabled = fixed;
      input.setAttribute("aria-label", `${segment.id}-${n}`);
      input.addEventListener("input", () => {
        setFieldValue(segIndex, n, input.value.split(d.field).join(" ").replace(/[\r\n]/g, " "));
      });
      const meaning = cell("small", "hl7-meaning");
      inputsRow.append(cell("span", "hl7-comp"), input, meaning);
      attachTable(input, `${segment.id}-${n}`, meaning);
    }
    box.append(inputsRow);
    return box;
  }

  function setView(next) {
    view = next === "raw" ? "raw" : next === "fields" ? "fields" : "segments";
    root.classList.toggle("is-raw", view === "raw");
    root.classList.toggle("is-fields", view === "fields");
    root.querySelectorAll("[data-hl7-view]").forEach((btn) => {
      const active = btn.getAttribute("data-hl7-view") === view;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-pressed", active ? "true" : "false");
    });
    if (view === "segments") {
      rebuildRows();
    }
    if (view === "fields") {
      buildFields();
    }
  }

  function syncRawFromRows() {
    const lines = [...segments.querySelectorAll(".hl7-seg-row")].map((row) => {
      const id = row.querySelector(".hl7-seg-id");
      const fields = row.querySelector(".hl7-seg-fields");
      const type = id instanceof HTMLInputElement ? id.value : "";
      const rest = fields instanceof HTMLTextAreaElement ? fields.value : "";
      return composeHl7Segment(type, rest);
    });
    raw.value = lines.join("\n");
  }

  function addRow(line) {
    const parsed = parseHl7Segment(line);
    const row = document.createElement("div");
    row.className = "hl7-seg-row";

    const id = document.createElement("input");
    id.className = "hl7-seg-id";
    id.type = "text";
    id.maxLength = 3;
    id.spellcheck = false;
    id.autocomplete = "off";
    id.setAttribute("aria-label", "Segment ID");
    id.value = parsed.id;

    const fields = document.createElement("textarea");
    fields.className = "hl7-seg-fields";
    fields.rows = 1;
    fields.spellcheck = false;
    fields.wrap = "soft";
    fields.setAttribute("aria-label", "Segment fields");
    fields.value = parsed.rest;

    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "link-button danger hl7-seg-remove";
    remove.setAttribute("aria-label", "Remove segment");
    remove.textContent = "Remove";

    id.addEventListener("input", () => {
      id.value = id.value.replace(/[\r\n]/g, "").slice(0, 3).toUpperCase();
      syncRawFromRows();
    });
    fields.addEventListener("input", () => {
      resizeHl7Field(fields);
      syncRawFromRows();
    });
    remove.addEventListener("click", () => {
      const rows = segments.querySelectorAll(".hl7-seg-row");
      if (rows.length <= 1) {
        id.value = "";
        fields.value = "";
        resizeHl7Field(fields);
      } else {
        row.remove();
      }
      syncRawFromRows();
    });

    row.append(id, fields, remove);
    segments.append(row);
    resizeHl7Field(fields);
  }

  function rebuildRows() {
    segments.replaceChildren();
    splitHl7Lines(raw.value).forEach(addRow);
  }

  root.querySelectorAll("[data-hl7-view]").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (view === "segments") {
        syncRawFromRows();
      }
      setView(btn.getAttribute("data-hl7-view") || "segments");
    });
  });

  if (addBtn) {
    addBtn.addEventListener("click", () => {
      addRow("");
      syncRawFromRows();
      const lastId = segments.querySelector(".hl7-seg-row:last-child .hl7-seg-id");
      if (lastId instanceof HTMLInputElement) {
        lastId.focus();
      }
    });
  }

  if (form) {
    form.addEventListener("submit", () => {
      if (view === "segments") {
        syncRawFromRows();
      }
    });
    // A sent message is a duplicate if it goes out again unchanged, so ask again after a send.
    const forgetApplied = () => {
      appliedSuggestions.clear();
      ignoredSuggestions.clear();
    };
    form.addEventListener("submit", forgetApplied);
    form.addEventListener("htmx:beforeRequest", forgetApplied);
  }

  setView("segments");
}

// HL7 send: the host a chosen remote node lends, and a summary of which
// "Adjust before sending" rewrites are on, so they're visible while folded.
function initHl7Form(scope) {
  const root = scope instanceof Element ? scope : document;
  const form = root.querySelector("[data-hl7-form]");
  if (!(form instanceof HTMLFormElement) || form.dataset.hl7FormReady === "1") {
    return;
  }
  form.dataset.hl7FormReady = "1";
  const remote = form.querySelector("[data-hl7-remote]");
  const host = form.querySelector("[data-hl7-host]");
  function applyRemote() {
    if (!(remote instanceof HTMLSelectElement) || !(host instanceof HTMLInputElement)) {
      return;
    }
    const option = remote.selectedOptions[0];
    const lent = option?.getAttribute("data-host") || "";
    host.placeholder = lent ? `${lent} (from the node; type to override)` : "10.0.0.20";
    // An HL7 interface node has an HL7 port (a DICOM node's port is no use here), so it fills the port too.
    const lentPort = option?.getAttribute("data-port") || "";
    const portField = form.elements.namedItem("port");
    if (lentPort && portField instanceof HTMLInputElement) {
      portField.value = lentPort;
    }
  }
  // A saved destination fills the connection fields and the MSH names; the message is not touched.
  const destination = form.querySelector("[data-hl7-destination]");
  const destinationDelete = form.querySelector("[data-hl7-destination-delete]");
  function setField(name, text) {
    const el = form.elements.namedItem(name);
    if (el && "value" in el) {
      el.value = text;
    }
  }
  function applyDestination(fill) {
    const option = destination instanceof HTMLSelectElement ? destination.selectedOptions[0] : null;
    const picked = !!(option && option.value);
    if (destinationDelete instanceof HTMLButtonElement) {
      destinationDelete.disabled = !picked;
    }
    if (!fill || !picked) {
      return;
    }
    const data = option.dataset;
    if (remote instanceof HTMLSelectElement) {
      remote.value = "";
    }
    setField("host", data.host || "");
    setField("port", data.port || "");
    setField("mllp", data.mllp || "mllp");
    const names = [data.sendingApp, data.sendingFacility, data.receivingApp, data.receivingFacility].map((v) => v || "");
    setField("msh_sending_app", names[0]);
    setField("msh_sending_facility", names[1]);
    setField("msh_receiving_app", names[2]);
    setField("msh_receiving_facility", names[3]);
    const box = form.elements.namedItem("msh_names");
    if (box instanceof HTMLInputElement) {
      box.checked = names.some(Boolean);
    }
    applyRemote();
    applyStamps();
  }
  const summary = form.querySelector("[data-hl7-stamps-summary]");
  const value = (name) => (form.elements.namedItem(name)?.value || "").trim();
  // What each rewrite will do, in the words the result uses.
  const describe = {
    names: () => {
      const parts = [["MSH-3", "msh_sending_app"], ["MSH-4", "msh_sending_facility"], ["MSH-5", "msh_receiving_app"], ["MSH-6", "msh_receiving_facility"]]
        .filter(([, field]) => value(field))
        .map(([label, field]) => `${label} → ${value(field)}`);
      return parts.length ? parts.join(", ") : "MSH-3 to MSH-6 (nothing set)";
    },
    control: () => "New MSH-10",
    order: () => `ORC-1 → ${value("orc_control")}`,
    reason: () => {
      const text = value("obr_reason_text");
      const code = value("obr_reason_code") || text.split(/\s+/)[0];
      return code ? `OBR-31 → ${code}${text ? `^${text}` : ""}` : "OBR-31 as CE";
    },
    status: () => `OBR-25 → ${value("obr_status")}${value("orc_status") ? ` · ORC-5 → ${value("orc_status")}` : ""}`,
  };
  function applyStamps() {
    const on = [];
    form.querySelectorAll("[data-stamp]").forEach((box) => {
      const fields = box.closest(".stamp")?.querySelector("[data-stamp-fields]");
      if (fields instanceof HTMLElement) {
        fields.hidden = !box.checked;
      }
      if (box.checked) {
        on.push(describe[box.getAttribute("data-stamp")]?.() || "");
      }
    });
    if (summary) {
      summary.textContent = on.length ? `Rewritten on send: ${on.join(" · ")}` : "Nothing is rewritten; the message is sent as it is";
    }
  }
  destination?.addEventListener("change", () => applyDestination(true));
  remote?.addEventListener("change", applyRemote);
  form.querySelector("[data-hl7-stamps]")?.addEventListener("change", applyStamps);
  form.querySelector("[data-hl7-stamps]")?.addEventListener("input", applyStamps);
  applyRemote();
  applyStamps();
  applyDestination(false);
}

function initHl7Editors(scope) {
  const root = scope instanceof Element ? scope : document;
  if (root instanceof HTMLElement && root.matches("[data-hl7-editor]")) {
    initHl7Editor(root);
  }
  root.querySelectorAll("[data-hl7-editor]").forEach(initHl7Editor);
}

// A message handed over from the HL7 analyzer (same tab; kept in sessionStorage only until it is read here).
(function takeHl7Handoff() {
  try {
    const raw = document.querySelector("[data-hl7-editor] .hl7-body");
    const text = window.sessionStorage.getItem("az-handoff-hl7-send");
    if (text === null || !(raw instanceof HTMLTextAreaElement)) {
      return;
    }
    window.sessionStorage.removeItem("az-handoff-hl7-send");
    raw.value = text.replace(/\r\n|\r|\n/g, "\n");
  } catch {
    // Browser storage can be blocked; the message can be copied instead.
  }
})();

initHl7Editors(document);
initHl7Form(document);

// Remote node form: an HL7 interface has no AE title, so the field stops being required for that type.
function initRemoteKind(scope) {
  const root = scope instanceof Element ? scope : document;
  const kind = root.querySelector("[data-remote-kind]");
  const ae = root.querySelector("[data-remote-ae]");
  if (!(kind instanceof HTMLSelectElement) || !(ae instanceof HTMLInputElement) || kind.dataset.ready === "1") {
    return;
  }
  kind.dataset.ready = "1";
  const star = ae.closest(".fld")?.querySelector(".req");
  const apply = () => {
    const none = kind.value === "hl7";
    ae.required = !none;
    if (star instanceof HTMLElement) {
      star.hidden = none;
    }
  };
  kind.addEventListener("change", apply);
  apply();
}
initRemoteKind(document);
window.addEventListener("resize", () => {
  document.querySelectorAll(".hl7-seg-fields").forEach(resizeHl7Field);
});

document.body.addEventListener("htmx:afterSwap", (event) => {
  const target = event.detail.target;
  if (target instanceof HTMLElement) {
    initHl7Editors(target);
    initPdfStoreForm(document);
    initCleanerPreview(target);
  }
  if (target && target.id === "log-view-panel") {
    const view = document.getElementById("log-view");
    const follow = document.getElementById("log-follow");
    if (view instanceof HTMLElement && follow instanceof HTMLInputElement && follow.checked) {
      view.scrollTop = view.scrollHeight;
    }
  }
});

const initialLogView = document.getElementById("log-view");
if (initialLogView) {
  initialLogView.scrollTop = initialLogView.scrollHeight;
}

function csvCell(value) {
  const text = value == null ? "" : String(value);
  if (/[",\n\r]/.test(text)) {
    return `"${text.replaceAll('"', '""')}"`;
  }
  return text;
}

function downloadText(filename, text, type) {
  const blob = new Blob([text], { type });
  if (window.navigator && typeof window.navigator.msSaveOrOpenBlob === "function") {
    window.navigator.msSaveOrOpenBlob(blob, filename);
    return true;
  }
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.rel = "noopener";
  document.body.appendChild(link);
  link.click();
  window.setTimeout(() => {
    link.remove();
    URL.revokeObjectURL(url);
  }, 1500);
  return true;
}

function copyText(text) {
  if (navigator.clipboard && navigator.clipboard.writeText) {
    return navigator.clipboard.writeText(text);
  }
  const area = document.createElement("textarea");
  area.value = text;
  area.setAttribute("readonly", "");
  area.style.position = "fixed";
  area.style.left = "-9999px";
  document.body.appendChild(area);
  area.select();
  document.execCommand("copy");
  area.remove();
  return Promise.resolve();
}

function findAdvancedForm() {
  return document.querySelector("[data-find-advanced]");
}

function findValueInput(form, keyword) {
  return form.querySelector(`[data-find-value="${keyword}"]`);
}

function selectedFindLevel(form) {
  const checked = form.querySelector("[data-find-level]:checked");
  return checked ? checked.value : "STUDY";
}

function collectFindValues(form) {
  const values = {};
  form.querySelectorAll("[data-find-value]").forEach((input) => {
    values[input.getAttribute("data-find-value")] = input.value.trim();
  });
  return values;
}

function setFindValue(form, keyword, value) {
  const input = findValueInput(form, keyword);
  if (input) {
    input.value = value || "";
  }
}

function setFindLevel(form, level) {
  const radio = form.querySelector(`[data-find-level][value="${level}"]`);
  if (radio) {
    radio.checked = true;
  }
}

const MODALITY_CHIP_CODES = ["CR", "CT", "DX", "MG", "MR", "NM", "OT", "PT", "RF", "SC", "SR", "US", "XA"];

function syncModalityChipsFromInput(form) {
  const input = findValueInput(form, "ModalitiesInStudy");
  const chipsBox = form.querySelector("[data-find-modality-chips]");
  if (!input || !chipsBox) {
    return;
  }
  const tokens = input.value
    .split("\\")
    .map((token) => token.trim().toUpperCase())
    .filter(Boolean);
  chipsBox.querySelectorAll("[data-modality-chip]").forEach((box) => {
    box.checked = tokens.includes(box.value);
  });
  const more = chipsBox.querySelector("[data-find-modality-more]");
  const moreToggle = chipsBox.querySelector("[data-find-modality-more-toggle]");
  if (more && more.hidden && [...more.querySelectorAll("[data-modality-chip]")].some((box) => box.checked)) {
    more.hidden = false;
    if (moreToggle) {
      moreToggle.setAttribute("aria-expanded", "true");
      moreToggle.textContent = "Show fewer";
    }
  }
}

function syncModalityInputFromChips(form) {
  const input = findValueInput(form, "ModalitiesInStudy");
  const chipsBox = form.querySelector("[data-find-modality-chips]");
  if (!input || !chipsBox) {
    return;
  }
  const known = new Set(MODALITY_CHIP_CODES);
  const extras = input.value
    .split("\\")
    .map((token) => token.trim().toUpperCase())
    .filter((token) => token && !known.has(token));
  const checked = [...chipsBox.querySelectorAll("[data-modality-chip]:checked")].map((box) => box.value);
  input.value = [...checked, ...extras].join("\\");
}

// The page turns every <select> into its own dropdown widget, which redraws its label on a
// "change" event on the select. Setting select.value from script does not send one, so tell the
// widget directly. The event does not bubble, so the page's own change handlers do not run again.
function setSelectValue(select, value) {
  if (select.value === value) {
    return;
  }
  select.value = value;
  select.dispatchEvent(new Event("change"));
}

// The modality dropdown shows what the value box holds.
function updateModalitySummary(form) {
  const summary = form.querySelector("[data-find-modality-summary]");
  const input = findValueInput(form, "ModalitiesInStudy");
  if (!summary || !input) {
    return;
  }
  const tokens = input.value
    .split("\\")
    .map((token) => token.trim().toUpperCase())
    .filter(Boolean);
  summary.textContent = tokens.length ? tokens.join(", ") : "Any";
}

// The Study Date period menu follows the state of the date: a preset when one produced
// it, "Date range…" when dates were typed or picked, "Any date" when there are none.
function syncDatePresetMenu(form) {
  const menu = form.querySelector("[data-date-preset-select]");
  if (!menu) {
    return;
  }
  const preset = form.querySelector("[data-find-date-preset]")?.value || "";
  const raw = findValueInput(form, "StudyDate");
  let mode = "any";
  if (preset && [...menu.options].some((option) => option.value === preset)) {
    mode = preset;
  } else if (form.dataset.findDateCustom === "1" || (raw && raw.value.trim())) {
    mode = "custom";
  }
  setSelectValue(menu, mode);
  const range = form.querySelector("[data-find-date-range]");
  if (range) {
    range.hidden = mode !== "custom";
  }
}

function isoDateFromDicomToken(token) {
  return /^\d{8}$/.test(token) ? `${token.slice(0, 4)}-${token.slice(4, 6)}-${token.slice(6, 8)}` : token;
}

function syncDatePickersFromInput(form) {
  const input = findValueInput(form, "StudyDate");
  const from = form.querySelector("[data-date-from]");
  const to = form.querySelector("[data-date-to]");
  if (!input || !from || !to) {
    return;
  }
  const text = input.value.trim();
  const datePart = "\\d{4}-\\d{2}-\\d{2}|\\d{8}";
  const rangeMatch = text.match(new RegExp(`^(${datePart})\\s*-\\s*(${datePart})$`));
  if (rangeMatch) {
    from.value = isoDateFromDicomToken(rangeMatch[1]);
    to.value = isoDateFromDicomToken(rangeMatch[2]);
  } else if (new RegExp(`^(${datePart})$`).test(text)) {
    from.value = isoDateFromDicomToken(text);
    to.value = "";
  } else {
    // Open-ended range, wildcard, or other raw DICOM syntax the pickers can't represent.
    from.value = "";
    to.value = "";
  }
}

function syncDateInputFromPickers(form) {
  const input = findValueInput(form, "StudyDate");
  const from = form.querySelector("[data-date-from]");
  const to = form.querySelector("[data-date-to]");
  if (!input || !from || !to) {
    return;
  }
  if (from.value && to.value) {
    input.value = `${from.value}-${to.value}`;
  } else {
    input.value = from.value || to.value || "";
  }
}

// Which Study Date preset produced the current date, so a saved query can
// keep "Today" relative. Typing or picking a date clears it.
function setFindDatePreset(form, preset) {
  const field = form.querySelector("[data-find-date-preset]");
  if (field) {
    field.value = preset || "";
  }
}

function applyDatePreset(form, preset) {
  const from = form.querySelector("[data-date-from]");
  const to = form.querySelector("[data-date-to]");
  if (!from || !to) {
    return;
  }
  // Local calendar date: toISOString() is UTC, which east of Greenwich turns
  // local midnight into the previous day.
  const pad = (number) => String(number).padStart(2, "0");
  const fmt = (date) => `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  if (preset === "clear") {
    from.value = "";
    to.value = "";
  } else if (preset === "today") {
    from.value = fmt(today);
    to.value = "";
  } else if (preset === "yesterday") {
    const day = new Date(today);
    day.setDate(day.getDate() - 1);
    from.value = fmt(day);
    to.value = "";
  } else if (preset === "7" || preset === "30") {
    const start = new Date(today);
    start.setDate(start.getDate() - (Number(preset) - 1));
    from.value = fmt(start);
    to.value = fmt(today);
  } else if (preset === "month") {
    from.value = fmt(new Date(today.getFullYear(), today.getMonth(), 1));
    to.value = fmt(today);
  }
  setFindDatePreset(form, preset === "clear" ? "" : preset);
  syncDateInputFromPickers(form);
  syncFindAdvanced(form);
}

function syncFindCombineSeries(form) {
  const wrap = form.querySelector("[data-find-combine-series]");
  if (!wrap) {
    return;
  }
  const onStudy = selectedFindLevel(form) === "STUDY";
  wrap.hidden = !onStudy;
  const toggle = wrap.querySelector("[data-find-combine-series-toggle]");
  toggle.disabled = !onStudy;
  if (!onStudy) {
    toggle.checked = false;
  }
  const fields = wrap.querySelector("[data-find-combine-series-fields]");
  const value = wrap.querySelector("[data-find-combine-series-value]");
  const active = onStudy && toggle.checked;
  if (fields) {
    fields.hidden = !active;
  }
  if (value) {
    value.disabled = !active;
  }
}

function syncFindAdvanced(form) {
  if (!form) {
    return;
  }
  syncFindCombineSeries(form);
  const level = selectedFindLevel(form);
  const values = collectFindValues(form);
  const hint = form.querySelector("[data-find-level-hint]");
  const hints = {
    STUDY:
      "Study Root FIND at Study level (patient + study keys). Empty checked fields are return columns. This is not Modality Worklist. Vue does not offer relational C-FIND or C-GET.",
    SERIES:
      "Series keys unlock after Study Instance UID is filled. Hierarchical FIND cannot search series across the archive without that parent Unique key.",
    IMAGE:
      "Image keys unlock after Study Instance UID and Series Instance UID are filled. Retrieve of SR text is C-MOVE of the SR series, not C-GET.",
  };
  if (hint) {
    hint.textContent = hints[level] || hints.STUDY;
  }
  form.querySelectorAll("[data-find-key]").forEach((node) => {
    const levels = (node.getAttribute("data-levels") || "").split(/\s+/).filter(Boolean);
    const onLevel = levels.includes(level);
    node.hidden = !onLevel;
    const include = node.querySelector("[data-find-include]");
    const input = node.querySelector("[data-find-value]");
    const hintNode = node.querySelector("[data-find-hint]");
    const requires = (node.getAttribute("data-requires") || "").split(/\s+/).filter(Boolean);
    const modalityIn = (node.getAttribute("data-modality-in") || "")
      .split(/\s+/)
      .filter(Boolean)
      .map((item) => item.toUpperCase());
    const missing = requires.filter((name) => !values[name]);
    const modality = (values.Modality || "").toUpperCase();
    const modalityBlocked = modalityIn.length > 0 && modality && !modalityIn.includes(modality);
    const locked = !onLevel || missing.length > 0 || modalityBlocked;
    node.classList.toggle("is-locked", onLevel && locked);
    if (include) {
      include.disabled = locked;
    }
    if (input) {
      input.disabled = locked;
      input.required = node.getAttribute("data-match-required") === "1" && onLevel && !locked;
    }
    if (hintNode) {
      const original = node.getAttribute("data-hint-original");
      if (original == null) {
        node.setAttribute("data-hint-original", hintNode.textContent || "");
      }
      if (!onLevel) {
        hintNode.textContent = node.getAttribute("data-hint-original") || "";
      } else if (missing.length) {
        hintNode.textContent = `Enter ${missing.join(", ")} first`;
      } else if (modalityBlocked) {
        hintNode.textContent = `Available when Modality is ${modalityIn.join(", ")} (or left empty)`;
      } else {
        hintNode.textContent = node.getAttribute("data-hint-original") || "";
      }
    }
  });
  syncModalityChipsFromInput(form);
  updateModalitySummary(form);
  syncDatePickersFromInput(form);
  syncDatePresetMenu(form);
  syncFindMoreFiltersCount(form);
}

function syncFindMoreFiltersCount(form) {
  const countNode = form.querySelector("[data-find-more-count]");
  const vueExtra = form.querySelector("[data-find-vue-extra]");
  if (countNode) {
    const primary = form.querySelector(".find-primary");
    const visible = [...form.querySelectorAll("[data-find-key]")].filter(
      (node) => !node.hidden && (!primary || !primary.contains(node)) && (!vueExtra || !vueExtra.contains(node))
    ).length;
    countNode.textContent = visible ? ` · ${visible} available` : "";
  }
  const vueToggle = form.querySelector("[data-find-vue-toggle]");
  if (vueToggle && vueExtra) {
    const visibleVue = [...vueExtra.querySelectorAll("[data-find-key]")].filter((node) => !node.hidden).length;
    vueToggle.hidden = visibleVue === 0;
    if (vueExtra.hidden) {
      vueToggle.textContent = `+ show ${visibleVue} more (Vue · ELSCINT1)`;
    }
  }
}

function applyFindSelection(form, mode) {
  if (mode === "sr") {
    const uid = findValueInput(form, "StudyInstanceUID");
    if (uid && uid.value.trim()) {
      setFindLevel(form, "SERIES");
      syncFindAdvanced(form);
      setFindValue(form, "Modality", "SR");
      const include = form.querySelector('[data-find-key="Modality"] [data-find-include]');
      if (include) {
        include.checked = true;
      }
    }
    syncFindAdvanced(form);
    return;
  }
  if (mode === "clear") {
    form.querySelectorAll("[data-find-extra-row] input:not([type=checkbox])").forEach((input) => {
      input.value = "";
    });
  }
  form.querySelectorAll("[data-find-key]").forEach((node) => {
    if (node.hidden) {
      return;
    }
    const include = node.querySelector("[data-find-include]");
    const input = node.querySelector("[data-find-value]");
    if (mode === "clear" && input && !input.disabled) {
      input.value = "";
      if (input.matches('[data-find-value="StudyDate"]')) {
        setFindDatePreset(form, "");
      }
    }
    if (!include || include.disabled) {
      return;
    }
    if (mode === "all") {
      include.checked = true;
    } else if (mode === "defaults") {
      const role = node.getAttribute("data-role");
      include.checked =
        node.getAttribute("data-default-return") === "1" || role === "unique" || role === "required";
    }
  });
  syncFindAdvanced(form);
}

function parseFindExport(root) {
  const node = root.querySelector("[data-find-export]");
  if (!node) {
    return null;
  }
  const raw = node.tagName === "TEXTAREA" ? node.value : node.textContent;
  try {
    const payload = JSON.parse(raw || "null");
    // Exports (and the column choice in the export window) follow the order the columns are shown in.
    const table = root.querySelector("[data-find-table]");
    if (payload && Array.isArray(payload.columns) && table) {
      const shown = findTableColumns(table).map((cell) => cell.dataset.col);
      payload.columns = [
        ...shown.filter((key) => payload.columns.includes(key)),
        ...payload.columns.filter((key) => !shown.includes(key)),
      ];
    }
    return payload;
  } catch {
    return null;
  }
}

function flashFindExport(root, message, ok) {
  const bar = root.querySelector("[data-find-export-hint]") || root.querySelector(".find-export-bar .hint");
  if (!bar) {
    if (!ok) {
      window.alert(message);
    }
    return;
  }
  if (!bar.getAttribute("data-find-hint-original")) {
    bar.setAttribute("data-find-hint-original", bar.textContent || "");
  }
  bar.textContent = message;
  bar.classList.toggle("find-copy-flash", Boolean(ok));
  bar.classList.toggle("find-export-error", !ok);
  window.setTimeout(() => {
    bar.classList.remove("find-copy-flash");
    bar.classList.remove("find-export-error");
    bar.textContent = bar.getAttribute("data-find-hint-original") || "";
  }, 2200);
}

function findExportFilename(payload, extension) {
  const level = (payload && payload.level ? payload.level : "STUDY").toLowerCase();
  const stamp = new Date().toISOString().slice(0, 19).replace(/[:T]/g, "-");
  return `c-find-advanced-${level}-${stamp}.${extension}`;
}

const FIND_EXPORT_PATIENT = new Set([
  "PatientName", "PatientID", "PatientBirthDate", "PatientSex", "IssuerOfPatientID",
  "AccessionNumber", "StudyID", "TamarStudyReason", "TamarMiscString4", "TamarMiscString5",
]);
const FIND_EXPORT_REPORT = new Set(["Findings", "Impression", "sr_text", "sr_items"]);
const FIND_EXPORT_SITE = new Set([
  "ReferringPhysicianName", "TamarSiteId", "TamarOriginalStoringAe", "TamarPracticeSettingsCode",
  "TamarPatientLocation", "TamarAssignToDoctor", "TamarStudyReferredBy", "TamarReadingPhysicianId",
  "TamarReferringPhysiciansStudyRead", "TamarSubspecialtyId", "TamarStudySubspecialtyId",
]);

function findExportDialog(root) {
  return root.querySelector("[data-find-export-dialog]");
}

function findExportColumnList(payload) {
  const columns = [...(payload.columns || [])];
  const labels = { ...(payload.labels || {}) };
  if (payload.kind === "sr_content" && (payload.records || []).some((row) => row.sr_items)) {
    columns.push("sr_items");
    labels.sr_items = "Content Sequence tree (JSON only)";
  }
  return { columns, labels };
}

function updateFindExportCount(dialog) {
  const boxes = [...dialog.querySelectorAll(".find-export-col input")];
  const on = boxes.filter((box) => box.checked).length;
  const count = dialog.querySelector("[data-find-export-count]");
  if (count) {
    count.textContent = on ? `${on} of ${boxes.length} columns selected` : "Select at least one column.";
  }
  dialog.querySelectorAll(".find-export-actions button").forEach((button) => {
    button.disabled = on === 0;
  });
}

function openFindExport(root) {
  const payload = parseFindExport(root);
  const dialog = findExportDialog(root);
  if (!payload || !dialog || typeof dialog.showModal !== "function") {
    return;
  }
  const { columns, labels } = findExportColumnList(payload);
  const grid = dialog.querySelector("[data-find-export-cols]");
  grid.replaceChildren();
  columns.forEach((column) => {
    const label = document.createElement("label");
    label.className = "find-export-col";
    const input = document.createElement("input");
    input.type = "checkbox";
    input.checked = true;
    input.value = column;
    const text = document.createElement("span");
    text.textContent = labels[column] || column;
    label.append(input, text);
    [[FIND_EXPORT_PATIENT, "patient"], [FIND_EXPORT_SITE, "site"], [FIND_EXPORT_REPORT, "report"]].forEach(([set, name]) => {
      if (set.has(column)) {
        const tag = document.createElement("span");
        tag.className = "badge";
        tag.textContent = name;
        label.append(tag);
      }
    });
    grid.append(label);
  });
  updateFindExportCount(dialog);
  dialog.showModal();
}

function applyFindExportPreset(dialog, mode) {
  dialog.querySelectorAll(".find-export-col input").forEach((box) => {
    const hidePatient = (mode === "patient" || mode === "both") && FIND_EXPORT_PATIENT.has(box.value);
    const hideSite = (mode === "site" || mode === "both") && FIND_EXPORT_SITE.has(box.value);
    if (mode === "report") {
      box.checked = box.value === "Findings" || box.value === "Impression";
    } else if (mode === "all") {
      box.checked = true;
    } else if (mode === "none") {
      box.checked = false;
    } else if (hidePatient || hideSite) {
      box.checked = false;
    }
  });
  updateFindExportCount(dialog);
}

// The columns ticked in the Export dialog; every column when it was never opened.
function findExportColumns(root, payload) {
  const dialog = findExportDialog(root);
  const boxes = dialog ? [...dialog.querySelectorAll(".find-export-col input")] : [];
  if (!boxes.length) {
    return [...(payload.columns || [])];
  }
  return boxes.filter((box) => box.checked).map((box) => box.value);
}

function closeFindExport(root) {
  const dialog = findExportDialog(root);
  if (dialog && dialog.open) {
    dialog.close();
  }
}

function copyFindTable(root) {
  const payload = parseFindExport(root);
  const table = root.querySelector("[data-find-table]");
  let text = "";
  if (payload && payload.records && payload.columns) {
    const columns = findExportColumns(root, payload).filter((column) => payload.columns.includes(column));
    const labels = columns.map((column) => (payload.labels && payload.labels[column]) || column);
    const lines = [labels.join("\t")];
    payload.records.forEach((row) => {
      lines.push(columns.map((column) => String(row[column] ?? "").replaceAll("\t", " ")).join("\t"));
    });
    text = lines.join("\n");
  } else if (table) {
    text = [...table.rows]
      .map((row) => [...row.cells].map((cell) => cell.innerText.replaceAll("\t", " ")).join("\t"))
      .join("\n");
  }
  closeFindExport(root);
  if (!text) {
    flashFindExport(root, "Nothing to copy.", false);
    return;
  }
  copyText(text)
    .then(() => flashFindExport(root, "Copied as tab-separated rows.", true))
    .catch(() => {
      window.prompt("Copy this table", text);
    });
}

function downloadFindCsv(root) {
  const payload = parseFindExport(root);
  closeFindExport(root);
  if (!payload || !payload.records || !payload.columns) {
    flashFindExport(root, "Nothing to download.", false);
    return;
  }
  const columns = findExportColumns(root, payload).filter((column) => payload.columns.includes(column));
  const labels = columns.map((column) => (payload.labels && payload.labels[column]) || column);
  const lines = [labels.map(csvCell).join(",")];
  payload.records.forEach((row) => {
    lines.push(columns.map((column) => csvCell(row[column])).join(","));
  });
  downloadText(findExportFilename(payload, "csv"), `${lines.join("\n")}\n`, "text/csv;charset=utf-8");
  flashFindExport(root, "Downloading CSV…", true);
}

function downloadFindJson(root) {
  const payload = parseFindExport(root);
  closeFindExport(root);
  if (!payload) {
    flashFindExport(root, "Nothing to download.", false);
    return;
  }
  const columns = findExportColumns(root, payload);
  const labels = {};
  columns.forEach((column) => {
    if (payload.labels && payload.labels[column]) {
      labels[column] = payload.labels[column];
    }
  });
  const chosen = {
    ...payload,
    columns: columns.filter((column) => (payload.columns || []).includes(column)),
    labels,
    records: (payload.records || []).map((row) => {
      const kept = {};
      columns.forEach((column) => {
        if (column in row) {
          kept[column] = row[column];
        }
      });
      return kept;
    }),
  };
  downloadText(
    findExportFilename(payload, "json"),
    `${JSON.stringify(chosen, null, 2)}\n`,
    "application/json;charset=utf-8"
  );
  flashFindExport(root, "Downloading JSON…", true);
}

function patientNameLetter(name) {
  const family = String(name || "").split("^")[0].trim();
  const letter = family.charAt(0).toUpperCase();
  return /[A-Z]/.test(letter) ? letter : "#";
}

function buildFindPatientSummary(payload) {
  const seen = new Map(); // dedupe key -> letter
  payload.records.forEach((row) => {
    const id = String(row.PatientID || "").trim();
    const name = String(row.PatientName || "").trim();
    const key = id || name;
    if (!key || seen.has(key)) {
      return;
    }
    seen.set(key, patientNameLetter(name));
  });
  const counts = new Map();
  seen.forEach((letter) => {
    counts.set(letter, (counts.get(letter) || 0) + 1);
  });
  const letters = [...counts.keys()].filter((l) => l !== "#").sort();
  if (counts.has("#")) {
    letters.push("#");
  }
  return { total: seen.size, studyRows: payload.records.length, letters, counts };
}

function renderFindPatientSummary(box, summary, note) {
  const rows = summary.letters
    .map((letter) => `<tr><td>${letter}</td><td>${summary.counts.get(letter)}</td></tr>`)
    .join("");
  const dupeNote =
    summary.total < summary.studyRows
      ? `${summary.studyRows} matching studies, ${summary.total} distinct patients (deduplicated by Patient ID, or Patient Name where ID was blank).`
      : `${summary.total} distinct patients.`;
  box.innerHTML = `
    <h3 class="result-subhead">Patients by name</h3>
    <p class="hint">${dupeNote}</p>
    ${note || ""}
    <div class="table-wrap find-table-wrap">
      <table class="find-table">
        <thead><tr><th>Starts with</th><th>Patients</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>
    </div>
  `;
  box.hidden = false;
}

function collectFindQueryPayload() {
  const form = document.querySelector("[data-find-advanced]");
  if (!form) {
    return null;
  }
  const remoteId = form.querySelector('select[name="remote_id"]')?.value;
  const level = form.querySelector("[data-find-level]:checked")?.value || "STUDY";
  const identityId = form.querySelector('select[name="identity_id"]')?.value || "";
  if (!remoteId) {
    return null;
  }
  const values = {};
  form.querySelectorAll("[data-find-value]").forEach((input) => {
    const keyword = input.getAttribute("data-find-value");
    const value = (input.value || "").trim();
    if (keyword && value) {
      values[keyword] = value;
    }
  });
  return { remoteId, level, identityId, values };
}

async function fetchExactPatientRecords(query) {
  const response = await fetch("/api/tools/c-find-advanced/run", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      remote_id: query.remoteId,
      identity_id: query.identityId || null,
      options: {
        level: query.level,
        values: query.values,
        return_keys: ["PatientName", "PatientID"],
        max_records: 50000,
      },
    }),
  });
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`);
  }
  const body = await response.json();
  if (!body.ok) {
    throw new Error(body.summary || "Query failed");
  }
  const stillTruncated = (body.steps || []).some(
    (step) => step.name === "C-FIND" && step.details && step.details.truncated
  );
  return { records: body.records || [], truncated: stillTruncated };
}

function appendFindExportError(box, text) {
  const p = document.createElement("p");
  p.className = "hint find-export-error";
  p.textContent = text;
  box.append(p);
}

async function recountFindPatientsExact(box, capNote) {
  const query = collectFindQueryPayload();
  if (!query) {
    appendFindExportError(box, `Could not find the query form to re-run without the row cap — ${capNote}`);
    return;
  }
  const note = document.createElement("p");
  note.className = "hint";
  note.textContent = "Re-querying without the row limit for an exact count…";
  box.appendChild(note);
  try {
    const { records, truncated } = await fetchExactPatientRecords(query);
    const summary = buildFindPatientSummary({ records });
    const truncNote = truncated
      ? `<p class="hint find-export-error">Even the uncapped re-query hit its own safety limit (50000 studies) — narrow Study Date (or another filter) for an exact count.</p>`
      : `<p class="hint">Recomputed without the display row cap — this count covers every matching study.</p>`;
    renderFindPatientSummary(box, summary, truncNote);
  } catch (err) {
    note.remove();
    // err.message can carry the server's summary, which can quote what a PACS
    // sent back: text, never markup.
    appendFindExportError(box, `Automatic re-query failed (${err.message}) — ${capNote}`);
  }
}

function toggleFindPatientSummary(root) {
  const box = root.querySelector("[data-find-patient-summary-result]");
  if (!box) {
    return;
  }
  if (!box.hidden) {
    box.hidden = true;
    return;
  }
  const payload = parseFindExport(root);
  if (!payload || !payload.records || !payload.records.length) {
    flashFindExport(root, "Nothing to count.", false);
    return;
  }
  const summary = buildFindPatientSummary(payload);
  renderFindPatientSummary(box, summary, "");
  if (payload.truncated) {
    offerFindPatientsRecount(box);
  }
}

function offerFindPatientsRecount(box) {
  const capNote = "narrow Study Date (or other filters) and re-run to get a complete count.";
  const prompt = document.createElement("div");
  prompt.className = "find-cap-confirm";
  prompt.innerHTML =
    "<p>These counts only cover the first 2000 studies in the table. Getting an exact count re-queries the PACS without that limit, which could have a significant impact on the performance of the PACS.</p>" +
    '<button class="button compact" type="button" data-find-recount-confirm>Get exact count anyway</button>';
  box.appendChild(prompt);
  prompt.querySelector("[data-find-recount-confirm]").addEventListener("click", () => {
    prompt.remove();
    recountFindPatientsExact(box, capNote);
  });
}

function clearFindFollow(form) {
  const follow = form.querySelector("[data-find-follow-field]");
  const studies = form.querySelector("[data-find-studies-field]");
  const cap = form.querySelector("[data-find-cap-field]");
  if (follow) {
    follow.value = "";
  }
  if (studies) {
    studies.value = "";
  }
  if (cap) {
    cap.value = "";
  }
}

const FOLLOW_RECORD_KEYS = {
  sr_series: [
    "StudyInstanceUID",
    "PatientName",
    "PatientID",
    "StudyDate",
    "AccessionNumber",
    "StudyDescription",
    "ModalitiesInStudy",
  ],
  list_series: [
    "StudyInstanceUID",
    "PatientName",
    "PatientID",
    "StudyDate",
    "AccessionNumber",
    "StudyDescription",
    "ModalitiesInStudy",
  ],
  retrieve_sr: [
    "StudyInstanceUID",
    "SeriesInstanceUID",
    "SOPInstanceUID",
    "Modality",
    "PatientName",
    "PatientID",
    "StudyDate",
    "AccessionNumber",
    "StudyDescription",
  ],
};

function compactFollowRecords(kind, records) {
  const keys = FOLLOW_RECORD_KEYS[kind] || FOLLOW_RECORD_KEYS.sr_series;
  const seenStudies = new Set();
  return (records || [])
    .map((row) => {
      const out = {};
      keys.forEach((key) => {
        const value = row[key];
        if (value !== undefined && value !== null && String(value).trim() !== "") {
          out[key] = value;
        }
      });
      return out;
    })
    .filter((row) => row.StudyInstanceUID)
    // A series-level result can list the same study more than once (one row
    // per matching series) — one C-FIND per study, not per row, on the
    // follow-up.
    .filter((row) => {
      if (seenStudies.has(row.StudyInstanceUID)) {
        return false;
      }
      seenStudies.add(row.StudyInstanceUID);
      return true;
    });
}

function clearFindParentUids(form) {
  ["StudyInstanceUID", "SeriesInstanceUID", "SOPInstanceUID"].forEach((keyword) => {
    const input = findValueInput(form, keyword);
    if (input) {
      input.value = "";
    }
  });
  syncFindAdvanced(form);
}

let findResultHistory = [];

function resetFindHistory() {
  findResultHistory = [];
}

function pushFindHistory() {
  const result = document.getElementById("result");
  if (result && result.querySelector("[data-find-result]")) {
    findResultHistory.push(result.innerHTML);
  }
}

function popFindHistory() {
  const result = document.getElementById("result");
  const html = findResultHistory.pop();
  if (result && html !== undefined) {
    result.innerHTML = html;
  }
}

function continueFindWithHigherCap(cap) {
  const form = findAdvancedForm();
  const capField = form && form.querySelector("[data-find-cap-field]");
  if (!form || !capField) {
    return;
  }
  resetFindHistory();
  capField.value = cap || "50000";
  if (typeof form.requestSubmit === "function") {
    form.requestSubmit();
  } else {
    form.submit();
  }
}

function startFindFollow(kind, resultRoot) {
  const form = findAdvancedForm();
  const payload = parseFindExport(resultRoot);
  const records = compactFollowRecords(kind, payload && payload.records);
  if (!form || !records.length) {
    if (resultRoot) {
      flashFindExport(resultRoot, "No result rows to follow up.", false);
    }
    return;
  }
  const follow = form.querySelector("[data-find-follow-field]");
  const studies = form.querySelector("[data-find-studies-field]");
  if (!follow || !studies) {
    return;
  }
  pushFindHistory();
  clearFindParentUids(form);
  follow.value = kind;
  studies.value = JSON.stringify(records);
  if (kind === "list_series") {
    const description = resultRoot && resultRoot.querySelector("[data-find-series-description]");
    const descriptionField = form.querySelector("[data-find-series-description-field]");
    if (descriptionField) {
      descriptionField.value = description ? description.value.trim() : "";
    }
  }
  if (typeof form.requestSubmit === "function") {
    form.requestSubmit();
  } else {
    form.submit();
  }
}

function useFindRow(row) {
  const form = findAdvancedForm();
  if (!form || !row) {
    return;
  }
  const values = {};
  row.querySelectorAll("td[data-key]").forEach((cell) => {
    values[cell.getAttribute("data-key")] = (cell.textContent || "").trim();
  });
  row.closest("tbody")?.querySelectorAll("tr.is-selected").forEach((item) => {
    item.classList.remove("is-selected");
  });
  row.classList.add("is-selected");
  if (values.StudyInstanceUID) {
    setFindValue(form, "StudyInstanceUID", values.StudyInstanceUID);
  }
  if (values.SeriesInstanceUID) {
    setFindValue(form, "SeriesInstanceUID", values.SeriesInstanceUID);
  }
  const level = selectedFindLevel(form);
  if (values.SeriesInstanceUID && level !== "IMAGE") {
    setFindLevel(form, "IMAGE");
  } else if (values.StudyInstanceUID && !values.SeriesInstanceUID && level === "STUDY") {
    setFindLevel(form, "SERIES");
  }
  syncFindAdvanced(form);
  form.querySelector("[data-find-value='StudyInstanceUID']")?.closest("details")?.setAttribute("open", "");
  form.querySelector("[data-find-value='StudyInstanceUID']")?.scrollIntoView({
    block: "center",
    behavior: "smooth",
  });
}

function bindFindAdvanced(root) {
  const scope = root || document;
  const form = scope.querySelector ? scope.querySelector("[data-find-advanced]") : null;
  const target = form || findAdvancedForm();
  if (target && !target.dataset.findBound) {
    target.dataset.findBound = "1";
    target.addEventListener("change", (event) => {
      if (event.target.matches("[data-modality-chip]")) {
        syncModalityInputFromChips(target);
        syncFindAdvanced(target);
        return;
      }
      if (event.target.matches("[data-date-preset-select]")) {
        const value = event.target.value;
        if (value === "custom") {
          setFindDatePreset(target, ""); // the dates stay, but they are no longer "Last 7 days"
          target.dataset.findDateCustom = "1";
          syncDatePresetMenu(target);
        } else {
          delete target.dataset.findDateCustom;
          applyDatePreset(target, value === "any" ? "clear" : value);
        }
        return;
      }
      if (event.target.matches("[data-find-select-menu]")) {
        const mode = event.target.value;
        if (mode) {
          applyFindSelection(target, mode);
        }
        setSelectValue(event.target, "");
        return;
      }
      if (event.target.matches("[data-date-from], [data-date-to]")) {
        setFindDatePreset(target, "");
        syncDateInputFromPickers(target);
        syncFindAdvanced(target);
        return;
      }
      if (
        event.target.closest(
          "[data-find-level], [data-find-value], [data-find-include], [data-find-combine-series-toggle]"
        )
      ) {
        syncFindAdvanced(target);
      }
    });
    target.addEventListener("input", (event) => {
      if (event.target.matches('[data-find-value="StudyDate"]')) {
        setFindDatePreset(target, "");
      }
      if (event.target.matches("[data-find-value]")) {
        syncFindAdvanced(target);
      }
    });
    target.addEventListener("click", (event) => {
      const select = event.target.closest("[data-find-select]");
      if (select) {
        applyFindSelection(target, select.getAttribute("data-find-select"));
      }
      const run = event.target.closest("[data-find-run]");
      if (run) {
        clearFindFollow(target);
        resetFindHistory();
      }
      const stop = event.target.closest("[data-find-stop]");
      if (stop) {
        stopFindQuery(target);
      }
      const helpToggle = event.target.closest("[data-find-help-toggle]");
      if (helpToggle) {
        const help = helpToggle.closest("fieldset")?.querySelector("[data-find-help]");
        if (help) {
          help.hidden = !help.hidden;
          helpToggle.setAttribute("aria-expanded", help.hidden ? "false" : "true");
          helpToggle.textContent = help.hidden ? "Why?" : "Hide";
        }
      }
      const vueToggle = event.target.closest("[data-find-vue-toggle]");
      if (vueToggle) {
        const vueExtra = target.querySelector("[data-find-vue-extra]");
        if (vueExtra) {
          vueExtra.hidden = !vueExtra.hidden;
          vueToggle.setAttribute("aria-expanded", vueExtra.hidden ? "false" : "true");
          if (!vueExtra.hidden) {
            vueToggle.textContent = "Hide Vue · ELSCINT1 fields";
          }
          syncFindMoreFiltersCount(target);
        }
      }
    });
    target.querySelectorAll("[data-find-modality-chips], [data-find-date-tools]").forEach((box) => {
      // These sit inside the <label class="find-key"> row; without this, a click on
      // blank space between chips/buttons would bubble to the label and toggle its
      // "include as return column" checkbox instead of doing nothing. Handle the date
      // presets here before stopping propagation, since stopPropagation also keeps the
      // click from ever reaching the delegated listener on `target` above.
      box.addEventListener("click", (event) => {
        const preset = event.target.closest("[data-date-preset]");
        if (preset) {
          applyDatePreset(target, preset.getAttribute("data-date-preset"));
        }
        // stopPropagation below means the page-wide modality-more-toggle
        // listener (bound on document, for Dicom Anonymizer/Pixel Redact's plain
        // modality field) never sees these clicks, so it's handled here too.
        const moreToggle = event.target.closest("[data-find-modality-more-toggle]");
        if (moreToggle) {
          const more = box.querySelector("[data-find-modality-more]");
          if (more) {
            more.hidden = !more.hidden;
            moreToggle.setAttribute("aria-expanded", more.hidden ? "false" : "true");
            moreToggle.textContent = more.hidden ? moreToggle.getAttribute("data-collapsed-label") : "Show fewer";
          }
        }
        event.stopPropagation();
      });
    });
    target.addEventListener("htmx:beforeRequest", () => {
      delete target.dataset.findAborted;
      target.dataset.findBusy = "1";
    });
    target.addEventListener("htmx:afterRequest", () => {
      delete target.dataset.findBusy;
      clearFindFollow(target);
    });
    syncFindAdvanced(target);
    initFindExtraTags(target);
    // A saved query with a date preset gets today's range, not the saved one.
    if (target.dataset.savedDatePreset) {
      applyDatePreset(target, target.dataset.savedDatePreset);
    }
  }
}

// DICOM Import: the folder's Browse button and the select all / none buttons.
// Delegated from the page root, which stays put while the body below it is
// swapped by the polling and the forms.
function initDicomImport() {
  const root = document.querySelector("[data-import-page]");
  if (!root) {
    return;
  }
  root.addEventListener("click", async (event) => {
    const browse = event.target.closest("[data-import-browse]");
    if (browse) {
      const input = root.querySelector("[data-import-folder]");
      const status = root.querySelector("[data-import-browse-status]");
      browse.disabled = true;
      try {
        const url = browse.dataset.importBrowse === "zip" ? "/api/fs/pick-zip" : "/api/fs/pick-directory?purpose=dicom";
        const response = await fetch(url, { method: "POST" });
        const payload = await response.json().catch(() => ({}));
        if (response.ok && payload.path && input instanceof HTMLInputElement) {
          input.value = payload.path;
          if (status) {
            status.hidden = true;
          }
        } else if (status) {
          status.hidden = false;
          status.textContent =
            response.status === 403
              ? "Your account may not use the dialog. Type a path from the allowed list."
              : response.status === 400
                ? "Nothing was chosen, or this computer could not show a dialog. Type the path instead."
                : payload.detail || "The folder dialog is not available. Type the path instead.";
        }
      } catch (error) {
        if (status) {
          status.hidden = false;
          status.textContent = "The folder dialog is not available. Type the path instead.";
        }
      } finally {
        browse.disabled = false;
      }
      return;
    }
    const select = event.target.closest("[data-import-select]");
    if (select) {
      const on = select.getAttribute("data-import-select") === "all";
      root.querySelectorAll("[data-import-study]").forEach((box) => {
        box.checked = on;
      });
    }
  });
}

// Dicomtag Analytics: "Add other DICOM tags". Search the standard dictionary,
// tick several tags, add them as rows (return checkbox + match value) that post
// with the form like the catalog keys do. Built with the DOM API, no innerHTML.
function findExtraEl(tag, className, text) {
  const node = document.createElement(tag);
  if (className) {
    node.className = className;
  }
  if (text !== undefined) {
    node.textContent = text;
  }
  return node;
}

function findExtraKeywords(root) {
  return new Set([...root.querySelectorAll("[data-find-extra-row]")].map((row) => row.dataset.keyword));
}

function buildFindExtraRow(item) {
  const row = findExtraEl("div", "find-extra-row");
  row.setAttribute("data-find-extra-row", "");
  row.dataset.keyword = item.keyword;
  const head = findExtraEl("label", "find-extra-head");
  head.title = `${item.label} ${item.tag}`;
  const include = document.createElement("input");
  include.type = "checkbox";
  include.name = "include";
  include.value = item.keyword;
  include.checked = true;
  include.setAttribute("aria-label", `Return ${item.label} as a column`);
  head.append(
    include,
    findExtraEl("span", "find-key-title", item.label),
    findExtraEl("code", "find-extra-tag", item.tag),
    findExtraEl("span", "find-extra-vr", item.vr)
  );
  const value = document.createElement("input");
  value.name = `key_${item.keyword}`;
  value.placeholder = item.placeholder || "";
  value.spellcheck = false;
  value.autocomplete = "off";
  value.setAttribute("aria-label", `Match ${item.label}`);
  const remove = findExtraEl("button", "link-button danger", "Remove");
  remove.type = "button";
  remove.setAttribute("data-find-extra-remove", "");
  row.append(head, value, remove);
  return row;
}

function initFindExtraTags(form) {
  const root = form.querySelector("[data-find-extra]");
  if (!root) {
    return;
  }
  const search = root.querySelector("[data-find-tag-search]");
  const resultsBox = root.querySelector("[data-find-tag-results]");
  const list = root.querySelector("[data-find-tag-list]");
  const status = root.querySelector("[data-find-tag-status]");
  const extraList = root.querySelector("[data-find-extra-list]");
  const empty = root.querySelector("[data-find-extra-empty]");
  const count = root.querySelector("[data-find-extra-count]");
  const privateHint = root.querySelector("[data-find-private-hint]");
  const addButton = root.querySelector("[data-find-tag-add]");
  // The browsable list: every tag the page can add, filtered and searched in the browser.
  let timer = null;
  const CHUNK = 150;
  const MAX_ADDED = 100;
  const PRIVATE_KEY = /^\(([0-9A-Fa-f]{4}),([0-9A-Fa-f]{4})\)@(.+):([A-Z]{2})$/;
  const TAG_QUERY = /^\(?\s*([0-9a-f]{4})\s*,\s*([0-9a-f]{0,4})\s*\)?$|^([0-9a-f]{4})([0-9a-f]{4})$/i;
  const filterSelect = root.querySelector("[data-find-tag-filter]");
  let presets = new Set();
  try {
    presets = new Set(JSON.parse(root.dataset.findPresets || "[]"));
  } catch (error) {
    presets = new Set();
  }
  let catalog = null;
  let loading = null;
  let found = [];
  let rendered = 0;
  // Tags ticked so far, kept across searches until "Add selected".
  const staged = new Map();

  function refreshStaged() {
    addButton.textContent = staged.size ? `Add selected (${staged.size})` : "Add selected";
  }

  function refreshCount() {
    const added = extraList.querySelectorAll("[data-find-extra-row]").length;
    empty.hidden = added > 0;
    count.textContent = added ? ` · ${added} added` : "";
  }

  function addItem(item) {
    if (findExtraKeywords(root).has(item.keyword)) {
      return false;
    }
    extraList.appendChild(buildFindExtraRow(item));
    refreshCount();
    return true;
  }

  function privateItem(keyword) {
    const match = PRIVATE_KEY.exec(keyword);
    if (!match) {
      return null;
    }
    const tag = `(${match[1].toUpperCase()},${match[2].toUpperCase()})`;
    return { keyword, tag, name: `${tag} ${match[3]}`, label: `${tag} ${match[3]}`, vr: match[4], creator: match[3] };
  }

  function allItems() {
    if (!catalog.items) {
      catalog.items = catalog.tags.map((tag) => ({ ...tag, label: tag.name, placeholder: catalog.placeholders[tag.vr] || "" }));
    }
    const known = new Set(catalog.items.map((item) => item.keyword));
    const extra = [];
    new Set([...presets, ...findExtraKeywords(root)]).forEach((keyword) => {
      const item = known.has(keyword) ? null : privateItem(keyword);
      if (item) {
        extra.push(item);
      }
    });
    return extra.length ? [...extra, ...catalog.items] : catalog.items;
  }

  function matchesFilter(item, mode, added) {
    if (mode === "preset") {
      return presets.has(item.keyword);
    }
    if (mode === "added") {
      return added.has(item.keyword);
    }
    if (mode === "elscint") {
      return (item.creator || "").toUpperCase().startsWith("ELSCINT");
    }
    if (mode === "standard") {
      return !item.creator;
    }
    return true;
  }

  function applyFilter() {
    const text = search.value.trim();
    const mode = filterSelect ? filterSelect.value : "all";
    const added = findExtraKeywords(root);
    const tagMatch = TAG_QUERY.exec(text);
    const words = text.toLowerCase().replace(/'/g, "").split(/\s+/).filter(Boolean);
    const hits = [];
    allItems().forEach((item) => {
      if (!matchesFilter(item, mode, added)) {
        return;
      }
      let rank = 0;
      if (text && tagMatch) {
        const group = (tagMatch[1] || tagMatch[3]).toUpperCase();
        const element = (tagMatch[1] ? tagMatch[2] : tagMatch[4]).toUpperCase();
        if (!item.tag.startsWith(`(${group},${element}`)) {
          return;
        }
      } else if (words.length) {
        const name = item.name.toLowerCase().replace(/'/g, "");
        const keyword = item.keyword.toLowerCase();
        if (!words.every((word) => name.includes(word) || keyword.includes(word))) {
          return;
        }
        const joined = words.join(" ");
        rank = joined === name || joined === keyword ? 0 : name.startsWith(words[0]) ? 1 : 2;
      }
      hits.push([rank, item]);
    });
    if (words.length && !tagMatch) {
      hits.sort((a, b) => a[0] - b[0]);
    }
    found = hits.map((pair) => pair[1]);
  }

  function renderChunk() {
    const present = findExtraKeywords(root);
    const end = Math.min(found.length, rendered + CHUNK);
    const fragment = document.createDocumentFragment();
    for (let index = rendered; index < end; index += 1) {
      const item = found[index];
      const li = findExtraEl("li", "find-tag-item");
      const label = findExtraEl("label", "find-tag-label");
      const box = document.createElement("input");
      box.type = "checkbox";
      box.value = String(index);
      const note = item.in_form ? "already on the form above" : present.has(item.keyword) ? "added" : "";
      box.disabled = Boolean(note);
      box.checked = !note && staged.has(item.keyword);
      label.append(
        box,
        findExtraEl("span", "find-key-title", item.name),
        findExtraEl("code", "find-extra-tag", item.tag),
        findExtraEl("span", "find-extra-vr", item.vr)
      );
      if (item.retired) {
        label.appendChild(findExtraEl("span", "find-extra-vr", "retired"));
      }
      if (presets.has(item.keyword)) {
        label.appendChild(findExtraEl("span", "badge", "preset"));
      }
      if (note) {
        label.appendChild(findExtraEl("span", "muted small", note));
      }
      li.appendChild(label);
      fragment.appendChild(li);
    }
    list.appendChild(fragment);
    rendered = end;
  }

  function renderList(keepScroll) {
    if (!catalog) {
      return;
    }
    const top = keepScroll ? list.scrollTop : 0;
    applyFilter();
    list.replaceChildren();
    rendered = 0;
    renderChunk();
    while (keepScroll && rendered < found.length && list.scrollHeight < top + list.clientHeight) {
      renderChunk();
    }
    list.scrollTop = top;
    status.textContent = found.length
      ? `${found.length} of ${catalog.items ? allItems().length : catalog.tags.length} tags`
      : "No matching tags";
  }

  // The list is long: more rows are made as it is scrolled.
  list.addEventListener("scroll", () => {
    if (rendered < found.length && list.scrollTop + list.clientHeight >= list.scrollHeight - 120) {
      renderChunk();
    }
  });

  async function loadCatalog() {
    if (catalog) {
      return;
    }
    if (!loading) {
      loading = fetch("/tools/c-find-advanced/tag-catalog")
        .then((response) => (response.ok ? response.json() : Promise.reject(new Error("tag list"))))
        .then((payload) => {
          catalog = payload;
        })
        .catch(() => {
          loading = null;
          status.textContent = "The tag list could not be loaded. Close and open this section to try again.";
        });
    }
    await loading;
    renderList(false);
  }

  if (root.open) {
    loadCatalog();
  }
  root.addEventListener("toggle", () => {
    if (root.open) {
      loadCatalog();
    }
  });
  search.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(() => renderList(false), 150);
  });
  if (filterSelect) {
    filterSelect.addEventListener("change", () => renderList(false));
  }

  // Enter in these boxes must not submit the form, which would run the query.
  root.addEventListener("keydown", (event) => {
    if (event.key !== "Enter" || !event.target.matches("input")) {
      return;
    }
    if (event.target.closest("[data-find-extra-row]")) {
      return;
    }
    event.preventDefault();
    if (event.target === search) {
      clearTimeout(timer);
      renderList(false);
    } else if (event.target.closest(".find-private")) {
      root.querySelector("[data-find-private-add]").click();
    }
  });

  list.addEventListener("change", (event) => {
    const box = event.target;
    if (!box.matches("input[type=checkbox]")) {
      return;
    }
    const item = found[Number(box.value)];
    if (box.checked) {
      staged.set(item.keyword, item);
    } else {
      staged.delete(item.keyword);
    }
    refreshStaged();
  });

  root.addEventListener("click", (event) => {
    if (event.target.closest("[data-find-tag-select-all]")) {
      // Every listed tag, not only the rows made so far, up to what one query can hold.
      const present = findExtraKeywords(root);
      let room = MAX_ADDED - present.size - staged.size;
      let skipped = 0;
      found.forEach((item) => {
        if (item.in_form || present.has(item.keyword) || staged.has(item.keyword)) {
          return;
        }
        if (room <= 0) {
          skipped += 1;
          return;
        }
        staged.set(item.keyword, item);
        room -= 1;
      });
      refreshStaged();
      renderList(true);
      if (skipped) {
        status.textContent = `A query can hold ${MAX_ADDED} added tags: ${skipped} were not ticked. Filter the list to pick others.`;
      }
      return;
    }
    if (event.target.closest("[data-find-tag-add]")) {
      let added = 0;
      staged.forEach((item) => {
        if (addItem(item)) {
          added += 1;
        }
      });
      staged.clear();
      refreshStaged();
      renderList(true);
      status.textContent = added ? `Added ${added} tag${added === 1 ? "" : "s"}` : "Tick the tags to add first";
      return;
    }
    if (event.target.closest("[data-find-private-add]")) {
      const tag = root.querySelector("[data-find-private-tag]");
      const creator = root.querySelector("[data-find-private-creator]");
      const vr = root.querySelector("[data-find-private-vr]");
      const match = tag.value.trim().match(/^\(?\s*([0-9A-Fa-f]{4})\s*,\s*([0-9A-Fa-f]{4})\s*\)?$/);
      const name = creator.value.trim();
      if (!match || parseInt(match[1], 16) % 2 === 0) {
        privateHint.textContent = "Give a private tag as (gggg,eeee) with an odd group number, for example (07a1,102a).";
        return;
      }
      if (!name) {
        privateHint.textContent = "Give the private creator string, for example ELSCINT1.";
        return;
      }
      const group = match[1].toUpperCase();
      const element = match[2].toUpperCase();
      const added = addItem({
        keyword: `(${group},${element})@${name}:${vr.value}`,
        label: `(${group},${element}) ${name}`,
        tag: `(${group},${element})`,
        vr: vr.value,
        placeholder: "",
      });
      privateHint.textContent = added ? `Added (${group},${element}) ${name}.` : "That tag is already added.";
      if (added) {
        tag.value = "";
        renderList(true);
      }
      return;
    }
    const remove = event.target.closest("[data-find-extra-remove]");
    if (remove) {
      remove.closest("[data-find-extra-row]").remove();
      refreshCount();
      renderList(true);
    }
  });
  refreshCount();
}

function pageProductName() {
  return (document.body && document.body.dataset.productName) || "Dicomtag Analytics";
}

function findStoppedMarkup() {
  return (
    '<article class="result fail" data-find-result>' +
    '<header><span class="badge fail">Fail</span>' +
    "<div><strong>" +
    pageProductName() +
    "</strong>" +
    "<p>Query stopped.</p></div></header></article>"
  );
}

function findQueryInFlight(form) {
  return form.dataset.findBusy === "1" || Boolean(form.querySelector(".htmx-request"));
}

function stopFindQuery(form) {
  if (!form || !window.htmx) {
    return;
  }
  if (!findQueryInFlight(form)) {
    return;
  }
  form.dataset.findAborted = "1";
  delete form.dataset.findBusy;
  htmx.trigger(form, "htmx:abort");
  const result = document.getElementById("result");
  if (result) {
    result.innerHTML = findStoppedMarkup();
  }
}

document.addEventListener("click", (event) => {
  const copy = event.target.closest("[data-find-copy]");
  const csv = event.target.closest("[data-find-csv]");
  const json = event.target.closest("[data-find-json]");
  const follow = event.target.closest("[data-find-follow]");
  const back = event.target.closest("[data-find-back]");
  const continueCap = event.target.closest("[data-find-continue-cap]");
  const patientSummary = event.target.closest("[data-find-patient-summary]");
  const row = event.target.closest("[data-find-row]");
  const result = event.target.closest("[data-find-result]");
  const view = event.target.closest("[data-viewer-open]");
  if (view && result) {
    openFindViewer(view, result);
  } else if (copy && result) {
    copyFindTable(result);
  } else if (csv && result) {
    downloadFindCsv(result);
  } else if (json && result) {
    downloadFindJson(result);
  } else if (back && result) {
    popFindHistory();
  } else if (continueCap && result) {
    continueFindWithHigherCap(continueCap.getAttribute("data-find-continue-cap"));
  } else if (patientSummary && result) {
    toggleFindPatientSummary(result);
  } else if (follow && result) {
    event.preventDefault();
    startFindFollow(follow.getAttribute("data-find-follow"), result);
  } else if (row && result) {
    useFindRow(row);
  }
});

// Generic "+N more" modality chip toggle, used on Dicomtag Analytics (where
// find-advanced's own delegated listener already handles and stops it before
// it ever reaches here) and on Dicom Anonymizer/Pixel Redact's plain checkbox
// modality field, which has no such listener of its own.
document.addEventListener("click", (event) => {
  const moreToggle = event.target.closest("[data-find-modality-more-toggle]");
  if (!moreToggle) {
    return;
  }
  const box = moreToggle.closest(".find-modality-chips");
  const more = box ? box.querySelector("[data-find-modality-more]") : null;
  if (more) {
    more.hidden = !more.hidden;
    moreToggle.setAttribute("aria-expanded", more.hidden ? "false" : "true");
    moreToggle.textContent = more.hidden ? moreToggle.getAttribute("data-collapsed-label") : "Show fewer";
  }
});

// An open dropdown (the modalities) closes on a click elsewhere or on Escape.
document.addEventListener("click", (event) => {
  document.querySelectorAll("details.find-multi[open]").forEach((box) => {
    if (!box.contains(event.target)) {
      box.open = false;
    }
  });
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") {
    document.querySelectorAll("details.find-multi[open]").forEach((box) => {
      box.open = false;
    });
  }
});

function filterFindSrResults(result, query) {
  const term = query.trim().toLowerCase();
  const cards = Array.from(result.querySelectorAll(".find-sr-card"));
  let visible = 0;
  cards.forEach((card) => {
    const index = card.getAttribute("data-sr-index");
    const row = result.querySelector(`tr[data-sr-index="${CSS.escape(index)}"]`);
    const match = !term || card.textContent.toLowerCase().includes(term);
    card.hidden = !match;
    if (row) {
      row.hidden = !match;
    }
    if (match) {
      visible += 1;
    }
  });
  const count = result.querySelector("[data-find-sr-search-count]");
  if (count) {
    count.textContent = term ? `${visible} of ${cards.length} shown` : "";
  }
}

document.addEventListener("input", (event) => {
  const search = event.target.closest("[data-find-sr-search]");
  if (!search) {
    return;
  }
  const result = event.target.closest("[data-find-result]");
  if (result) {
    filterFindSrResults(result, search.value);
  }
});

document.addEventListener("click", (event) => {
  const open = event.target.closest("[data-find-diag-open]");
  if (open) {
    const result = open.closest("[data-find-result]");
    const dialog = result && result.querySelector("[data-find-diag]");
    if (dialog && typeof dialog.showModal === "function") {
      dialog.showModal();
    }
    return;
  }
  if (event.target.matches("dialog.find-diag")) {
    event.target.close();
    return;
  }
  const exportOpen = event.target.closest("[data-find-export-open]");
  if (exportOpen) {
    const result = exportOpen.closest("[data-find-result]");
    if (result) {
      openFindExport(result);
    }
    return;
  }
  const preset = event.target.closest("[data-find-export-preset]");
  if (preset) {
    applyFindExportPreset(preset.closest("dialog"), preset.getAttribute("data-find-export-preset"));
    return;
  }
  // The Save this query popover closes on a click elsewhere.
  document.querySelectorAll(".find-actionbar .find-save[open]").forEach((menu) => {
    if (!menu.contains(event.target)) {
      menu.removeAttribute("open");
    }
  });
});

document.addEventListener("change", (event) => {
  if (event.target.matches(".find-export-col input")) {
    updateFindExportCount(event.target.closest("dialog"));
  }
});

function syncFindWorkspaceView(root) {
  const workspace = (root || document).querySelector(".find-workspace");
  if (!workspace) {
    return;
  }
  const resultBox = workspace.querySelector("#result");
  const hasResult = !!(resultBox && resultBox.querySelector(".result"));
  workspace.setAttribute("data-find-view", hasResult ? "results" : "query");
}

document.addEventListener("click", (event) => {
  const toggle = event.target.closest("[data-find-query-toggle]");
  if (!toggle) {
    return;
  }
  const workspace = toggle.closest(".find-workspace");
  if (!workspace) {
    return;
  }
  workspace.setAttribute("data-find-view", "query");
});

syncFindWorkspaceView(document);
bindFindAdvanced(document);
document.body.addEventListener("htmx:afterSwap", (event) => {
  bindFindAdvanced(event.target);
  if (event.target && event.target.id === "result") {
    syncFindWorkspaceView(document);
  }
});

document.body.addEventListener("htmx:beforeSwap", (event) => {
  const source = event.detail && event.detail.elt;
  if (source && source.dataset && source.dataset.findAborted) {
    event.detail.shouldSwap = false;
    delete source.dataset.findAborted;
  }
});

document.body.addEventListener("htmx:responseError", (event) => {
  const target = event.detail.target;
  if (target && target.id === "log-view-panel") {
    return;
  }
  if (target) {
    target.innerHTML =
      '<article class="result fail"><header><span class="badge fail">Fail</span><div><strong>Request failed</strong><p>The tool could not be started. Check the application logs.</p></div></header></article>';
  }
});


// Quick viewer (Dicomtag Analytics "View" column): a few images of one series, scrolled through in a dialog.
function openFindViewer(button, result) {
  const form = findAdvancedForm();
  const dialog = result.querySelector("[data-find-viewer-dialog]");
  const body = dialog ? dialog.querySelector("[data-find-viewer-body]") : null;
  if (!form || !body || typeof htmx === "undefined") {
    return;
  }
  const field = (name) => {
    const input = form.querySelector(`[name="${name}"]`);
    return input ? input.value : "";
  };
  const mode = dialog.getAttribute("data-viewer-mode") || "dialog";
  if (mode === "tab" || mode === "window") {
    // Opened straight from the click so the pop-up blocker allows it. The page asks for the viewer itself.
    const query = new URLSearchParams({
      remote_id: field("remote_id"),
      identity_id: field("identity_id"),
      study_uid: button.getAttribute("data-study-uid") || "",
      series_uid: button.getAttribute("data-series-uid") || "",
    });
    const url = `${dialog.getAttribute("data-viewer-page-url")}?${query}`;
    const features = mode === "window" ? "popup=yes,width=1280,height=900" : "";
    // One named target: the next row loads into the tab or window that is already open instead of adding another.
    const target = window.open(url, "dicomm-quick-view", features);
    if (target) {
      target.focus();
      return;
    }
    // Blocked: fall back to the dialog so the click still shows something.
  }
  body.innerHTML = '<p class="hint viewer-note">Fetching the series list and the first images…</p>';
  if (!dialog.open) {
    dialog.showModal();
  }
  htmx.ajax("POST", dialog.getAttribute("data-viewer-url"), {
    target: body,
    swap: "innerHTML",
    values: {
      remote_id: field("remote_id"),
      identity_id: field("identity_id"),
      study_uid: button.getAttribute("data-study-uid") || "",
      series_uid: button.getAttribute("data-series-uid") || "",
    },
  });
}

function viewerCanvas(node) {
  const stage = node instanceof Element ? node.closest("[data-viewer-stage]") : null;
  return stage ? stage.querySelector("[data-viewer-canvas]") : null;
}

function viewerShow(canvas, page) {
  const count = Number(canvas.getAttribute("data-viewer-count")) || 1;
  const next = Math.min(Math.max(page, 0), count - 1);
  const stage = canvas.closest("[data-viewer-stage]");
  const stretch = stage.querySelector("[data-viewer-stretch]")?.checked ? 1 : 0;
  const base = canvas.getAttribute("data-viewer-src");
  const img = canvas.querySelector("[data-viewer-img]");
  const error = canvas.querySelector("[data-viewer-error]");
  canvas.dataset.page = String(next);
  error.hidden = true;
  img.hidden = false;
  img.src = `${base}${next}.png?stretch=${stretch}`;
  stage.querySelector("[data-viewer-slider]").value = String(next + 1);
  stage.querySelector("[data-viewer-pos]").textContent = `${next + 1} / ${count}`;
  [next + 1, next + 2].forEach((ahead) => {
    if (ahead < count) {
      new Image().src = `${base}${ahead}.png?stretch=${stretch}`;
    }
  });
}

function viewerStep(canvas, delta) {
  viewerShow(canvas, (Number(canvas.dataset.page) || 0) + delta);
}

// Header buttons "All tags" and "Retrieve details": show that panel in place of the images, click again to go back.
function viewerFrame(node) {
  return node instanceof Element ? node.closest("dialog, [data-viewer-page]") : null;
}

function viewerShowPane(frame, name) {
  const stage = frame ? frame.querySelector("[data-viewer-stage]") : null;
  if (!stage) {
    return;
  }
  stage.querySelectorAll("[data-viewer-pane]").forEach((pane) => {
    pane.hidden = pane.getAttribute("data-viewer-pane") !== name;
  });
  frame.querySelectorAll("[data-viewer-show]").forEach((button) => {
    button.setAttribute("aria-pressed", button.getAttribute("data-viewer-show") === name ? "true" : "false");
  });
  if (name === "tags") {
    stage.querySelector("[data-viewer-tags-load]")?.click(); // loaded the first time it is shown
  }
}

function viewerSyncButtons(frame) {
  const stage = frame ? frame.querySelector("[data-viewer-stage]") : null;
  frame?.querySelectorAll("[data-viewer-show]").forEach((button) => {
    const name = button.getAttribute("data-viewer-show");
    button.disabled = !stage || !stage.querySelector(`[data-viewer-pane="${name}"]`);
    button.setAttribute("aria-pressed", "false");
  });
}

document.addEventListener("click", (event) => {
  const button = event.target instanceof Element ? event.target.closest("[data-viewer-show]") : null;
  if (!button || button.disabled) {
    return;
  }
  const name = button.getAttribute("data-viewer-show");
  viewerShowPane(viewerFrame(button), button.getAttribute("aria-pressed") === "true" ? "images" : name);
});

document.body.addEventListener("htmx:afterSwap", (event) => {
  const target = event.detail && event.detail.target;
  if (target instanceof Element && (target.matches("[data-viewer-stage]") || target.matches("[data-find-viewer-body]"))) {
    viewerSyncButtons(viewerFrame(target));
  }
});

document.body.addEventListener("htmx:afterSwap", (event) => {
  const target = event.detail && event.detail.target;
  const canvas = target instanceof Element ? target.querySelector("[data-viewer-canvas]") : null;
  if (canvas && !canvas.dataset.ready) {
    canvas.dataset.ready = "1";
    canvas.querySelector("[data-viewer-img]").addEventListener("error", () => {
      canvas.querySelector("[data-viewer-img]").hidden = true;
      canvas.querySelector("[data-viewer-error]").hidden = false;
    });
    viewerShow(canvas, 0);
    canvas.focus({ preventScroll: true });
  }
});

document.addEventListener("click", (event) => {
  const series = event.target.closest("[data-viewer-series]");
  if (series) {
    series.closest("ul")?.querySelectorAll(".is-current").forEach((item) => item.classList.remove("is-current"));
    series.classList.add("is-current");
    return;
  }
  const toggle = event.target.closest("[data-viewer-patient-toggle]");
  if (toggle) {
    const patient = toggle.closest("[data-viewer-stage]").querySelector("[data-viewer-patient]");
    patient.hidden = !patient.hidden;
    toggle.setAttribute("aria-expanded", patient.hidden ? "false" : "true");
    toggle.textContent = patient.hidden ? "Show patient details" : "Hide patient details";
  }
});

document.addEventListener("input", (event) => {
  const slider = event.target.closest("[data-viewer-slider]");
  const canvas = slider ? viewerCanvas(slider) : null;
  if (canvas) {
    viewerShow(canvas, Number(slider.value) - 1);
  }
});

document.addEventListener("change", (event) => {
  const stretch = event.target.closest("[data-viewer-stretch]");
  const canvas = stretch ? viewerCanvas(stretch) : null;
  if (canvas) {
    viewerShow(canvas, Number(canvas.dataset.page) || 0);
  }
});

document.addEventListener(
  "wheel",
  (event) => {
    const canvas = event.target instanceof Element ? event.target.closest("[data-viewer-canvas]") : null;
    if (canvas) {
      event.preventDefault();
      viewerStep(canvas, event.deltaY > 0 ? 1 : -1);
    }
  },
  { passive: false },
);

document.addEventListener("keydown", (event) => {
  const dialog = document.querySelector("[data-find-viewer-dialog][open]");
  const canvas = dialog ? dialog.querySelector("[data-viewer-canvas]") : null;
  if (!canvas || (event.target instanceof Element && event.target.closest("input[type=text], textarea, select"))) {
    return;
  }
  const keys = { ArrowUp: -1, ArrowLeft: -1, ArrowDown: 1, ArrowRight: 1, PageUp: -10, PageDown: 10 };
  if (event.key in keys) {
    event.preventDefault();
    viewerStep(canvas, keys[event.key]);
  } else if (event.key === "Home" || event.key === "End") {
    event.preventDefault();
    viewerShow(canvas, event.key === "Home" ? 0 : Number(canvas.getAttribute("data-viewer-count")));
  }
});

// "All tags" panel of the quick viewer: filter the tag table, show only tags that differ, copy the dump.
function viewerTagsFilter(box) {
  const text = (box.querySelector("[data-tags-filter]")?.value || "").trim().toLowerCase();
  const varies = Boolean(box.querySelector("[data-tags-varies]")?.checked);
  box.querySelectorAll("[data-tags-row]").forEach((row) => {
    const hit = !text || (row.getAttribute("data-text") || "").includes(text);
    row.hidden = !(hit && (!varies || row.getAttribute("data-varies") === "1"));
  });
}

document.addEventListener("input", (event) => {
  const box = event.target instanceof Element && event.target.matches("[data-tags-filter]") ? event.target.closest("[data-viewer-tags-box]") : null;
  if (box) {
    viewerTagsFilter(box);
  }
});

document.addEventListener("change", (event) => {
  const box = event.target instanceof Element && event.target.matches("[data-tags-varies]") ? event.target.closest("[data-viewer-tags-box]") : null;
  if (box) {
    viewerTagsFilter(box);
  }
});

document.addEventListener("click", async (event) => {
  const button = event.target instanceof Element ? event.target.closest("[data-tags-copy]") : null;
  if (!button) {
    return;
  }
  const box = button.closest("[data-viewer-tags-box]");
  const dump = box ? box.querySelector("[data-tags-dump]") : null;
  if (!dump) {
    return;
  }
  let done = false;
  try {
    await navigator.clipboard.writeText(dump.value);
    done = true;
  } catch (error) {
    dump.closest("details").open = true;
    dump.select();
    done = document.execCommand("copy");
  }
  const note = box.querySelector("[data-tags-copied]");
  if (note) {
    note.textContent = done ? "Copied" : "Copy failed: select the dump below and copy it";
    note.hidden = false;
    setTimeout(() => { note.hidden = true; }, 3000);
  }
});

// Send to Tag Compare: up to three tag dumps are kept for this browser tab only (sessionStorage, dropped after
// 30 minutes, when used, or when the tab closes) and filled into A, B and C when DICOM Tag Compare opens.
const TAGCOMPARE_KEY = "dicomm.tagcompare.slots";
const TAGCOMPARE_MAX = 3;
const TAGCOMPARE_TTL_MS = 30 * 60 * 1000;
const TAGCOMPARE_LETTERS = ["A", "B", "C"];

function tagCompareSlots() {
  try {
    const stored = JSON.parse(localStorage.getItem(TAGCOMPARE_KEY) || "null");
    if (stored && Array.isArray(stored.slots) && Date.now() - Number(stored.at || 0) < TAGCOMPARE_TTL_MS) {
      return stored.slots.slice(0, TAGCOMPARE_MAX);
    }
    localStorage.removeItem(TAGCOMPARE_KEY);
  } catch (error) {
    /* storage unavailable or damaged: no slots */
  }
  return [];
}

function tagCompareSave(slots) {
  try {
    if (slots.length) {
      localStorage.setItem(TAGCOMPARE_KEY, JSON.stringify({ at: Date.now(), slots }));
    } else {
      localStorage.removeItem(TAGCOMPARE_KEY);
    }
    return true;
  } catch (error) {
    return false;
  }
}

let appToastTimer = 0;
function appToast(message, { link = "", linkText = "", clear = false, ok = true } = {}) {
  let toast = document.querySelector("[data-app-toast]");
  if (!toast) {
    toast = document.createElement("div");
    toast.className = "app-toast";
    toast.setAttribute("data-app-toast", "");
    toast.setAttribute("role", "status");
    toast.setAttribute("aria-live", "polite");
  }
  // A modal dialog sits in the top layer above the page, so the toast goes inside it while one is open.
  const host = document.querySelector("dialog[open]") || document.body;
  if (toast.parentElement !== host) {
    host.appendChild(toast);
  }
  toast.classList.toggle("is-error", !ok);
  toast.textContent = "";
  const text = document.createElement("span");
  text.textContent = message;
  toast.appendChild(text);
  if (link) {
    const anchor = document.createElement("a");
    anchor.href = link;
    anchor.textContent = linkText;
    if (document.querySelector("[data-viewer-page]")) {
      // In a viewer tab or window: Tag Compare gets a tab of its own (reused next time), so the viewer stays.
      anchor.target = "dicomm-tag-compare";
    }
    toast.appendChild(anchor);
  }
  if (clear) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = "Clear";
    button.setAttribute("data-toast-clear-slots", "");
    toast.appendChild(button);
  }
  toast.hidden = false;
  clearTimeout(appToastTimer);
  appToastTimer = setTimeout(() => { toast.hidden = true; }, 8000);
}

function tagCompareSend(box) {
  const dump = box.querySelector("[data-tags-dump]");
  const href = box.querySelector("[data-tags-send]")?.getAttribute("data-compare-url") || "/tools/dicom-compare";
  if (!dump || !dump.value) {
    return;
  }
  const slots = tagCompareSlots();
  if (slots.length >= TAGCOMPARE_MAX) {
    appToast(`All ${TAGCOMPARE_MAX} Tag Compare slots are used. Open Tag Compare to use them, or clear them to start again.`, {
      link: href, linkText: "Open Tag Compare", clear: true, ok: false,
    });
    return;
  }
  const stage = box.closest("[data-viewer-stage]");
  const title = stage?.querySelector(".viewer-title strong")?.textContent.trim() || "Series";
  const instance = box.querySelector("select[name=instance] option:checked")?.textContent.trim() || "";
  slots.push({ label: [title, instance].filter(Boolean).join(" · ").slice(0, 60), text: dump.value });
  if (!tagCompareSave(slots)) {
    appToast("This browser would not keep the dump. Use Copy dump and paste it into Tag Compare instead.", { ok: false });
    return;
  }
  const left = TAGCOMPARE_MAX - slots.length;
  appToast(
    `Copied to Tag Compare ${slots.length} (dataset ${TAGCOMPARE_LETTERS[slots.length - 1]}).` +
      (left ? ` You can add ${left} more.` : " All three slots are used."),
    { link: href, linkText: "Open Tag Compare" },
  );
}

document.addEventListener("click", (event) => {
  const target = event.target instanceof Element ? event.target : null;
  const send = target?.closest("[data-tags-send]");
  if (send) {
    const box = send.closest("[data-viewer-tags-box]");
    if (box) {
      tagCompareSend(box);
    }
    return;
  }
  if (target?.closest("[data-toast-clear-slots]")) {
    tagCompareSave([]);
    appToast("Tag Compare slots cleared.");
  }
});

// On the Tag Compare page: fill what was sent. The dumps are taken out of storage as they are used.
function tagCompareFill() {
  const app = document.getElementById("dcmp-workbench");
  const slots = app ? tagCompareSlots() : [];
  if (!app || !slots.length) {
    return;
  }
  tagCompareSave([]);
  const keys = ["a", "b", "c"];
  if (slots.length > 1) {
    app.querySelector("[data-dcmp-add-b]")?.click();
  }
  if (slots.length > 2) {
    app.querySelector("[data-dcmp-add-c]")?.click();
  }
  slots.forEach((slot, index) => {
    const area = app.querySelector(`[data-dcmp-input="${keys[index]}"]`);
    const name = app.querySelector(`[data-dcmp-name="${keys[index]}"]`);
    if (name) {
      name.value = slot.label || "";
      name.dispatchEvent(new Event("input", { bubbles: true }));
    }
    if (area) {
      area.value = slot.text || "";
      area.dispatchEvent(new Event("input", { bubbles: true }));
    }
  });
  setTimeout(() => app.querySelector("[data-dcmp-compare]")?.click(), 400);
  appToast(`Filled ${slots.length === 1 ? "dataset A" : "datasets " + TAGCOMPARE_LETTERS.slice(0, slots.length).join(", ")} from Analytics.`);
}

tagCompareFill();

// The viewer as a page of its own (new tab or window): drop what it held when the page goes, and let Close work.
(function viewerPage() {
  const root = document.querySelector("[data-viewer-page]");
  if (!root) {
    return;
  }
  const release = () => {
    const tokens = [...root.querySelectorAll("[data-viewer-token]")].map((input) => input.value);
    if (tokens.length && navigator.sendBeacon) {
      const data = new URLSearchParams();
      tokens.forEach((token) => data.append("token", token));
      navigator.sendBeacon(root.getAttribute("data-viewer-release-url"), data);
    }
  };
  window.addEventListener("pagehide", release);
  document.querySelector("[data-viewer-page-close]")?.addEventListener("click", () => {
    window.close();
  });
})();

// Closing the viewer drops what it held right away instead of waiting for the few minutes to pass.
document.addEventListener(
  "close",
  (event) => {
    const dialog = event.target;
    if (!(dialog instanceof HTMLElement) || !dialog.matches("[data-find-viewer-dialog]")) {
      return;
    }
    const body = dialog.querySelector("[data-find-viewer-body]");
    const tokens = [...dialog.querySelectorAll("[data-viewer-token]")].map((input) => input.value);
    if (tokens.length) {
      const data = new URLSearchParams();
      tokens.forEach((token) => data.append("token", token));
      fetch(dialog.getAttribute("data-viewer-release-url"), { method: "POST", body: data }).catch(() => {});
    }
    if (body) {
      body.innerHTML = "";
    }
  },
  true,
);


// Result columns: drag a header (or Alt+Left / Alt+Right on it) to move a column. The order is kept in this
// browser only, and applies to every later result that has those columns. The View column stays first.
const FIND_COLUMN_ORDER_KEY = "dicommunication.findColumnOrder";

function loadFindColumnOrder() {
  try {
    const saved = JSON.parse(window.localStorage.getItem(FIND_COLUMN_ORDER_KEY) || "[]");
    return Array.isArray(saved) ? saved.filter((key) => typeof key === "string") : [];
  } catch {
    return [];
  }
}

function saveFindColumnOrder(order) {
  try {
    if (order.length) {
      window.localStorage.setItem(FIND_COLUMN_ORDER_KEY, JSON.stringify(order));
    } else {
      window.localStorage.removeItem(FIND_COLUMN_ORDER_KEY);
    }
  } catch {
    // Browser storage can be blocked; the order then lasts until the next result.
  }
}

function findTableColumns(table) {
  const head = table.tHead && table.tHead.rows[0];
  return head ? [...head.cells].filter((cell) => cell.dataset.col) : [];
}

function setFindColumnOrder(table, keys) {
  const place = (row, attribute) => {
    const byKey = new Map();
    const fixed = [];
    [...row.cells].forEach((cell) => {
      const key = attribute === "col" ? cell.dataset.col : cell.dataset.key;
      if (key) {
        byKey.set(key, cell);
      } else {
        fixed.push(cell);
      }
    });
    row.append(...fixed, ...keys.map((key) => byKey.get(key)).filter(Boolean));
  };
  place(table.tHead.rows[0], "col");
  [...table.tBodies].forEach((body) => [...body.rows].forEach((row) => place(row, "key")));
}

function applyFindColumnOrder(root) {
  const saved = loadFindColumnOrder();
  (root || document).querySelectorAll("[data-find-table]").forEach((table) => {
    const keys = findTableColumns(table).map((cell) => cell.dataset.col);
    if (!keys.length) {
      return;
    }
    const rank = (key) => (saved.includes(key) ? saved.indexOf(key) : saved.length + keys.indexOf(key));
    const wanted = [...keys].sort((a, b) => rank(a) - rank(b));
    if (wanted.some((key, index) => key !== keys[index])) {
      setFindColumnOrder(table, wanted);
    }
    const result = table.closest("[data-find-result]");
    const reset = result ? result.querySelector("[data-find-columns-reset]") : null;
    if (reset) {
      reset.hidden = !saved.length;
    }
  });
}

function moveFindColumn(table, key, targetKey, after) {
  const keys = findTableColumns(table).map((cell) => cell.dataset.col).filter((item) => item !== key);
  const at = keys.indexOf(targetKey);
  if (at < 0 || key === targetKey) {
    return;
  }
  keys.splice(after ? at + 1 : at, 0, key);
  setFindColumnOrder(table, keys);
  saveFindColumnOrder([...keys, ...loadFindColumnOrder().filter((item) => !keys.includes(item))]);
  const reset = table.closest("[data-find-result]")?.querySelector("[data-find-columns-reset]");
  if (reset) {
    reset.hidden = false;
  }
}

let findDraggedColumn = null;

function clearFindDropMarks(table) {
  table.querySelectorAll("th.drop-before, th.drop-after").forEach((cell) => cell.classList.remove("drop-before", "drop-after"));
}

document.addEventListener("dragstart", (event) => {
  const head = event.target instanceof Element ? event.target.closest("th[data-col]") : null;
  if (!head) {
    return;
  }
  findDraggedColumn = head.dataset.col;
  head.classList.add("is-dragging");
  event.dataTransfer.effectAllowed = "move";
  event.dataTransfer.setData("text/plain", head.dataset.col);
});

document.addEventListener("dragover", (event) => {
  const head = event.target instanceof Element ? event.target.closest("th[data-col]") : null;
  if (!head || !findDraggedColumn) {
    return;
  }
  event.preventDefault();
  const table = head.closest("table");
  clearFindDropMarks(table);
  const box = head.getBoundingClientRect();
  head.classList.add(event.clientX > box.left + box.width / 2 ? "drop-after" : "drop-before");
});

document.addEventListener("drop", (event) => {
  const head = event.target instanceof Element ? event.target.closest("th[data-col]") : null;
  if (!head || !findDraggedColumn) {
    return;
  }
  event.preventDefault();
  const table = head.closest("table");
  moveFindColumn(table, findDraggedColumn, head.dataset.col, head.classList.contains("drop-after"));
  clearFindDropMarks(table);
});

document.addEventListener("dragend", () => {
  findDraggedColumn = null;
  document.querySelectorAll("th.is-dragging").forEach((cell) => cell.classList.remove("is-dragging"));
  document.querySelectorAll("th.drop-before, th.drop-after").forEach((cell) => cell.classList.remove("drop-before", "drop-after"));
});

document.addEventListener("keydown", (event) => {
  const head = event.target instanceof Element ? event.target.closest("th[data-col]") : null;
  if (!head || !event.altKey || (event.key !== "ArrowLeft" && event.key !== "ArrowRight")) {
    return;
  }
  event.preventDefault();
  const table = head.closest("table");
  const keys = findTableColumns(table).map((cell) => cell.dataset.col);
  const at = keys.indexOf(head.dataset.col) + (event.key === "ArrowLeft" ? -1 : 1);
  if (at >= 0 && at < keys.length) {
    moveFindColumn(table, head.dataset.col, keys[at], event.key === "ArrowRight");
    table.querySelector(`th[data-col="${CSS.escape(head.dataset.col)}"]`)?.focus();
  }
});

document.addEventListener("click", (event) => {
  const reset = event.target.closest("[data-find-columns-reset]");
  if (!reset) {
    return;
  }
  saveFindColumnOrder([]);
  const table = reset.closest("[data-find-result]")?.querySelector("[data-find-table]");
  if (table) {
    const original = JSON.parse(table.closest("[data-find-result]").querySelector("[data-find-export]")?.value || "{}").columns || [];
    setFindColumnOrder(table, original.filter((key) => table.querySelector(`th[data-col="${CSS.escape(key)}"]`)));
  }
  reset.hidden = true;
});

document.addEventListener("DOMContentLoaded", () => applyFindColumnOrder(document));
document.body.addEventListener("htmx:afterSwap", (event) => {
  const target = event.detail && event.detail.target;
  if (target instanceof Element) {
    applyFindColumnOrder(target);
  }
});


// Menu filter: type to narrow the tool list, "/" to jump to it, Enter to open the first match.
(function initNavFilter() {
  const input = document.getElementById("nav-filter");
  if (!(input instanceof HTMLInputElement)) {
    return;
  }
  const sidebar = input.closest(".sidebar");
  const empty = document.getElementById("nav-filter-empty");
  function apply() {
    const words = input.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    sidebar.classList.toggle("is-filtering", words.length > 0);
    let shown = 0;
    sidebar.querySelectorAll(".nav-section").forEach((section) => {
      let any = false;
      section.querySelectorAll(".nav-children a").forEach((link) => {
        const text = (link.textContent || "").toLowerCase();
        const hit = words.every((word) => text.includes(word));
        link.classList.toggle("is-nomatch", !hit);
        any = any || hit;
        if (hit) {
          shown += 1;
        }
      });
      section.classList.toggle("is-nomatch", !any);
    });
    if (empty) {
      empty.hidden = !(words.length > 0 && shown === 0);
    }
  }
  input.addEventListener("input", apply);
  input.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      const first = sidebar.querySelector(".nav-section .nav-children a:not(.is-nomatch)");
      if (first instanceof HTMLAnchorElement) {
        event.preventDefault();
        first.click();
      }
    } else if (event.key === "Escape") {
      input.value = "";
      apply();
      input.blur();
    }
  });
  document.addEventListener("keydown", (event) => {
    const target = event.target;
    const typing = target instanceof HTMLElement && (target.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName));
    if (event.key === "/" && !typing && !event.metaKey && !event.ctrlKey && !event.altKey) {
      event.preventDefault();
      input.focus();
      input.select();
    }
  });
})();
