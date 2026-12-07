// Shared front-end helpers: theme, sidebar, Chart.js defaults.
const CSRF = document.querySelector('meta[name="csrf-token"]')?.content;

function toggleTheme() {
  const html = document.documentElement;
  const next = html.getAttribute('data-bs-theme') === 'dark' ? 'light' : 'dark';
  html.setAttribute('data-bs-theme', next);
  document.querySelectorAll('.theme-icon').forEach(i => i.className = 'theme-icon bi ' + (next === 'dark' ? 'bi-sun' : 'bi-moon-stars'));
  fetch('/theme', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': CSRF }, body: JSON.stringify({ theme: next }) });
  setTimeout(() => location.reload(), 150); // redraw charts with the new colors
}

function toggleSidebar() { document.querySelector('.sidebar')?.classList.toggle('open'); }

const PALETTE = ['#4f46e5', '#7c3aed', '#06b6d4', '#16a34a', '#d97706', '#dc2626', '#db2777', '#0ea5e9'];
const RISK = { low: '#16a34a', moderate: '#d97706', high: '#dc2626' };

if (window.Chart) {
  const dark = document.documentElement.getAttribute('data-bs-theme') === 'dark';
  Chart.defaults.font.family = 'Inter, system-ui, sans-serif';
  Chart.defaults.color = dark ? '#9ca3af' : '#6b7280';
  Chart.defaults.borderColor = dark ? '#262b36' : '#e5e7eb';
  Chart.defaults.maintainAspectRatio = false;
  Chart.defaults.plugins.legend.labels.usePointStyle = true;
}

// Bar chart of depression rate (%) — colored from green (low) to red (high).
function rateColor(v) { return v >= 70 ? '#dc2626' : v >= 55 ? '#f97316' : v >= 40 ? '#d97706' : '#16a34a'; }
const tl = l => (window.LABELS && LABELS[l]) || l;  // translate a data label
function rateChart(id, labels, rates, opts = {}) {
  const el = document.getElementById(id); if (!el) return;
  labels = labels.map(tl);
  return new Chart(el, {
    type: 'bar',
    data: { labels, datasets: [{ label: opts.label || '% depressed', data: rates, backgroundColor: rates.map(rateColor), borderRadius: 6, maxBarThickness: 48 }] },
    options: {
      indexAxis: opts.horizontal ? 'y' : 'x',
      plugins: { legend: { display: false }, tooltip: { callbacks: { label: c => ` ${c.parsed[opts.horizontal ? 'x' : 'y']}%` } } },
      scales: { [opts.horizontal ? 'x' : 'y']: { beginAtZero: true, max: 100, ticks: { callback: v => v + '%' } } }
    }
  });
}
