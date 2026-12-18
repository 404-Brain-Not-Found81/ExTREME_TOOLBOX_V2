'use strict';

function randomPage() {
  const app = window.TABLEVIEWER;
  if (!app.rows.length) return;
  goPage(1 + Math.floor(Math.random() * app.pages));
}
