(function () {
  'use strict';

  window.CALCULATOR.handleAddStep = function handleAddStep() {
    const app = window.CALCULATOR;
    const lastStep = app.dom.steps.querySelector('.step:last-child');
    const initialA = lastStep ? lastStep.querySelector('textarea.out').value : '';

    app.dom.steps.appendChild(app.createStep(initialA && initialA.length ? initialA : ''));
    app.relabelSteps();
    app.recalcAll();
  };
})();
