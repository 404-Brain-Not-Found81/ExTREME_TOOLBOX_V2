'use strict';

function bindTableButtons() {
  const app = window.TABLEVIEWER;

  app.elements.fileInput.addEventListener('change', (event) => {
    const file = event.target.files && event.target.files[0];
    loadSelectedFile(file);
  });

  app.elements.perPageSel.addEventListener('change', () => {
    app.perPage = parseInt(app.elements.perPageSel.value, 10);
    app.pages = Math.max(1, Math.ceil(app.rows.length / app.perPage));
    app.currentPage = 1;
    updateMeta();
    renderBody();
  });

  app.elements.gotoBtn.addEventListener('click', () => {
    const pageNumber = parseInt(app.elements.gotoPageInput.value, 10);
    if (!Number.isNaN(pageNumber)) goPage(pageNumber);
  });

  app.elements.firstBtn.addEventListener('click', () => goPage(1));
  app.elements.prevBtn.addEventListener('click', () => goPage(app.currentPage - 1));
  app.elements.nextBtn.addEventListener('click', () => goPage(app.currentPage + 1));
  app.elements.lastBtn.addEventListener('click', () => goPage(app.pages));
  app.elements.randBtn.addEventListener('click', randomPage);

  // Die Tabelle scrollt im <main>-Bereich (ohne sichtbaren Scrollbalken).
  const scroller = document.querySelector('main');
  app.elements.toTop.addEventListener('click', () => scroller.scrollTo({ top: 0, behavior: 'smooth' }));
  app.elements.toBottom.addEventListener('click', () => scroller.scrollTo({ top: scroller.scrollHeight, behavior: 'smooth' }));

  app.elements.searchBtn.addEventListener('click', () => searchAndShow(app.elements.searchInput.value.trim()));
  app.elements.searchInput.addEventListener('keydown', (event) => {
    if (event.key === 'Enter') {
      event.preventDefault();
      searchAndShow(app.elements.searchInput.value.trim());
    }
  });

  app.elements.popupClose.addEventListener('click', hidePopup);

  document.addEventListener('keydown', (event) => {
    if (event.target.matches('input, textarea, select')) return;
    if (event.key === 'ArrowRight') goPage(app.currentPage + 1);
    if (event.key === 'ArrowLeft') goPage(app.currentPage - 1);
    if (event.key === 'Home') goPage(1);
    if (event.key === 'End') goPage(app.pages);
  });
}
