'use strict';

function updateMeta(filename) {
  const app = window.TABLEVIEWER;
  const safeFilename = filename || 'keine';

  app.elements.metaName.innerHTML = `<strong>Datei:</strong> ${safeFilename}`;
  app.elements.metaDelim.innerHTML = `<strong>Trennzeichen:</strong> ${app.delimInfo.name}`;
  app.elements.metaRows.innerHTML = `<strong>Zeilen:</strong> ${app.rows.length}`;
  app.elements.metaCols.innerHTML = `<strong>Spalten:</strong> ${app.headers.length}`;
  app.elements.metaRecords.innerHTML = `<strong>Datensätze:</strong> ${app.rows.length}`;

  app.pages = Math.max(1, Math.ceil(app.rows.length / app.perPage));

  app.elements.metaPages.innerHTML = `<strong>Seiten:</strong> ${app.pages}`;
  app.elements.pageIndicator.textContent = `${app.rows.length ? app.currentPage : 0} / ${app.pages}`;
}
