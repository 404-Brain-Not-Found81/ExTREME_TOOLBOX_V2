'use strict';

function renderColumnsPanel() {
  const app = window.TABLEVIEWER;
  const columnsList = app.elements.columnsList;
  columnsList.innerHTML = '';

  app.headers.forEach((header, index) => {
    const wrapper = document.createElement('label');
    const checkbox = document.createElement('input');
    const icon = document.createElement('span');
    const text = document.createElement('span');

    checkbox.type = 'checkbox';
    checkbox.checked = !app.hiddenCols.has(index);

    icon.className = 'icon';
    icon.setAttribute('data-i', checkbox.checked ? 'eye' : 'eye-off');

    text.textContent = header || `Spalte ${index + 1}`;

    checkbox.addEventListener('change', () => {
      if (checkbox.checked) {
        app.hiddenCols.delete(index);
      } else {
        app.hiddenCols.add(index);
      }
      icon.setAttribute('data-i', checkbox.checked ? 'eye' : 'eye-off');
      renderTable();
    });

    wrapper.append(checkbox, icon, text);
    columnsList.appendChild(wrapper);
  });
}
