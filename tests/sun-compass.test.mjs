import assert from 'node:assert/strict';
import { test } from 'node:test';
import { computeSunParameters } from '../src/utils/sunCalc.js';

const degrees = angle => angle * 180 / Math.PI;
const northClockwise = ([x, , z]) => ((degrees(Math.atan2(x, -z)) + 360) % 360);

test('illustrative arc follows the scene compass: east, south, west', () => {
  for (const [hour, bearing] of [[6, 90], [9, 135], [12, 180], [15, 225], [18, 270]]) {
    const p = computeSunParameters(hour);
    assert.equal(p.azimuthDeg, bearing);
    assert.ok(Math.abs(northClockwise(p.position) - bearing) < 1e-8, `bearing at ${hour}`);
  }
});

test('all 241 slider stops report the angle of the rendered light including the visual floor', () => {
  let previous = 0;
  for (let step = 0; step <= 240; step++) {
    const p = computeSunParameters(6 + step / 20);
    const [x, y, z] = p.position;
    assert.equal(p.azimuthDeg, Math.round(northClockwise(p.position)));
    assert.equal(p.elevationDeg, Math.round(degrees(Math.atan2(y, Math.hypot(x, z)))));
    assert.ok(p.azimuthDeg >= previous);
    assert.ok(y >= 1.5);
    previous = p.azimuthDeg;
  }
});

test('display time and illustrative light controls retain their previous meaning', () => {
  assert.equal(computeSunParameters(6).formattedTime, '6:00 AM');
  assert.equal(computeSunParameters(12).formattedTime, '12:00 PM');
  assert.equal(computeSunParameters(17.2).formattedTime, '5:12 PM');
  assert.equal(computeSunParameters(18).formattedTime, '6:00 PM');
  assert.equal(computeSunParameters(12).elevationDeg, 65);
  assert.equal(computeSunParameters(12).sunIntensity, 1.5);
});
