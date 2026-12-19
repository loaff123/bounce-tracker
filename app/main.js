import {
  createElement,
  ArrowUpRight,
  BookOpen,
  ChartSpline,
  CircleCheck,
  ChevronDown,
  Download,
  Github,
  LocateFixed,
  Pause,
  Play,
  RotateCcw,
  ScanSearch,
  StepBack,
  StepForward,
  TriangleAlert,
  Video,
  ZoomOut,
} from 'lucide';
import data from '../public/tracking.json';
import { translate, method } from './strings.js';
import { drawChart, drawOverlay } from './visuals.js';

const icons = {
  ArrowUpRight,
  BookOpen,
  CircleCheck,
  ChevronDown,
  Download,
  Github,
  RotateCcw,
  StepBack,
  StepForward,
  Video,
};
const icon = (node) => createElement(node, { width: 18, height: 18, 'aria-hidden': 'true' });
const $ = (id) => document.getElementById(id);
document.querySelectorAll('[data-icon]').forEach((el) => el.replaceWith(icon(icons[el.dataset.icon])));

let name = 'clean',
  clip = data.clean,
  current = clip.contact;
let zoom = false,
  overlay = true,
  zh = false,
  tr = translate(false);
let chart,
  playing = false,
  request,
  session = 0;
const cache = new Map();
const source = (d, n) => (d.simulated ? 'court/' : 'real/') + String(n).padStart(3, '0') + '.webp';
const number = (n) => String(n).padStart(3, '0');
const label = (id, value) => {
  $(id).title = value;
  $(id).setAttribute('aria-label', value);
};

function preload(d) {
  const key = d.simulated ? 'court' : 'real';
  if (!cache.has(key)) {
    const images = d.frames.map((_, i) => {
      const img = new Image();
      img.src = source(d, i);
      return img;
    });
    cache.set(key, {
      images,
      ready: Promise.all(images.map((img) => img.decode())).then(
        () => true,
        () => false,
      ),
    });
  }
  return cache.get(key).ready;
}

function updateFrame(n) {
  current = Math.max(0, Math.min(n, clip.frames.length - 1));
  const f = clip.frames[current];
  if (!clip.fit.ok) updateAction();
  if (zoom && (current < chart.start || current > chart.end)) {
    zoom = false;
    renderGraph();
  }
  const src = source(clip, current);
  if ($('frame').getAttribute('src') !== src) $('frame').src = src;
  $('frame').alt = tr(name) + ' · ' + tr('frame') + ' ' + current;
  $('counter').textContent = tr('frame') + ' ' + number(current);
  $('clock').textContent = f.t.toFixed(3);
  $('end').textContent = clip.frames.at(-1).t.toFixed(3) + ' s';
  $('status').textContent =
    f.x == null ? tr('noData') : !f.reliable && current !== clip.contact ? tr('uncertain') : '';
  $('scrubber').value = current;
  $('scrubber').setAttribute(
    'aria-valuetext',
    tr('frame') + ' ' + current + ', ' + f.t.toFixed(3) + ' s',
  );
  const progress = current / (clip.frames.length - 1);
  $('scrubber').parentElement.style.setProperty('--progress', progress * 100 + '%');
  $('prev').disabled = current === 0;
  $('next').disabled = current === clip.frames.length - 1;
  drawOverlay($('overlaySvg'), clip, current);
  chart.move(current);
}

function updateAction() {
  const action = clip.fit.ok
    ? zoom
      ? 'full'
      : 'show'
    : current === clip.contact
      ? 'before'
      : 'inspect';
  if ($('focus').textContent !== tr(action)) {
    $('focus').replaceChildren(
      icon(!clip.fit.ok ? LocateFixed : zoom ? ZoomOut : ScanSearch),
      tr(action),
    );
  }
}

function renderGraph() {
  const { fit } = clip;
  updateAction();
  if (!fit.ok) {
    $('chartTitle').innerHTML =
      '<div class="warning">' +
      icon(TriangleAlert).outerHTML +
      '<span>' +
      tr(name + 'Fail') +
      '</span></div>';
  } else if (zoom) {
    $('chartTitle').innerHTML =
      `<div class="result"><strong>${(fit.ratio * 100).toFixed(1)}%</strong>${tr('retained')}</div>`;
  } else {
    $('chartTitle').innerHTML =
      `<h2>${icon(ChartSpline).outerHTML}${tr('chart')}</h2><div class="legend"><span>${tr('descent')}</span><span>${tr('rebound')}</span></div>`;
  }
  chart = drawChart($('chart'), clip, zoom, tr);
  label('chart', tr('chart'));
}

function showPlayState() {
  $('play').replaceChildren(icon(playing ? Pause : Play));
  label('play', tr(playing ? 'pause' : 'play'));
}
function render() {
  tr = translate(zh);
  document.documentElement.lang = zh ? 'zh-Hans' : 'en';
  document.title = tr('name') + ' · ' + tr('question');
  document.querySelectorAll('[data-t]').forEach((el) => (el.textContent = tr(el.dataset.t)));
  $('en').setAttribute('aria-pressed', !zh);
  $('zh').setAttribute('aria-pressed', zh);
  ['prev', 'next', 'reset', 'speed', 'source', 'scrubber'].forEach((k) => label(k, tr(k)));
  $('type').textContent = tr(clip.simulated ? 'sim' : 'footage');
  for (const btn of document.querySelectorAll('[data-case]'))
    btn.setAttribute('aria-pressed', btn.dataset.case === name);
  $('overlay').setAttribute('aria-checked', overlay);
  $('overlaySvg').style.display = overlay ? '' : 'none';
  $('post').hidden = !clip.post;
  if (clip.post) {
    const [a, b] = clip.post;
    $('post').style.left = (a / clip.width) * 100 + '%';
    $('post').style.width = ((b - a) / clip.width) * 100 + '%';
  }
  $('scrubber').max = clip.frames.length - 1;
  $('scrubber').parentElement.style.setProperty(
    '--impact',
    (100 * clip.contact) / (clip.frames.length - 1) + '%',
  );
  $('explain').innerHTML = method(clip, zh);
  renderGraph();
  updateFrame(current);
  showPlayState();
}

function stop() {
  session++;
  playing = false;
  cancelAnimationFrame(request);
  showPlayState();
}
function seek(n) {
  stop();
  updateFrame(n);
}
async function togglePlay() {
  if (playing) return stop();
  if (current === chart.end) updateFrame(chart.start);
  playing = true;
  showPlayState();
  const id = ++session;
  const ready = await preload(clip);
  if (id !== session) return;
  if (!ready) {
    cache.clear();
    $('status').textContent = zh ? '画面加载失败，请重试' : 'Frame failed to load. Retry playback.';
    return stop();
  }
  const begin = performance.now(),
    initial = clip.frames[current].t;
  function tick(now) {
    if (id !== session) return;
    const time = initial + ((now - begin) / 1000) * Number($('speed').value);
    let next = current;
    while (next < chart.end && clip.frames[next + 1].t <= time) next++;
    if (next !== current) updateFrame(next);
    if (current === chart.end) return stop();
    request = requestAnimationFrame(tick);
  }
  request = requestAnimationFrame(tick);
}

function selectCase(key) {
  stop();
  name = key;
  clip = data[key];
  current = clip.contact;
  zoom = false;
  render();
  preload(clip);
}
$('focus').onclick = () => {
  stop();
  if (!clip.fit.ok) {
    // Toggle between the missing impact and the last observed centre before it.
    let target = clip.contact;
    if (current === target) {
      while (target > 0 && clip.frames[target].x == null) target--;
    }
    return updateFrame(target);
  }
  zoom = !zoom;
  if (zoom) current = clip.contact;
  renderGraph();
  updateFrame(current);
};
$('play').onclick = togglePlay;
$('prev').onclick = () => seek(current - 1);
$('next').onclick = () => seek(current + 1);
$('scrubber').oninput = (e) => seek(Number(e.target.value));
$('speed').onchange = () => {
  if (playing) {
    stop();
    togglePlay();
  }
};
$('overlay').onclick = () => {
  overlay = !overlay;
  $('overlay').setAttribute('aria-checked', overlay);
  $('overlaySvg').style.display = overlay ? '' : 'none';
};
$('reset').onclick = () => {
  overlay = true;
  $('speed').value = '0.5';
  $('method').open = false;
  selectCase('clean');
};
$('en').onclick = () => {
  zh = false;
  render();
};
$('zh').onclick = () => {
  zh = true;
  render();
};
for (const btn of document.querySelectorAll('[data-case]')) {
  btn.onclick = () => {
    selectCase(btn.dataset.case);
    if (matchMedia('(max-width:740px)').matches)
      document.querySelector('.viewer').scrollIntoView({ block: 'nearest' });
  };
}
function scrubChart(e) {
  seek(chart.frameAt(e.clientX - $('chart').getBoundingClientRect().left));
}
$('chart').onpointerdown = (e) => {
  $('chart').setPointerCapture(e.pointerId);
  scrubChart(e);
};
$('chart').onpointermove = (e) => {
  if ($('chart').hasPointerCapture(e.pointerId)) scrubChart(e);
};
document.addEventListener('keydown', (e) => {
  if (e.altKey || e.ctrlKey || e.metaKey || e.target.matches('select')) return;
  if (['ArrowLeft', 'ArrowRight'].includes(e.key)) {
    e.preventDefault();
    seek(current + (e.key === 'ArrowLeft' ? -1 : 1));
  } else if (e.code === 'Space' && !e.target.matches('button,summary,a')) {
    e.preventDefault();
    if (!e.repeat) togglePlay();
  }
});
document.addEventListener('visibilitychange', () => {
  if (document.hidden && playing) stop();
});
render();
preload(clip);
new ResizeObserver(() => {
  chart = drawChart($('chart'), clip, zoom, tr);
  chart.move(current);
}).observe($('graph'));
