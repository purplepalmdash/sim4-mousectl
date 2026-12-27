/* sims4-mouse-panel front-end (vanilla JS, no external dependencies) */
(() => {
  'use strict';

  const TOKEN = document.querySelector('meta[name="sims4-token"]').content;
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

  // ------------------------------------------------------------------ i18n

  const LOCALES = [
    { code: 'en', label: 'English' },
    { code: 'zh-CN', label: '简体中文' },
    { code: 'zh-TW', label: '繁體中文' },
    { code: 'ja', label: '日本語' },
  ];
  const localeCache = {};
  let enData = {};
  let localeData = {};
  let currentLocale = 'en';

  function normalizeLocale(raw) {
    const v = String(raw || '').toLowerCase().replace('_', '-');
    if (!v) return null;
    if (v.startsWith('zh')) {
      if (v.includes('tw') || v.includes('hk') || v.includes('mo') || v.includes('hant')) return 'zh-TW';
      return 'zh-CN';
    }
    if (v.startsWith('ja')) return 'ja';
    if (v.startsWith('en')) return 'en';
    for (const loc of LOCALES) {
      const base = loc.code.toLowerCase();
      if (v === base || v.split('-')[0] === base.split('-')[0]) return loc.code;
    }
    return null;
  }

  function detectBrowserLocale() {
    const list = (navigator.languages && navigator.languages.length) ? navigator.languages : [navigator.language || 'en'];
    for (const raw of list) {
      const code = normalizeLocale(raw);
      if (code) return code;
    }
    return 'en';
  }

  async function fetchLocale(code) {
    const res = await fetch(`/static/locale-${encodeURIComponent(code)}.json`, { cache: 'no-store' });
    if (!res.ok) throw new Error(`locale ${code}: HTTP ${res.status}`);
    return res.json();
  }

  function lookup(data, key) {
    return String(key).split('.').reduce((acc, part) => (acc && typeof acc === 'object') ? acc[part] : undefined, data);
  }

  function t(key, vars) {
    let value = lookup(localeData, key);
    if (typeof value !== 'string') value = lookup(enData, key);
    if (typeof value !== 'string') return String(key);
    if (vars) value = value.replace(/\{(\w+)\}/g, (m, name) => (Object.prototype.hasOwnProperty.call(vars, name) ? String(vars[name]) : m));
    return value;
  }

  function applyStaticTranslations() {
    document.documentElement.lang = currentLocale;
    $$('[data-i18n]').forEach((el) => {
      let vars = null;
      if (el.dataset && el.dataset.i18nVars) {
        try { vars = JSON.parse(el.dataset.i18nVars); } catch (err) { vars = null; }
      }
      el.textContent = t(el.dataset.i18n, vars);
    });
    $$('[data-i18n-html]').forEach((el) => { el.innerHTML = t(el.dataset.i18nHtml); });
    $$('[data-i18n-title]').forEach((el) => { el.setAttribute('title', t(el.dataset.i18nTitle)); });
    $$('[data-i18n-aria]').forEach((el) => { el.setAttribute('aria-label', t(el.dataset.i18nAria)); });
  }

  function buildLanguageSelect() {
    const sel = $('#langSelect');
    if (!sel) return;
    sel.innerHTML = '';
    LOCALES.forEach(({ code, label }) => {
      const option = document.createElement('option');
      option.value = code;
      option.textContent = label;
      sel.appendChild(option);
    });
    sel.value = currentLocale;
    sel.addEventListener('change', () => { setLocale(sel.value); });
  }

  async function setLocale(code, rebuild = true) {
    let target = normalizeLocale(code) || 'en';
    if (!LOCALES.some((loc) => loc.code === target)) target = 'en';
    if (target !== 'en' && !localeCache[target]) {
      try {
        localeCache[target] = await fetchLocale(target);
      } catch (err) {
        console.warn('sims4-panel: locale load failed, falling back to English', err);
        target = 'en';
      }
    }
    currentLocale = target;
    localeData = target === 'en' ? enData : localeCache[target];
    try { localStorage.setItem('sims4-lang', target); } catch (err) { /* ignore */ }
    const sel = $('#langSelect');
    if (sel && sel.value !== target) sel.value = target;
    applyStaticTranslations();
    if (rebuild && S) {
      buildStaticUI();
      renderAll();
    }
  }

  async function initI18n() {
    enData = await fetchLocale('en');
    localeCache.en = enData;
    localeData = enData;
    const params = new URLSearchParams(location.search);
    let wanted = params.get('lang');
    if (wanted) {
      wanted = normalizeLocale(wanted) || 'en';
    } else {
      try { wanted = localStorage.getItem('sims4-lang'); } catch (err) { wanted = null; }
      if (!wanted) wanted = detectBrowserLocale();
    }
    await setLocale(wanted, false);
  }

  let S = null;                 // last snapshot from the server
  let dirty = false;            // local edits not yet sent
  let syncTimer = null;
  let syncSeq = 0;
  let localRev = 0;           // bumped on every optimistic local edit
  let selectedAction = null;
  let view = 'top';
  let sidebarCollapsed = false;
  let pickerDragging = false;
  let hueDragging = false;
  let hsv = { h: 0, s: 1, v: 1 };
  let historyColors = loadHistory();
  let historyTimer = null;
  let toastTimer = null;
  let modalLastFocus = null;
  const dragging = () => pickerDragging || hueDragging;

  // ------------------------------------------------------------------ helpers

  function toast(message, isError = false) {
    const el = $('#toast');
    el.textContent = message;
    el.classList.toggle('error', !!isError);
    el.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { el.hidden = true; }, isError ? 4200 : 2400);
  }

  async function api(path, body) {
    const headers = { 'X-Sims4-Token': TOKEN };
    const opts = { method: 'GET', headers, cache: 'no-store' };
    if (body !== undefined) {
      opts.method = 'POST';
      headers['Content-Type'] = 'application/json';
      opts.body = JSON.stringify(body);
    }
    const res = await fetch(path, opts);
    let data = null;
    try { data = await res.json(); } catch (err) { /* ignore */ }
    if (!res.ok) throw new Error(data && data.error ? data.error : `request failed (HTTP ${res.status})`);
    return data;
  }

  function rgbToHex(rgb) {
    return '#' + rgb.map((v) => clamp(Math.round(v), 0, 255).toString(16).padStart(2, '0')).join('');
  }

  function hexToRgb(text) {
    const m = /^#?([0-9a-f]{6}|[0-9a-f]{3})$/i.exec(String(text).trim());
    if (!m) return null;
    let h = m[1];
    if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
    return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
  }

  function hsvToRgb(h, s, v) {
    h = ((h % 1) + 1) % 1; s = clamp(s, 0, 1); v = clamp(v, 0, 1);
    const i = Math.floor(h * 6), f = h * 6 - i;
    const p = v * (1 - s), q = v * (1 - f * s), t = v * (1 - (1 - f) * s);
    let r, g, b;
    switch (i % 6) {
      case 0: r = v; g = t; b = p; break;
      case 1: r = q; g = v; b = p; break;
      case 2: r = p; g = v; b = t; break;
      case 3: r = p; g = q; b = v; break;
      case 4: r = t; g = p; b = v; break;
      default: r = v; g = p; b = q; break;
    }
    return [Math.round(r * 255), Math.round(g * 255), Math.round(b * 255)];
  }

  function rgbToHsv(rgb) {
    const r = rgb[0] / 255, g = rgb[1] / 255, b = rgb[2] / 255;
    const max = Math.max(r, g, b), min = Math.min(r, g, b), d = max - min;
    let h = 0;
    if (d > 0) {
      if (max === r) h = ((g - b) / d) % 6;
      else if (max === g) h = (b - r) / d + 2;
      else h = (r - g) / d + 4;
      h /= 6;
      if (h < 0) h += 1;
    }
    return { h, s: max === 0 ? 0 : d / max, v: max };
  }

  function scaleRgb(rgb, f) {
    return rgb.map((c) => Math.round(c * clamp(f, 0, 1)));
  }

  function gradientAt(stops, t) {
    if (!stops || !stops.length) return [0, 0, 0];
    if (stops.length === 1) return stops[0].slice();
    const n = stops.length;
    const closed = n > 2 && stops[0][0] === stops[n - 1][0] && stops[0][1] === stops[n - 1][1] && stops[0][2] === stops[n - 1][2];
    const segments = closed ? n - 1 : n;
    const phase = (((t % 1) + 1) % 1) * segments;
    const i = Math.floor(phase) % segments;
    const f = phase - Math.floor(phase);
    const a = stops[i];
    const b = closed ? stops[i + 1] : stops[(i + 1) % n];
    return [
      Math.round(a[0] + (b[0] - a[0]) * f),
      Math.round(a[1] + (b[1] - a[1]) * f),
      Math.round(a[2] + (b[2] - a[2]) * f),
    ];
  }

  function gradientCss(stops) {
    if (!stops || !stops.length) return '#222';
    const list = stops.slice();
    const first = list[0], last = list[list.length - 1];
    if (list.length > 1 && (first[0] !== last[0] || first[1] !== last[1] || first[2] !== last[2])) list.push(first);
    const n = list.length - 1;
    return 'linear-gradient(90deg, ' + list.map((c, i) => `rgb(${c[0]}, ${c[1]}, ${c[2]}) ${(i / n * 100).toFixed(1)}%`).join(', ') + ')';
  }

  function polar(cx, cy, r, deg) {
    const a = deg * Math.PI / 180;
    return [cx + r * Math.cos(a), cy + r * Math.sin(a)];
  }

  function arcPath(cx, cy, r, a0, a1) {
    const [x0, y0] = polar(cx, cy, r, a0), [x1, y1] = polar(cx, cy, r, a1);
    const large = (a1 - a0) > 180 ? 1 : 0;
    return `M ${x0.toFixed(2)} ${y0.toFixed(2)} A ${r} ${r} 0 ${large} 1 ${x1.toFixed(2)} ${y1.toFixed(2)}`;
  }

  // ------------------------------------------------------------------ history

  function loadHistory() {
    try {
      const raw = JSON.parse(localStorage.getItem('sims4-panel-history') || '[]');
      if (Array.isArray(raw)) return raw.filter((h) => typeof h === 'string' && /^#[0-9a-f]{6}$/i.test(h)).slice(0, 9);
    } catch (err) { /* ignore */ }
    return [];
  }

  function saveHistory() {
    try { localStorage.setItem('sims4-panel-history', JSON.stringify(historyColors)); } catch (err) { /* ignore */ }
  }

  function pushHistoryDebounced(rgb) {
    clearTimeout(historyTimer);
    historyTimer = setTimeout(() => {
      const hex = rgbToHex(rgb);
      historyColors = [hex, ...historyColors.filter((h) => h.toLowerCase() !== hex)].slice(0, 9);
      saveHistory();
      renderHistory();
    }, 450);
  }

  // ------------------------------------------------------------------ state sync

  function updateState(patch) {
    if (!S) return;
    localRev += 1;
    Object.assign(S.state, patch);
    renderAll();
    dirty = true;
    if (syncTimer) clearTimeout(syncTimer);
    syncTimer = setTimeout(() => { syncTimer = null; flushNow(); }, 70);
  }

  async function flushNow() {
    if (syncTimer) { clearTimeout(syncTimer); syncTimer = null; }
    if (!dirty || !S) return;
    dirty = false;
    const seq = ++syncSeq;
    try {
      const res = await api('/api/state', { state: S.state });
      if (seq === syncSeq && !dirty) {
        S = res.snapshot;
        renderAll();
      }
    } catch (err) {
      toast(t('toast.error', { message: err.message }), true);
      try {
        const res = await api('/api/state');
        S = res.snapshot;
        renderAll();
      } catch (err2) { /* server unreachable; keep UI as is */ }
    }
  }

  async function doAction(path, body, successMessage) {
    try {
      await flushNow();
      const rev = localRev;
      const res = await api(path, body || {});
      if (res.snapshot) {
        if (localRev === rev) {
          S = res.snapshot;
        } else {
          // A newer local edit happened while this request was in flight: adopt
          // the fresh device/profile/live-preview info but keep the optimistic
          // local state; the scheduled state sync will send it right after.
          const pendingState = S.state;
          S = res.snapshot;
          S.state = pendingState;
        }
        renderAll();
      }
      let message = null;
      if (typeof successMessage === 'function') message = successMessage(S);
      else if (typeof successMessage === 'string') message = successMessage;
      if (message) toast(message);
    } catch (err) {
      toast(t('toast.error', { message: err.message }), true);
    }
  }

  // ------------------------------------------------------------------ static DOM builders

  let segButtons = { brightness: [], effect: [] };
  let presetButtons = {};
  let customInputs = [];
  let cpiTicks = [];
  let cpiScaleButtons = [];
  let pollTickEls = [];
  const mouseWrap = $('#mouseWrap');
  const stage = $('#stage');
  const svBox = $('#svBox');
  const hueBar = $('#hueBar');

  function buildStaticUI() {
    // gauge geometry
    $('#cpiArcBg').setAttribute('d', arcPath(70, 70, 50, 135, 405));
    $('#cpiArc').setAttribute('d', arcPath(70, 70, 50, 135, 405));
    const ticksG = $('#cpiTicks');
    ticksG.innerHTML = '';
    cpiTicks = [];
    S.choices.cpi.forEach((_dpi, i) => {
      const angle = 135 + i * 90;
      const [x1, y1] = polar(70, 70, 58, angle), [x2, y2] = polar(70, 70, 64, angle);
      const line = document.createElementNS('http://www.w3.org/2000/svg', 'line');
      line.setAttribute('x1', x1.toFixed(2)); line.setAttribute('y1', y1.toFixed(2));
      line.setAttribute('x2', x2.toFixed(2)); line.setAttribute('y2', y2.toFixed(2));
      ticksG.appendChild(line);
      cpiTicks.push(line);
    });
    const scale = $('#cpiScale');
    scale.innerHTML = '';
    cpiScaleButtons = [];
    S.choices.cpi.forEach((dpi) => {
      const b = document.createElement('button');
      b.type = 'button'; b.textContent = dpi;
      b.addEventListener('click', () => setCpi(dpi));
      scale.appendChild(b);
      cpiScaleButtons.push({ el: b, dpi });
    });

    // polling ticks
    const pollTicks = $('#pollTicks');
    pollTicks.innerHTML = '';
    pollTickEls = [];
    S.choices.polling.forEach((hz, i) => {
      const sp = document.createElement('span');
      sp.textContent = hz;
      sp.addEventListener('click', () => setPollingIndex(i));
      pollTicks.appendChild(sp);
      pollTickEls.push(sp);
    });
    $('#pollSlider').max = String(S.choices.polling.length - 1);

    // brightness segment
    const bSeg = $('#brightnessSeg');
    bSeg.innerHTML = '';
    segButtons.brightness = [];
    S.choices.brightness.forEach((value) => {
      const b = document.createElement('button');
      b.type = 'button'; b.dataset.value = value; b.textContent = t('brightness.' + value);
      b.addEventListener('click', () => { if (S.state.brightness !== value) updateState({ brightness: value }); });
      bSeg.appendChild(b);
      segButtons.brightness.push(b);
    });

    // effect segment
    const eSeg = $('#effectSeg');
    eSeg.innerHTML = '';
    segButtons.effect = [];
    S.choices.effects.forEach((value) => {
      const b = document.createElement('button');
      b.type = 'button'; b.dataset.value = value; b.textContent = t('effect.' + value);
      b.addEventListener('click', () => { if (S.state.effect !== value) updateState({ effect: value }); });
      eSeg.appendChild(b);
      segButtons.effect.push(b);
    });

    // presets
    const list = $('#presetList');
    list.innerHTML = '';
    presetButtons = {};
    S.presets.forEach((preset) => {
      const b = document.createElement('button');
      b.type = 'button'; b.className = 'preset-item'; b.dataset.preset = preset.name;
      const strip = document.createElement('span');
      strip.className = 'preset-strip';
      strip.style.background = gradientCss(preset.stops);
      const name = document.createElement('span');
      name.className = 'preset-name';
      name.textContent = t('presets.' + preset.name + '.label', null) !== 'presets.' + preset.name + '.label'
        ? t('presets.' + preset.name + '.label') : preset.label;
      const desc = document.createElement('span');
      desc.className = 'preset-desc';
      const summaryKey = 'presets.' + preset.name + '.summary';
      desc.textContent = t(summaryKey) !== summaryKey ? t(summaryKey) : preset.summary;
      b.append(strip, name, desc);
      b.addEventListener('click', () => { if (S.state.preset !== preset.name) updateState({ preset: preset.name, effect: 'colorshift' }); });
      list.appendChild(b);
      presetButtons[preset.name] = { el: b, strip };
    });

    buildCustomStops();
  }

  function buildCustomStops() {
    const wrap = $('#customStops');
    wrap.innerHTML = '';
    customInputs = [];
    const stops = S.state.custom_colors;
    stops.forEach((rgb, i) => {
      const label = document.createElement('label');
      label.className = 'stop';
      const input = document.createElement('input');
      input.type = 'color'; input.value = rgbToHex(rgb); input.dataset.stop = String(i);
      input.setAttribute('aria-label', t('led.stop_aria', { n: i + 1 }));
      input.addEventListener('input', () => {
        const parsed = hexToRgb(input.value);
        if (!parsed || !S) return;
        const next = S.state.custom_colors.map((c) => c.slice());
        while (next.length <= i) next.push([0, 0, 0]);
        next[i] = parsed;
        updateState({ custom_colors: next, preset: 'custom', effect: 'colorshift' });
      });
      const span = document.createElement('span');
      span.textContent = t('led.stop_label', { n: i + 1 });
      label.append(input, span);
      wrap.appendChild(label);
      customInputs.push({ input, index: i });
    });
  }

  // ------------------------------------------------------------------ render

  function renderAll() {
    if (!S) return;
    renderHeader();
    renderProfiles();
    renderActions();
    renderView();
    renderGauge();
    renderPolling();
    renderLive();
    renderStatus();
    renderDialog();
    tickLedPreview();
  }

  function renderHeader() {
    $('#configHeading').textContent = String(S.current_profile || 'The Sims 4 Config').toUpperCase();
    document.title = `${S.current_profile} - ${t('titlebar.page_title')}`;
  }

  function renderProfiles() {
    const ul = $('#profileList');
    ul.innerHTML = '';
    S.profiles.forEach((name) => {
      const li = document.createElement('li');
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'profile-btn' + (name === S.current_profile ? ' active' : '');
      const diamond = document.createElement('span');
      diamond.className = 'diamond'; diamond.textContent = '◆';
      const label = document.createElement('span');
      label.className = 'profile-name'; label.textContent = name;
      btn.append(diamond, label);
      btn.addEventListener('click', () => {
        if (name !== S.current_profile) {
          doAction('/api/profiles/select', { name }, (snap) => t('toast.profile_selected', { name: snap.current_profile }));
        }
      });
      li.appendChild(btn);
      if (name !== S.current_profile) {
        const del = document.createElement('button');
        del.type = 'button'; del.className = 'profile-del'; del.textContent = '✕';
        del.title = t('sidebar.delete_title'); del.setAttribute('aria-label', t('sidebar.delete_aria', { name }));
        del.addEventListener('click', (e) => {
          e.stopPropagation();
          if (window.confirm(t('sidebar.delete_confirm', { name }))) doAction('/api/profiles/delete', { name }, t('toast.profile_deleted'));
        });
        li.appendChild(del);
      }
      ul.appendChild(li);
    });
  }

  function renderActions() {
    $$('.action-row').forEach((row) => row.classList.toggle('active', row.dataset.target === selectedAction));
    $$('.hotspot[data-target]').forEach((hs) => hs.classList.toggle('active', hs.dataset.target === selectedAction));
  }

  function renderView() {
    mouseWrap.classList.toggle('show-top', view === 'top');
    mouseWrap.classList.toggle('show-left', view === 'left');
    $$('.view-btn').forEach((b) => b.classList.toggle('active', b.dataset.view === view));
    ['top', 'left'].forEach((v) => $$(`.view-${v} .hotspot[data-target]`).forEach((hs) => hs.classList.toggle('active', hs.dataset.target === selectedAction)));
  }

  function renderGauge() {
    const choices = S.choices.cpi;
    const idx = Math.max(0, choices.indexOf(S.state.cpi));
    const angle = 135 + idx * 90;
    $('#cpiNeedle').setAttribute('transform', `rotate(${(angle + 90).toFixed(1)} 70 70)`);
    $('#cpiValue').textContent = String(S.state.cpi);
    const gauge = $('#cpiGauge');
    gauge.setAttribute('aria-valuenow', String(S.state.cpi));
    gauge.setAttribute('aria-valuetext', t('cpi.valuetext', { dpi: S.state.cpi }));
    cpiTicks.forEach((line, i) => line.classList.toggle('active', i === idx));
    cpiScaleButtons.forEach(({ el, dpi }) => el.classList.toggle('active', dpi === S.state.cpi));
  }

  function drawPollWave(idx) {
    const cycles = [3, 5, 8][idx] || 5;
    const W = 224, H = 64, high = 14, low = 50;
    const period = W / cycles;
    let d = `M 0 ${low}`;
    for (let c = 0; c < cycles; c++) {
      const xm = c * period + period / 2;
      const x1 = (c + 1) * period;
      d += ` H ${xm.toFixed(2)} V ${high} H ${x1.toFixed(2)} V ${low}`;
    }
    let grid = '';
    for (let g = 1; g < 4; g++) {
      const x = (W / 4) * g;
      grid += `<line x1="${x}" y1="0" x2="${x}" y2="${H}" stroke="#26282b" stroke-width="1"/>`;
    }
    $('#pollWave').innerHTML = grid + `<path d="${d}" fill="none" stroke="#ff6a00" stroke-width="2" stroke-linejoin="miter"/>`;
  }

  function setPollingIndex(index) {
    if (!S) return;
    index = clamp(index, 0, S.choices.polling.length - 1);
    const hz = S.choices.polling[index];
    if (hz !== S.state.polling) updateState({ polling: hz });
  }

  function setCpi(dpi) {
    if (!S || !S.choices.cpi.includes(dpi) || dpi === S.state.cpi) return;
    updateState({ cpi: dpi });
  }

  function stepCpi(delta) {
    if (!S) return;
    const idx = S.choices.cpi.indexOf(S.state.cpi);
    setCpi(S.choices.cpi[clamp(idx + delta, 0, S.choices.cpi.length - 1)]);
  }

  function renderPolling() {
    const choices = S.choices.polling;
    const idx = Math.max(0, choices.indexOf(S.state.polling));
    const slider = $('#pollSlider');
    slider.value = String(idx);
    slider.style.setProperty('--fill', `${(idx / Math.max(1, choices.length - 1)) * 100}%`);
    slider.setAttribute('aria-valuetext', t('polling.valuetext', { hz: S.state.polling }));
    $('#pollValue').textContent = String(S.state.polling);
    pollTickEls.forEach((el, i) => el.classList.toggle('active', i === idx));
    drawPollWave(idx);
  }

  function renderLive() {
    const btn = $('#liveBtn');
    btn.classList.toggle('on', S.live_preview);
    btn.classList.toggle('off', !S.live_preview);
    btn.setAttribute('aria-pressed', String(S.live_preview));
    $('#liveLabel').textContent = S.live_preview ? t('bar.live_on') : t('bar.live_off');
  }

  function renderStatus() {
    const d = S.device;
    $('#statusDot').className = 'status-dot ' + (d.online ? 'on' : 'off');
    let text;
    if (d.online) {
      text = d.dry_run ? t('device.connected_dry') : t('device.connected');
      if (d.firmware) text += ` · ${t('device.fw', { fw: d.firmware })}`;
    } else {
      text = t('device.offline');
    }
    $('#deviceText').textContent = text;
    $('#devicePill').title = [d.path || '', d.error || ''].filter(Boolean).join(' — ');
    let note = '';
    if (!d.online) note = d.error ? t('status.offline_error', { error: d.error }) : t('status.offline');
    else if (!S.live_preview) note = S.applied ? t('status.live_off') : t('status.staged');
    else if (S.state.effect === 'colorshift') note = t('status.streaming');
    $('#statusText').textContent = note;
    $('#reconnectBtn').hidden = !!d.online;
  }

  function renderHistory() {
    const wrap = $('#history');
    wrap.innerHTML = '';
    for (let i = 0; i < 9; i++) {
      const hex = historyColors[i];
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'swatch' + (hex ? '' : ' empty');
      if (hex) {
        b.style.background = hex;
        b.title = hex;
        b.setAttribute('aria-label', t('led.recent_use_aria', { hex }));
        b.addEventListener('click', () => applyHexColor(hex));
      } else {
        b.tabIndex = -1;
        b.setAttribute('aria-hidden', 'true');
      }
      wrap.appendChild(b);
    }
  }

  function syncHsvFromState(force = false) {
    const active = document.activeElement;
    const editingInput = active && active.closest && active.closest('.fields');
    if (force || (!dragging() && !editingInput)) {
      hsv = rgbToHsv(S.state.color);
    }
  }

  function renderDialog() {
    const st = S.state;
    // segments
    segButtons.brightness.forEach((b) => b.classList.toggle('active', b.dataset.value === st.brightness));
    segButtons.effect.forEach((b) => b.classList.toggle('active', b.dataset.value === st.effect));

    const hintKey = 'led.effect_hint_' + st.effect;
    $('#effectHint').textContent = t(hintKey) !== hintKey ? t(hintKey) : '';

    const shiftBlock = $('#shiftBlock');
    shiftBlock.classList.toggle('shift-block-hidden', st.effect !== 'colorshift');
    const customWrap = $('#customStops');
    customWrap.hidden = !(st.effect === 'colorshift' && st.preset === 'custom');

    Object.entries(presetButtons).forEach(([name, { el, strip }]) => {
      el.classList.toggle('active', st.preset === name);
      if (name === 'custom') strip.style.background = gradientCss(st.custom_colors);
    });

    // custom stop inputs: sync values unless the user is interacting with that input
    customInputs.forEach(({ input, index }) => {
      if (document.activeElement !== input) {
        const rgb = st.custom_colors[index];
        if (rgb) input.value = rgbToHex(rgb);
      }
    });

    // picker column enabled only for steady effect
    const pickerCol = $('#pickerCol');
    const pickerDisabled = st.effect !== 'steady';
    pickerCol.classList.toggle('disabled', pickerDisabled);
    const pickerHint = $('#pickerHint');
    if (st.effect === 'colorshift') pickerHint.textContent = t('led.picker_disabled_cs');
    else if (st.effect === 'off') pickerHint.textContent = t('led.picker_disabled_off');
    else pickerHint.textContent = t('led.picker_hint_steady');

    // picker visuals
    syncHsvFromState(false);
    svBox.style.setProperty('--hue', (hsv.h * 360).toFixed(1));
    $('#svSelector').style.left = `${(hsv.s * 100).toFixed(1)}%`;
    $('#svSelector').style.top = `${((1 - hsv.v) * 100).toFixed(1)}%`;
    $('#hueKnob').style.top = `${(hsv.h * 100).toFixed(1)}%`;

    const active = document.activeElement;
    const setIfIdle = (el, value) => { if (el !== active) el.value = value; };
    setIfIdle($('#inR'), String(st.color[0]));
    setIfIdle($('#inG'), String(st.color[1]));
    setIfIdle($('#inB'), String(st.color[2]));
    setIfIdle($('#inHex'), rgbToHex(st.color).slice(1));

    renderHistory();
  }

  function tickLedPreview() {
    if (!S) return;
    const st = S.state;
    let rgb = [0, 0, 0];
    if (st.effect === 'steady') {
      rgb = scaleRgb(st.color, S.brightness_factors[st.brightness]);
    } else if (st.effect === 'colorshift') {
      const preset = S.presets.find((p) => p.name === st.preset) || S.presets[0];
      const stops = st.preset === 'custom' ? st.custom_colors : preset.stops;
      const period = preset.period || 22;
      const t = (performance.now() / 1000) / period;
      rgb = scaleRgb(gradientAt(stops, t), S.brightness_factors[st.brightness]);
    }
    const css = `rgb(${rgb[0]}, ${rgb[1]}, ${rgb[2]})`;
    stage.style.setProperty('--led', css);
    document.documentElement.style.setProperty('--led', css);
    document.documentElement.style.setProperty('--led-raw', rgbToHex(st.color));
  }

  // ------------------------------------------------------------------ color picker interactions

  function applyHsv() {
    const rgb = hsvToRgb(hsv.h, hsv.s, hsv.v);
    updateState({ color: rgb });
    pushHistoryDebounced(rgb);
  }

  function handleSvPointer(e) {
    const rect = svBox.getBoundingClientRect();
    hsv.s = clamp((e.clientX - rect.left) / rect.width, 0, 1);
    hsv.v = clamp(1 - (e.clientY - rect.top) / rect.height, 0, 1);
    applyHsv();
  }

  function handleHuePointer(e) {
    const rect = hueBar.getBoundingClientRect();
    hsv.h = clamp((e.clientY - rect.top) / rect.height, 0, 1);
    applyHsv();
  }

  function applyHexColor(text) {
    const rgb = hexToRgb(text);
    if (!rgb) return false;
    hsv = rgbToHsv(rgb);
    updateState({ color: rgb });
    const hex = rgbToHex(rgb);
    historyColors = [hex, ...historyColors.filter((h) => h.toLowerCase() !== hex)].slice(0, 9);
    saveHistory();
    renderHistory();
    return true;
  }

  function bindColorInputs() {
    svBox.addEventListener('pointerdown', (e) => {
      if (S.state.effect !== 'steady') return;
      e.preventDefault();
      pickerDragging = true;
      try { svBox.setPointerCapture(e.pointerId); } catch (err) { /* ignore */ }
      handleSvPointer(e);
    });
    svBox.addEventListener('pointermove', (e) => { if (pickerDragging) handleSvPointer(e); });
    const endSv = (e) => {
      if (!pickerDragging) return;
      pickerDragging = false;
      try { svBox.releasePointerCapture(e.pointerId); } catch (err) { /* ignore */ }
      renderAll();
    };
    svBox.addEventListener('pointerup', endSv);
    svBox.addEventListener('pointercancel', endSv);

    hueBar.addEventListener('pointerdown', (e) => {
      if (S.state.effect !== 'steady') return;
      e.preventDefault();
      hueDragging = true;
      try { hueBar.setPointerCapture(e.pointerId); } catch (err) { /* ignore */ }
      handleHuePointer(e);
    });
    hueBar.addEventListener('pointermove', (e) => { if (hueDragging) handleHuePointer(e); });
    const endHue = (e) => {
      if (!hueDragging) return;
      hueDragging = false;
      try { hueBar.releasePointerCapture(e.pointerId); } catch (err) { /* ignore */ }
      renderAll();
    };
    hueBar.addEventListener('pointerup', endHue);
    hueBar.addEventListener('pointercancel', endHue);

    const channels = [['#inR', 0], ['#inG', 1], ['#inB', 2]];
    channels.forEach(([sel, index]) => {
      const input = $(sel);
      input.addEventListener('change', () => {
        const value = Number(input.value);
        if (!Number.isFinite(value)) { renderAll(); return; }
        const next = S.state.color.slice();
        next[index] = clamp(Math.round(value), 0, 255);
        hsv = rgbToHsv(next);
        updateState({ color: next });
        pushHistoryDebounced(next);
      });
      input.addEventListener('keydown', (e) => { if (e.key === 'Enter') input.blur(); });
    });
    const hexInput = $('#inHex');
    hexInput.addEventListener('change', () => {
      if (!applyHexColor(hexInput.value)) {
        hexInput.value = rgbToHex(S.state.color).slice(1);
        toast(t('toast.bad_color'), true);
      }
    });
    hexInput.addEventListener('keydown', (e) => { if (e.key === 'Enter') hexInput.blur(); });
  }

  // ------------------------------------------------------------------ dialog open/close

  function openLedDialog() {
    const backdrop = $('#modalBackdrop');
    if (!backdrop.hidden) return;
    modalLastFocus = document.activeElement;
    syncHsvFromState(true);
    backdrop.hidden = false;
    renderDialog();
    $('#ledClose').focus();
  }

  function closeLedDialog() {
    const backdrop = $('#modalBackdrop');
    if (backdrop.hidden) return;
    backdrop.hidden = true;
    if (modalLastFocus && modalLastFocus.focus) modalLastFocus.focus();
  }

  // ------------------------------------------------------------------ event wiring

  function bindEvents() {
    $$('.view-btn').forEach((b) => b.addEventListener('click', () => { view = b.dataset.view; renderView(); }));

    document.addEventListener('click', (e) => {
      const ledTrigger = e.target.closest && e.target.closest('[data-open-led]');
      if (ledTrigger) { openLedDialog(); return; }
      const hotspot = e.target.closest && e.target.closest('.hotspot[data-target]');
      if (hotspot) toggleAction(hotspot.dataset.target);
    });
    document.addEventListener('keydown', (e) => {
      const backdrop = $('#modalBackdrop');
      if (e.key === 'Escape' && !backdrop.hidden) { closeLedDialog(); return; }
      const t = e.target;
      if (t && t.matches) {
        if ((e.key === 'Enter' || e.key === ' ') && t.matches('[data-open-led]')) { e.preventDefault(); openLedDialog(); return; }
        if ((e.key === 'Enter' || e.key === ' ') && t.matches('.hotspot[data-target]')) { e.preventDefault(); toggleAction(t.dataset.target); return; }
        if (document.activeElement === $('#cpiGauge')) {
          if (e.key === 'ArrowLeft' || e.key === 'ArrowDown') { e.preventDefault(); stepCpi(-1); }
          if (e.key === 'ArrowRight' || e.key === 'ArrowUp') { e.preventDefault(); stepCpi(1); }
        }
      }
    });

    $$('.action-row').forEach((row) => row.addEventListener('click', () => toggleAction(row.dataset.target)));

    $('#cpiPrev').addEventListener('click', () => stepCpi(-1));
    $('#cpiNext').addEventListener('click', () => stepCpi(1));
    $('#cpiGauge').addEventListener('click', (e) => {
      if (!S) return;
      const svg = $('#cpiGauge');
      const rect = svg.getBoundingClientRect();
      const x = (e.clientX - rect.left) / rect.width * 140 - 70;
      const y = (e.clientY - rect.top) / rect.height * 140 - 70;
      if (Math.hypot(x, y) < 18) return;
      let ang = Math.atan2(y, x) * 180 / Math.PI;
      if (ang < 0) ang += 360;
      // The live arc runs from 135 deg (400 DPI) through the top to 405 deg (=45 deg, 1600 DPI).
      if (ang <= 45) ang += 360;                       // bottom-right quadrant belongs to the end of the arc
      else if (ang > 45 && ang < 135) ang = ang < 90 ? 135 : 405;  // gap at the bottom: snap to nearest end
      const frac = clamp((ang - 135) / 270, 0, 1);
      const idx = Math.round(frac * (S.choices.cpi.length - 1));
      setCpi(S.choices.cpi[idx]);
    });

    const slider = $('#pollSlider');
    slider.addEventListener('input', () => setPollingIndex(Number(slider.value)));

    $('#liveBtn').addEventListener('click', () => doAction('/api/live-preview', { on: !S.live_preview },
      (snap) => snap.live_preview ? t('toast.live_on') : t('toast.live_off')));
    $('#saveBtn').addEventListener('click', () => doAction('/api/save', {},
      (snap) => snap.device.online ? t('toast.saved') : t('toast.save_offline')));
    $('#revertBtn').addEventListener('click', () => doAction('/api/revert', {}, t('toast.reverted')));
    $('#reconnectBtn').addEventListener('click', () => doAction('/api/reconnect', {},
      (snap) => snap.device.online ? t('toast.reconnected') : t('toast.still_offline', { error: snap.device.error || 'no device' })));
    $('#configsBtn').addEventListener('click', () => {
      sidebarCollapsed = !sidebarCollapsed;
      $('#app').classList.toggle('sidebar-collapsed', sidebarCollapsed);
      $('#configsBtn').setAttribute('aria-pressed', String(sidebarCollapsed));
    });
    $('#newProfileBtn').addEventListener('click', () => {
      if (!S) return;
      const suggestion = `${t('sidebar.custom_name')} ${S.profiles.length}`;
      const name = window.prompt(t('sidebar.new_prompt'), suggestion);
      if (name === null) return;
      doAction('/api/profiles/new', { name: name.trim() ? name.trim() : null },
        (snap) => t('toast.profile_created', { name: snap.current_profile }));
    });

    $('#ledClose').addEventListener('click', closeLedDialog);
    $('#ledDone').addEventListener('click', closeLedDialog);
    $('#modalBackdrop').addEventListener('mousedown', (e) => { if (e.target === $('#modalBackdrop')) closeLedDialog(); });

    bindColorInputs();
  }

  function toggleAction(target) {
    selectedAction = selectedAction === target ? null : target;
    renderActions();
  }

  // ------------------------------------------------------------------ boot

  async function init() {
    try {
      await initI18n();
    } catch (err) {
      console.warn('sims4-panel: i18n init failed', err);
      enData = {};
      localeData = {};
    }
    buildLanguageSelect();
    try {
      const res = await api('/api/state');
      S = res.snapshot;
    } catch (err) {
      $('#deviceText').textContent = 'panel server unreachable';
      toast(t('toast.error', { message: err.message }), true);
      return;
    }
    buildStaticUI();
    renderAll();
    bindEvents();
    setInterval(tickLedPreview, 80);
  }

  init();
})();