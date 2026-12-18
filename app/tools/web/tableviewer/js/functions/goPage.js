'use strict';

function goPage(pageNumber) {
  const app = window.TABLEVIEWER;
  if (!app.rows.length) return;

  app.currentPage = Math.max(1, Math.min(app.pages, pageNumber));
  renderBody();

  const main = document.querySelector('main');
  if (main) main.scrollTo({ top: 0, behavior: 'smooth' });
}
