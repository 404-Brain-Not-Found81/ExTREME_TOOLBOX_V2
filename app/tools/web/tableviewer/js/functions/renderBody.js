'use strict';

function renderBody() {
  const app = window.TABLEVIEWER;
  const tbody = app.elements.tbody;
  const start = (app.currentPage - 1) * app.perPage;
  const end = Math.min(start + app.perPage, app.rows.length);

  const fragment = document.createDocumentFragment();

  for (let rowIndex = start; rowIndex < end; rowIndex += 1) {
    const tr = document.createElement('tr');
    tr.dataset.globalIndex = String(rowIndex);

    app.rows[rowIndex].forEach((cell, columnIndex) => {
      if (app.hiddenCols.has(columnIndex)) return;
      const td = document.createElement('td');
      td.textContent = cell;
      tr.appendChild(td);
    });

    fragment.appendChild(tr);
  }

  tbody.replaceChildren(fragment);
  app.elements.pageIndicator.textContent = `${app.rows.length ? app.currentPage : 0} / ${app.pages}`;
}
