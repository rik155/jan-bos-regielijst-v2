const $ = selector => document.querySelector(selector);

function numberValue(input) {
  if (!input || input.value === '') return 0;
  return Number(String(input.value).replace(',', '.'));
}

function collect() {
  const medewerkers = [...document.querySelectorAll('.employee-row')]
    .map(row => ({
      naam: row.querySelector('.medewerker-naam').value.trim(),
      uren: numberValue(row.querySelector('.medewerker-uren')),
    }))
    .filter(item => item.naam || item.uren > 0);

  for (const item of medewerkers) {
    if (!item.naam || item.uren <= 0) {
      throw new Error('Vul bij iedere medewerker zowel de naam als het aantal uren in.');
    }
  }
  if (medewerkers.length === 0) {
    throw new Error('Vul minimaal één medewerker in.');
  }

  const materialen = [...document.querySelectorAll('.materiaal-aantal')]
    .map(input => ({
      excel_rij: Number(input.dataset.rij),
      naam: input.dataset.naam,
      aantal: numberValue(input),
    }))
    .filter(item => item.aantal > 0);

  return {
    werkadres: $('#werkadres').value.trim(),
    medewerkers,
    materialen,
    klein_materiaal: numberValue($('#kleinMateriaal')),
    export_email: $('#exportEmail').value.trim(),
  };
}

function show(message, kind = 'ok') {
  const status = $('#status');
  status.textContent = message;
  status.className = kind;
}

$('#form').addEventListener('submit', async event => {
  event.preventDefault();
  const button = event.submitter;
  button.disabled = true;
  show('Bezig met verwerken en verzenden...');

  try {
    const payload = collect();
    if (!payload.werkadres) throw new Error('Vul het werkadres in.');

    const response = await fetch('/api/regielijsten', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(payload),
    });
    const data = await response.json();
    if (!response.ok) {
      const detail = Array.isArray(data.detail) ? data.detail.map(x => x.msg).join(', ') : data.detail;
      throw new Error(detail || 'Opslaan mislukt.');
    }

    if (data.email_verzonden) {
      show(`Gelukt: ${data.regiecode}. De Excel is naar kantoor verzonden.`);
      $('#form').reset();
      $('#kleinMateriaal').value = '0';
      window.scrollTo({top: 0, behavior: 'smooth'});
    } else {
      show(`Regielijst ${data.regiecode} is opgeslagen, maar mailen is mislukt: ${data.email_fout || 'onbekende fout'}`, 'error');
    }
  } catch (error) {
    show(error.message, 'error');
  } finally {
    button.disabled = false;
  }
});

if ('serviceWorker' in navigator) navigator.serviceWorker.register('/static/sw.js');
