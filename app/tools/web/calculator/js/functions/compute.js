(function () {
  'use strict';

  window.CALCULATOR.compute = function compute(operator, leftValue, rightValue) {
    const toString = window.CALCULATOR.bigIntToString;

    switch (operator) {
      case 'add':
        return { kind: 'plain', text: toString(leftValue + rightValue) };
      case 'sub':
        return { kind: 'plain', text: toString(leftValue - rightValue) };
      case 'mul':
        return { kind: 'plain', text: toString(leftValue * rightValue) };
      case 'div': {
        if (rightValue === 0n) {
          throw new Error('Division durch 0 ist nicht erlaubt.');
        }

        const quotient = leftValue / rightValue;
        const remainder = leftValue % rightValue;

        return {
          kind: 'div',
          text: window.CALCULATOR.formatDivisionResult(quotient, remainder, rightValue),
          nextA: quotient
        };
      }
      default:
        throw new Error('Unbekannte Rechnungsart.');
    }
  };
})();
