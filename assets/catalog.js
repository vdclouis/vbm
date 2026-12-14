// Category filters (generated catalogue). Within a group: OR; across groups: AND.
document.addEventListener('DOMContentLoaded', function () {
  var bar = document.querySelector('.cat-filter');
  if (!bar) return;
  var cards = Array.prototype.slice.call(document.querySelectorAll('.prod-card[data-f], .prod-grid .prod-card'));
  var count = bar.querySelector('.f-count');
  var reset = bar.querySelector('.f-reset');
  var word = bar.getAttribute('data-label-items') || '';

  function apply() {
    var active = {};
    bar.querySelectorAll('.f-opt[aria-pressed="true"]').forEach(function (b) {
      var v = b.getAttribute('data-v'), f = v.split(':')[0];
      (active[f] = active[f] || []).push(v);
    });
    var groups = Object.keys(active), shown = 0;
    cards.forEach(function (c) {
      var vals = (c.getAttribute('data-f') || '').split(' ');
      var ok = groups.every(function (f) {
        return active[f].some(function (v) { return vals.indexOf(v) !== -1; });
      });
      c.hidden = !ok;
      if (ok) shown++;
    });
    document.querySelectorAll('.cat-block').forEach(function (b) {
      b.hidden = !b.querySelector('.prod-card:not([hidden])');
    });
    count.textContent = shown + ' ' + word;
    reset.hidden = groups.length === 0;
  }

  // deep link: #f=conn:si217,cable:yes pre-selects filters (used by the guides)
  var m = /[#&]f=([^&]+)/.exec(location.hash);
  if (m) {
    decodeURIComponent(m[1]).split(',').forEach(function (v) {
      var b = bar.querySelector('.f-opt[data-v="' + v + '"]');
      if (b) b.setAttribute('aria-pressed', 'true');
    });
    apply();
  }

  bar.addEventListener('click', function (ev) {
    var b = ev.target.closest('.f-opt');
    if (b) {
      b.setAttribute('aria-pressed', b.getAttribute('aria-pressed') === 'true' ? 'false' : 'true');
      apply();
    } else if (ev.target.closest('.f-reset')) {
      bar.querySelectorAll('.f-opt').forEach(function (o) { o.setAttribute('aria-pressed', 'false'); });
      apply();
    }
  });
});

// Catalogue search (hub page). Index is inlined as JSON: [code, name, category, url, thumb, extra text].
document.addEventListener('DOMContentLoaded', function () {
  var data = document.getElementById('cat-index');
  var input = document.getElementById('cat-q');
  if (!data || !input) return;
  var rows = JSON.parse(data.textContent);
  var resSec = document.getElementById('zoekresultaten');
  var grid = document.getElementById('cat-q-results');
  var count = document.getElementById('cat-q-count');
  var none = document.getElementById('cat-q-none');
  var cats = document.getElementById('categorieen');
  var countTpl = data.getAttribute('data-count');

  // synonyms, applied to both the index and the query
  var SYN = [
    [/\bspoel(?:adaptors?|adapters?|koppelingen|koppeling)\b|\breinigingsadapters?\b/g, 'spoelkoppeling'],
    [/\b(?:rinse|cleaning) (?:adaptors?|adapters?|couplings?|connectors?)\b/g, 'cleaning connector'],
    [/\b(?:adaptateurs?|raccords?) de (?:rincage|nettoyage)\b/g, 'raccord de rincage'],
    [/\badaptors?\b/g, 'adapter'],
    [/\bo-?rings?\b/g, 'o-ring'],
    [/\bo-?ringen\b/g, 'o-ring']
  ];
  function norm(s) {
    s = (s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '')
      .replace(/(\d),(\d)/g, '$1.$2').replace(/[″“”]/g, '"');
    SYN.forEach(function (p) { s = s.replace(p[0], p[1]); });
    return s;
  }
  function squash(s) { return s.replace(/[\s\-\/.]/g, ''); }
  var idx = rows.map(function (r) {
    var hay = norm(r[0] + ' ' + r[1] + ' ' + r[2] + ' ' + r[5]);
    return { r: r, hay: hay, flat: squash(hay), code: squash(norm(r[0])) };
  });
  function esc(s) { return s.replace(/[&<>"]/g, function (c) { return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]; }); }

  function run() {
    var q = norm(input.value.trim());
    if (q.length < 2) { resSec.hidden = true; cats.hidden = false; return; }
    var toks = q.split(/\s+/);
    var hits = [];
    idx.forEach(function (it) {
      var score = 0;
      var ok = toks.every(function (t) {
        var ft = squash(t);
        if (it.code.indexOf(ft) === 0) { score += 100; return true; }
        if (it.code.indexOf(ft) !== -1) { score += 60; return true; }
        if (norm(it.r[1]).indexOf(t) !== -1) { score += 20; return true; }
        if (it.hay.indexOf(t) !== -1) { score += 5; return true; }
        if (ft.length > 2 && it.flat.indexOf(ft) !== -1) { score += 2; return true; }
        return false;
      });
      if (ok) hits.push({ it: it, s: score + (it.r[4] ? 1 : 0) });
    });
    hits.sort(function (a, b) { return b.s - a.s; });
    grid.innerHTML = hits.slice(0, 60).map(function (h) {
      var r = h.it.r;
      var img = r[4] ? '<img src="' + r[4] + '" alt="' + esc(r[1]) + '" width="320" height="320" loading="lazy">'
                     : '<div class="prod-noimg"><span>' + esc(r[0]) + '</span></div>';
      return '<a class="prod-card" href="' + r[3] + '"><div class="prod-card-img">' + img + '</div>' +
             '<span class="prod-code">' + esc(r[0]) + ' · ' + esc(r[2]) + '</span><h3>' + esc(r[1]) + '</h3></a>';
    }).join('');
    count.textContent = countTpl.replace('{n}', hits.length);
    none.hidden = hits.length > 0;
    resSec.hidden = false; cats.hidden = true;
  }

  var t;
  input.addEventListener('input', function () {
    clearTimeout(t); t = setTimeout(function () {
      run();
      var u = new URL(location.href);
      if (input.value.trim()) u.searchParams.set('q', input.value.trim()); else u.searchParams.delete('q');
      history.replaceState(null, '', u);
    }, 120);
  });
  var q0 = new URLSearchParams(location.search).get('q');
  if (q0) { input.value = q0; run(); }
});
