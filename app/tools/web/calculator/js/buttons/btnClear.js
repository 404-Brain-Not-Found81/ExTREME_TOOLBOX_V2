(function () {
  'use strict';

  window.CALCULATOR.handleClear = function handleClear() {
    const app = window.CALCULATOR;
    const steps = Array.from(app.dom.steps.querySelectorAll('.step'));

    steps.forEach(function removeStep(step) {
      step.remove();
    });

    app.state.stepIdSeq = 0;
    app.dom.steps.appendChild(app.createStep(''));
    app.relabelSteps();
    app.recalcAll();
  };
})();
