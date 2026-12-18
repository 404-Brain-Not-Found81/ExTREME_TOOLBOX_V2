(function () {
  'use strict';

  window.CALCULATOR.parseBigIntStrict = function parseBigIntStrict(input) {
    const normalized = window.CALCULATOR.normalizeDecString(input);

    if (normalized.length === 0) {
      throw new Error('Eingabe ist leer.');
    }

    if (!window.CALCULATOR.isValidDecString(normalized)) {
      throw new Error('Ungültige Zahl. Erlaubt: optional +/-, dann nur Ziffern (0-9).');
    }

    return BigInt(normalized);
  };
})();
