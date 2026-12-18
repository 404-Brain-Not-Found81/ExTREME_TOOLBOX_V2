'use strict';

function buildPopupNoResult(query) {
  const app = window.TABLEVIEWER;
  app.elements.popup.classList.add('error');
  app.elements.popupTitle.textContent = 'Kein Treffer';
  app.elements.popupBody.textContent = `In der gesamten Tabelle keine Übereinstimmung für: "${query}"`;
  app.elements.popupActions.innerHTML = '';

  const closeButton = document.createElement('button');
  closeButton.type = 'button';
  closeButton.textContent = 'Schließen';
  closeButton.addEventListener('click', hidePopup);

  app.elements.popupActions.appendChild(closeButton);
  showPopup();
}
