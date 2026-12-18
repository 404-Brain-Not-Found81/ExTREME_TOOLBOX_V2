'use strict';

function detectDelimiterAndSplit(sampleText, alreadyNormalized = false) {
  const candidates = [
    { name: 'Komma', type: 'csv', delimiter: ',', re: null, raw: ',' },
    { name: 'Semikolon', type: 'csv', delimiter: ';', re: null, raw: ';' },
    { name: 'Pipe', type: 'plain', delimiter: null, re: /\|/, raw: '|' },
    { name: 'Tab', type: 'plain', delimiter: null, re: /\t/, raw: '\\t' },
    { name: 'Mehrere Leerzeichen', type: 'plain', delimiter: null, re: /\s{2,}/, raw: '<2+ Leer>' },
    { name: 'Ein Leerzeichen', type: 'plain', delimiter: null, re: /[ ]+/, raw: '<Leer>' }
  ];

  // Only the first 50 non-empty lines are used for delimiter scoring.
  // Stop scanning as soon as the sample is complete, without allocating the whole file's line array.
  const normalized = alreadyNormalized ? sampleText : normalizeNewlines(sampleText);
  const lines = [];
  for (let start = 0; start < normalized.length && lines.length < 50;) {
    const end = normalized.indexOf('\n', start);
    const line = normalized.slice(start, end === -1 ? normalized.length : end);
    if (line.trim().length > 0) lines.push(line);
    if (end === -1) break;
    start = end + 1;
  }

  function splitLine(line, candidate) {
    if (candidate.type === 'csv') {
      return splitCSV(line, candidate.delimiter);
    }
    return line.split(candidate.re).map((cell) => cell.trim());
  }

  function scoreCandidate(candidate) {
    if (!lines.length) return -1000;

    const counts = lines.map((line) => splitLine(line, candidate).length);
    const frequencies = {};

    counts.forEach((count) => {
      frequencies[count] = (frequencies[count] || 0) + 1;
    });

    let mode = 0;
    let modeCount = 0;

    Object.entries(frequencies).forEach(([key, value]) => {
      const parsedKey = parseInt(key, 10);
      if (value > modeCount || (value === modeCount && parsedKey > mode)) {
        mode = parsedKey;
        modeCount = value;
      }
    });

    const average = counts.reduce((sum, count) => sum + count, 0) / counts.length;
    const penalty = mode === 1 ? -1000 : 0;
    return modeCount * 5 + average + penalty;
  }

  let best = candidates[0];
  let bestScore = -Infinity;

  candidates.forEach((candidate) => {
    const score = scoreCandidate(candidate);
    if (score > bestScore) {
      best = candidate;
      bestScore = score;
    }
  });

  return {
    candidate: best,
    split(line) {
      return splitLine(line, best);
    }
  };
}
