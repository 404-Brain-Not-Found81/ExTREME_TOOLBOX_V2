(function () {
  'use strict';

  window.CALCULATOR.normalizeDecString = function normalizeDecString(value) {
    return String(value || '').replace(/[\s\r\n\t]+/g, '');
  };
})();
