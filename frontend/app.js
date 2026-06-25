/* Log Monitor frontend. Vanilla JS, no build step. */

const API_BASE = window.location.protocol === 'file:' ? 'http://127.0.0.1:8000' : '';
const apiUrl = (path) => `${API_BASE}${path}`;

const API = {
  overview: () => fetch(apiUrl('/dashboard/overview')).then(handle),
  logs: (params) => fetch(apiUrl('/logs?' + new URLSearchParams(params))).then(handle),
  stats: (hours) => fetch(apiUrl(`/logs/stats?hours=${hours}`)).then(handle),
  alerts: (params) => fetch(apiUrl('/alerts?' + new URLSearchParams(params))).then(handle),
  resolveAlert: (id) => fetch(apiUrl(`/alerts/${id}/resolve`), { method: 'POST' }).then(handle),
  report: (days) => fetch(apiUrl(`/reports/summary?days=${days}`)).then(handle),
  simStart: (rate) => fetch(apiUrl(`/simulator/start?rate=${rate}`), { method: 'POST' }).then(handle),
  simStop: () => fetch(apiUrl('/simulator/stop'), { method: 'POST' }).then(handle),
  simBurst: (n) => fetch(apiUrl(`/simulator/burst?count=${n}`), { method: 'POST' }).then(handle),
  health: () => fetch(apiUrl('/health')).then(handle),
};

async function handle(response) {
  if (!response.ok) {
    let detail = `HTTP ${response.status}`;
    try {
      const payload = await response.json();
      if (payload.detail) detail = payload.detail;
    } catch {}
    throw new Error(detail);
  }
  return response.json();
}

const state = {
  view: 'overview',
  logs: { level: '', search: '', offset: 0, limit: 50, total: 0 },
  alerts: { severity: '', resolved: '', offset: 0, limit: 50, total: 0 },
  pollHandle: null,
};

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

function escapeHtml(value) {
  return (value ?? '').toString()
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function fmtTime(iso) {
  if (!iso) return '-';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  const pad = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
}

function fmtRel(iso) {
  if (!iso) return '-';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '-';
  const sec = Math.max(0, Math.round((Date.now() - d.getTime()) / 1000));
  if (sec < 5) return 'just now';
  if (sec < 60) return `${sec}s ago`;
  if (sec < 3600) return `${Math.floor(sec / 60)}m ago`;
  if (sec < 86400) return `${Math.floor(sec / 3600)}h ago`;
  return `${Math.floor(sec / 86400)}d ago`;
}

function toast(message, kind = '') {
  const el = document.createElement('div');
  el.className = `toast ${kind}`;
  el.textContent = message;
  $('#toastWrap').appendChild(el);
  setTimeout(() => el.remove(), 3200);
}

function setStatus(kind, label) {
  const dot = $('#statusDot');
  dot.classList.remove('ok', 'err', 'warn');
  if (kind) dot.classList.add(kind);
  $('#statusLabel').textContent = label;
}

const VIEW_TITLES = {
  overview: ['Overview', 'Live system health and recent activity'],
  logs: ['Logs', 'Search and filter captured log lines'],
  alerts: ['Alerts', 'Issues detected by pattern and rate rules'],
  reports: ['Reports', 'Aggregated metrics and error distribution'],
};

function showView(name) {
  state.view = name;
  $$('.view').forEach((view) => view.classList.add('hidden'));
  $(`#view-${name}`).classList.remove('hidden');
  $$('.nav-item').forEach((item) => item.classList.toggle('active', item.dataset.view === name));
  const [title, subtitle] = VIEW_TITLES[name] || [name, ''];
  $('#viewTitle').textContent = title;
  $('#viewSub').textContent = subtitle;

  if (name === 'overview') refreshOverview();
  if (name === 'logs') refreshLogs();
  if (name === 'alerts') refreshAlerts();
  if (name === 'reports') refreshReport();
}

$$('[data-view]').forEach((link) => {
  link.addEventListener('click', (event) => {
    event.preventDefault();
    showView(link.dataset.view);
  });
});

async function refreshOverview() {
  try {
    const data = await API.overview();
    const levels = data.level_counts || {};
    const errorTotal = (levels.ERROR || 0) + (levels.CRITICAL || 0) + (levels.FATAL || 0);

    $('#kpiTotal').textContent = (data.total_logs ?? 0).toLocaleString();
    $('#kpiError').textContent = errorTotal.toLocaleString();
    $('#kpiWarn').textContent = (levels.WARNING || 0).toLocaleString();
    $('#kpiErrorRate').textContent = `${data.error_rate_60m ?? 0}%`;
    $('#kpiLast').textContent = `last: ${fmtRel(data.last_log_timestamp)}`;
    $('#watcherState').textContent = data.watcher_running ? 'Running' : 'Stopped';
    $('#simState').textContent = data.simulator_running ? 'Running' : 'Idle';

    renderHourlyChart();
    renderDonut(levels);
    renderRecentLogs(data.recent_logs || []);
    renderRecentAlerts(data.recent_alerts || []);
    setStatus(data.watcher_running ? 'ok' : 'warn', data.watcher_running ? 'Live' : 'Watcher stopped');
  } catch (error) {
    setStatus('err', 'API error');
    console.error(error);
  }
}

function renderRecentLogs(logs) {
  const body = $('#recentLogsBody');
  if (!logs.length) {
    body.innerHTML = '<tr><td colspan="3" class="empty">No logs yet. Start the simulator to stream activity.</td></tr>';
    return;
  }
  body.innerHTML = logs.map((log) => `
    <tr>
      <td class="ts">${fmtTime(log.timestamp)}</td>
      <td><span class="lvl lvl-${escapeHtml(log.level)}">${escapeHtml(log.level)}</span></td>
      <td class="col-msg"><span class="msg">${escapeHtml(log.message)}</span></td>
    </tr>
  `).join('');
}

function renderRecentAlerts(alerts) {
  const body = $('#recentAlertsBody');
  if (!alerts.length) {
    body.innerHTML = '<tr><td colspan="4" class="empty">No alerts. The system is quiet.</td></tr>';
    return;
  }
  body.innerHTML = alerts.map((alert) => `
    <tr>
      <td class="ts">${fmtTime(alert.timestamp)}</td>
      <td><span class="sev sev-${escapeHtml(alert.severity)}">${escapeHtml(alert.severity)}</span></td>
      <td>${escapeHtml(alert.alert_type)}</td>
      <td class="col-msg"><span class="msg">${escapeHtml(alert.message)}</span></td>
    </tr>
  `).join('');
}

const COLORS = {
  INFO: '#2563eb',
  DEBUG: '#64748b',
  WARNING: '#d97706',
  ERROR: '#dc2626',
  CRITICAL: '#7f1d1d',
  FATAL: '#7f1d1d',
  UNKNOWN: '#9ca3af',
};

async function renderHourlyChart() {
  try {
    const stats = await API.stats(24);
    const data = stats.hourly_breakdown || [];
    const svg = $('#hourlyChart');
    svg.innerHTML = '';
    const W = 600;
    const H = 220;
    const padL = 36;
    const padR = 10;
    const padT = 10;
    const padB = 28;
    const innerW = W - padL - padR;
    const innerH = H - padT - padB;

    if (!data.length) {
      svgText(svg, W / 2, H / 2, 'No activity yet', '#7a8493', 12);
      return;
    }

    const totals = data.map((item) => item.total || 0);
    const max = Math.max(10, ...totals);
    const xStep = innerW / Math.max(data.length, 1);

    for (let i = 0; i <= 4; i += 1) {
      const y = padT + (innerH * i / 4);
      svgLine(svg, padL, y, W - padR, y, '#e7eaf0');
      svgText(svg, padL - 6, y + 3, Math.round(max * (1 - i / 4)), '#7a8493', 10, 'end');
    }

    const levels = ['CRITICAL', 'ERROR', 'WARNING', 'INFO', 'DEBUG', 'UNKNOWN'];
    const barW = Math.max(4, Math.min(28, xStep - 5));

    data.forEach((item, index) => {
      let stack = 0;
      levels.forEach((level) => {
        const statsForHour = item.stats || {};
        const value = statsForHour[level.toLowerCase()] ?? statsForHour[level] ?? 0;
        if (!value) return;
        const x = padL + xStep * index + (xStep - barW) / 2;
        const y = padT + innerH - (innerH * (stack + value) / max);
        const h = Math.max(1, innerH * value / max);
        svgRect(svg, x, y, barW, h, COLORS[level] || COLORS.UNKNOWN);
        stack += value;
      });
    });

    data.forEach((item, index) => {
      if (index % Math.max(1, Math.floor(data.length / 6)) !== 0) return;
      const x = padL + xStep * index + xStep / 2;
      const label = (item.hour || '').slice(-5) || item.hour || '';
      svgText(svg, x, H - 8, label, '#7a8493', 10, 'middle');
    });
  } catch (error) {
    console.warn('chart:', error);
  }
}

function svgText(svg, x, y, value, fill, size, anchor = 'middle') {
  const text = document.createElementNS('http://www.w3.org/2000/svg', 'text');
  text.setAttribute('x', x);
  text.setAttribute('y', y);
  text.setAttribute('fill', fill);
  text.setAttribute('font-size', size);
  text.setAttribute('text-anchor', anchor);
  text.textContent = value;
  svg.appendChild(text);
}

function svgLine(svg, x1, y1, x2, y2, stroke) {
  const line = document.createElementNS('http://www.w3.org/2000/svg', 'line');
  line.setAttribute('x1', x1);
  line.setAttribute('y1', y1);
  line.setAttribute('x2', x2);
  line.setAttribute('y2', y2);
  line.setAttribute('stroke', stroke);
  svg.appendChild(line);
}

function svgRect(svg, x, y, width, height, fill) {
  const rect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
  rect.setAttribute('x', x);
  rect.setAttribute('y', y);
  rect.setAttribute('width', width);
  rect.setAttribute('height', height);
  rect.setAttribute('fill', fill);
  rect.setAttribute('rx', '3');
  svg.appendChild(rect);
}

function renderDonut(levelCounts) {
  const svg = $('#donutChart');
  const legend = $('#donutLegend');
  svg.innerHTML = '';
  legend.innerHTML = '';

  const total = Object.values(levelCounts).reduce((sum, value) => sum + value, 0);
  if (!total) {
    svgText(svg, 100, 100, 'No data', '#7a8493', 12);
    return;
  }

  const items = ['CRITICAL', 'ERROR', 'WARNING', 'INFO', 'DEBUG', 'UNKNOWN']
    .map((key) => ({ key, value: levelCounts[key] || 0 }))
    .filter((item) => item.value > 0);

  const cx = 100;
  const cy = 100;
  const r = 70;
  const ir = 48;
  let angle = -Math.PI / 2;

  items.forEach((item) => {
    const fraction = item.value / total;
    const a1 = angle;
    const a2 = angle + fraction * Math.PI * 2;
    const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    path.setAttribute('d', donutPath(cx, cy, r, ir, a1, a2));
    path.setAttribute('fill', COLORS[item.key] || COLORS.UNKNOWN);
    path.setAttribute('stroke', '#ffffff');
    path.setAttribute('stroke-width', '2');
    svg.appendChild(path);
    angle = a2;

    const row = document.createElement('div');
    row.className = 'legend-row';
    row.innerHTML = `
      <div class="legend-left">
        <span class="legend-swatch" style="background:${COLORS[item.key] || COLORS.UNKNOWN}"></span>
        <span>${item.key}</span>
      </div>
      <span class="legend-count">${item.value.toLocaleString()}</span>
    `;
    legend.appendChild(row);
  });

  svgText(svg, cx, cy - 2, total.toLocaleString(), '#0f172a', 22);
  svgText(svg, cx, cy + 16, 'logs', '#5b6472', 10);
}

function donutPath(cx, cy, r, ir, a1, a2) {
  const large = (a2 - a1) > Math.PI ? 1 : 0;
  const x1 = cx + r * Math.cos(a1);
  const y1 = cy + r * Math.sin(a1);
  const x2 = cx + r * Math.cos(a2);
  const y2 = cy + r * Math.sin(a2);
  const x3 = cx + ir * Math.cos(a2);
  const y3 = cy + ir * Math.sin(a2);
  const x4 = cx + ir * Math.cos(a1);
  const y4 = cy + ir * Math.sin(a1);
  return `M ${x1} ${y1} A ${r} ${r} 0 ${large} 1 ${x2} ${y2} L ${x3} ${y3} A ${ir} ${ir} 0 ${large} 0 ${x4} ${y4} Z`;
}

async function refreshLogs() {
  const params = { limit: state.logs.limit, offset: state.logs.offset };
  if (state.logs.level) params.level = state.logs.level;
  if (state.logs.search) params.search = state.logs.search;

  try {
    const data = await API.logs(params);
    state.logs.total = data.total || 0;
    $('#logsTotal').textContent = `${state.logs.total.toLocaleString()} entries`;
    updatePager('logs', data);

    const body = $('#logsBody');
    if (!data.logs.length) {
      body.innerHTML = '<tr><td colspan="4" class="empty">No logs match these filters.</td></tr>';
      return;
    }

    body.innerHTML = data.logs.map((log) => `
      <tr>
        <td class="ts">${fmtTime(log.timestamp)}</td>
        <td><span class="lvl lvl-${escapeHtml(log.level)}">${escapeHtml(log.level)}</span></td>
        <td>${escapeHtml(log.source || '')}</td>
        <td class="col-msg"><span class="msg">${escapeHtml(log.message)}</span></td>
      </tr>
    `).join('');
  } catch (error) {
    toast(`Failed to load logs: ${error.message}`, 'error');
  }
}

function updatePager(kind, data) {
  const total = data.total || 0;
  const offset = data.offset || 0;
  const limit = data.limit || state[kind].limit;
  const start = total === 0 ? 0 : offset + 1;
  const end = Math.min(total, offset + limit);
  $(`#${kind}Pager`).textContent = `${start}-${end} of ${total.toLocaleString()}`;
  $(`#${kind}Prev`).disabled = offset <= 0;
  $(`#${kind}Next`).disabled = end >= total;
}

$('#logSearch').addEventListener('input', (event) => {
  state.logs.search = event.target.value;
  state.logs.offset = 0;
  refreshLogs();
});

$$('#logLevelChips .chip').forEach((chip) => chip.addEventListener('click', () => {
  $$('#logLevelChips .chip').forEach((item) => item.classList.remove('active'));
  chip.classList.add('active');
  state.logs.level = chip.dataset.level;
  state.logs.offset = 0;
  refreshLogs();
}));

$('#logsRefresh').addEventListener('click', refreshLogs);
$('#logsPrev').addEventListener('click', () => {
  state.logs.offset = Math.max(0, state.logs.offset - state.logs.limit);
  refreshLogs();
});
$('#logsNext').addEventListener('click', () => {
  if (state.logs.offset + state.logs.limit >= state.logs.total) return;
  state.logs.offset += state.logs.limit;
  refreshLogs();
});

async function refreshAlerts() {
  const params = { limit: state.alerts.limit, offset: state.alerts.offset };
  if (state.alerts.severity) params.severity = state.alerts.severity;
  if (state.alerts.resolved !== '') params.resolved = state.alerts.resolved;

  try {
    const data = await API.alerts(params);
    state.alerts.total = data.total || 0;
    $('#alertsTotal').textContent = `${state.alerts.total.toLocaleString()} alerts`;
    updatePager('alerts', data);

    const body = $('#alertsBody');
    if (!data.alerts.length) {
      body.innerHTML = '<tr><td colspan="6" class="empty">No alerts.</td></tr>';
      return;
    }

    body.innerHTML = data.alerts.map((alert) => `
      <tr data-id="${alert.id}">
        <td class="ts">${fmtTime(alert.timestamp)}</td>
        <td><span class="sev sev-${escapeHtml(alert.severity)}">${escapeHtml(alert.severity)}</span></td>
        <td>${escapeHtml(alert.alert_type)}</td>
        <td class="col-msg"><span class="msg">${escapeHtml(alert.message)}</span></td>
        <td>${alert.resolved ? '<span class="pill pill-resolved">Resolved</span>' : '<span class="pill pill-open">Open</span>'}</td>
        <td>${alert.resolved ? '' : `<button class="resolve-btn" data-id="${alert.id}">Resolve</button>`}</td>
      </tr>
    `).join('');

    $$('.resolve-btn', body).forEach((button) => button.addEventListener('click', async () => {
      button.disabled = true;
      try {
        await API.resolveAlert(button.dataset.id);
        toast('Alert resolved', 'ok');
        refreshAlerts();
      } catch (error) {
        toast(`Resolve failed: ${error.message}`, 'error');
        button.disabled = false;
      }
    }));
  } catch (error) {
    toast(`Failed to load alerts: ${error.message}`, 'error');
  }
}

$$('#alertSevChips .chip').forEach((chip) => chip.addEventListener('click', () => {
  $$('#alertSevChips .chip').forEach((item) => item.classList.remove('active'));
  chip.classList.add('active');
  state.alerts.severity = chip.dataset.sev;
  state.alerts.offset = 0;
  refreshAlerts();
}));

$$('#alertResChips .chip').forEach((chip) => chip.addEventListener('click', () => {
  $$('#alertResChips .chip').forEach((item) => item.classList.remove('active'));
  chip.classList.add('active');
  state.alerts.resolved = chip.dataset.res;
  state.alerts.offset = 0;
  refreshAlerts();
}));

$('#alertsRefresh').addEventListener('click', refreshAlerts);
$('#alertsPrev').addEventListener('click', () => {
  state.alerts.offset = Math.max(0, state.alerts.offset - state.alerts.limit);
  refreshAlerts();
});
$('#alertsNext').addEventListener('click', () => {
  if (state.alerts.offset + state.alerts.limit >= state.alerts.total) return;
  state.alerts.offset += state.alerts.limit;
  refreshAlerts();
});

async function refreshReport() {
  const days = parseInt($('#reportDays').value, 10) || 7;
  $('#reportRange').textContent = `last ${days} days`;
  $$('.report-list').forEach((node) => node.remove());

  try {
    const data = await API.report(days);
    const total = data.total_logs || 0;
    const byLevel = data.by_level || {};
    const errors = (byLevel.ERROR || 0) + (byLevel.CRITICAL || 0);
    const cells = [
      { label: 'Total logs', value: total.toLocaleString(), sub: `${days}-day window` },
      { label: 'Errors', value: errors.toLocaleString(), sub: 'ERROR + CRITICAL' },
      { label: 'Warnings', value: (byLevel.WARNING || 0).toLocaleString(), sub: 'WARNING' },
      { label: 'Error rate', value: total ? `${((errors / total) * 100).toFixed(1)}%` : '-', sub: 'percent of total' },
      { label: 'Peak hour', value: data.peak_hour || '-', sub: data.peak_count ? `${data.peak_count} logs` : '' },
    ];

    $('#reportGrid').innerHTML = cells.map((cell) => `
      <div class="report-cell">
        <div class="label">${cell.label}</div>
        <div class="value">${cell.value}</div>
        <div class="sub">${cell.sub}</div>
      </div>
    `).join('');

    const maxLevel = Math.max(1, ...Object.values(byLevel));
    const rows = Object.entries(byLevel)
      .sort((a, b) => b[1] - a[1])
      .map(([level, count]) => {
        const pct = (count / maxLevel) * 100;
        return `
          <div class="report-bar-row">
            <div><span class="lvl lvl-${escapeHtml(level)}">${escapeHtml(level)}</span></div>
            <div class="report-bar"><span style="width:${pct.toFixed(1)}%; background:${COLORS[level] || COLORS.UNKNOWN}"></span></div>
            <div class="bar-count">${count.toLocaleString()}</div>
          </div>
        `;
      }).join('');

    const list = document.createElement('div');
    list.className = 'report-list';
    list.innerHTML = `
      <div class="card-head report-list-head">
        <h2>Breakdown by level</h2>
        <span class="card-sub">${total.toLocaleString()} total</span>
      </div>
      ${rows || '<div class="empty">No data in this window.</div>'}
    `;
    $('#reportGrid').parentElement.appendChild(list);
  } catch (error) {
    toast(`Failed to load report: ${error.message}`, 'error');
  }
}

$('#reportRefresh').addEventListener('click', refreshReport);

$('#simStart').addEventListener('click', async () => {
  const rate = parseFloat($('#simRate').value) || 1.0;
  try {
    await API.simStart(rate);
    toast(`Simulator started at ${rate}/s`, 'ok');
    refreshOverview();
  } catch (error) {
    toast(`Sim start failed: ${error.message}`, 'error');
  }
});

$('#simStop').addEventListener('click', async () => {
  try {
    await API.simStop();
    toast('Simulator stopped', 'ok');
    refreshOverview();
  } catch (error) {
    toast(`Sim stop failed: ${error.message}`, 'error');
  }
});

$('#simBurst').addEventListener('click', async () => {
  try {
    await API.simBurst(20);
    toast('Injected 20 lines', 'ok');
    setTimeout(refreshOverview, 600);
  } catch (error) {
    toast(`Burst failed: ${error.message}`, 'error');
  }
});

function startPolling() {
  if (state.pollHandle) clearInterval(state.pollHandle);
  state.pollHandle = setInterval(() => {
    if (state.view === 'overview') refreshOverview();
    else if (state.view === 'logs') refreshLogs();
    else if (state.view === 'alerts') refreshAlerts();
    else API.health().then(() => setStatus('ok', 'Live')).catch(() => setStatus('err', 'Offline'));
  }, 3000);
}

(function init() {
  showView('overview');
  startPolling();
})();
