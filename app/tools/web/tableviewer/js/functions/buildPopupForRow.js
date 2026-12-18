'use strict';

function buildPopupForRow(globalIndex) {
  const app = window.TABLEVIEWER;
  const row = app.rows[globalIndex];

  app.elements.popup.classList.remove('error');
  app.elements.popupTitle.textContent = `Treffer: Zeile ${globalIndex + 1}`;
  app.elements.popupBody.textContent = row.map((value, index) => `${app.headers[index]}: ${value}`).join('\n');
  app.elements.popupActions.innerHTML = '';

  const jumpButton = document.createElement('button');
  jumpButton.type = 'button';
  jumpButton.innerHTML = '<span class="icon" data-i="next"></span> Zum Datensatz springen';
  jumpButton.addEventListener('click', () => {
    const targetPage = Math.floor(globalIndex / app.perPage) + 1;
    goPage(targetPage);

    setTimeout(() => {
      const rowElement = Array.from(app.elements.tbody.querySelectorAll('tr')).find((tr) => Number(tr.dataset.globalIndex) === globalIndex);
      if (rowElement) {
        rowElement.classList.add('highlight');
        rowElement.scrollIntoView({ behavior: 'smooth', block: 'center' });
        setTimeout(() => rowElement.classList.remove('highlight'), 2000);
      }
    }, 100);

    hidePopup();
  });

  const closeButton = document.createElement('button');
  closeButton.type = 'button';
  closeButton.textContent = 'Schließen';
  closeButton.addEventListener('click', hidePopup);

  app.elements.popupActions.append(jumpButton, closeButton);
  showPopup();
}
