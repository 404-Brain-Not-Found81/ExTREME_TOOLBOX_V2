'use strict';

function splitCSV(line, delimiterChar) {
  if (!line.includes('"')) return line.split(delimiterChar).map(cell => cell.trim());
  const output = [];
  let current = '';
  let inQuotes = false;

  for (let index = 0; index < line.length; index += 1) {
    const character = line[index];

    if (character === '"') {
      if (inQuotes && line[index + 1] === '"') {
        current += '"';
        index += 1;
      } else {
        inQuotes = !inQuotes;
      }
      continue;
    }

    if (!inQuotes && character === delimiterChar) {
      output.push(current.trim());
      current = '';
      continue;
    }

    current += character;
  }

  output.push(current.trim());
  return output;
}
