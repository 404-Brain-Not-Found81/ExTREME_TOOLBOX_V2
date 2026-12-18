(function () {
  'use strict';

  window.CALCULATOR.setStatus = function setStatus(stepElement, kind, message) {
    const statusElement = stepElement.querySelector('.statusLine');

    if (!message) {
      statusElement.className = 'statusLine muted';
      statusElement.textContent = '';
      return;
    }

    statusElement.className = 'statusLine ' + (kind === 'err' ? 'err' : (kind === 'ok' ? 'ok' : 'muted'));
    statusElement.textContent = message;
  };
})();
