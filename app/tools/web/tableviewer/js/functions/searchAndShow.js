'use strict';

function searchAndShow(query) {
  const app = window.TABLEVIEWER;
  if (!query || !app.rows.length) return;

  const normalizedQuery = query.toLowerCase();

  for (let index = 0; index < app.rows.length; index += 1) {
    const joined = app.rows[index].join(' ').toLowerCase();
    if (joined.includes(normalizedQuery)) {
      buildPopupForRow(index);
      return;
    }
  }

  buildPopupNoResult(query);
}
