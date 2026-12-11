// Report "Der perfekte Keks": liest DATEN aus <jahr>/daten.js und zeichnet alle Elemente mit data-draw.
// Alle Zahlen und Texte berechnet auswertung.py; hier wird nur gezeichnet.
const RANG = DATEN.art === 'rang'; // rang: Plätze 1 bis n, 1 ist am besten. note: Punkte 1 bis 10, 10 ist am besten.
const WERTE = d3.range(1, DATEN.hoechstwert + 1);
const RANGLISTE = DATEN.rangliste;
const wertText = (w) => (RANG ? `Platz ${w}` : `${w} ${w === 1 ? 'Punkt' : 'Punkte'}`);
const WERT_WORT = RANG ? 'Platz' : 'Punkte';
const abstandZumZufall = (p) => Math.abs(p.r - DATEN.zufall_r);
// Beim Öffnen: das Paar, das am weitesten vom Zufallswert entfernt liegt.
let gewaehlt = [...DATEN.paare].sort((a, b) => abstandZumZufall(b) - abstandZumZufall(a))[0].paar;

const zahl = (v, dez = 0) => (+v).toFixed(dez).replace('.', ',').replace('-', '−');
const FARBEN = ['var(--reihe-1)', 'var(--reihe-2)'];

// ---------- Hilfen für die Zeichnungen ----------

const zeichnungen = [];
function zeichnung(name, fn) { zeichnungen.push({ name, fn }); }
function zeichne(name) {
  for (const z of zeichnungen) {
    if (name && z.name !== name) continue;
    if (z.name === 'text') z.fn();
    else document.querySelectorAll(`[data-draw="${z.name}"]`).forEach((el) => z.fn(el));
  }
}

function hinweis(el) {
  const t = document.createElement('div');
  t.className = 'kx-tip';
  t.hidden = true;
  el.appendChild(t);
  return {
    zeige(text, x, y) {
      t.textContent = text;
      t.hidden = false;
      const w = t.offsetWidth;
      t.style.left = Math.max(0, Math.min(x - w / 2, el.clientWidth - w)) + 'px';
      t.style.top = y + 14 + 'px';
    },
    weg() { t.hidden = true; },
  };
}

function zeiger(ev, el) {
  const r = el.getBoundingClientRect();
  return [ev.clientX - r.left, ev.clientY - r.top];
}

function aufzaehlung(namen) {
  if (namen.length < 2) return namen.join('');
  return `${namen.slice(0, -1).join(', ')} und ${namen[namen.length - 1]}`;
}

// ---------- Texte ----------

// Texte aus auswertung.py. Sie enthalten nur dort erzeugtes HTML; Keksnamen sind bereits maskiert.
zeichnung('text', () => {
  document.querySelectorAll('[data-text]').forEach((el) => {
    el.innerHTML = DATEN.texte[el.dataset.text];
    el.hidden = !el.innerHTML; // leere Texte, z. B. ein Jahrgang ohne Hinweis, nehmen keinen Platz ein
  });
  document.querySelectorAll('[data-nur]').forEach((el) => {
    el.hidden = !DATEN.karte.some((k) => k.gruppe === el.dataset.nur);
  });
});

zeichnung('achse', (el) => {
  const [achse, seite] = el.dataset.seite.split('-');
  const pfeil = { 'x-plus': ['', ' →'], 'x-minus': ['← ', ''], 'y-plus': ['↑ ', ''], 'y-minus': ['↓ ', ''] }[el.dataset.seite];
  el.textContent = `${pfeil[0]}mag ${aufzaehlung(DATEN.achsen[achse][seite])}${pfeil[1]}`;
});

// ---------- Punkte je Keks ----------

zeichnung('balken', (el) => {
  el.replaceChildren();
  const W = el.clientWidth;
  const rh = 30;
  const svg = d3.select(el).append('svg').attr('width', W).attr('height', RANGLISTE.length * rh)
    .attr('role', 'img').attr('aria-label', 'Punkte je Keks als Balken, absteigend sortiert');
  const tip = hinweis(el);
  const lab = svg.append('g').selectAll('text').data(RANGLISTE).join('text')
    .attr('x', 0).attr('y', (d, i) => i * rh + rh / 2).attr('dy', '.35em').text((d) => d.name);
  const lw = Math.min(W * 0.5, d3.max(lab.nodes(), (n) => n.getComputedTextLength()) + 12);
  const x = d3.scaleLinear([0, RANG ? d3.max(RANGLISTE, (d) => d.punkte) : DATEN.hoechstwert], [0, Math.max(40, W - lw - 36)]);
  svg.append('g').selectAll('rect').data(RANGLISTE).join('rect')
    .attr('x', lw).attr('y', (d, i) => i * rh + 7).attr('height', rh - 14).attr('rx', 4)
    .attr('width', (d) => x(d.punkte)).style('fill', FARBEN[0])
    .on('pointermove', (ev, d) => {
      const [px, py] = zeiger(ev, el);
      tip.zeige(d.tipp, px, py);
    })
    .on('pointerleave', () => tip.weg());
  svg.append('g').selectAll('text').data(RANGLISTE).join('text')
    .attr('x', (d) => lw + x(d.punkte) + 6).attr('y', (d, i) => i * rh + rh / 2).attr('dy', '.35em')
    .text((d) => d.punkte_text);
});

// ---------- Jede einzelne Stimme ----------

zeichnung('streifen', (el) => {
  el.replaceChildren();
  const W = el.clientWidth;
  const schmal = W < 600;
  const svg = d3.select(el).append('svg').attr('role', 'img')
    .attr('aria-label', `Alle Stimmen je Keks nach ${WERT_WORT} 1 bis ${DATEN.hoechstwert}, mit Mittelwert und Streuung`);
  const tip = hinweis(el);
  const kopf = 24;
  // Stimmen mit gleichem Wert stehen in Dreierreihen übereinander; die vollste Stelle bestimmt die Zeilenhöhe.
  const meiste = d3.max(d3.rollups(DATEN.stimmen, (v) => v.length, (s) => `${s.keks}-${s.wert}`), (d) => d[1]);
  const stapel = Math.ceil(meiste / 3) * 11 + 18;
  const rh = Math.max(schmal ? 58 : 40, stapel + (schmal ? 18 : 0));
  const lab = svg.append('g').selectAll('text').data(RANGLISTE).join('text').text((d) => d.name);
  const links = schmal ? 0 : d3.max(lab.nodes(), (n) => n.getComputedTextLength()) + 12;
  const rechts = 40;
  const band = (W - links - rechts) / WERTE.length;
  const mitte = (i) => kopf + i * rh + (schmal ? 18 + (rh - 18) / 2 : rh / 2);
  lab.attr('x', 0).attr('y', (d, i) => (schmal ? kopf + i * rh + 14 : mitte(i))).attr('dy', schmal ? 0 : '.35em');
  svg.attr('width', W).attr('height', kopf + RANGLISTE.length * rh);
  svg.append('g').selectAll('text').data(WERTE).join('text').attr('class', 'kx-dim')
    .attr('x', (p) => links + (p - 0.5) * band).attr('y', 12).attr('text-anchor', 'middle')
    .text((p) => (p === 1 && !schmal ? wertText(1) : p));
  svg.append('text').attr('class', 'kx-dim').attr('x', W).attr('y', 12).attr('text-anchor', 'end').text('±');
  svg.append('g').selectAll('line').data(RANGLISTE).join('line')
    .attr('x1', links).attr('x2', links + WERTE.length * band).attr('y1', (d, i) => mitte(i)).attr('y2', (d, i) => mitte(i))
    .style('stroke', 'var(--raster)');
  svg.append('g').selectAll('line').data(RANGLISTE).join('line')
    .attr('x1', (d) => links + (d.mittel - 0.5) * band).attr('x2', (d) => links + (d.mittel - 0.5) * band)
    .attr('y1', (d, i) => mitte(i) - stapel / 2 + 2).attr('y2', (d, i) => mitte(i) + stapel / 2 - 2)
    .style('stroke', 'var(--text)').style('stroke-width', 2);
  svg.append('g').selectAll('text').data(RANGLISTE).join('text')
    .attr('x', W).attr('y', (d, i) => mitte(i)).attr('dy', '.35em').attr('text-anchor', 'end')
    .text((d) => zahl(d.streuung, 1));
  const punkte = [];
  RANGLISTE.forEach((r, i) => {
    for (const p of WERTE) {
      const hier = DATEN.stimmen.filter((s) => s.keks === r.keks && s.wert === p);
      const spalten = Math.min(3, hier.length);
      const zeilen = Math.ceil(hier.length / 3);
      hier.forEach((s, j) => {
        punkte.push({
          s, r,
          cx: links + (p - 0.5) * band + ((j % 3) - (spalten - 1) / 2) * 11,
          cy: mitte(i) + (Math.floor(j / 3) - (zeilen - 1) / 2) * 11,
        });
      });
    }
  });
  const kreise = svg.append('g').selectAll('circle').data(punkte).join('circle')
    .attr('cx', (d) => d.cx).attr('cy', (d) => d.cy).attr('r', 4.5)
    .style('fill', FARBEN[0]).style('stroke', 'var(--karte)').style('stroke-width', 1);
  kreise
    .on('pointerenter', (ev, d) => {
      kreise.style('opacity', (o) => (o.s.bogen === d.s.bogen ? 1 : 0.15));
      tip.zeige(`Bogen ${d.s.bogen}\n${wertText(d.s.wert)} für ${d.r.name}`, d.cx, d.cy);
    })
    .on('pointerleave', () => { kreise.style('opacity', 1); tip.weg(); });
});

// ---------- Fans der hinteren Plätze ----------

zeichnung('fans', (el) => {
  d3.select(el).selectAll('tr').data(DATEN.fans, (d) => d.keks).join('tr')
    .each(function zeile(d) {
      const zellen = [d.name, d.rang, d.punkte_text, d.anzahl, d.fans];
      d3.select(this).selectAll('td').data(zellen).join('td')
        .attr('class', (v, i) => (i >= 1 && i <= 3 ? 'kx-num' : null)).text((v) => v);
    });
});

// ---------- Karte der Stimmzettel ----------

zeichnung('karte', (el) => {
  const pts = DATEN.karte;
  el.replaceChildren();
  const W = el.clientWidth;
  const H = Math.max(240, Math.min(420, W * 0.7));
  const rand = 28;
  const ex = d3.extent(pts, (d) => d.x);
  const ey = d3.extent(pts, (d) => d.y);
  const k = Math.min((W - 2 * rand) / (ex[1] - ex[0]), (H - 2 * rand) / (ey[1] - ey[0]));
  const X = (v) => W / 2 + (v - (ex[0] + ex[1]) / 2) * k;
  const Y = (v) => H / 2 - (v - (ey[0] + ey[1]) / 2) * k;
  const svg = d3.select(el).append('svg').attr('width', W).attr('height', H).attr('role', 'img')
    .attr('aria-label', 'Streudiagramm der Stimmzettel nach Ähnlichkeit ihrer Ranglisten');
  const tip = hinweis(el);
  svg.append('line').attr('x1', 0).attr('x2', W).attr('y1', Y(0)).attr('y2', Y(0)).style('stroke', 'var(--achse)');
  svg.append('line').attr('x1', X(0)).attr('x2', X(0)).attr('y1', 0).attr('y2', H).style('stroke', 'var(--achse)');
  svg.append('g').selectAll('text').data(pts).join('text')
    .attr('x', (d) => X(d.x) + (X(d.x) > W - 40 ? -10 : 10)).attr('y', (d) => Y(d.y)).attr('dy', '.35em')
    .attr('text-anchor', (d) => (X(d.x) > W - 40 ? 'end' : 'start'))
    .text((d) => d.bogen);
  svg.append('g').selectAll('circle').data(pts).join('circle')
    .attr('cx', (d) => X(d.x)).attr('cy', (d) => Y(d.y)).attr('r', 6)
    .style('fill', (d) => FARBEN[d.gruppe === 'Gegenstimmen' ? 1 : 0])
    .style('stroke', 'var(--karte)').style('stroke-width', 2)
    .on('pointerenter', (ev, d) => tip.zeige(d.tipp, X(d.x), Y(d.y)))
    .on('pointerleave', () => tip.weg());
});

// ---------- Zusammenhänge zwischen Keksen ----------

function waehle(paar) {
  gewaehlt = paar;
  ['matrix', 'paarwahl', 'paar', 'paartext'].forEach(zeichne);
}

zeichnung('matrix', (el) => {
  const paare = new Map(DATEN.paare.map((p) => [p.paar, p]));
  const hol = (a, b) => paare.get(a < b ? `${a}-${b}` : `${b}-${a}`);
  el.replaceChildren();
  const W = el.clientWidth;
  const svg = d3.select(el).append('svg').attr('role', 'img')
    .attr('aria-label', 'Matrix der Zusammenhänge zwischen je zwei Keksen');
  const tip = hinweis(el);
  const lab = svg.append('g').selectAll('text').data(RANGLISTE).join('text').text((d) => d.name);
  const links = d3.max(lab.nodes(), (n) => n.getComputedTextLength()) + 8;
  const n = RANGLISTE.length;
  const z = Math.max(18, Math.min(46, (W - links) / n));
  // Spaltenköpfe: Keksnamen senkrecht, von unten nach oben gelesen.
  const spalten = svg.append('g').selectAll('text').data(RANGLISTE).join('text').text((d) => d.name);
  const kopf = d3.max(spalten.nodes(), (n) => n.getComputedTextLength()) + 8;
  spalten.attr('dy', '.35em').attr('transform', (d, i) => `translate(${links + i * z + z / 2},${kopf - 6}) rotate(-90)`);
  lab.attr('x', 0).attr('y', (d, i) => kopf + i * z + z / 2).attr('dy', '.35em');
  svg.attr('width', links + n * z).attr('height', kopf + n * z);
  const felder = [];
  RANGLISTE.forEach((a, i) => RANGLISTE.forEach((b, j) => { if (i !== j) felder.push({ i, j, a, b, p: hol(a.keks, b.keks) }); }));
  const g = svg.append('g').selectAll('g').data(felder).join('g').attr('class', 'kx-cell')
    .attr('transform', (f) => `translate(${links + f.j * z},${kopf + f.i * z})`)
    .on('click', (ev, f) => waehle(f.p.paar))
    .on('pointerenter', (ev, f) => tip.zeige(`${f.a.name} und ${f.b.name}\nZusammenhang ${zahl(f.p.r, 2)}`, links + f.j * z + z / 2, kopf + f.i * z + z / 2))
    .on('pointerleave', () => tip.weg());
  g.append('rect').attr('x', 1).attr('y', 1).attr('width', z - 2).attr('height', z - 2).attr('rx', 3)
    .style('fill', (f) => FARBEN[f.p.r >= 0 ? 0 : 1])
    .style('fill-opacity', (f) => Math.min(0.6, Math.abs(f.p.r) * 0.9))
    .style('stroke', (f) => (f.p.paar === gewaehlt ? 'var(--text)' : 'var(--linie)'))
    .style('stroke-width', (f) => (f.p.paar === gewaehlt ? 2 : 1));
  if (z >= 32) {
    g.append('text').attr('x', z / 2).attr('y', z / 2).attr('dy', '.35em').attr('text-anchor', 'middle')
      .style('font-size', '10px').text((f) => zahl(f.p.r, 2));
  }
});

zeichnung('paarwahl', (sel) => {
  // Stärkste Abweichung vom Zufallswert zuerst.
  const rows = [...DATEN.paare].sort((a, b) => abstandZumZufall(b) - abstandZumZufall(a));
  sel.replaceChildren(...rows.map((p) => new Option(`${p.name_a} und ${p.name_b} (${zahl(p.r, 2)})`, p.paar)));
  sel.value = gewaehlt;
  sel.onchange = () => waehle(sel.value);
});

zeichnung('paar', (el) => {
  const p = DATEN.paare.find((q) => q.paar === gewaehlt);
  el.replaceChildren();
  const W = el.clientWidth;
  const S = Math.max(200, Math.min(W, 360));
  const m = { l: 30, r: 10, t: 26, b: 40 };
  const svg = d3.select(el).append('svg').attr('width', S).attr('height', S).attr('role', 'img')
    .attr('aria-label', `Streudiagramm: ${WERT_WORT} für ${p.name_a} gegen ${WERT_WORT} für ${p.name_b} auf jedem Stimmzettel`);
  const tip = hinweis(el);
  // Besser ist immer rechts und oben: Platz 1 bei Ranglisten, die höchste Punktzahl bei Noten.
  const aufsteigend = RANG ? [...WERTE].reverse() : WERTE;
  const x = d3.scalePoint(aufsteigend, [m.l, S - m.r]).padding(0.5);
  const y = d3.scalePoint([...aufsteigend].reverse(), [m.t, S - m.b]).padding(0.5);
  const raster = svg.append('g');
  WERTE.forEach((v) => {
    raster.append('line').attr('x1', x(v)).attr('x2', x(v)).attr('y1', m.t).attr('y2', S - m.b).style('stroke', 'var(--raster)');
    raster.append('line').attr('x1', m.l).attr('x2', S - m.r).attr('y1', y(v)).attr('y2', y(v)).style('stroke', 'var(--raster)');
    raster.append('text').attr('class', 'kx-dim').attr('x', x(v)).attr('y', S - m.b + 14).attr('text-anchor', 'middle').text(v);
    raster.append('text').attr('class', 'kx-dim').attr('x', m.l - 8).attr('y', y(v)).attr('dy', '.35em').attr('text-anchor', 'end').text(v);
  });
  svg.append('text').attr('x', 0).attr('y', 12).text(`↑ ${WERT_WORT} für ${p.name_b}`);
  svg.append('text').attr('x', S - m.r).attr('y', S - 6).attr('text-anchor', 'end').text(`${WERT_WORT} für ${p.name_a} →`);
  const boegen = d3.groups(DATEN.stimmen, (s) => s.bogen).map(([bogen, zs]) => ({
    bogen,
    pa: zs.find((s) => s.keks === p.a)?.wert,
    pb: zs.find((s) => s.keks === p.b)?.wert,
  })).filter((d) => d.pa !== undefined && d.pb !== undefined); // nur Bögen, die beide Kekse bewertet haben
  d3.groups(boegen, (d) => `${d.pa}-${d.pb}`).forEach(([, gleiche]) => {
    gleiche.forEach((d, i) => { d.dx = (i - (gleiche.length - 1) / 2) * 12; });
  });
  svg.append('g').selectAll('circle').data(boegen).join('circle')
    .attr('cx', (d) => x(d.pa) + d.dx).attr('cy', (d) => y(d.pb)).attr('r', 6)
    .style('fill', FARBEN[0]).style('stroke', 'var(--karte)').style('stroke-width', 2)
    .on('pointerenter', (ev, d) => tip.zeige(`Bogen ${d.bogen}\n${p.name_a}: ${wertText(d.pa)}\n${p.name_b}: ${wertText(d.pb)}`, x(d.pa) + d.dx, y(d.pb)))
    .on('pointerleave', () => tip.weg());
});

zeichnung('paartext', (el) => {
  el.innerHTML = DATEN.paare.find((q) => q.paar === gewaehlt).text;
});

// ---------- Start ----------

let breite = window.innerWidth;
let wartet = 0;
window.addEventListener('resize', () => {
  if (window.innerWidth === breite) return;
  cancelAnimationFrame(wartet);
  wartet = requestAnimationFrame(() => { breite = window.innerWidth; zeichne(); });
});
zeichne();
