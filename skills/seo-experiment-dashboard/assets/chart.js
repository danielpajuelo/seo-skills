function chart() {
  const options = ['Clics', 'Impresiones', 'CTR', 'Cobertura'];
  const value = (c, i) => metric === 2 ? i ? 100 * c / i : null : metric ? i : c,
    unit = metric >= 2 ? ' %' : '';
  const series = t.series.map(s => {
    function slice(xs) {
      return value(sum(xs.map(v => v[0])), sum(xs.map(v => v[1])))
    }
    const after = s.points.slice(t.split),
      base = slice(s.points.slice(0, t.split)) / (metric === 2 ? 1 : t.split);
    if (metric === 3) return {
      label: groups[s.group],
      points: s.points.map(v => 100 * v[2] / s.count),
      base: 0,
      total: after.length ? 100 * sum(after.map(v => v[2])) / after.length / s.count : null
    };
    return {
      label: groups[s.group],
      points: s.points.map(([c, i]) => value(c, i)),
      base,
      total: after.some(a => a[0] != null) ? slice(after) : null
    }
  });
  const normal = !t.missing && series.every(s => s.base > 0);
  const index = relative && normal;
  $('#chart').innerHTML = '<div class="row charttop"><h2>Evolución diaria</h2><div class="seg">' + options.map((m, i) => !t.impressions && (i === 1 || i === 2) ? '' : '<button class="' + (i === metric ? 'active' : '') + '" data-ui="metric:' + i + '">' + m + '</button>').join('') + '</div></div><div class="legend">' + series.map((s, j) => '<div><small><i class="key ' + (j ? 'ctrl' : '') + '"></i>' + s.label + '</small><div class="num">' + num(s.total) + unit + '</div></div>').join('') + '</div><div class="row"><small>' + options[metric] + ' · ' + (metric === 3 ? 'URL con datos en el seguimiento' : t.missing ? 'Datos parciales' : 'Periodo de seguimiento') + '</small>' + (normal ? '<button class="link" data-ui="scale">' + (index ? 'Ver valores' : 'Ver índice') + ' ⇄</button>' : '') + '</div><div class="graph"><svg role="img" aria-label="Serie temporal diaria"></svg><div class="tip" hidden></div></div><div class="foot">' + (index ? '100 = referencia diaria previa de cada grupo. ' : 'Valores diarios. ') + (metric === 3 ? 'Porcentaje de páginas con fila cada día. ' : t.missing ? 'Puntos sueltos = días incompletos. Totales de filas recibidas, sin imputar huecos. ' : '') + 'La línea vertical marca el inicio del seguimiento. Las fechas entre despliegue e inicio se omiten.</div>';
  const svg = $('#chart svg'),
    w = svg.clientWidth,
    h = svg.clientHeight,
    l = 45,
    n = t.dates.length,
    x = i => l + (w - l - 12) * i / Math.max(1, n - 1);
  const ys = series.map(s => s.points.map(v => v === null ? null : index ? 100 * v / s.base : v)),
    max = Math.max(...ys.flat(), 1) * 1.05,
    y = v => h - 29 - v / max * (h - 48);
  let html = '';
  const label = (a, b, txt, anchor = 'middle') => '<text x="' + a + '" y="' + b + '" fill="#b6c1cb" font-size="11" text-anchor="' + anchor + '">' + txt + '</text>';
  for (let k = 0; k <= 4; k++) {
    let v = max * k / 4;
    html += '<path d="M' + l + ' ' + y(v) + 'H' + w + '" stroke="#424e5b" stroke-dasharray="3 4"/>' + label(l - 5, y(v) + 4, Intl.NumberFormat('es', {
      notation: 'compact',
      maximumFractionDigits: 1
    }).format(v), 'end')
  }
  const ticks = Math.min(n, w < 440 ? 3 : 6);
  for (let k = 0; k < ticks; k++) {
    const i = Math.round((n - 1) * k / Math.max(1, ticks - 1));
    html += label(x(i), h - 6, date(t.dates[i]).slice(0, 5), k === ticks - 1 ? 'end' : 'middle')
  }
  if (t.days) html += '<path d="M' + x(t.split - .5) + ' 10V' + (h - 29) + '" stroke="#688097" stroke-dasharray="5 4"/>';
  ys.forEach((raw, j) => {
    const s = raw.map((v, i) => metric === 3 || t.series[j].points[i][2] === t.series[j].count ? v : null);
    let color = j ? '#adb3ff' : '#20dfdc';
    html += '<path fill="none" stroke="' + color + '" stroke-width="2" ' + (j ? 'stroke-dasharray="5 3"' : '') + ' d="' + s.map((v, i) => v === null ? '' : (i && s[i - 1] != null ? 'L' : 'M') + x(i) + ',' + y(v)).join(' ') + '"/>';
    raw.forEach((v, i) => {
      if (v != null && (s[i] == null || s[i - 1] == null && s[i + 1] == null)) html += '<circle fill="' + color + '" cx="' + x(i) + '" cy="' + y(v) + '" r="3"/>'
    })
  });
  svg.innerHTML = html;
  const tip = $('.tip');
  svg.onpointermove = e => {
    const i = Math.max(0, Math.min(n - 1, Math.round((e.clientX - svg.getBoundingClientRect().left - l) * (n - 1) / (w - l - 12))));
    tip.style.left = Math.max(0, Math.min(w - 180, x(i) - 60)) + 'px';
    tip.hidden = false;
    tip.innerHTML = '<b>' + date(t.dates[i]) + '</b>' + series.map((s, j) => '<br>' + s.label + ' · ' + num(ys[j][i]) + (index ? ' índice' : unit) + '<br>' + t.series[j].points[i][2] + '/' + t.series[j].count + ' URL').join('')
  };
  svg.onpointerleave = () => tip.hidden = true
}
