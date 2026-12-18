'use strict';

(function initTABLEVIEWER() {
  const app = window.TABLEVIEWER;

  app.elements = {
    fileInput: el('fileInput'),
    metaName: el('meta-name'),
    metaDelim: el('meta-delim'),
    metaRows: el('meta-rows'),
    metaCols: el('meta-cols'),
    metaRecords: el('meta-records'),
    metaPages: el('meta-pages'),
    perPageSel: el('perPage'),
    thead: el('thead'),
    tbody: el('tbody'),
    pageIndicator: el('pageIndicator'),
    gotoPageInput: el('gotoPage'),
    gotoBtn: el('gotoBtn'),
    columnsList: el('columnsList'),
    searchInput: el('searchInput'),
    searchBtn: el('searchBtn'),
    popup: el('popup'),
    popupTitle: el('popupTitle'),
    popupBody: el('popupBody'),
    popupActions: el('popupActions'),
    popupClose: el('popupClose'),
    firstBtn: el('firstBtn'),
    prevBtn: el('prevBtn'),
    nextBtn: el('nextBtn'),
    lastBtn: el('lastBtn'),
    randBtn: el('randBtn'),
    toTop: el('toTop'),
    toBottom: el('toBottom')
  };

  app.perPage = parseInt(app.elements.perPageSel.value, 10);
  updateMeta();
  renderTable();
  bindTableButtons();
  document.addEventListener("dragover", e => { if (Array.from(e.dataTransfer?.types || []).includes("Files")) e.preventDefault(); });
  document.addEventListener("drop", e => { if (!Array.from(e.dataTransfer?.types || []).includes("Files")) return; e.preventDefault(); const f = Array.from(e.dataTransfer.files).find(f => /\.(csv|txt)$/i.test(f.name)); if (f) loadSelectedFile(f); });
}());
