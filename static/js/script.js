// Submit toggle forms with a subtle animation
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.toggle-btn').forEach(btn => {
    btn.addEventListener('click', (e) => {
      const li = e.target.closest('li');
      if (li) li.classList.add('opacity-50');
    });
  });
});
