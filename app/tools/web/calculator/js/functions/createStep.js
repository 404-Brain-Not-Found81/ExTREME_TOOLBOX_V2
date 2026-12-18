(function () {
  'use strict';

  window.CALCULATOR.createStep = function createStep(initialAString) {
    const app = window.CALCULATOR;
    app.state.stepIdSeq += 1;

    const wrapper = document.createElement('div');
    wrapper.className = 'step';
    wrapper.dataset.stepId = 'step_' + app.state.stepIdSeq;

    wrapper.innerHTML = [
      '<div class="stepHeader">',
      '  <div>RECHENSCHRITT <span class="stepIndex">?</span></div>',
      '  <div class="right">',
      '    <span class="muted">Auto-Rechnung bei Änderung</span>',
      '    <button type="button" class="removeBtn">✖ Entfernen</button>',
      '  </div>',
      '</div>',
      '<div class="stepBody">',
      '  <div class="grid">',
      '    <div>',
      '      <label>Zwischenwert / Eingabe A</label>',
      '      <textarea class="a" spellcheck="false" placeholder="z.B. 999999999999999999..."></textarea>',
      '    </div>',
      '    <div>',
      '      <label>Rechnungsart</label>',
      '      <select class="op">',
      '        <option value="add">+ Addition</option>',
      '        <option value="sub">− Subtraktion</option>',
      '        <option value="mul">× Multiplikation</option>',
      '        <option value="div">÷ Division</option>',
      '      </select>',
      '      <div class="smallActions" style="margin-top:10px;">',
      '        <button type="button" class="copyOutBtn">⧉ Ergebnis kopieren</button>',
      '      </div>',
      '      <div class="muted" style="margin-top:8px;">Division = Ganzzahldivision (Quotient + Rest).</div>',
      '    </div>',
      '    <div>',
      '      <label>Eingabe B</label>',
      '      <textarea class="b" spellcheck="false" placeholder="z.B. 123456789012345678..."></textarea>',
      '    </div>',
      '  </div>',
      '  <div class="result">',
      '    <label>Ergebnis</label>',
      '    <textarea class="out" spellcheck="false" readonly placeholder="Ergebnis erscheint hier..."></textarea>',
      '    <div class="statusLine muted"></div>',
      '  </div>',
      '</div>'
    ].join('');

    const aElement = wrapper.querySelector('textarea.a');
    const bElement = wrapper.querySelector('textarea.b');
    const operatorElement = wrapper.querySelector('select.op');
    const outputElement = wrapper.querySelector('textarea.out');
    const statusElement = wrapper.querySelector('.statusLine');
    const removeButton = wrapper.querySelector('button.removeBtn');
    const copyOutputButton = wrapper.querySelector('button.copyOutBtn');

    if (typeof initialAString === 'string') {
      aElement.value = initialAString;
    }

    const onChange = function onChange() {
      app.recalcAll();
    };

    aElement.addEventListener('input', onChange);
    bElement.addEventListener('input', onChange);
    operatorElement.addEventListener('change', onChange);

    removeButton.addEventListener('click', function removeCurrentStep() {
      wrapper.remove();
      app.relabelSteps();
      app.recalcAll();
    });

    copyOutputButton.addEventListener('click', function copyResult() {
      const text = outputElement.value || '';

      if (!navigator.clipboard || !navigator.clipboard.writeText) {
        statusElement.className = 'statusLine err';
        statusElement.textContent = 'Fehler: Konnte nicht kopieren (Browser-/Berechtigungs-Problem).';
        return;
      }

      navigator.clipboard.writeText(text).then(function onCopied() {
        statusElement.className = 'statusLine ok';
        statusElement.textContent = 'OK: Ergebnis in die Zwischenablage kopiert.';
        window.setTimeout(function resetCopyStatus() {
          statusElement.className = 'statusLine muted';
        }, 1200);
      }).catch(function onCopyError() {
        statusElement.className = 'statusLine err';
        statusElement.textContent = 'Fehler: Konnte nicht kopieren (Browser-/Berechtigungs-Problem).';
      });
    });

    return wrapper;
  };
})();
