(function () {
  'use strict';

  window.CALCULATOR.isValidDecString = function isValidDecString(value) {
    return /^[-+]?\d+$/.test(value);
  };
})();
