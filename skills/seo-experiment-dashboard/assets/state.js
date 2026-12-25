'use strict';
const tests = JSON.parse(document.getElementById('experiments').textContent),
  $ = s => document.querySelector(s),
  view = $('#view'),
  dialog = $('#dialog');
const esc = x => String(x ?? '—').replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;').replaceAll("'", '&#39;');
const num = n => n == null ? '—' : n.toLocaleString('es-ES', {
    maximumFractionDigits: 2
  }),
  pct = n => n == null ? '—' : (n > 0 ? '+' : '') + num(n) + ' %';
const date = s => s ? s.slice(8) + '/' + s.slice(5, 7) + '/' + s.slice(0, 4) : '—';
const groups = {
    observed: 'Observación',
    control: 'Control',
    treatment: 'Tratamiento'
  },
  modes = {
    draft: 'Plan sin activar',
    history: 'Histórico',
    pilot: 'Sin control',
    groups: 'Dos grupos',
    paired: 'Por parejas'
  };
const stat = (label, value, info = '', style = '') => '<div class="card stat ' + style + '"><span class="label">' + label + '</span><strong>' + value + '</strong><small class="block">' + info + '</small></div>';
const line = (a, b) => '<div class="line"><span>' + a + '</span><b>' + b + '</b></div>';
const sum = a => a.reduce((x, y) => x + y, 0),
  coverage = t => t.expected ? 100 * (1 - t.missing / t.expected) : null;
const interval = t => t.result ? (t.result.lower > 0 ? 'Mejora detectada' : t.result.upper < 0 ? 'Caída detectada' : 'Sin conclusión') : 'Sin inferencia';
let t, idx, tab, metric = 0,
  relative = true,
  filter = '',
  term = '',
  group = '',
  page = 0,
  scope = 0;
const rules = ['Control alterado', 'Cambio inesperado', 'Rastreo pendiente', 'Faltan datos', 'Sin verificar', 'Error HTTP'];
const settings = tests.map(x => rules.map((r, i) => ({
  on: true,
  n: x.thresholds?.[r] || 1
})));

function fired(x) {
  return rules.filter((r, i) => settings[tests.indexOf(x)][i].on && (x.issues?.[r] || 0) >= settings[tests.indexOf(x)][i].n)
}
