'use strict';

window.TABLEVIEWER = {
  rows: [],
  headers: [],
  hiddenCols: new Set(),
  delimInfo: { name: '-', sample: '' },
  currentPage: 1,
  perPage: 100,
  pages: 0,
  originalHeaderRow: null,
  elements: {}
};
