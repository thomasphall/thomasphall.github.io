const assert = require('node:assert/strict');
const { calculateColdWindow } = require('../assets/js/hyperv-window.js');

const base = { size: 480, rate: 120, fixed: 30, reserve: 25, windowMin: 120 };
assert.equal(calculateColdWindow(base).message, 'Copy 69 min. Forward work 99 min. Decide by minute 95. Short by 4 min.');
assert.equal(calculateColdWindow({ ...base, rate: 150 }).message, 'Copy 55 min. Forward work 85 min. Decide by minute 95. Margin 10 min.');
assert.equal(calculateColdWindow({ ...base, rate: 127 }).message, 'Copy 65 min. Forward work 95 min. Decide by minute 95. No margin remains.');
assert.equal(calculateColdWindow({ ...base, windowMin: 20 }).message, 'Recovery consumes the entire window or more. Reschedule.');
for (const patch of [{ rate: 0 }, { rate: NaN }, { size: 0 }, { windowMin: 0.5 }, { fixed: -1 }, { reserve: -1 }]) {
  const result = calculateColdWindow({ ...base, ...patch });
  assert.equal(result.ok, false);
  assert.match(result.message, /positive/);
}
console.log('Hyper-V window example, margin, no-margin, reschedule, and invalid inputs passed.');
