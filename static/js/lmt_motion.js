/* ==========================================================================
   LMT PORTAL - MOTION & INTERACTION ENGINE
   GPU-composited micro-interactions, 3D tilt, spotlight, viewport counters,
   SVG ring draw, magnetic buttons, scroll reveal, and clean teardown.
   ========================================================================== */
(function () {
  'use strict';

  const prefersReduced =
    window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const finePointer =
    window.matchMedia && window.matchMedia('(hover: hover) and (pointer: fine)').matches;

  const ac = typeof AbortController !== 'undefined' ? new AbortController() : null;
  const sig = ac ? { signal: ac.signal } : {};

  /* 1. Word-by-word Hero Heading Reveal (runs once per page load) */
  function initHeroWordReveal() {
    const headings = document.querySelectorAll('.hero-word-reveal');
    headings.forEach((h) => {
      if (h.dataset.wordsReady === '1') return;
      const raw = (h.textContent || '').replace(/\s+/g, ' ').trim();
      if (!raw || prefersReduced) {
        h.dataset.wordsReady = '1';
        return;
      }

      const words = raw.split(' ');
      h.textContent = '';
      words.forEach((word, idx) => {
        const span = document.createElement('span');
        span.className = 'hero-word-token';
        span.textContent = word;
        span.style.animationDelay = (0.04 + idx * 0.055).toFixed(3) + 's';
        h.appendChild(span);
        if (idx < words.length - 1) {
          h.appendChild(document.createTextNode(' '));
        }
      });
      h.dataset.wordsReady = '1';
    });
  }

  /* 2. Interactive Hero Spotlight & Subtle Pointer Parallax */
  function initHeroInteractive() {
    if (prefersReduced || !finePointer) return;
    document.querySelectorAll('.hero-premium').forEach((hero) => {
      let rafId = null;
      let targetX = 50;
      let targetY = 50;
      let dx = 0;
      let dy = 0;

      const orb1 = hero.querySelector('.hero-float-orb-1');
      const orb2 = hero.querySelector('.hero-float-orb-2');
      const snapshot = hero.querySelector('.hero-glass-summary');

      function apply() {
        rafId = null;
        hero.style.setProperty('--hero-mx', targetX + '%');
        hero.style.setProperty('--hero-my', targetY + '%');
        if (orb1) orb1.style.transform = `translate3d(${dx * 14}px, ${dy * 12}px, 0)`;
        if (orb2) orb2.style.transform = `translate3d(${-dx * 16}px, ${-dy * 12}px, 0)`;
        if (snapshot) snapshot.style.transform = `translate3d(${dx * 5}px, ${dy * 4}px, 0)`;
      }

      hero.addEventListener(
        'pointermove',
        (e) => {
          const rect = hero.getBoundingClientRect();
          if (!rect.width || !rect.height) return;
          const rx = (e.clientX - rect.left) / rect.width;
          const ry = (e.clientY - rect.top) / rect.height;
          targetX = (rx * 100).toFixed(2);
          targetY = (ry * 100).toFixed(2);
          dx = rx - 0.5;
          dy = ry - 0.5;
          hero.classList.add('hero-lit');
          if (!rafId) rafId = requestAnimationFrame(apply);
        },
        Object.assign({ passive: true }, sig)
      );

      hero.addEventListener(
        'pointerleave',
        () => {
          hero.classList.remove('hero-lit');
          dx = 0;
          dy = 0;
          if (orb1) orb1.style.transform = '';
          if (orb2) orb2.style.transform = '';
          if (snapshot) snapshot.style.transform = '';
        },
        Object.assign({ passive: true }, sig)
      );
    });
  }

  /* 3. 3D Tilt Management Cards + Moving Spotlight */
  function init3DCards() {
    if (prefersReduced || !finePointer) return;
    const cards = document.querySelectorAll('.tilt-card-3d');
    cards.forEach((card) => {
      let rafId = null;
      let rx = 0;
      let ry = 0;
      let mx = 50;
      let my = 50;

      function update() {
        rafId = null;
        card.style.setProperty('--card-mx', mx + '%');
        card.style.setProperty('--card-my', my + '%');
        card.style.transform = `perspective(950px) rotateX(${rx}deg) rotateY(${ry}deg) translate3d(0, -5px, 0)`;
      }

      card.addEventListener(
        'pointermove',
        (e) => {
          const rect = card.getBoundingClientRect();
          if (!rect.width || !rect.height) return;
          const px = (e.clientX - rect.left) / rect.width;
          const py = (e.clientY - rect.top) / rect.height;
          mx = (px * 100).toFixed(1);
          my = (py * 100).toFixed(1);
          ry = ((px - 0.5) * 7.5).toFixed(2);
          rx = ((0.5 - py) * 7.5).toFixed(2);
          card.classList.add('is-tilting');
          if (!rafId) rafId = requestAnimationFrame(update);
        },
        Object.assign({ passive: true }, sig)
      );

      card.addEventListener(
        'pointerleave',
        () => {
          if (rafId) {
            cancelAnimationFrame(rafId);
            rafId = null;
          }
          card.classList.remove('is-tilting');
          card.style.transform = '';
        },
        Object.assign({ passive: true }, sig)
      );
    });
  }

  /* 4. Magnetic-Style Buttons */
  function initMagneticButtons() {
    if (prefersReduced || !finePointer) return;
    document.querySelectorAll('.btn-magnetic').forEach((btn) => {
      let rafId = null;
      let tx = 0;
      let ty = 0;

      function apply() {
        rafId = null;
        btn.style.transform = `translate3d(${tx}px, ${ty}px, 0) translateY(-2px)`;
      }

      btn.addEventListener(
        'pointermove',
        (e) => {
          const rect = btn.getBoundingClientRect();
          if (!rect.width || !rect.height) return;
          tx = (((e.clientX - rect.left) / rect.width) - 0.5) * 6;
          ty = (((e.clientY - rect.top) / rect.height) - 0.5) * 4;
          if (!rafId) rafId = requestAnimationFrame(apply);
        },
        Object.assign({ passive: true }, sig)
      );

      btn.addEventListener(
        'pointerleave',
        () => {
          if (rafId) {
            cancelAnimationFrame(rafId);
            rafId = null;
          }
          btn.style.transform = '';
        },
        Object.assign({ passive: true }, sig)
      );
    });
  }

  /* 5. Viewport-Triggered Counters, Progress Bars & SVG Circular Rings */
  function animateCounter(el) {
    if (el.dataset.counted === '1') return;
    el.dataset.counted = '1';
    const raw = (el.textContent || '').trim();
    const match = raw.match(/^(₹?)(\d+(?:,\d+)*)(\s*mins)?$/);
    if (!match) return;
    const prefix = match[1] || '';
    const target = parseInt(match[2].replace(/,/g, ''), 10);
    const suffix = match[3] || '';
    if (isNaN(target) || target === 0 || prefersReduced) return;

    const duration = 620;
    const start = performance.now();
    function step(now) {
      const t = Math.min((now - start) / duration, 1);
      const eased = 1 - Math.pow(1 - t, 3);
      el.textContent = prefix + Math.round(target * eased) + suffix;
      if (t < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }

  function animateProgressAndRings(container) {
    container.querySelectorAll('.progress-fill[data-progress]').forEach((bar) => {
      if (bar.dataset.animated === '1') return;
      bar.dataset.animated = '1';
      const pct = parseFloat(bar.dataset.progress || '0');
      const clamped = Math.max(8, Math.min(100, isNaN(pct) ? 12 : pct));
      requestAnimationFrame(() => {
        bar.style.transform = `scaleX(${(clamped / 100).toFixed(3)})`;
      });
    });

    container.querySelectorAll('.svg-ring-progress[data-ring-pct]').forEach((circle) => {
      if (circle.dataset.animated === '1') return;
      circle.dataset.animated = '1';
      const r = parseFloat(circle.getAttribute('r') || '20');
      const circ = 2 * Math.PI * r;
      const pct = Math.max(8, Math.min(100, parseFloat(circle.dataset.ringPct || '65')));
      circle.style.strokeDasharray = circ.toFixed(2);
      circle.style.strokeDashoffset = circ.toFixed(2);
      requestAnimationFrame(() => {
        circle.style.strokeDashoffset = (circ * (1 - pct / 100)).toFixed(2);
      });
    });
  }

  function initScrollObservers() {
    const revealEls = document.querySelectorAll('.reveal-on-scroll');
    const statTargets = document.querySelectorAll(
      '.snapshot-tile div:last-child, .hero-kpi-item div:last-child, .stat-card > div:first-child > div:nth-child(2)'
    );
    const chartContainers = document.querySelectorAll('.chart-observe-scope');

    if (prefersReduced || !('IntersectionObserver' in window)) {
      revealEls.forEach((el) => el.classList.add('is-visible'));
      chartContainers.forEach(animateProgressAndRings);
      return;
    }

    const obs = new IntersectionObserver(
      (entries, observer) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          const target = entry.target;
          if (target.classList.contains('reveal-on-scroll')) {
            target.classList.add('is-visible');
          }
          if (target.classList.contains('chart-observe-scope')) {
            animateProgressAndRings(target);
          }
          if (target.dataset && target.dataset.kpiTarget === '1') {
            animateCounter(target);
          }
          observer.unobserve(target);
        });
      },
      { threshold: 0.12, rootMargin: '0px 0px -24px 0px' }
    );

    revealEls.forEach((el) => obs.observe(el));
    chartContainers.forEach((el) => obs.observe(el));
    statTargets.forEach((el) => {
      el.dataset.kpiTarget = '1';
      obs.observe(el);
    });

    window.addEventListener(
      'pagehide',
      () => obs.disconnect(),
      Object.assign({ once: true }, sig)
    );
  }

  /* 6. Subtle Scroll Parallax for Decorative Orbs */
  function initScrollParallax() {
    if (prefersReduced) return;
    const orbs = document.querySelectorAll('.hero-float-orb');
    if (!orbs.length) return;
    let rafId = null;

    function onScroll() {
      if (rafId) return;
      rafId = requestAnimationFrame(() => {
        rafId = null;
        const y = window.scrollY || 0;
        if (y > 460) return;
        orbs.forEach((orb, idx) => {
          const factor = idx % 2 === 0 ? 0.08 : -0.06;
          orb.style.marginTop = (y * factor).toFixed(1) + 'px';
        });
      });
    }

    window.addEventListener('scroll', onScroll, Object.assign({ passive: true }, sig));
  }

  /* 7. Sidebar Collapse Toggle (Desktop) */
  window.toggleSidebarCollapse = function () {
    const isCollapsed = document.body.classList.toggle('sidebar-collapsed');
    try {
      localStorage.setItem('lmt_sidebar_collapsed', isCollapsed ? '1' : '0');
    } catch (_) {}
  };

  function restoreSidebarCollapse() {
    try {
      if (localStorage.getItem('lmt_sidebar_collapsed') === '1' && window.innerWidth > 1024) {
        document.body.classList.add('sidebar-collapsed');
      }
    } catch (_) {}
  }

  /* 8. Page Transitions & Async Submit Loading Feedback */
  function initNavigationAndForms() {
    const mainWrapper = document.querySelector('.main-wrapper');

    document.querySelectorAll('a[href]').forEach((link) => {
      link.addEventListener(
        'click',
        (e) => {
          if (e.defaultPrevented || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
          const href = link.getAttribute('href') || '';
          if (
            !href ||
            href.startsWith('#') ||
            href.startsWith('javascript:') ||
            link.target === '_blank' ||
            link.hasAttribute('download')
          ) {
            return;
          }
          if (mainWrapper && !prefersReduced) {
            mainWrapper.classList.add('page-leaving');
          }
        },
        sig
      );
    });

    document.querySelectorAll('form[method="post"], form[method="POST"]').forEach((form) => {
      form.addEventListener(
        'submit',
        (e) => {
          if (e.defaultPrevented) return;
          const btn = form.querySelector('button[type="submit"], input[type="submit"]');
          if (btn && btn.tagName === 'BUTTON' && !btn.classList.contains('is-loading')) {
            btn.dataset.origHtml = btn.innerHTML;
            btn.classList.add('is-loading');
            btn.innerHTML = btn.textContent.trim().length > 0
              ? '<i class="fa-solid fa-spinner fa-spin"></i> Processing...'
              : '<i class="fa-solid fa-spinner fa-spin"></i>';
          }
        },
        sig
      );
    });

    window.addEventListener(
      'pageshow',
      () => {
        if (mainWrapper) mainWrapper.classList.remove('page-leaving');
        document.querySelectorAll('button.is-loading').forEach((btn) => {
          btn.classList.remove('is-loading');
          if (btn.dataset.origHtml) btn.innerHTML = btn.dataset.origHtml;
        });
      },
      sig
    );
  }

  /* 9. Init & Clean Teardown */
  function boot() {
    restoreSidebarCollapse();
    initHeroWordReveal();
    initHeroInteractive();
    init3DCards();
    initMagneticButtons();
    initScrollObservers();
    initScrollParallax();
    initNavigationAndForms();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot, { once: true });
  } else {
    boot();
  }

  window.addEventListener(
    'pagehide',
    () => {
      if (ac) ac.abort();
    },
    { once: true }
  );
})();
