(function () {
  'use strict';

  const INVALID = 'Fill in all fields. Data, rate and window must be positive. Times cannot be negative.';

  function calculateColdWindow(input) {
    const keys = ['size', 'rate', 'fixed', 'reserve', 'windowMin'];
    if (keys.some(key => typeof input[key] !== 'number' || !Number.isFinite(input[key])) ||
        input.size < 0.01 || input.rate < 0.01 || input.windowMin < 1 ||
        input.fixed < 0 || input.reserve < 0) {
      return { ok: false, message: INVALID };
    }
    const copy = Math.ceil(input.size * 1024 / input.rate / 60);
    const forward = Math.ceil(copy + input.fixed);
    const deadline = Math.floor(input.windowMin - input.reserve);
    const margin = deadline - forward;
    if (deadline <= 0) {
      return { ok: true, copy, forward, deadline, margin, message: 'Recovery consumes the entire window or more. Reschedule.' };
    }
    const tail = margin < 0 ? 'Short by ' + (-margin) + ' min.' : margin === 0 ? 'No margin remains.' : 'Margin ' + margin + ' min.';
    return {
      ok: true,
      copy,
      forward,
      deadline,
      margin,
      message: 'Copy ' + copy + ' min. Forward work ' + forward + ' min. Decide by minute ' + deadline + '. ' + tail
    };
  }

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = { calculateColdWindow };
  }
  if (typeof document === 'undefined') return;

  const form = document.getElementById('hyperv-window-form');
  if (!form) return;
  const result = document.getElementById('hyperv-window-result');

  function update() {
    const input = {
      size: form.elements.size.valueAsNumber,
      rate: form.elements.rate.valueAsNumber,
      fixed: form.elements.fixed.valueAsNumber,
      reserve: form.elements.reserve.valueAsNumber,
      windowMin: form.elements.windowMin.valueAsNumber
    };
    const fields = Array.from(form.querySelectorAll('input'));
    const invalid = fields.some(field => !Number.isFinite(field.valueAsNumber) || !field.validity.valid);
    result.textContent = invalid ? INVALID : calculateColdWindow(input).message;
  }

  form.hidden = false;
  form.addEventListener('submit', event => { event.preventDefault(); update(); });
  form.addEventListener('input', update);
  form.addEventListener('reset', () => { setTimeout(update, 0); });
  update();
})();
