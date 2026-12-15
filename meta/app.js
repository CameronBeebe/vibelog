// Meta VibeLog draft: JS only adds a kind filter to the static timeline.
const filter = document.getElementById('vm-filter');
const scroll = document.querySelector('.vm-scroll');
if (filter && scroll) {
  filter.hidden = false;
  filter.addEventListener('click', (ev) => {
    const b = ev.target.closest('button[data-kind]');
    if (!b) return;
    for (const x of filter.querySelectorAll('button[data-kind]')) x.setAttribute('aria-pressed', String(x === b));
    if (b.dataset.kind === 'all') scroll.removeAttribute('data-show');
    else scroll.setAttribute('data-show', b.dataset.kind);
  });
}
