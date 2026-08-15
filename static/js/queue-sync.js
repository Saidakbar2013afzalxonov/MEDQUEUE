/**
 * MedQueue Tashkent - Real-Time Queue Synchronization & Audio Chime Engine
 */

class MedQueueAudio {
  constructor() {
    this.audioCtx = null;
  }

  init() {
    if (!this.audioCtx) {
      const AudioContext = window.AudioContext || window.webkitAudioContext;
      if (AudioContext) {
        this.audioCtx = new AudioContext();
      }
    }
  }

  playChime() {
    try {
      this.init();
      if (!this.audioCtx) return;
      if (this.audioCtx.state === 'suspended') {
        this.audioCtx.resume();
      }

      const now = this.audioCtx.currentTime;
      // High quality 3-tone hospital chime: E5 (659.25Hz) -> G#5 (830.61Hz) -> B5 (987.77Hz)
      const tones = [
        { freq: 659.25, start: 0.0, dur: 0.35 },
        { freq: 830.61, start: 0.25, dur: 0.4 },
        { freq: 987.77, start: 0.55, dur: 0.8 },
      ];

      tones.forEach(t => {
        const osc = this.audioCtx.createOscillator();
        const gain = this.audioCtx.createGain();

        osc.type = 'sine';
        osc.frequency.setValueAtTime(t.freq, now + t.start);

        gain.gain.setValueAtTime(0, now + t.start);
        gain.gain.linearRampToValueAtTime(0.3, now + t.start + 0.05);
        gain.gain.exponentialRampToValueAtTime(0.001, now + t.start + t.dur);

        osc.connect(gain);
        gain.connect(this.audioCtx.destination);

        osc.start(now + t.start);
        osc.stop(now + t.start + t.dur + 0.1);
      });
    } catch (e) {
      console.warn('Audio chime note could not be played:', e);
    }
  }

  speakCall(ticketCode, roomNumber) {
    if ('speechSynthesis' in window) {
      try {
        window.speechSynthesis.cancel();
        const utterance = new SpeechSynthesisUtterance(`Bemor ${ticketCode}, ${roomNumber} qabuliga marhamat.`);
        utterance.lang = 'uz-UZ';
        utterance.rate = 0.95;
        window.speechSynthesis.speak(utterance);
      } catch (e) {
        console.warn('Speech synthesis error:', e);
      }
    }
  }
}

const mqAudio = new MedQueueAudio();

// Unlock audio context on any user click
document.addEventListener('click', () => mqAudio.init(), { once: true });

// ==========================================
// Patient Live Queue Tracker Polling
// ==========================================
class PatientQueueTracker {
  constructor(ticketCode, options = {}) {
    this.ticketCode = ticketCode;
    this.pollInterval = options.pollInterval || 2500;
    this.timer = null;
    this.lastStatus = options.initialStatus || 'waiting';
    this.lastPeopleAhead = options.initialPeopleAhead || 0;
    this.isCalled = false;
  }

  start() {
    this.poll();
    this.timer = setInterval(() => this.poll(), this.pollInterval);
  }

  stop() {
    if (this.timer) {
      clearInterval(this.timer);
      this.timer = null;
    }
  }

  async poll() {
    try {
      const response = await fetch(`/api/v1/queue/status/${this.ticketCode}/`);
      if (!response.ok) return;
      const data = await response.json();

      if (data.success) {
        this.updateUI(data);
      }
    } catch (err) {
      console.error('Queue poll error:', err);
    }
  }

  updateUI(data) {
    const peopleAheadEl = document.getElementById('peopleAheadCount');
    const estWaitEl = document.getElementById('estWaitMinutes');
    const statusBadgeEl = document.getElementById('ticketStatusBadge');
    const callingAlertEl = document.getElementById('callingTurnAlert');
    const progressBarEl = document.getElementById('queueProgressBar');
    const currentActiveEl = document.getElementById('currentActiveTicket');

    // Smoothly update numbers with highlight
    if (peopleAheadEl && this.lastPeopleAhead !== data.people_ahead) {
      peopleAheadEl.classList.add('text-warning');
      peopleAheadEl.innerText = data.people_ahead;
      setTimeout(() => peopleAheadEl.classList.remove('text-warning'), 600);
      this.lastPeopleAhead = data.people_ahead;
    }

    if (estWaitEl) {
      estWaitEl.innerText = `~${data.estimated_wait_minutes} min`;
    }

    if (currentActiveEl && data.current_active_ticket) {
      currentActiveEl.innerText = data.current_active_ticket;
    }

    // Step progress update
    this.updateStepIndicators(data.people_ahead, data.status);

    // Status transition handling
    if (data.status === 'called' || data.status === 'in_consultation') {
      if (!this.isCalled) {
        this.isCalled = true;
        // Trigger alert effects!
        mqAudio.playChime();
        if (navigator.vibrate) {
          navigator.vibrate([300, 150, 300, 150, 600]);
        }
        if (callingAlertEl) {
          callingAlertEl.classList.remove('d-none');
        }
      }

      if (statusBadgeEl) {
        statusBadgeEl.className = 'badge-status-called fs-6 py-2 px-4 shadow-sm';
        statusBadgeEl.innerHTML = '<i class="bi bi-bell-fill me-1"></i> Sizning navbatingiz! Xonaga kiring';
      }

      if (progressBarEl) {
        progressBarEl.style.width = '100%';
        progressBarEl.className = 'progress-bar progress-bar-striped progress-bar-animated bg-success';
      }
    } else if (data.status === 'completed') {
      if (statusBadgeEl) {
        statusBadgeEl.className = 'badge bg-success fs-6 py-2 px-3';
        statusBadgeEl.innerHTML = '<i class="bi bi-check-circle-fill me-1"></i> Qabul tugallandi';
      }
      if (callingAlertEl) callingAlertEl.classList.add('d-none');
      this.stop();
    } else if (data.status === 'skipped') {
      if (statusBadgeEl) {
        statusBadgeEl.className = 'badge bg-warning text-dark fs-6 py-2 px-3';
        statusBadgeEl.innerHTML = '<i class="bi bi-pause-circle-fill me-1"></i> O\'tkazib yuborildi';
      }
    }
  }

  updateStepIndicators(peopleAhead, status) {
    const step3 = document.getElementById('stepNode3');
    const step2 = document.getElementById('stepNode2');
    const step1 = document.getElementById('stepNode1');
    const step0 = document.getElementById('stepNode0');

    if (!step0) return;

    // Reset classes
    [step3, step2, step1, step0].forEach(el => {
      if (el) el.className = 'queue-step-item';
    });

    if (status === 'called' || status === 'in_consultation' || peopleAhead === 0) {
      if (step3) step3.classList.add('completed');
      if (step2) step2.classList.add('completed');
      if (step1) step1.classList.add('completed');
      if (step0) step0.classList.add('calling');
    } else if (peopleAhead === 1) {
      if (step3) step3.classList.add('completed');
      if (step2) step2.classList.add('completed');
      if (step1) step1.classList.add('active');
    } else if (peopleAhead === 2) {
      if (step3) step3.classList.add('completed');
      if (step2) step2.classList.add('active');
    } else {
      if (step3) step3.classList.add('active');
    }
  }
}

// ==========================================
// Doctor Dashboard Queue Controller
// ==========================================
class DoctorQueueManager {
  constructor(doctorId) {
    this.doctorId = doctorId;
  }

  async callNextPatient() {
    const btn = document.getElementById('btnNextPatient');
    if (btn) {
      btn.disabled = true;
      btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Chaqirilmoqda...';
    }

    try {
      const response = await fetch('/api/v1/doctor/next-patient/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': this.getCsrfToken(),
        },
        body: JSON.stringify({ doctor_id: this.doctorId }),
      });

      const data = await response.json();
      if (data.success) {
        mqAudio.playChime();
        if (data.has_next && data.current_ticket) {
          mqAudio.speakCall(data.current_ticket.ticket_code, 'shifokor xonasi');
          this.renderActivePatient(data.current_ticket);
          this.showToast('Bemor chaqirildi!', `Talon: ${data.current_ticket.ticket_code} (${data.current_ticket.patient_name})`, 'success');
        } else {
          this.showToast('Navbat tugadi', data.message, 'info');
        }
        // Refresh queue table
        this.reloadDoctorQueue();
      } else {
        this.showToast('Xatolik', data.error || 'Amalni bajarib bo\'lmadi', 'danger');
      }
    } catch (err) {
      console.error('Next patient error:', err);
      this.showToast('Xatolik', 'Tarmoq xatosi yuz berdi', 'danger');
    } finally {
      if (btn) {
        btn.disabled = false;
        btn.innerHTML = '<i class="bi bi-arrow-right-circle-fill me-2 fs-5"></i>KEYINGI BEMOR';
      }
    }
  }

  async completeConsultation(ticketId) {
    const diagnosis = document.getElementById('consultDiagnosis')?.value || '';
    const treatment = document.getElementById('consultTreatment')?.value || '';
    const notes = document.getElementById('consultNotes')?.value || '';
    const prescription = document.getElementById('consultPrescription')?.value || '';

    try {
      const response = await fetch('/api/v1/doctor/complete-patient/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': this.getCsrfToken(),
        },
        body: JSON.stringify({
          ticket_id: ticketId,
          doctor_id: this.doctorId,
          diagnosis: diagnosis,
          treatment_plan: treatment,
          doctor_notes: notes,
          prescription: prescription,
        }),
      });

      const data = await response.json();
      if (data.success) {
        this.showToast('Qabul yakunlandi', data.message, 'success');
        setTimeout(() => location.reload(), 800);
      }
    } catch (err) {
      console.error('Complete error:', err);
    }
  }

  async skipPatient(ticketId) {
    if (!confirm('Haqiqatdan ham ushbu bemorni o\'tkazib yubormoqchimisiz?')) return;
    try {
      const response = await fetch('/api/v1/doctor/skip-patient/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': this.getCsrfToken(),
        },
        body: JSON.stringify({ ticket_id: ticketId }),
      });

      const data = await response.json();
      if (data.success) {
        this.showToast('O\'tkazib yuborildi', data.message, 'warning');
        setTimeout(() => location.reload(), 600);
      }
    } catch (err) {
      console.error('Skip error:', err);
    }
  }

  async toggleStatus(status) {
    try {
      const response = await fetch('/api/v1/doctor/toggle-status/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': this.getCsrfToken(),
        },
        body: JSON.stringify({ doctor_id: this.doctorId, status: status }),
      });
      const data = await response.json();
      if (data.success) {
        this.showToast('Holat yangilandi', `Yangi holat: ${data.status_display}`, 'info');
        setTimeout(() => location.reload(), 500);
      }
    } catch (err) {
      console.error('Status toggle error:', err);
    }
  }

  renderActivePatient(ticket) {
    const cardEl = document.getElementById('activePatientCardContainer');
    if (!cardEl) return;

    cardEl.innerHTML = `
      <div class="mq-card border-primary p-4 shadow-lg mb-4 bg-white position-relative">
        <div class="d-flex justify-content-between align-items-center mb-3">
          <span class="badge bg-primary fs-6 px-3 py-2">
            <i class="bi bi-person-check-fill me-1"></i> HOZIR QABULDA
          </span>
          <span class="text-muted small"><i class="bi bi-clock me-1"></i> Chaqirildi: ${ticket.called_at}</span>
        </div>
        <div class="row align-items-center">
          <div class="col-md-7">
            <div class="d-flex align-items-center gap-3">
              <div class="queue-code-display text-primary" style="font-size: 2.75rem;">${ticket.ticket_code}</div>
              <div>
                <h4 class="mb-0 fw-bold">${ticket.patient_name}</h4>
                <p class="text-muted mb-0 small">
                  <i class="bi bi-telephone me-1"></i> ${ticket.patient_phone || 'Tel ko\'rsatilmagan'} | 
                  <span>Qon: <b>${ticket.blood_group || 'Noma\'lum'}</b></span>
                </p>
                <p class="text-secondary small mb-0 mt-1">Shikoyat: "${ticket.chief_complaint || 'Rejali ko\'rik'}"</p>
              </div>
            </div>
          </div>
          <div class="col-md-5 text-md-end mt-3 mt-md-0">
            <button class="btn btn-success btn-lg px-4 me-2 fw-semibold" onclick="docQueue.openConsultModal(${ticket.id})">
              <i class="bi bi-check2-circle me-1"></i> Qabulni tugatish
            </button>
            <button class="btn btn-outline-warning btn-sm" onclick="docQueue.skipPatient(${ticket.id})">
              <i class="bi bi-skip-forward me-1"></i> O'tkazish
            </button>
          </div>
        </div>
      </div>
    `;
  }

  async reloadDoctorQueue() {
    try {
      const res = await fetch(`/api/v1/doctor/queue-list/${this.doctorId}/`);
      const data = await res.json();
      if (data.success) {
        const badgeEl = document.getElementById('waitingQueueBadge');
        if (badgeEl) badgeEl.innerText = data.waiting;
      }
    } catch (e) {}
  }

  showToast(title, message, type = 'info') {
    let container = document.getElementById('mqToastContainer');
    if (!container) {
      container = document.createElement('div');
      container.id = 'mqToastContainer';
      container.className = 'mq-toast-container';
      document.body.appendChild(container);
    }

    const toastId = 'toast_' + Date.now();
    const bgClass = type === 'success' ? 'bg-success text-white' : (type === 'danger' ? 'bg-danger text-white' : (type === 'warning' ? 'bg-warning text-dark' : 'bg-primary text-white'));

    const toastHtml = `
      <div id="${toastId}" class="toast align-items-center ${bgClass} border-0 show shadow-lg mb-2" role="alert" aria-live="assertive" aria-atomic="true">
        <div class="d-flex">
          <div class="toast-body">
            <strong>${title}</strong><br>${message}
          </div>
          <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>
        </div>
      </div>
    `;
    container.insertAdjacentHTML('beforeend', toastHtml);
    setTimeout(() => {
      const el = document.getElementById(toastId);
      if (el) el.remove();
    }, 4500);
  }

  getCsrfToken() {
    const cookie = document.cookie.split('; ').find(row => row.startsWith('csrftoken='));
    return cookie ? cookie.split('=')[1] : '';
  }
}

// ==========================================
// Landing Page Live Demo Simulator
// ==========================================
let demoStep = 3;
function runLandingQueueDemo() {
  const peopleEl = document.getElementById('heroDemoPeopleAhead');
  const timeEl = document.getElementById('heroDemoWaitTime');
  const codeEl = document.getElementById('heroDemoTicketCode');
  const badgeEl = document.getElementById('heroDemoStatusBadge');
  const demoCardEl = document.getElementById('heroDemoCard');

  mqAudio.init();
  mqAudio.playChime();

  if (demoStep > 1) {
    demoStep--;
    if (peopleEl) peopleEl.innerText = `${demoStep} kishi`;
    if (timeEl) timeEl.innerText = `~${demoStep * 9} min`;
    if (badgeEl) {
      badgeEl.className = 'pulse-badge';
      badgeEl.innerHTML = `<span class="pulse-dot"></span> Navbat yaqinlashmoqda (${demoStep})`;
    }
  } else if (demoStep === 1) {
    demoStep = 0;
    if (peopleEl) peopleEl.innerText = '0 kishi';
    if (timeEl) timeEl.innerText = 'HOZIR!';
    if (badgeEl) {
      badgeEl.className = 'badge-status-called px-3 py-2 rounded-pill';
      badgeEl.innerHTML = '<i class="bi bi-bell-fill me-1"></i> SIZNING NAVBATINGIZ! XONAGA KIRING';
    }
    if (demoCardEl) {
      demoCardEl.style.boxShadow = '0 0 45px rgba(16, 185, 129, 0.6)';
    }
  } else {
    // Reset back to 3 for continuous testing
    demoStep = 3;
    if (peopleEl) peopleEl.innerText = '2 kishi';
    if (timeEl) timeEl.innerText = '~18 min';
    if (badgeEl) {
      badgeEl.className = 'pulse-badge';
      badgeEl.innerHTML = '<span class="pulse-dot"></span> Jonli navbat faol';
    }
    if (demoCardEl) {
      demoCardEl.style.boxShadow = '';
    }
  }
}
