document.addEventListener('click', e => {
  const b = e.target.closest('button[data-ui]');
  if (!b) return;
  const [action,i,j] = b.dataset.ui.split(':');
  switch(action) {
    case 'reset': return home();
    case 'close': return dialog.close();
    case 'home': return home(+i);
    case 'open': return openTest(+i);
    case 'back': return home(scope);
    case 'tab': return go(+i);
    case 'first': return go(1,fired(t)[0]);
    case 'pages': return go(1);
    case 'issue': return go(1,rules[i]);
    case 'design': return go(3);
    case 'activity': return go(2);
    case 'metric': metric = +i; return chart();
    case 'scale': relative = !relative; return chart();
    case 'compare': return compare(+i);
    case 'field': return compare(+i,+j);
    case 'prev': page--; return list();
    case 'next': page++; return list();
  }
});
document.addEventListener('input', ({target:b}) => {
  if (b.dataset.ui === 'search') { term = b.value; page = 0; list() }
});
document.addEventListener('change', ({target:b}) => {
  if (!b.dataset.ui) return;
  const [action,i] = b.dataset.ui.split(':');
  if (action === 'group' || action === 'filter') {
    if (action === 'group') group = b.value;
    else filter = b.value;
    page = 0;
    return list()
  }
  const rule = settings[idx][i];
  if (action === 'toggle') rule.on = b.checked;
  if (action === 'threshold') {
    if (b.value && b.checkValidity()) rule.n = +b.value;
    else b.value = rule.n;
  }
  signals()
});
window.addEventListener('resize', () => {
  if ($('#chart')) chart()
});
if (tests.every(x => x.synthetic)) $('#source').textContent = 'Demo · Datos ficticios';
home()
