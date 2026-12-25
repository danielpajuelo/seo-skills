function pages() {
  $('#tab').innerHTML = '<section class="card"><h2>Páginas del experimento</h2><div class="flex tools"><input type="search" aria-label="Buscar página" placeholder="Buscar página…" data-ui="search"><select aria-label="Grupo" data-ui="group"><option value="">Todos los grupos</option>' + t.series.map(s => '<option value="' + s.group + '">' + groups[s.group] + '</option>').join('') + '</select><select aria-label="Incidencia" data-ui="filter"><option value="">Todas las páginas</option>' + rules.map(r => t.issues[r] ? '<option ' + (r === filter ? 'selected' : '') + '>' + r + '</option>' : '').join('') + '</select><button class="link" data-ui="pages">Limpiar filtros</button></div><div class="tablewrap" id="list"></div></section>';
  list()
}

function list() {
  const rows = t.pages.map((p, i) => ({
    ...p,
    i
  })).filter(p => (!group || p.group === group) && (!filter || p.issues.includes(filter)) && p.page.toLowerCase().includes(term.trim().toLowerCase()));
  const cols = ['Página', 'Grupo', 'Pareja', 'Huecos', 'Rastreo', 'HTML'];
  $('#list').innerHTML = '<small>' + rows.length + ' de ' + t.pages.length + ' URL · Pulsa en la página para ver los cambios</small><table class="pages pad"><thead><tr>' + cols.map(c => '<th>' + c + '</th>').join('') + '</tr></thead><tbody>' + rows.slice(page * 15, page * 15 + 15).map(p => '<tr>' + ['<button class="link" data-ui="compare:' + p.i + '">' + esc(p.page) + ' ↗</button>', groups[p.group], esc(p.pair || '—'), p.missing, date(p.crawl), !p.changes.length ? 'No observado' : p.issues.some(r => rules[0] === r || rules[1] === r || r === rules[4]) ? 'Revisar' : 'Coincide'].map((a, j) => '<td data-label="' + cols[j] + '">' + a + '</td>').join('') + '</tr>').join('') + '</tbody></table><div class="row pad"><button class="btn" ' + (page ? '' : 'hidden') + ' data-ui="prev">← Anterior</button><button class="btn right" ' + (rows.length > (page + 1) * 15 ? '' : 'hidden') + ' data-ui="next">Siguiente →</button></div>'
}

function compare(i, k = 0) {
  const p = t.pages[i],
    c = p.changes[k],
    other = t.mode === 'paired' ? t.pages.findIndex(a => a !== p && a.pair === p.pair) : -1;
  $('#diff').innerHTML = '<p><b>' + esc(p.page) + '</b> · ' + groups[p.group] + '</p>' + (c ? '<div class="seg">' + p.changes.map(([a], j) => '<button class="' + (k === j ? 'active' : '') + '" data-ui="field:' + i + ':' + j + '">' + esc(a) + '</button>').join('') + '</div>' + ['Antes', 'Previsto', 'Observado'].map((a, j) => '<div class="version"><small>' + a + '</small><b class="' + (j === 2 && c[2] && c[3] ? (c[2] === c[3] ? 'good' : 'warning') : '') + '">' + esc(c[j + 1] || 'Sin dato') + '</b></div>').join('') : '<p>No hay capturas de HTML para esta página.</p>') + line('HTTP',esc(p.http||'—')) + line('Comprobación HTML',date(p.checked)) + line('Rastreo', date(p.crawl)) + line('Días ausentes', p.missing) + '<p>' + p.issues.join(' · ') + '</p>' + (other >= 0 ? '<button class="link" data-ui="compare:' + other + '">Ver la otra página de la pareja →</button>' : '');
  if (!dialog.open) dialog.showModal()
}
