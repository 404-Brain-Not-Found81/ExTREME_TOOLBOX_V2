(function () {
  'use strict';

  window.CALCULATOR.updateStepCount = function updateStepCount() {
    const dom = window.CALCULATOR.dom;
    const count = dom.steps.querySelectorAll('.step').length;
    dom.stepCount.textContent = 'Schritte: ' + count;
  };
})();
