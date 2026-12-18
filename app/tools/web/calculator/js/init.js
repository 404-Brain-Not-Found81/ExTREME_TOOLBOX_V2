(function () {
  'use strict';

  function init() {
    const app = window.CALCULATOR;

    app.dom = {
      steps: document.getElementById('steps'),
      addStepBtn: document.getElementById('addStepBtn'),
      recalcBtn: document.getElementById('recalcBtn'),
      clearBtn: document.getElementById('clearBtn'),
      stepCount: document.getElementById('stepCount')
    };

    app.dom.addStepBtn.addEventListener('click', app.handleAddStep);
    app.dom.recalcBtn.addEventListener('click', app.handleRecalc);
    app.dom.clearBtn.addEventListener('click', app.handleClear);

    app.dom.steps.appendChild(app.createStep(''));
    app.relabelSteps();
    app.recalcAll();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init, { once: true });
  } else {
    init();
  }
})();
