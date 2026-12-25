function spark(x) {
  if (!x.series) return '<svg></svg>';
  const paths = x.series.map((s, j) => {
    const data = s.points.map(v => v[2] === s.count ? v[0] : null),
      max = Math.max(...data, 1);
    return '<path fill="none" stroke="' + (j ? '#adb3ff' : '#20dfdc') + '" stroke-width="1.7" d="' + data.map((n, i) => n == null ? '' : (i && data[i - 1] != null ? 'L' : 'M') + (i * 145 / Math.max(1, data.length - 1)) + ',' + (40 - 36 * n / max)).join(' ') + '"/>'
  });
  return '<svg viewBox="0 0 148 44" aria-hidden="true">' + paths.join('') + '</svg>'
}

function home(s = 0) {
  scope = s;
  t = null;
  const sets = [tests, tests.filter(x => ['En curso', 'Esperando datos', 'Pendiente'].includes(x.phase)), tests.filter(x => x.phase === 'Cerrado'), tests.filter(x => x.phase === 'Histórico'), tests.filter(x => x.phase === 'Borrador')];
  const n = tests.filter(x => fired(x).length).length;
  view.innerHTML = '<section id="home"><div class="label">Panel de seguimiento</div><h1>Mis experimentos</h1><p class="sub">Cortes independientes · Datos definitivos hasta la fecha indicada en cada ficha</p><div class="overview">' + stat('En curso', sets[1].length, 'Incluye pendientes') + stat('Cerrados', sets[2].length, 'Con fecha de cierre') + stat('Con avisos', n, 'Requieren revisión', n ? 'hero' : '') + '</div><div class="flex tools">' + ['Todos', 'En curso', 'Cerrados', 'Históricos', 'Borradores'].map((a, i) => !sets[i].length ? '' : '<button class="tag ' + (s === i ? 'active' : '') + '" data-ui="home:' + i + '">' + a + ' · ' + sets[i].length + '</button>').join('') + '</div><section class="card"><h2>Experimentos y seguimientos</h2>' + sets[s].map(x => '<button class="product" data-ui="open:' + tests.indexOf(x) + '"><span>' + (x.synthetic ? 'Demo · ' : '') + esc(x.name) + '<small>' + modes[x.mode] + (x.pages ? ' · ' + num(x.pages.length) + ' URL' : '') + '</small></span>' + spark(x) + '<span><span class="pill neutral">' + x.phase + '</span><small>' + (x.end ? date(x.start) + ' – ' + date(x.end) : 'Por completar') + '</small></span><span>' + (fired(x).length ? '<span class="pill amber">' + fired(x).length + ' avisos</span>' : x.result ? pct(x.result.pct) : '—') + '<small>' + interval(x) + '</small></span><span class="arrow">→</span></button>').join('') + '<div class="foot">Las líneas muestran la tendencia de clics en días completos de cada grupo a escala propia. Abre una ficha para comparar valores.</div></section></section>';
  scrollTo(0, 0)
}

function openTest(i) {
  idx = i;
  t = tests[i];
  metric = t.missing ? 3 : 0;
  relative = !t.missing;
  go(0)
}

function go(n, f = '') {
  tab = n;
  filter = f;
  group = term = '';
  page = 0;
  const back = '<button class="back" data-ui="back">← Todos los experimentos</button>';
  if (t.mode === 'draft') {
    view.innerHTML = back + '<div class="card wide"><span class="pill neutral">Borrador</span><h1>' + (t.synthetic ? 'Demo · ' : '') + esc(t.name) + '</h1><p>El plan no autoriza la puesta en marcha.</p>' + line('Método', esc(t.method)) + line('Duración', esc(t.duration) + ' días') + line('Objetivo', pct(t.target)) + '<h2 class="pad">Pendiente de confirmar</h2><p class="text">' + esc(t.pending.join(' · ')) + '</p></div>';
    return
  }
  view.innerHTML = back + '<div class="row intro stack"><div><div class="flex"><span class="label">' + modes[t.mode] + '</span><span class="pill neutral">' + t.phase + '</span></div><h1>' + (t.synthetic ? 'Demo · ' : '') + esc(t.name) + '</h1><p class="sub">' + num(t.pages.length) + ' URL · ' + date(t.start) + ' – ' + date(t.end) + (t.target ? ' · Objetivo ' + pct(t.target) : '') + '</p></div><div class="progress"><div class="row"><b>' + t.elapsed + ' de ' + t.total + ' días</b><small>' + date(t.asof) + '</small></div><div class="track"><div style="width:' + 100 * t.elapsed / t.total + '%"></div></div><small>' + t.days + ' días medidos · Datos hasta el ' + date(t.final) + '</small></div></div><nav>' + ['Resumen', 'Páginas', 'Actividad', 'Diseño', 'Alertas'].map((a, i) => '<button class="' + (n === i ? 'active' : '') + '" data-ui="tab:' + i + '">' + a + '</button>').join('') + '</nav><div id="tab"></div>';
  [summary, pages, activity, design, alerts][n]();
  scrollTo(0, 0)
}
