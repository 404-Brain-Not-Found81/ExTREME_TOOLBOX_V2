"use strict";
(() => {
  let data = [];
  let busy = false;
  let pendingDelete = null;
  let loaded = false;
  const $ = id => document.getElementById(id);
  const categories = $("categories");
  const search = $("search");
  const reset = $("reset");
  const expand = $("expand");
  const collapse = $("collapse");
  const feedback = $("feedback");
  const svgNS = "http://www.w3.org/2000/svg";
  let feedbackTimer;

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function icon(name, extra = "") {
    const svg = document.createElementNS(svgNS, "svg");
    svg.setAttribute("class", `icon ${extra}`.trim());
    svg.setAttribute("aria-hidden", "true");
    const use = document.createElementNS(svgNS, "use");
    use.setAttribute("href", `#i-${name}`);
    svg.append(use);
    return svg;
  }

  function terms() {
    return search.value.trim().toLocaleLowerCase("de-DE").split(/\s+/u).filter(Boolean);
  }

  // Direct scan of the original data. No precomputed search index or result cache.
  function matches(group, words) {
    if (!words.length) return group.prompts;
    const name = group.name.toLocaleLowerCase("de-DE");
    if (words.every(word => name.includes(word))) return group.prompts;
    return group.prompts.filter(entry => {
      const text = `${name} ${entry.prompt} ${entry.description}`.toLocaleLowerCase("de-DE");
      return words.every(word => text.includes(word));
    });
  }

  function actionButton(symbol, label, extra) {
    const button = element("button", `button ${extra}`);
    button.type = "button";
    button.append(icon(symbol), element("span", "", label));
    return button;
  }

  function makeCard(entry) {
    const article = element("article", "prompt-card");
    const heading = element("h3", "prompt-command", entry.prompt);
    const description = element("p", "prompt-description", entry.description);
    const button = element("button", "button copy");
    button.type = "button";
    button.setAttribute("aria-label", `${entry.prompt} kopieren`);
    button.append(icon("copy"), element("span", "", "Kopieren"));
    const actions = element("div", "card-actions");
    const remove = actionButton("trash", "Löschen", "delete-prompt button-danger");
    remove.setAttribute("aria-label", `${entry.prompt} löschen`);
    actions.append(button, remove);
    article.append(heading, description, actions);
    return article;
  }

  function fillGrid(grid, entries) {
    const fragment = document.createDocumentFragment();
    for (const entry of entries) fragment.append(makeCard(entry));
    grid.replaceChildren(fragment);
  }

  function makeCategory(group, entries, open) {
    const details = element("details", "category");
    details.dataset.category = group.name;
    const summary = element("summary");
    const tile = element("span", "category-icon");
    tile.append(icon("layers"));
    const count = element("span", "category-count", `${entries.length} ${entries.length === 1 ? "Prompt" : "Prompts"}`);
    summary.append(tile, element("span", "category-title", group.name), count, icon("chevron", "chevron"));
    const grid = element("div", "prompt-grid");
    details.append(summary, grid);
    if (open) {
      fillGrid(grid, entries);
      details.open = true;
    }
    const wrapper = element("div", "category-shell");
    const remove = actionButton("trash", "Kategorie löschen", "delete-category button-danger");
    remove.setAttribute("aria-label", `Kategorie ${group.name} löschen`);
    wrapper.append(details, remove);
    return wrapper;
  }

  function syncControls() {
    const sections = categories.querySelectorAll("details");
    let opened = 0;
    for (const section of sections) if (section.open) opened++;
    expand.disabled = !loaded || sections.length === opened;
    collapse.disabled = !loaded || opened === 0;
    reset.disabled = !loaded || search.value.length === 0;
  }

  function render(mode = "search", keep = []) {
    const words = terms();
    const results = [];
    let total = 0;
    for (const group of data) {
      const entries = matches(group, words);
      if (entries.length || (!group.prompts.length && words.every(word => group.name.toLocaleLowerCase("de-DE").includes(word)))) {
        total += entries.length;
        results.push({group, entries});
      }
    }
    // Broad searches stay compact, avoiding hundreds of unnecessary card renders.
    const open = mode === "open" || (mode === "search" && words.length > 0 && total <= 80);
    const fragment = document.createDocumentFragment();
    for (const {group, entries} of results) fragment.append(makeCategory(group, entries, open || keep.includes(group.name)));
    categories.replaceChildren(fragment);
    $("result-count").textContent = `${total} ${total === 1 ? "Prompt" : "Prompts"} · ${results.length} ${results.length === 1 ? "Kategorie" : "Kategorien"}`;
    $("empty").hidden = results.length !== 0;
    syncControls();
  }

  function setOpen(section, open) {
    const grid = section.querySelector(".prompt-grid");
    if (open) {
      if (!grid.firstElementChild) {
        const group = data.find(item => item.name === section.dataset.category);
        if (group) fillGrid(grid, matches(group, terms()));
      }
    } else {
      grid.replaceChildren();
    }
    section.open = open;
  }

  function setAll(open) {
    // Keep existing headers and focus; render only sections changing state.
    for (const section of categories.querySelectorAll("details")) {
      if (section.open !== open) setOpen(section, open);
    }
    syncControls();
  }

  function notify(message, success) {
    clearTimeout(feedbackTimer);
    feedback.replaceChildren(icon(success ? "check" : "alert"), element("span", "", message));
    feedbackTimer = setTimeout(() => feedback.replaceChildren(), 3600);
  }

  async function copyText(text, button) {
    let copied = false;
    if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      try {
        await navigator.clipboard.writeText(text);
        copied = true;
      } catch { /* Browser permission or unsupported context: try the local fallback. */ }
    }
    if (!copied) {
      const area = element("textarea");
      area.value = text;
      area.setAttribute("readonly", "");
      area.style.cssText = "position:fixed;left:0;top:0;width:1px;height:1px;opacity:0;pointer-events:none";
      document.body.append(area);
      area.select();
      try { copied = document.execCommand("copy") === true; } catch { copied = false; }
      area.remove();
      if (button.isConnected) button.focus({preventScroll: true});
    }
    return copied;
  }

  async function copyCommand(button) {
    const command = button.closest(".prompt-card").querySelector(".prompt-command");
    const text = command.textContent;
    if (!await copyText(text, button)) {
      // Do not report success when the browser blocks clipboard access.
      if (command.isConnected) {
        const selection = window.getSelection();
        if (selection) {
          const range = document.createRange();
          range.selectNodeContents(command);
          selection.removeAllRanges();
          selection.addRange(range);
        }
      }
      notify("Kopieren nicht erlaubt. Bitte den Befehl manuell kopieren.", false);
      return;
    }
    if (button.isConnected) {
      button.dataset.copied = "true";
      button.replaceChildren(icon("check"), element("span", "", "Kopiert"));
      setTimeout(() => {
        if (!button.isConnected) return;
        delete button.dataset.copied;
        button.replaceChildren(icon("copy"), element("span", "", "Kopieren"));
      }, 1800);
    }
    notify(`${text} kopiert.`, true);
  }

  const generatorText = $("generator-text");
  const generatorCopy = $("generator-copy");
  function syncGenerator() {
    generatorCopy.disabled = generatorText.value.length === 0;
  }
  generatorText.addEventListener("input", syncGenerator);
  generatorCopy.addEventListener("click", async () => {
    const text = generatorText.value;
    if (!text) return;
    if (await copyText(text, generatorCopy)) {
      notify("Vollständiger Prompt kopiert.", true);
    } else {
      generatorText.focus({preventScroll: true});
      generatorText.select();
      notify("Kopieren nicht erlaubt. Bitte den markierten Prompt manuell kopieren.", false);
    }
  });
  syncGenerator();

  search.addEventListener("input", () => render());
  reset.addEventListener("click", () => {
    search.value = "";
    render();
    search.focus();
  });
  expand.addEventListener("click", () => setAll(true));
  collapse.addEventListener("click", () => setAll(false));
  categories.addEventListener("toggle", event => {
    const section = event.target;
    if (!(section instanceof HTMLDetailsElement) || !categories.contains(section)) return;
    const grid = section.querySelector(".prompt-grid");
    // Avoid reprocessing programmatic toggles; the DOM is the displayed state, not a result cache.
    if (section.open && !grid.firstElementChild) setOpen(section, true);
    else if (!section.open && grid.firstElementChild) setOpen(section, false);
    else return;
    syncControls();
  }, true);
  const addDialog = $("add-dialog");
  const deleteDialog = $("delete-dialog");
  const selector = $("category-select");

  function updateTotals() {
    $("total-prompts").textContent = data.reduce((sum, group) => sum + group.prompts.length, 0).toLocaleString("de-DE");
    $("total-categories").textContent = data.length.toLocaleString("de-DE");
  }

  function showError(id, message = "") {
    $(id).textContent = message;
    $(id).hidden = !message;
  }

  async function request(payload) {
    const response = await fetch("/api/prompts", {
      cache: "no-store",
      ...(payload ? {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload)} : {})
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Projektdatei konnte nicht aktualisiert werden.");
    if (!Array.isArray(result)) throw new Error("Ungültige Projektdaten.");
    return result;
  }

  function updateCategoryField() {
    const create = selector.value === "new";
    $("new-category-field").hidden = !create;
    $("new-category").required = create;
    $("new-category").disabled = !create;
  }

  function openAdd() {
    if (!loaded || busy) return;
    $("add-form").reset();
    showError("add-error");
    const options = document.createDocumentFragment();
    for (const group of data) {
      const option = element("option", "", group.name);
      option.value = `existing:${group.name}`;
      options.append(option);
    }
    const create = element("option", "", "+ Neue Kategorie hinzufügen");
    create.value = "new";
    options.append(create);
    selector.replaceChildren(options);
    updateCategoryField();
    addDialog.showModal();
  }

  function openDelete(group, prompt) {
    if (busy) return;
    pendingDelete = prompt === undefined ? {action: "deleteCategory", category: group.name} : {action: "deletePrompt", category: group.name, prompt};
    $("delete-title").textContent = prompt === undefined ? "Kategorie endgültig löschen?" : "Prompt endgültig löschen?";
    $("delete-message").textContent = prompt === undefined
      ? `„${group.name}“ und alle ${group.prompts.length} enthaltenen Prompts werden dauerhaft aus der Projektdatei gelöscht.`
      : `„${prompt}“ wird dauerhaft aus der Kategorie „${group.name}“ gelöscht.`;
    showError("delete-error");
    deleteDialog.showModal();
    $("delete-cancel").focus();
  }

  async function commit(payload, dialog, errorId) {
    if (busy) return;
    busy = true;
    const controls = Array.from(dialog.querySelectorAll("button, input, textarea, select")).filter(node => !node.disabled);
    for (const control of controls) control.disabled = true;
    dialog.setAttribute("aria-busy", "true");
    showError(errorId);
    try {
      const keep = Array.from(categories.querySelectorAll("details[open]"), node => node.dataset.category);
      data = await request(payload);
      if (payload.action === "add") {
        search.value = "";
        if (!keep.includes(payload.category)) keep.push(payload.category);
      }
      updateTotals();
      dialog.close();
      render("preserve", keep);
      if (payload.action === "add") {
        const section = Array.from(categories.querySelectorAll("details")).find(node => node.dataset.category === payload.category);
        if (section) section.querySelector("summary").focus({preventScroll: true});
      } else {
        $("add-prompt").focus({preventScroll: true});
      }
      notify(payload.action === "add" ? "Prompt dauerhaft gespeichert." : payload.action === "deleteCategory" ? "Kategorie und Inhalt dauerhaft gelöscht." : "Prompt dauerhaft gelöscht.", true);
    } catch (error) {
      showError(errorId, error.message || "Speichern fehlgeschlagen. Bitte Projekt neu laden und Datei prüfen.");
    } finally {
      busy = false;
      for (const control of controls) control.disabled = false;
      dialog.removeAttribute("aria-busy");
    }
  }

  $("add-prompt").addEventListener("click", openAdd);
  selector.addEventListener("change", updateCategoryField);
  $("add-cancel").addEventListener("click", () => { if (!busy) addDialog.close(); });
  $("delete-cancel").addEventListener("click", () => { if (!busy) deleteDialog.close(); });
  for (const dialog of [addDialog, deleteDialog]) dialog.addEventListener("cancel", event => { if (busy) event.preventDefault(); });
  deleteDialog.addEventListener("close", () => { pendingDelete = null; });
  $("add-form").addEventListener("submit", event => {
    event.preventDefault();
    const create = selector.value === "new";
    const category = create ? $("new-category").value.trim() : selector.value.slice(9);
    const prompt = $("new-prompt").value.trim();
    const description = $("new-description").value.trim();
    if (!category || !description || !prompt.startsWith("/") || !prompt.slice(1).trim()) {
      showError("add-error", "Bitte Kategorie, einen Kurzprompt mit / und eine Beschreibung eingeben.");
      return;
    }
    void commit({action: "add", category, newCategory: create, prompt, description}, addDialog, "add-error");
  });
  $("delete-form").addEventListener("submit", event => {
    event.preventDefault();
    if (pendingDelete) void commit(pendingDelete, deleteDialog, "delete-error");
  });
  categories.addEventListener("click", event => {
    const button = event.target.closest("button");
    if (!button || !categories.contains(button)) return;
    if (button.classList.contains("copy")) { void copyCommand(button); return; }
    const wrapper = button.closest(".category-shell");
    if (!wrapper) return;
    const group = data.find(item => item.name === wrapper.querySelector("details").dataset.category);
    if (!group) return;
    if (button.classList.contains("delete-category")) openDelete(group);
    else if (button.classList.contains("delete-prompt")) openDelete(group, button.closest(".prompt-card").querySelector(".prompt-command").textContent);
  });

  async function init() {
    try {
      data = await request();
      loaded = true;
      search.disabled = false;
      $("add-prompt").disabled = false;
      updateTotals();
      render("closed");
    } catch {
      $("result-count").textContent = "Projektdatei nicht erreichbar. Bitte SHORT_PROMPTS schließen und erneut öffnen.";
      notify("Projekt konnte nicht geladen werden.", false);
    }
  }
  void init();
})();
