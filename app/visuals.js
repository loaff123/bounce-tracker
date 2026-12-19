// Paths split at missing centres. Every point retains its own timestamp.
function segments(frames) {
  const groups = [];
  let run = [];
  for (const f of frames) {
    if (f.x == null) {
      run = [];
    } else {
      if (!run.length) groups.push(run);
      run.push(f);
    }
  }
  return groups;
}

export function drawOverlay(el, d, index) {
  const f = d.frames[index];
  el.setAttribute('viewBox', `0 0 ${d.width} ${d.height}`);
  let html = '';
  for (const group of segments(d.frames)) {
    const coordinates = group.map((p) => p.x + ',' + p.y).join(' ');
    html += `<polyline points="${coordinates}" stroke="#082335" stroke-width="3" stroke-opacity=".16" fill="none"/>
      <polyline points="${coordinates}" stroke="#fff" stroke-width="1.7" stroke-opacity=".56" fill="none"/>`;
    for (const [j, p] of group.entries()) {
      if (d.simulated && j % 3 && j !== group.length - 1) continue;
      if (f.x !== null && Math.hypot(p.x - f.x, p.y - f.y) < f.r + 13) continue;
      html += `<circle cx="${p.x}" cy="${p.y}" r="${d.simulated ? 4.5 : 2.8}" opacity=".94" fill="${p.reliable ? 'white' : 'none'}" stroke="white" stroke-width="1.5"/>`;
    }
  }
  if (f.x !== null) {
    const radius = d.simulated ? f.r + 10 : f.r + 5;
    html += `<circle id="ring" cx="${f.x}" cy="${f.y}" r="${radius}" fill="none" stroke="white" stroke-width="1.7" vector-effect="non-scaling-stroke"/>
      <circle cx="${f.x}" cy="${f.y}" r="${d.simulated ? 3.7 : 1.7}" fill="white" stroke="#21371f" stroke-width="1"/>`;
  }
  el.innerHTML = html;
}

const fmt = (n) => +n.toFixed(3);
const line = (x1, y1, x2, y2, attr) => `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" ${attr}/>`;
const label = (x, y, t, anchor = 'middle', cls = '', attrs = '') =>
  `<text x="${x}" y="${y}" class="${cls}" text-anchor="${anchor}" ${attrs}>${t}</text>`;

// The drawing uses CSS pixel coordinates, recalculated on every resize.
export function drawChart(el, d, zoom, tr) {
  const { width: w, height: h } = el.getBoundingClientRect();
  const { frames, fit, contact } = d;
  const compact = w < 410 || h < 240;
  const left = compact ? 30 : 38,
    right = w - (compact ? 9 : 15);
  const top = compact ? 24 : 31,
    bottom = h - (compact ? 36 : 46);
  const start = zoom ? fit.incoming.start : 0,
    end = zoom ? fit.outgoing.end : frames.length - 1;
  const tMin = frames[start].t,
    tMax = frames[end].t;
  const ymax = zoom ? 300 : d.simulated ? 500 : 400;
  const yStep = zoom && !compact ? 50 : 100;
  const x = (t) => left + ((t - tMin) / (tMax - tMin)) * (right - left);
  const y = (v) => bottom - (v / ymax) * (bottom - top);
  const eventX = x(frames[contact].t);
  const styles = ['var(--in)', 'var(--out)'];
  el.setAttribute('viewBox', `0 0 ${w} ${h}`);
  let html =
    '<defs>' +
    styles
      .map(
        (color, i) => `<linearGradient id="shade${i}" x1="0" x2="0" y1="0" y2="1">
      <stop offset="0%" stop-color="${color}" stop-opacity=".13"/>
      <stop offset="100%" stop-color="${color}" stop-opacity=".015"/>
    </linearGradient>`,
      )
      .join('') +
    '</defs>';
  html += label(0, compact ? 10 : 12, tr('height'), 'start', 'axis');
  html += label((left + right) / 2, h - 2, tr('time'), 'middle', 'axis');
  for (let v = 0; v <= ymax; v += yStep) {
    html += line(
      left,
      y(v),
      right,
      y(v),
      v ? 'stroke="#dfe5ef" stroke-dasharray="4 4"' : 'stroke="#ced6e4"',
    );
    html += label(left - 9, y(v) + 4, v, 'end');
  }
  const tick = zoom ? (compact ? 0.1 : 0.05) : 0.2;
  for (let t = Math.ceil(tMin / tick) * tick; t <= tMax + 0.0001; t += tick) {
    const tx = x(t);
    html += line(tx, top, tx, bottom, 'stroke="#e9edf4" stroke-dasharray="4 4"');
    html += label(tx, bottom + (compact ? 16 : 21), t.toFixed(tick === 0.05 ? 2 : 1));
  }
  const chunks = [frames.slice(start, contact + 1), frames.slice(contact, end + 1)];
  for (const [i, flight] of chunks.entries()) {
    for (const points of segments(flight)) {
      const coords = points.map((p) => [x(p.t), y(p.height)]);
      const path = 'M' + coords.map((a) => a.join(',')).join(' L');
      if (!zoom) {
        html += `<path d="${path} V${bottom} H${coords[0][0]} Z" fill="url(#shade${i})"/>
         <path d="${path}" stroke="${styles[i]}" fill="none" stroke-width="2.6" stroke-linejoin="round"/>`;
      }
      for (const [j, p] of points.entries()) {
        if (p.t === fit.t0 || (!zoom && d.simulated && j % 3 && j !== points.length - 1)) continue;
        html += `<circle cx="${x(p.t)}" cy="${y(p.height)}" r="${compact ? 2.2 : 3}" stroke="${styles[i]}" stroke-width="1.4" fill="${p.reliable && !zoom ? styles[i] : 'white'}"/>`;
      }
    }
    if (zoom) {
      const arc = i === 0 ? fit.incoming : fit.outgoing;
      const [a, b, c] = arc.coeff;
      const t1 = i === 0 ? tMin : fit.t0,
        t2 = i === 0 ? fit.t0 : tMax;
      const coords = Array.from({ length: 61 }, (_, j) => {
        const t = t1 + ((t2 - t1) * j) / 60,
          dt = t - fit.t0;
        return [x(t), y(a * dt * dt + b * dt + c)];
      });
      html += `<polyline class="fitted" points="${coords.map((a) => a.join(',')).join(' ')}" fill="none" stroke="${styles[i]}" stroke-width="2.5"/>`;
      html += label(
        i ? right : left + 5,
        top + (i ? 13 : 1),
        (i ? '+' : '−') + Math.abs(arc.velocity).toFixed(1) + ' px/s',
        i ? 'end' : 'start',
        'speed',
        `style="fill:${styles[i]}"`,
      );
    }
  }
  if (!fit.ok) {
    let a = contact,
      b = contact;
    while (a > 0 && frames[a - 1].x == null) a--;
    while (b < frames.length - 1 && frames[b + 1].x == null) b++;
    html += `<rect x="${x(frames[a].t)}" y="${top}" width="${x(frames[b].t) - x(frames[a].t)}" height="${bottom - top}" fill="#fff4e8" opacity=".85"/>`;
  }
  html += line(
    eventX,
    top - 2,
    eventX,
    bottom,
    'stroke="var(--accent)" stroke-width="1.5" stroke-dasharray="5 4"',
  );
  const flagW = fit.ok ? (compact ? 56 : 66) : 105;
  html +=
    `<g data-impact="${eventX}"><rect x="${eventX - flagW / 2}" y="0" width="${flagW}" height="${compact ? 19 : 23}" rx="6" fill="#fff0e2"/>` +
    label(eventX, compact ? 13.6 : 16, tr(fit.ok ? 'impact' : 'lost'), 'middle', 'flag') +
    '</g>';
  if (fit.ok)
    html += `<circle cx="${eventX}" cy="${y(frames[contact].height)}" r="5" fill="var(--accent)" stroke="white" stroke-width="2"/>`;
  el.innerHTML = html + '<g id="cursor"></g>';
  return {
    start,
    end,
    frameAt(offset) {
      const time = tMin + ((offset - left) / (right - left)) * (tMax - tMin);
      let nearest = start;
      for (let n = start + 1; n <= end; n++) {
        if (Math.abs(frames[n].t - time) < Math.abs(frames[nearest].t - time)) nearest = n;
      }
      return nearest;
    },
    move(n) {
      const f = frames[n],
        cx = x(f.t),
        cy = y(f.height);
      const cursor = el.querySelector('#cursor');
      const color = n === contact ? 'var(--accent)' : '#1b273b';
      cursor.setAttribute('data-time', f.t);
      cursor.setAttribute('transform', `translate(${fmt(cx)} 0)`);
      cursor.innerHTML =
        (n === contact
          ? ''
          : line(0, top, 0, bottom, 'stroke="#47516a" stroke-dasharray="3 3" stroke-width="1.5"')) +
        (f.height == null
          ? `<path d="M-4 ${bottom - 10} l8 8 m0 -8 l-8 8" stroke="${color}" stroke-width="2"/>`
          : `<circle cy="${cy}" r="10" fill="${color}" opacity=".14"/><circle cy="${cy}" r="6" fill="${color}" stroke="white" stroke-width="2"/>`);
    },
  };
}
