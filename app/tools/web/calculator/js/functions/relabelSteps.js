(function () {
  'use strict';

  window.CALCULATOR.relabelSteps = function relabelSteps() {
    const dom = window.CALCULATOR.dom;
    const stepElements = Array.from(dom.steps.querySelectorAll('.step'));

    stepElements.forEach((stepElement, index) => {
      stepElement.querySelector('.stepIndex').textContent = String(index + 1);
    });

    window.CALCULATOR.updateStepCount();
  };
})();
