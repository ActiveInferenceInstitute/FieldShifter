(() => {
  const form = document.querySelector('.pair-finder');
  const matrix = document.getElementById('pair-matrix');
  if (!form || !matrix) return;

  const source = document.getElementById('source-field');
  const target = document.getElementById('target-field');
  const open = document.getElementById('open-pair');
  const status = document.getElementById('selection-status');
  const rows = Array.from(matrix.tBodies[0].rows);
  const columns = Array.from(matrix.tHead.rows[0].cells);
  const links = Array.from(matrix.querySelectorAll('td > a'));
  const panel = matrix.parentElement;
  let active = null;
  let tabStop = null;

  function cellAt(row, column) {
    return rows[row - 1]?.cells[column];
  }

  function setTabStop(link) {
    if (tabStop) tabStop.tabIndex = -1;
    if (link) link.tabIndex = 0;
    tabStop = link;
  }

  function revealCell(cell) {
    const clip = panel.getBoundingClientRect();
    const corner = columns[0].getBoundingClientRect();
    const bounds = cell.getBoundingClientRect();
    if (bounds.top < clip.top + corner.height) {
      panel.scrollTop += bounds.top - clip.top - corner.height;
    } else if (bounds.bottom > clip.bottom) {
      panel.scrollTop += bounds.bottom - clip.bottom;
    }
    if (bounds.left < clip.left + corner.width) {
      panel.scrollLeft += bounds.left - clip.left - corner.width;
    } else if (bounds.right > clip.right) {
      panel.scrollLeft += bounds.right - clip.right;
    }
  }

  function selectCell(cell, { reveal = false, focus = false } = {}) {
    if (active) {
      active.classList.remove('is-selected');
      active.parentElement.classList.remove('is-selected');
      columns[active.dataset.column].classList.remove('is-selected');
    }
    active = cell || null;
    open.disabled = !active?.querySelector('a');
    if (!active) {
      status.textContent = 'Choose a source row and a target column, or select a cell below. The diagonal contains one self-pair per field.';
      return;
    }

    const link = active.querySelector('a');
    active.classList.add('is-selected');
    active.parentElement.classList.add('is-selected');
    columns[active.dataset.column].classList.add('is-selected');
    source.value = active.dataset.row;
    target.value = active.dataset.column;
    const description = active.title || link.getAttribute('aria-label');
    const roles = source.value === target.value ? 'Self-pair (source → target)' : 'Source → target';
    status.textContent = `${roles}: ${description}`;
    if (link) setTabStop(link);
    if (reveal) revealCell(active);
    if (focus && link) link.focus();
  }

  function useFields() {
    const cell = source.value && target.value ? cellAt(+source.value, +target.value) : null;
    selectCell(cell, { reveal: true });
  }

  function adjacent(cell, key, jump) {
    const row = +cell.dataset.row;
    const column = +cell.dataset.column;
    if (jump && key === 'Home') return links[0]?.parentElement;
    if (jump && key === 'End') return links.at(-1)?.parentElement;
    if (key === 'Home') return rows[row - 1].querySelector('td > a')?.parentElement;
    if (key === 'End') return Array.from(rows[row - 1].querySelectorAll('td > a')).at(-1)?.parentElement;
    const directions = { ArrowLeft: [0, -1], ArrowRight: [0, 1], ArrowUp: [-1, 0], ArrowDown: [1, 0] };
    const [dx, dy] = directions[key];
    for (let offset = 1; offset < columns.length; offset += 1) {
      const candidate = cellAt(row + offset * dx, column + offset * dy);
      if (!candidate || !candidate.matches('td')) return null;
      if (candidate.querySelector('a')) return candidate;
    }
    return null;
  }

  selectCell(null);
  form.hidden = false;
  links.forEach(link => { link.tabIndex = -1; });
  setTabStop(links[0]);
  source.addEventListener('change', useFields);
  target.addEventListener('change', useFields);
  form.addEventListener('submit', event => {
    event.preventDefault();
    const link = active?.querySelector('a');
    if (link) window.location.assign(link.href);
  });
  matrix.addEventListener('focusin', event => {
    if (event.target.matches('td > a')) selectCell(event.target.parentElement);
  });
  matrix.addEventListener('keydown', event => {
    if (!event.target.matches('td > a')) return;
    if (!['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'Home', 'End'].includes(event.key)) return;
    event.preventDefault();
    const cell = adjacent(event.target.parentElement, event.key, event.ctrlKey || event.metaKey);
    if (cell) selectCell(cell, { focus: true });
  });

  function restorePair() {
    const key = window.location.hash.slice(1);
    if (/^p\d+-\d+$/.test(key)) selectCell(document.getElementById(key), { reveal: true });
  }

  window.addEventListener('hashchange', restorePair);
  restorePair();
})();
