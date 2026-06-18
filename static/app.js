/* pySDFlasher — frontend logic */

const flashForm    = document.getElementById('flashForm');
const progressCard = document.getElementById('progressCard');
const resultCard   = document.getElementById('resultCard');

const flashBtn    = document.getElementById('flashBtn');
const cancelBtn   = document.getElementById('cancelBtn');
const newFlashBtn = document.getElementById('newFlashBtn');
const refreshBtn  = document.getElementById('refreshDisks');

const progressBar    = document.getElementById('progressBar');
const progressDetail = document.getElementById('progressDetail');
const logOutput      = document.getElementById('logOutput');
const resultIcon     = document.getElementById('resultIcon');
const resultMessage  = document.getElementById('resultMessage');

let eventSource = null;

// ── Helpers ──────────────────────────────────────────────────────────────

function appendLog(text, cls = '') {
  const el = document.createElement('div');
  if (cls) el.className = cls;
  el.textContent = text;
  logOutput.appendChild(el);
  logOutput.scrollTop = logOutput.scrollHeight;
}

function setProgress(pct, written, total) {
  const label = pct + '%';
  progressBar.style.width = Math.max(pct, 2) + '%';
  progressBar.textContent = label;

  if (written != null && total != null) {
    const mb = (written / 1_048_576).toFixed(0);
    const totalMb = (total / 1_048_576).toFixed(0);
    progressDetail.textContent = `${mb} / ${totalMb} MB`;
  } else if (pct > 0) {
    progressDetail.textContent = '';
  }
}

function showSection(id) {
  [flashForm, progressCard, resultCard].forEach(el => el.classList.add('hidden'));
  document.getElementById(id).classList.remove('hidden');
}

function showResult(success, message) {
  resultIcon.textContent = success ? '✔' : '✕';
  resultIcon.className   = 'result-icon' + (success ? '' : ' error');
  resultMessage.textContent = message;
  showSection('resultCard');
}

// ── Flash ─────────────────────────────────────────────────────────────────

flashBtn.addEventListener('click', () => {
  const image  = document.getElementById('image').value;
  const device = document.getElementById('device').value;

  if (!image || !device) {
    alert('Wybierz obraz i urządzenie docelowe.');
    return;
  }

  // Reset
  logOutput.innerHTML = '';
  setProgress(0, null, null);
  progressDetail.textContent = '';
  showSection('progressCard');

  const url = `/flash/stream?image=${encodeURIComponent(image)}&device=${encodeURIComponent(device)}`;
  eventSource = new EventSource(url);

  eventSource.onmessage = ({ data }) => {
    const event = JSON.parse(data);

    switch (event.type) {
      case 'log':
        appendLog(event.message);
        break;

      case 'progress':
        setProgress(event.percent ?? 0, event.written ?? null, event.total ?? null);
        break;

      case 'done':
        setProgress(100, event.written ?? null, event.total ?? null);
        appendLog(event.message, 'log-success');
        eventSource.close();
        eventSource = null;
        showResult(true, event.message);
        break;

      case 'error':
        appendLog('BŁĄD: ' + event.message, 'log-error');
        eventSource.close();
        eventSource = null;
        showResult(false, event.message);
        break;
    }
  };

  eventSource.onerror = () => {
    if (eventSource && eventSource.readyState !== EventSource.CLOSED) {
      appendLog('Utracono połączenie z serwerem.', 'log-error');
      eventSource.close();
      eventSource = null;
      showResult(false, 'Utracono połączenie z serwerem.');
    }
  };
});

// ── Cancel ────────────────────────────────────────────────────────────────

cancelBtn.addEventListener('click', () => {
  if (eventSource) {
    eventSource.close();
    eventSource = null;
  }
  showSection('flashForm');
});

// ── New flash ─────────────────────────────────────────────────────────────

newFlashBtn.addEventListener('click', () => {
  showSection('flashForm');
});

// ── Refresh disk list ─────────────────────────────────────────────────────

refreshBtn.addEventListener('click', async () => {
  refreshBtn.textContent = '…';
  refreshBtn.disabled = true;

  try {
    const res = await fetch('/api/disks');
    if (!res.ok) throw new Error('HTTP ' + res.status);

    const disks = await res.json();
    const select = document.getElementById('device');
    select.innerHTML = '';

    if (disks.length === 0) {
      const opt = document.createElement('option');
      opt.disabled = true;
      opt.value = '';
      opt.textContent = 'Brak wykrytych dysków USB';
      select.appendChild(opt);
      flashBtn.disabled = true;
    } else {
      disks.forEach(disk => {
        const opt = document.createElement('option');
        opt.value = disk.path;
        opt.textContent = `${disk.path} — ${disk.model} (${disk.size})`;
        select.appendChild(opt);
      });
      const hasImages = document.getElementById('image').options.length > 0
        && document.getElementById('image').value !== '';
      flashBtn.disabled = !hasImages;
    }
  } catch (err) {
    console.error('Błąd odświeżania dysków:', err);
  } finally {
    refreshBtn.textContent = '↺ Odśwież';
    refreshBtn.disabled = false;
  }
});
