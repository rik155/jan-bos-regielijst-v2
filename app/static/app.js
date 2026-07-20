const $ = selector => document.querySelector(selector);


const signatureCanvas = $('#signatureCanvas');
const signatureContext = signatureCanvas.getContext('2d');
let signatureHasInk = false;
let drawing = false;

function resizeSignatureCanvas() {
  const rect = signatureCanvas.getBoundingClientRect();
  const ratio = Math.max(window.devicePixelRatio || 1, 1);
  const previous = signatureHasInk ? signatureCanvas.toDataURL('image/png') : null;

  signatureCanvas.width = Math.round(rect.width * ratio);
  signatureCanvas.height = Math.round(rect.height * ratio);
  signatureContext.setTransform(ratio, 0, 0, ratio, 0, 0);
  signatureContext.lineCap = 'round';
  signatureContext.lineJoin = 'round';
  signatureContext.lineWidth = 2.4;
  signatureContext.strokeStyle = '#111827';

  if (previous) {
    const image = new Image();
    image.onload = () => signatureContext.drawImage(image, 0, 0, rect.width, rect.height);
    image.src = previous;
  }
}

function signaturePoint(event) {
  const rect = signatureCanvas.getBoundingClientRect();
  return {x: event.clientX - rect.left, y: event.clientY - rect.top};
}

signatureCanvas.addEventListener('pointerdown', event => {
  event.preventDefault();
  drawing = true;
  signatureHasInk = true;
  signatureCanvas.setPointerCapture(event.pointerId);
  const point = signaturePoint(event);
  signatureContext.beginPath();
  signatureContext.moveTo(point.x, point.y);
});

signatureCanvas.addEventListener('pointermove', event => {
  if (!drawing) return;
  event.preventDefault();
  const point = signaturePoint(event);
  signatureContext.lineTo(point.x, point.y);
  signatureContext.stroke();
});

function stopSignature(event) {
  if (!drawing) return;
  drawing = false;
  signatureContext.closePath();
  if (event?.pointerId !== undefined && signatureCanvas.hasPointerCapture(event.pointerId)) {
    signatureCanvas.releasePointerCapture(event.pointerId);
  }
}

signatureCanvas.addEventListener('pointerup', stopSignature);
signatureCanvas.addEventListener('pointercancel', stopSignature);
signatureCanvas.addEventListener('pointerleave', stopSignature);

$('#clearSignature').addEventListener('click', () => {
  signatureContext.clearRect(0, 0, signatureCanvas.width, signatureCanvas.height);
  signatureHasInk = false;
  $('#signatureError').textContent = '';
});

window.addEventListener('resize', resizeSignatureCanvas);
requestAnimationFrame(resizeSignatureCanvas);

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
    handtekening_data: signatureCanvas.toDataURL('image/png'),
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
    if (!signatureHasInk) {
      $('#signatureError').textContent = 'Laat de klant eerst een handtekening zetten.';
      throw new Error('De handtekening van de klant ontbreekt.');
    }
    $('#signatureError').textContent = '';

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
      signatureContext.clearRect(0, 0, signatureCanvas.width, signatureCanvas.height);
      signatureHasInk = false;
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
