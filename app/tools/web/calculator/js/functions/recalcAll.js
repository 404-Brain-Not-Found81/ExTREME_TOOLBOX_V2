(function () {
  'use strict';

  window.CALCULATOR.recalcAll = function recalcAll() {
    const app = window.CALCULATOR;
    const stepElements = Array.from(app.dom.steps.querySelectorAll('.step'));
    let currentAString = null;

    for (let index = 0; index < stepElements.length; index += 1) {
      const stepElement = stepElements[index];
      const aElement = stepElement.querySelector('textarea.a');
      const bElement = stepElement.querySelector('textarea.b');
      const operatorElement = stepElement.querySelector('select.op');
      const outputElement = stepElement.querySelector('textarea.out');

      if (index > 0) {
        aElement.value = currentAString !== null ? currentAString : '';
        aElement.readOnly = true;
      } else {
        aElement.readOnly = false;
      }

      try {
        const leftValue = app.parseBigIntStrict(aElement.value);
        const rightValue = app.parseBigIntStrict(bElement.value);
        const result = app.compute(operatorElement.value, leftValue, rightValue);

        outputElement.value = result.text;
        app.setStatus(stepElement, 'ok', 'OK: berechnet.');

        currentAString = result.kind === 'div'
          ? app.bigIntToString(result.nextA)
          : outputElement.value.trim();
      } catch (error) {
        outputElement.value = '';
        app.setStatus(stepElement, 'err', 'FEHLER: ' + (error && error.message ? error.message : String(error)));
        currentAString = null;
      }
    }
  };
})();
