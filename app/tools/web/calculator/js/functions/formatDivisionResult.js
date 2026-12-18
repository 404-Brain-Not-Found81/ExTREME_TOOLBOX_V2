(function () {
  'use strict';

  window.CALCULATOR.formatDivisionResult = function formatDivisionResult(quotient, remainder, divisor) {
    const toString = window.CALCULATOR.bigIntToString;

    return [
      'QUOTIENT: ' + toString(quotient),
      'REST:     ' + toString(remainder),
      '',
      'CHECK: q*b + r = ' + toString(quotient * divisor + remainder)
    ].join('\n');
  };
})();
