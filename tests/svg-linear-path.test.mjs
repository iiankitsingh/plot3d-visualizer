import assert from 'node:assert/strict';
import { test } from 'node:test';
import { parseLinearSvgPath } from '../src/utils/linearSvgPath.js';
import { computePolygonArea, computePolygonPerimeter } from '../src/utils/geojson.js';

const square=[[0,0],[10,0],[10,10],[0,10],[0,0]];
test('absolute implicit pairs and relative h/v commands preserve all vertices',()=>{
  for(const d of [
    'M0 0L10 0 10 10 0 10Z',
    'M0 0 10 0 10 10 0 10Z',
    'm0 0 h10 v10 h-10 z',
    'M0,0 H10 V10 H0 Z',
    'M0,0 l10 0 0 10 -10 0z',
    'M0 0 L1e1 0 10 1e1 0 10 Z',
    'M0 0 H10 V10 H0',
  ]) {
    const ring=parseLinearSvgPath(d);
    assert.deepEqual(ring,square,d);
    assert.equal(computePolygonArea(ring),100,d);
    assert.equal(computePolygonPerimeter(ring),40,d);
  }
});
test('repeated H/V values and compact coordinate signs are parsed',()=>{
  assert.deepEqual(parseLinearSvgPath('M0 0 H5 10 V5 10 h-5-5 z'),
    [[0,0],[5,0],[10,0],[10,5],[10,10],[5,10],[0,10],[0,0]]);
  assert.deepEqual(parseLinearSvgPath('M-5-5h10v10h-10z'),
    [[-5,-5],[5,-5],[5,5],[-5,5],[-5,-5]]);
});
test('unsupported and incomplete geometry is rejected instead of partially imported',()=>{
  for(const d of ['L0 0 L10 0 L0 10Z','M0 0 C5 0 5 5 10 10 L0 10Z',
    'M0 0 L10 0 M20 20 L30 20 L30 30Z','M0 0 L10 0 10Z','M0 0 L1e999 0 10 10Z',
    'M0 0 L10 0 L10 10Z 0 10','M0 0 L10 0 L10 10 Z M20 20', 'M0 0L10 0Z','M0 0?L10 10Z']) {
    assert.throws(()=>parseLinearSvgPath(d),undefined,d);
  }
});
