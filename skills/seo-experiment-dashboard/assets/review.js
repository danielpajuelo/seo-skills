function events(n) {
  const log = [...t.events];
  if (t.mode !== 'history' && t.launch <= t.asof) log.push([t.launch, 'Despliegue registrado']);
  log.push([t.final, 'Último día definitivo de la fuente']);
  if (t.phase === 'Cerrado') log.push([t.end, 'Fin del periodo de seguimiento']);
  return '<div class="events">' + log.sort((a, b) => b[0].localeCompare(a[0])).slice(0, n).map(e => '<div class="event"><small>' + date(e[0]) + '</small><span class="dot"></span><b>' + esc(e[1]) + '</b></div>').join('') + '</div>'
}

function activity() {
  $('#tab').innerHTML = '<section class="card"><h2>Actividad del experimento</h2>' + events(1000) + '</section>'
}

function design() {
  $('#tab').innerHTML = '<section class="card"><h2>Diseño y límites</h2>' + line('Método', esc(t.method)) + line('Referencia desde', date(t.first)) + line(t.mode === 'history' ? 'Corte descriptivo' : 'Despliegue', date(t.launch)) + line('Inicio de medición', date(t.start)) + line('Fin previsto', date(t.end)) + t.series.map(s => line(groups[s.group], s.count + ' URL')).join('') + '<div class="next"><b>Lectura de los resultados</b>' + t.blockers.map(b => '<p>' + esc(b) + '</p>').join('') + '<p>Los filtros solo cambian la vista. Los días ausentes no se imputan y las páginas conservan su grupo original.</p></div></section>'
}

function damage() {
  return t.mode === 'history' ? '' : '<p class="note"><b>Daño · Revisión manual ' + (t.harm_checked ? 'registrada al cierre' : 'pendiente') + '</b><br>' + esc(t.harm || 'Sin regla definida') + '. El panel no evalúa esta regla automáticamente.</p>'
}

function alerts() {
  $('#tab').innerHTML = '<section class="card"><h2>Alertas de seguimiento</h2>' + damage() + '<p class="text">Umbrales por número de páginas afectadas. Los ajustes de esta vista duran hasta que recargues el informe. Para el próximo informe guarda los umbrales en la ficha.</p><div id="signals" class="next wide"></div>' + rules.map((r, i) => '<div class="watch row"><label class="flex"><input type="checkbox" class="toggle" ' + (settings[idx][i].on ? 'checked' : '') + ' data-ui="toggle:' + i + '">' + r + '</label><label>Desde <input aria-label="' + r + '" type="number" min="1" max="50000" style="width:88px" value="' + settings[idx][i].n + '" data-ui="threshold:' + i + '"> URL</label></div>').join('') + '<div class="foot">Las alertas se calculan al generar el informe con los datos aportados. No se envían notificaciones ni se ejecutan cambios. Un control sin observaciones no acredita que el HTML sea correcto.</div></section>';
  signals()
}

function signals() {
  const a = fired(t);
  $('#signals').innerHTML = '<b>' + a.length + ' avisos de páginas</b>' + a.map(r => '<p><button class="link" data-ui="issue:' + rules.indexOf(r) + '">' + r + ' · ' + t.issues[r] + ' URL →</button></p>').join('')
}
