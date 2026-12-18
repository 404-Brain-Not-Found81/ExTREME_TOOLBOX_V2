'use strict';

function parseContent(text) {
  const app = window.TABLEVIEWER;
  const content = normalizeNewlines(text);
  const detected = detectDelimiterAndSplit(content, true);
  const candidate = detected.candidate;
  const split = detected.split;

  app.delimInfo = { name: candidate.name, sample: candidate.raw };

  // Keep only the final parsed rows, not parallel arrays of raw lines and matrix copies.
  const matrix = [];
  for (let start = 0; start < content.length;) {
    const end = content.indexOf('\n', start);
    const line = content.slice(start, end === -1 ? content.length : end);
    if (line.trim().length) matrix.push(split(line));
    if (end === -1) break;
    start = end + 1;
  }

  if (!matrix.length) {
    app.headers = [];
    app.rows = [];
    app.originalHeaderRow = null;
    return;
  }

  const isTextOnlyRow = (row) => row.every((cell) => Number.isNaN(parseFloat(cell)) && !/^\d{4}-\d{2}-\d{2}/.test(cell));
  let headerRows = [];

  for (let index = 0; index < Math.min(3, matrix.length); index += 1) {
    if (index === 0 || (isTextOnlyRow(matrix[index]) && matrix[index].length === matrix[0].length)) {
      headerRows.push(matrix[index]);
    } else {
      break;
    }
  }

  if (!headerRows.length) headerRows.push(matrix[0]);

  const width = headerRows[0].length;
  headerRows = headerRows.map((row) => {
    if (row.length < width) return row.concat(Array(width - row.length).fill(''));
    if (row.length > width) return row.slice(0, width);
    return row;
  });

  app.headers = Array.from({ length: width }, (_, columnIndex) => {
    return headerRows.map((row) => row[columnIndex] || '').join(' / ').trim() || `Spalte ${columnIndex + 1}`;
  });

  app.originalHeaderRow = headerRows[headerRows.length - 1].join('||');

  // Compact in place, preserving the original repeated-header comparison before padding.
  let write = 0;
  for (let read = headerRows.length; read < matrix.length; read++) {
    const row = matrix[read];
    if (row.join('||') === app.originalHeaderRow) continue;
    if (row.length > width) row.length = width;
    while (row.length < width) row.push('');
    matrix[write++] = row;
  }
  matrix.length = write;
  app.rows = matrix;
}
