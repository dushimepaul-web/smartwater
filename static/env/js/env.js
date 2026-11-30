(function () {
  'use strict';

  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));
  const lire = (id) => {
    const n = document.getElementById(id);
    if (!n) return null;
    try { return JSON.parse(n.textContent); } catch (e) { return null; }
  };
  const csrf = () => $('meta[name="csrf-token"]')?.content || '';
  const fmt = (v, d = 1) => (v === null || v === undefined ? '—' : Number(v).toLocaleString('fr-FR', { maximumFractionDigits: d }));

  const racine = document.documentElement;
  const theme = localStorage.getItem('env-theme') || 'light';
  racine.setAttribute('data-theme', theme);
  miseAJourIconeTheme();

  function miseAJourIconeTheme() {
    const icone = $('#themeToggle i');
    if (icone) icone.className = 'bi ' + (racine.getAttribute('data-theme') === 'dark' ? 'bi-sun' : 'bi-moon-stars');
  }

  $('#sidebarToggle')?.addEventListener('click', () => $('#sidebar')?.classList.toggle('open'));
  $('#themeToggle')?.addEventListener('click', () => {
    const suivant = racine.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    localStorage.setItem('env-theme', suivant);
    racine.setAttribute('data-theme', suivant);
    miseAJourIconeTheme();
    window.location.reload();
  });

  const couleurs = {
    brand: '#21a86b',
    blue: '#2f8fd8',
    orange: '#f0a020',
    red: '#dc3545',
    purple: '#7c5cd6',
    teal: '#1fb8a6',
    grid: racine.getAttribute('data-theme') === 'dark' ? 'rgba(255,255,255,.08)' : 'rgba(16,45,30,.07)',
    texte: racine.getAttribute('data-theme') === 'dark' ? '#c8dccf' : '#52685b',
  };

  function baseOptions(unite) {
    return {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: '#0b2f22',
          padding: 10,
          cornerRadius: 9,
          callbacks: { label: (ctx) => ` ${fmt(ctx.parsed.y, 2)} ${unite || ''}` },
        },
      },
      scales: {
        x: { grid: { display: false }, ticks: { color: couleurs.texte, maxTicksLimit: 7, font: { size: 10 } } },
        y: { grid: { color: couleurs.grid }, ticks: { color: couleurs.texte, font: { size: 10 } }, beginAtZero: false },
      },
    };
  }

  function gradient(ctx, canvas, couleur) {
    const g = ctx.createLinearGradient(0, 0, 0, canvas.height || 220);
    g.addColorStop(0, couleur + '44');
    g.addColorStop(1, couleur + '05');
    return g;
  }

  function renderSeries(canvas, serie, couleur) {
    if (!canvas || typeof Chart === 'undefined') return null;
    const points = serie?.points || [];
    const labels = points.map((p) => new Date(p.t).toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' }));
    const valeurs = points.map((p) => p.valeur);
    const ctx = canvas.getContext('2d');
    return new Chart(canvas, {
      type: 'line',
      data: {
        labels,
        datasets: [{
          data: valeurs,
          borderColor: couleur,
          backgroundColor: gradient(ctx, canvas, couleur),
          borderWidth: 2.2,
          pointRadius: points.length > 40 ? 0 : 2.5,
          pointBackgroundColor: '#fff',
          pointBorderColor: couleur,
          pointBorderWidth: 1.6,
          tension: 0.35,
          fill: true,
        }],
      },
      options: baseOptions(serie?.unite),
    });
  }

  const couleursModules = ['#2f8fd8', '#f0a020', '#0dcaf0', '#20c997', '#7c5cd6', '#dc3545'];

  function dessinerDashboard() {
    const data = lire('dashboard-data');
    if (!data) return;
    const donut = $('#chart-etats');
    if (donut && typeof Chart !== 'undefined') {
      new Chart(donut, {
        type: 'doughnut',
        data: {
          labels: ['Actifs', 'Hors ligne', 'En panne'],
          datasets: [{
            data: [data.actifs, data.hors_ligne, data.pannes],
            backgroundColor: ['#21a86b', '#f0a020', '#dc3545'],
            borderWidth: 0,
            hoverOffset: 6,
          }],
        },
        options: {
          responsive: true, maintainAspectRatio: false, cutout: '68%',
          plugins: { legend: { position: 'bottom', labels: { color: couleurs.texte, boxWidth: 10, font: { size: 11 } } } },
        },
      });
    }
    const bar = $('#chart-alertes-modules');
    if (bar && typeof Chart !== 'undefined') {
      new Chart(bar, {
        type: 'bar',
        data: {
          labels: data.modules.map((m) => m.nom),
          datasets: [{
            data: data.modules.map((m) => m.nb_alertes),
            backgroundColor: data.modules.map((m, i) => couleursModules[i % couleursModules.length] + 'cc'),
            borderRadius: 7,
            maxBarThickness: 34,
          }],
        },
        options: {
          responsive: true, maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: {
            x: { grid: { display: false }, ticks: { color: couleurs.texte, font: { size: 9 } } },
            y: { beginAtZero: true, grid: { color: couleurs.grid }, ticks: { color: couleurs.texte, precision: 0, font: { size: 10 } } },
          },
        },
      });
    }
  }

  function dessinerModules() {
    const series = lire('series-data');
    if (!series) return;
    const charts = [];
    const palette = ['#2f8fd8', '#f0a020', '#0dcaf0', '#20c997', '#7c5cd6', '#dc3545', '#21a86b'];
    series.forEach((s, i) => {
      const canvas = document.querySelector(`canvas[data-series="${s.type}"]`);
      if (!canvas) return;
      const chart = renderSeries(canvas, s.serie, palette[i % palette.length]);
      if (chart) charts.push({ chart, canvas, serie: s });
    });
    if (!charts.length) return;
    setInterval(async () => {
      for (const item of charts) {
        const periode = item.canvas.dataset.periode || '24h';
        const capteur = item.canvas.dataset.capteur;
        if (!capteur) continue;
        try {
          const rep = await fetch(`/env/api/series/?capteur=${capteur}&periode=${periode}`, { headers: { Accept: 'application/json' } });
          if (!rep.ok) continue;
          const nouvelle = await rep.json();
          const points = nouvelle.points || [];
          item.chart.data.labels = points.map((p) => new Date(p.t).toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' }));
          item.chart.data.datasets[0].data = points.map((p) => p.valeur);
          item.chart.update('none');
        } catch (e) { /* réseau indisponible */ }
      }
    }, 12000);
  }

  function mettreAJourDashboard() {
    if (!$('#env-dashboard')) return;
    async function rafraichir() {
      if (document.hidden) return;
      try {
        const rep = await fetch('/env/api/dashboard/', { headers: { Accept: 'application/json' }, credentials: 'same-origin' });
        if (!rep.ok) return;
        const data = await rep.json();
        const g = data.global;
        const mapping = {
          nb_stations: g.nb_stations,
          nb_capteurs_actifs: `${g.nb_capteurs_actifs} / ${g.nb_capteurs}`,
          nb_alertes_critiques: g.nb_alertes_critiques,
          nb_alertes_nouvelles: g.nb_alertes_nouvelles,
          etat_global: g.etat_global,
        };
        Object.entries(mapping).forEach(([cle, valeur]) => {
          $$(`[data-k="${cle}"]`).forEach((n) => { n.textContent = valeur; });
        });
        (data.modules || []).forEach((m) => {
          (m.valeurs || []).forEach((v) => {
            const cible = document.querySelector(`[data-module="${m.code}"][data-v="${v.code}"]`);
            if (cible) cible.textContent = `${fmt(v.valeur, 1)} ${v.unite}`;
          });
          const badge = document.querySelector(`[data-etat-module="${m.code}"]`);
          if (badge) {
            badge.className = `state-badge state-${m.etat}`;
            badge.textContent = libelleEtat(m.etat);
          }
        });
        $$('[data-last-refresh]').forEach((n) => { n.textContent = new Date().toLocaleTimeString('fr-FR'); });
      } catch (e) { /* réseau indisponible */ }
    }
    setInterval(rafraichir, 8000);
  }

  function libelleEtat(etat) {
    return { normal: 'Normal', avertissement: 'Avertissement', critique: 'Critique', inconnu: 'En attente' }[etat] || etat;
  }

  function suivreSession() {
    if (!$('#control-page')) return;
    const initial = document.getElementById('session-state')?.dataset.etat || '';
    setInterval(async () => {
      if (document.hidden) return;
      try {
        const rep = await fetch('/env/api/dashboard/', { headers: { Accept: 'application/json' }, credentials: 'same-origin' });
        if (!rep.ok) return;
        const data = await rep.json();
        const etat = data.session?.etat || '';
        if (etat !== initial) window.location.reload();
      } catch (e) { /* réseau indisponible */ }
    }, 6000);
  }

  dessinerDashboard();
  dessinerModules();
  mettreAJourDashboard();
  suivreSession();
})();
