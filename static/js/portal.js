document.addEventListener('DOMContentLoaded', () => {
  const search = document.querySelector('#eventSearch');
  if (search) {
    const cards = [...document.querySelectorAll('.searchable')];
    const grid = document.querySelector('#eventGrid');
    const empty = document.createElement('div');
    empty.className = 'empty search-empty';
    empty.hidden = true;
    empty.textContent = 'No events match your search. Try another keyword.';
    grid?.append(empty);
    const filter = () => {
      const q = search.value.trim().toLocaleLowerCase();
      let shown = 0;
      cards.forEach(card => {
        const match = (card.dataset.search || card.textContent).toLocaleLowerCase().includes(q);
        card.hidden = !match;
        if (match) shown++;
      });
      empty.hidden = shown !== 0;
    };
    search.addEventListener('input', filter);
  }

  document.querySelectorAll('form[data-confirm]').forEach(form => {
    form.addEventListener('submit', event => {
      if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    });
  });

  document.querySelectorAll('input[type="password"]').forEach(input => {
    const toggle = document.createElement('button');
    toggle.type = 'button';
    toggle.className = 'btn ghost password-toggle';
    toggle.textContent = 'Show password';
    toggle.style.marginTop = '7px';
    toggle.setAttribute('aria-label', 'Toggle password visibility');
    toggle.addEventListener('click', () => {
      const visible = input.type === 'password';
      input.type = visible ? 'text' : 'password';
      toggle.textContent = visible ? 'Hide password' : 'Show password';
    });
    input.insertAdjacentElement('afterend', toggle);
  });

  const canvas = document.getElementById('eventStatusChart');
  const dataNode = document.getElementById('event-chart-data');
  if (canvas && dataNode && window.Chart) {
    let values = [];
    try { values = JSON.parse(dataNode.textContent); } catch (_) { values = []; }
    const hasData = values.some(value => Number(value) > 0);
    const parent = canvas.closest('.chart-box');
    if (!hasData) {
      canvas.hidden = true;
      const empty = document.createElement('div');
      empty.className = 'empty';
      empty.textContent = 'No proposal activity to visualize yet.';
      parent?.append(empty);
    } else {
      new Chart(canvas, {
        type: 'doughnut',
        data: {
          labels: ['Approved', 'Pending', 'Rejected'],
          datasets: [{
            data: values,
            backgroundColor: ['#20b89a', '#e8a94d', '#ed788b'],
            borderColor: '#ffffff',
            borderWidth: 5,
            hoverOffset: 8,
            borderRadius: 5
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          cutout: '70%',
          plugins: {
            legend: { display: false },
            tooltip: {
              backgroundColor: '#17213d',
              padding: 12,
              cornerRadius: 10,
              displayColors: true,
              callbacks: { label: context => ` ${context.label}: ${context.formattedValue}` }
            }
          }
        }
      });
    }
  }
});
