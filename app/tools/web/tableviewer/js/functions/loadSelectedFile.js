'use strict';

async function loadSelectedFile(file) {
  const app = window.TABLEVIEWER;
  if (!file) return;

  const text = await file.text();
  parseContent(text);

  app.hiddenCols = new Set();
  app.perPage = parseInt(app.elements.perPageSel.value, 10);
  app.currentPage = 1;
  app.pages = Math.max(1, Math.ceil(app.rows.length / app.perPage));

  updateMeta(file.name);
  renderColumnsPanel();
  renderTable();
}
