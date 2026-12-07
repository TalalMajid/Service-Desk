(function () {
  var root = document.documentElement;

  // theme toggle
  var toggle = document.getElementById('themeToggle');
  if (toggle) {
    toggle.addEventListener('click', function () {
      var next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      try { localStorage.setItem('theme', next); } catch (e) {}
    });
  }

  // live search + priority filter on the board
  var search = document.getElementById('search');
  var chips = document.querySelectorAll('#priorityChips .chip');
  var cards = document.querySelectorAll('.card');
  var activePriority = 'all';

  function applyFilters() {
    var q = search ? search.value.trim().toLowerCase() : '';
    cards.forEach(function (card) {
      var matchText = !q || card.dataset.search.indexOf(q) !== -1;
      var matchPrio = activePriority === 'all' || card.dataset.priority === activePriority;
      card.hidden = !(matchText && matchPrio);
    });
    document.querySelectorAll('.lane').forEach(function (lane) {
      var visible = lane.querySelectorAll('.card:not([hidden])').length;
      var count = lane.querySelector('.count');
      if (count) count.textContent = visible;
    });
  }

  if (search) search.addEventListener('input', applyFilters);
  chips.forEach(function (chip) {
    chip.addEventListener('click', function () {
      chips.forEach(function (c) { c.classList.remove('active'); });
      chip.classList.add('active');
      activePriority = chip.dataset.priority;
      applyFilters();
    });
  });

  // keyboard shortcuts: "/" focus search, "n" new request
  document.addEventListener('keydown', function (e) {
    var tag = (e.target.tagName || '').toLowerCase();
    if (tag === 'input' || tag === 'textarea' || e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.key === '/' && search) { e.preventDefault(); search.focus(); }
    if (e.key === 'n') { window.location.href = '/new'; }
  });

  // animated stat counters
  document.querySelectorAll('[data-count]').forEach(function (el) {
    var target = parseInt(el.dataset.count, 10) || 0;
    if (target === 0) return;
    var current = 0;
    var step = Math.max(1, Math.ceil(target / 20));
    var timer = setInterval(function () {
      current = Math.min(target, current + step);
      el.textContent = current;
      if (current >= target) clearInterval(timer);
    }, 30);
  });

  // auto-dismiss flash messages
  document.querySelectorAll('.flash').forEach(function (f) {
    setTimeout(function () { f.style.opacity = '0'; }, 6000);
    setTimeout(function () { f.remove(); }, 6600);
  });
})();