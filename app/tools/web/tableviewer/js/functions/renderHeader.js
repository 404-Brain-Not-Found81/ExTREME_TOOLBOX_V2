'use strict';

function renderHeader() {
  const app = window.TABLEVIEWER;
  const thead = app.elements.thead;
  const row = document.createElement('tr');
  thead.innerHTML = '';

  app.headers.forEach((header, index) => {
    if (app.hiddenCols.has(index)) return;
    const th = document.createElement('th');
    th.textContent = header || `Spalte ${index + 1}`;
    row.appendChild(th);
  });

  thead.appendChild(row);
}
