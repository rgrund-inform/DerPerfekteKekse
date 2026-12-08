// Report "Der perfekte Keks": liest DATEN aus daten.js und zeichnet alle Elemente mit data-draw.
const ZUFALL = 2.58; // Streuung, wenn die Plätze 1 bis 9 rein zufällig verteilt wären
let gewaehlt = '2-4'; // Paar, das beim Öffnen gezeigt wird

const zahl = (v, dez = 0) => (+v).toFixed(dez).replace('.', ',').replace('-', '−');
const FARBEN = ['var(--reihe-1)', 'var(--reihe-2)'];

// ---------- Berechnete Tabellen ----------

function berechneRangliste(stimmzettel, kekse) {
  const rows = kekse.map((k) => {
    const plaetze = stimmzettel.filter((s) => s.keks === k.keks).map((s) => s.platz);
    const n = plaetze.length || 1;
    const mittel = plaetze.reduce((a, p) => a + p, 0) / n;
    const streuung = Math.sqrt(plaetze.reduce((a, p) => a + (p - mittel) ** 2, 0) / n);
    return {
      keks: k.keks,
      name: k.name,
      punkte: plaetze.reduce((a, p) => a + 10 - p, 0),
      mittel,
      streuung,
      top3: plaetze.filter((p) => p <= 3).length,
    };
  });
  rows.sort((a, b) => b.punkte - a.punkte || a.keks - b.keks);
  rows.forEach((r) => { r.rang = 1 + rows.filter((o) => o.punkte > r.punkte).length; });
  return rows;
}

function berechneFakten(rangliste, stimmzettel) {
  const sieger = rangliste[0];
  const zweite = rangliste.filter((r) => r.rang === 2);
  const a = zweite[0] || rangliste[1];
  const b = zweite[1] || rangliste[2];
  const boegen = [...new Set(stimmzettel.map((s) => s.bogen))];
  const platz = (bogen, keks) => stimmzettel.find((s) => s.bogen === bogen && s.keks === keks).platz;
  const vorn = (x, y) => boegen.filter((bo) => platz(bo, x.keks) < platz(bo, y.keks)).length;
  const nachStreuung = [...rangliste].sort((x, y) => x.streuung - y.streuung);
  const ruhig = nachStreuung[0];
  const wild = nachStreuung[nachStreuung.length - 1];
  return {
    boegen: boegen.length,
    sieger: sieger.name,
    sieger_punkte: sieger.punkte,
    vorsprung: sieger.punkte - rangliste[1].punkte,
    sieger_top3: sieger.top3,
    silber_a: a.name,
    silber_b: b.name,
    duell_a: vorn(a, b),
    duell_b: vorn(b, a),
    ruhig_name: ruhig.name,
    ruhig_streuung: ruhig.streuung,
    wild_name: wild.name,
    wild_streuung: wild.streuung,
  };
}

function berechneFans(rangliste, stimmzettel) {
  return rangliste.filter((r) => r.rang >= 5).map((r) => {
    const top = stimmzettel.filter((s) => s.keks === r.keks && s.platz <= 3).sort((x, y) => x.platz - y.platz);
    return {
      keks: r.keks,
      name: r.name,
      rang: r.rang,
      punkte: r.punkte,
      anzahl: top.length,
      fans: top.map((s) => `Bogen ${s.bogen} (Platz ${s.platz})`).join(', ') || 'niemand',
    };
  });
}

const RANGLISTE = berechneRangliste(DATEN.stimmzettel, DATEN.kekse);
const FAKTEN = berechneFakten(RANGLISTE, DATEN.stimmzettel);
const FANS = berechneFans(RANGLISTE, DATEN.stimmzettel);

// ---------- Hilfen für die Zeichnungen ----------

const zeichnungen = [];
function zeichnung(name, fn) { zeichnungen.push({ name, fn }); }
function zeichne(name) {
  for (const z of zeichnungen) {
    if (name && z.name !== name) continue;
    document.querySelectorAll(`[data-draw="${z.name}"]`).forEach((el) => z.fn(el));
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

zeichnung('fakt', (el) => {
  const v = FAKTEN[el.dataset.field];
  el.textContent = typeof v === 'number' ? zahl(v, +el.dataset.dez || 0) : v;
});

zeichnung('zufall', (el) => { el.textContent = zahl(ZUFALL, 1); });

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
  const x = d3.scaleLinear([0, d3.max(RANGLISTE, (d) => d.punkte)], [0, Math.max(40, W - lw - 36)]);
  svg.append('g').selectAll('rect').data(RANGLISTE).join('rect')
    .attr('x', lw).attr('y', (d, i) => i * rh + 7).attr('height', rh - 14).attr('rx', 4)
    .attr('width', (d) => x(d.punkte)).style('fill', FARBEN[0])
    .on('pointermove', (ev, d) => {
      const [px, py] = zeiger(ev, el);
      tip.zeige(`${d.name}\n${d.punkte} Punkte, mittlerer Platz ${zahl(d.mittel, 1)}\n${d.top3}-mal unter den ersten drei`, px, py);
    })
    .on('pointerleave', () => tip.weg());
  svg.append('g').selectAll('text').data(RANGLISTE).join('text')
    .attr('x', (d) => lw + x(d.punkte) + 6).attr('y', (d, i) => i * rh + rh / 2).attr('dy', '.35em')
    .text((d) => d.punkte);
});

// ---------- Jede einzelne Stimme ----------

zeichnung('streifen', (el) => {
  el.replaceChildren();
  const W = el.clientWidth;
  const schmal = W < 600;
  const svg = d3.select(el).append('svg').attr('role', 'img')
    .attr('aria-label', 'Alle Stimmen je Keks nach Platz 1 bis 9, mit mittlerem Platz und Streuung');
  const tip = hinweis(el);
  const kopf = 24;
  const rh = schmal ? 58 : 40;
  const lab = svg.append('g').selectAll('text').data(RANGLISTE).join('text').text((d) => d.name);
  const links = schmal ? 0 : d3.max(lab.nodes(), (n) => n.getComputedTextLength()) + 12;
  const rechts = 40;
  const band = (W - links - rechts) / 9;
  const mitte = (i) => kopf + i * rh + (schmal ? 38 : rh / 2);
  lab.attr('x', 0).attr('y', (d, i) => (schmal ? kopf + i * rh + 14 : mitte(i))).attr('dy', schmal ? 0 : '.35em');
  svg.attr('width', W).attr('height', kopf + RANGLISTE.length * rh);
  svg.append('g').selectAll('text').data(d3.range(1, 10)).join('text').attr('class', 'kx-dim')
    .attr('x', (p) => links + (p - 0.5) * band).attr('y', 12).attr('text-anchor', 'middle')
    .text((p) => (p === 1 && !schmal ? 'Platz 1' : p));
  svg.append('text').attr('class', 'kx-dim').attr('x', W).attr('y', 12).attr('text-anchor', 'end').text('±');
  svg.append('g').selectAll('line').data(RANGLISTE).join('line')
    .attr('x1', links).attr('x2', links + 9 * band).attr('y1', (d, i) => mitte(i)).attr('y2', (d, i) => mitte(i))
    .style('stroke', 'var(--raster)');
  svg.append('g').selectAll('line').data(RANGLISTE).join('line')
    .attr('x1', (d) => links + (d.mittel - 0.5) * band).attr('x2', (d) => links + (d.mittel - 0.5) * band)
    .attr('y1', (d, i) => mitte(i) - 15).attr('y2', (d, i) => mitte(i) + 15)
    .style('stroke', 'var(--text)').style('stroke-width', 2);
  svg.append('g').selectAll('text').data(RANGLISTE).join('text')
    .attr('x', W).attr('y', (d, i) => mitte(i)).attr('dy', '.35em').attr('text-anchor', 'end')
    .text((d) => zahl(d.streuung, 1));
  const punkte = [];
  RANGLISTE.forEach((r, i) => {
    for (let p = 1; p <= 9; p += 1) {
      const hier = DATEN.stimmzettel.filter((s) => s.keks === r.keks && s.platz === p);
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
      tip.zeige(`Bogen ${d.s.bogen}\nPlatz ${d.s.platz} für ${d.r.name}`, d.cx, d.cy);
    })
    .on('pointerleave', () => { kreise.style('opacity', 1); tip.weg(); });
});

// ---------- Fans der hinteren Plätze ----------

zeichnung('fans', (el) => {
  d3.select(el).selectAll('tr').data(FANS, (d) => d.keks).join('tr')
    .each(function zeile(d) {
      const zellen = [d.name, d.rang, d.punkte, d.anzahl, d.fans];
      d3.select(this).selectAll('td').data(zellen).join('td')
        .attr('class', (v, i) => (i >= 1 && i <= 3 ? 'kx-num' : null)).text((v) => v);
    });
});

// ---------- Karte der Stimmzettel ----------

zeichnung('karte', (el) => {
  const pts = DATEN.waehlerkarte;
  const namen = new Map(DATEN.kekse.map((k) => [k.keks, k.name]));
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
    .on('pointerenter', (ev, d) => {
      const top = DATEN.stimmzettel.filter((s) => s.bogen === d.bogen && s.platz <= 3)
        .sort((a, b) => a.platz - b.platz).map((s) => namen.get(s.keks));
      tip.zeige(`Bogen ${d.bogen}\nTop 3: ${top.join(', ')}\nNähe zur Mehrheit: ${zahl(d.konsens, 2)}`, X(d.x), Y(d.y));
    })
    .on('pointerleave', () => tip.weg());
});

// ---------- Zusammenhänge zwischen Keksen ----------

function waehle(paar) {
  gewaehlt = paar;
  ['matrix', 'paarwahl', 'paar', 'paarwert'].forEach(zeichne);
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
  const z = Math.max(18, Math.min(46, (W - links) / 9));
  // Spaltenköpfe: Keksnamen senkrecht, von unten nach oben gelesen.
  const spalten = svg.append('g').selectAll('text').data(RANGLISTE).join('text').text((d) => d.name);
  const kopf = d3.max(spalten.nodes(), (n) => n.getComputedTextLength()) + 8;
  spalten.attr('dy', '.35em').attr('transform', (d, i) => `translate(${links + i * z + z / 2},${kopf - 6}) rotate(-90)`);
  lab.attr('x', 0).attr('y', (d, i) => kopf + i * z + z / 2).attr('dy', '.35em');
  svg.attr('width', links + 9 * z).attr('height', kopf + 9 * z);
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
  // Stärkste Abweichung vom Zufallswert zuerst; bei 9 Keksen liegt der bei -1/8.
  const rows = [...DATEN.paare].sort((a, b) => Math.abs(b.r + 0.125) - Math.abs(a.r + 0.125));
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
    .attr('aria-label', `Streudiagramm: Platz für ${p.name_a} gegen Platz für ${p.name_b} auf jedem Stimmzettel`);
  const tip = hinweis(el);
  const x = d3.scalePoint(d3.range(9, 0, -1), [m.l, S - m.r]).padding(0.5);
  const y = d3.scalePoint(d3.range(1, 10), [m.t, S - m.b]).padding(0.5);
  const raster = svg.append('g');
  d3.range(1, 10).forEach((v) => {
    raster.append('line').attr('x1', x(v)).attr('x2', x(v)).attr('y1', m.t).attr('y2', S - m.b).style('stroke', 'var(--raster)');
    raster.append('line').attr('x1', m.l).attr('x2', S - m.r).attr('y1', y(v)).attr('y2', y(v)).style('stroke', 'var(--raster)');
    raster.append('text').attr('class', 'kx-dim').attr('x', x(v)).attr('y', S - m.b + 14).attr('text-anchor', 'middle').text(v);
    raster.append('text').attr('class', 'kx-dim').attr('x', m.l - 8).attr('y', y(v)).attr('dy', '.35em').attr('text-anchor', 'end').text(v);
  });
  svg.append('text').attr('x', 0).attr('y', 12).text(`↑ Platz für ${p.name_b}`);
  svg.append('text').attr('x', S - m.r).attr('y', S - 6).attr('text-anchor', 'end').text(`Platz für ${p.name_a} →`);
  const boegen = d3.groups(DATEN.stimmzettel, (s) => s.bogen).map(([bogen, zs]) => ({
    bogen,
    pa: zs.find((s) => s.keks === p.a).platz,
    pb: zs.find((s) => s.keks === p.b).platz,
  }));
  d3.groups(boegen, (d) => `${d.pa}-${d.pb}`).forEach(([, gleiche]) => {
    gleiche.forEach((d, i) => { d.dx = (i - (gleiche.length - 1) / 2) * 12; });
  });
  svg.append('g').selectAll('circle').data(boegen).join('circle')
    .attr('cx', (d) => x(d.pa) + d.dx).attr('cy', (d) => y(d.pb)).attr('r', 6)
    .style('fill', FARBEN[0]).style('stroke', 'var(--karte)').style('stroke-width', 2)
    .on('pointerenter', (ev, d) => tip.zeige(`Bogen ${d.bogen}\n${p.name_a}: Platz ${d.pa}\n${p.name_b}: Platz ${d.pb}`, x(d.pa) + d.dx, y(d.pb)))
    .on('pointerleave', () => tip.weg());
});

zeichnung('paarwert', (el) => {
  const p = DATEN.paare.find((q) => q.paar === gewaehlt);
  el.textContent = zahl(p[el.dataset.field], +el.dataset.dez || 0);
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
