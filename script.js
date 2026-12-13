/* Небольшая навигация для единой длинной страницы. Текст и фотографии не меняются. */
(() => {
  const sections = Array.from(document.querySelectorAll('.chapter'));
  const navLinks = Array.from(document.querySelectorAll('.sidebar-link'));
  const prev = document.getElementById('prev-chapter');
  const next = document.getElementById('next-chapter');
  const name = document.getElementById('current-name');
  const number = document.getElementById('current-number');
  const progress = document.getElementById('reading-progress');
  const backToTop = document.getElementById('back-to-top');
  const sidebar = document.querySelector('.sidebar');
  if (!sections.length) return;

  let active = -1;
  let scheduled = false;

  function setDisabled(link, disabled) {
    link.classList.toggle('is-disabled', disabled);
    if (disabled) {
      link.setAttribute('aria-disabled', 'true');
      link.setAttribute('tabindex', '-1');
    } else {
      link.removeAttribute('aria-disabled');
      link.removeAttribute('tabindex');
    }
  }

  function update() {
    scheduled = false;
    const line = Math.min(window.innerHeight * 0.29, 240);
    let current = 0;
    for (let i = 0; i < sections.length; i++) {
      if (sections[i].getBoundingClientRect().top <= line) current = i;
      else break;
    }

    if (active !== current) {
      active = current;
      navLinks.forEach((link, i) => {
        link.classList.toggle('is-active', i === current);
        if (i === current) link.setAttribute('aria-current', 'location');
        else link.removeAttribute('aria-current');
      });
      const label = navLinks[current].querySelector('.nav-label').textContent;
      name.textContent = label;
      number.textContent = `${String(current + 1).padStart(2, '0')} / 06`;
      prev.href = current ? `#${sections[current - 1].id}` : '#top';
      next.href = current < sections.length - 1 ? `#${sections[current + 1].id}` : '#top';
      setDisabled(prev, current === 0);
      setDisabled(next, current === sections.length - 1);

      // На телефоне текущий раздел остается видимым в горизонтальном меню.
      if (window.matchMedia('(max-width: 760px)').matches) {
        const link = navLinks[current];
        const left = link.offsetLeft - sidebar.clientWidth / 2 + link.clientWidth / 2;
        sidebar.scrollTo({ left: Math.max(0, left), behavior: 'smooth' });
      }
    }
    const maxScroll = document.documentElement.scrollHeight - window.innerHeight;
    const percent = maxScroll > 0 ? Math.min(100, Math.max(0, window.scrollY / maxScroll * 100)) : 0;
    progress.style.width = `${percent}%`;
    backToTop.classList.toggle('is-visible', window.scrollY > 680);
  }

  function schedule() {
    if (scheduled) return;
    scheduled = true;
    requestAnimationFrame(update);
  }
  window.addEventListener('scroll', schedule, { passive: true });
  window.addEventListener('resize', schedule);
  window.addEventListener('hashchange', schedule);
  window.addEventListener('load', schedule);
  update();
})();
