import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { parseGeoJSON } from '../src/utils/geojson.js';

const ring = (x, y, w, h = w) => [[x,y],[x+w,y],[x+w,y+h],[x,y+h],[x,y]];
const polygon = (coordinates, properties = {}) => ({type:'Feature',properties,geometry:{type:'Polygon',coordinates}});
const collection = (features, coordinateSpace) => ({
  type:'FeatureCollection',features,
  ...(coordinateSpace ? {properties:{coordinateSpace}} : {})
});
function approx(actual, expected, tol=1e-7) {
  assert.ok(Math.abs(actual-expected)<=tol, `${actual} vs ${expected}`);
}

test('bundled local-metre villa, tower and penthouse use their intended scales and net areas', () => {
  // Independent rectangles/decomposition, not the implementation's shoelace formula.
  const cases = [
    ['villa-plot',36,30,24*18-8*6-4*3,84,2,3.2],
    ['commercial-tower',44,36,32*24-10*10,112,8,3.8],
    ['penthouse-floorplan',30,24,24*10+14*8+6*3-4*4,84,1,3.4],
  ];
  for (const [name,width,depth,area,perimeter,floors,height] of cases) {
    const source=JSON.parse(readFileSync(new URL(`../public/samples/${name}.json`,import.meta.url),'utf8'));
    const plot=parseGeoJSON(source);
    assert.equal(plot.bounds.width,width,name);
    assert.equal(plot.bounds.depth,depth,name);
    assert.equal(plot.totalFootprintArea,area,name);
    assert.equal(plot.totalPerimeter,perimeter,name);
    assert.equal(plot.buildings[0].defaultFloors,floors,name);
    assert.equal(plot.buildings[0].floorHeight,height,name);
  }
});
test('small explicit local coordinates do not become geographic degrees',()=>{
  const p=parseGeoJSON(collection([polygon([ring(0,0,10),ring(2,2,2)])],'meters'));
  assert.equal(p.bounds.width,10); assert.equal(p.totalFootprintArea,96);
  assert.equal(p.totalPerimeter,40); assert.equal(p.buildings[0].innerHoles.length,1);
});
test('planar courtyard areas are subtracted independent of hole winding',()=>{
  const p=parseGeoJSON({type:'Polygon',coordinates:[ring(1000,1000,10),ring(1002,1002,2).reverse(),ring(1006,1006,1)]});
  assert.equal(p.totalFootprintArea,95); assert.equal(p.totalPerimeter,40);
});
test('disjoint geographic features share a document origin and retain relative positions',()=>{
  const p=parseGeoJSON(collection([polygon([ring(72,19,.0001)]),polygon([ring(72.001,19,.0001)])]));
  const k=6378137*Math.PI/180*Math.cos(19*Math.PI/180);
  approx(p.buildings[1].outerRing[0][0]-p.buildings[0].outerRing[0][0],.001*k);
  approx(p.bounds.width,.0011*k);
});
test('boundary and building geographic coordinates use the same reference, not their own origins',()=>{
  const p=parseGeoJSON(collection([polygon([ring(72,19,.001)],{type:'boundary'}),polygon([ring(72.0002,19.0002,.0002)])],'geographic'));
  const k=6378137*Math.PI/180;
  approx(p.buildings[0].outerRing[0][0]-p.boundaries[0].outerRing[0][0],.0002*k*Math.cos(19*Math.PI/180));
  approx(p.buildings[0].outerRing[0][1]-p.boundaries[0].outerRing[0][1],.0002*k);
});
test('multipart geographic geometry retains inter-polygon displacement',()=>{
  const geom={type:'MultiPolygon',coordinates:[[ring(72,19,.0001)],[ring(72.002,19.001,.0001)]]};
  const p=parseGeoJSON(geom);
  const k=6378137*Math.PI/180;
  approx(p.buildings[1].outerRing[0][0]-p.buildings[0].outerRing[0][0],.002*k*Math.cos(19*Math.PI/180));
  approx(p.buildings[1].outerRing[0][1]-p.buildings[0].outerRing[0][1],.001*k);
});
test('legacy unambiguous local and single geographic polygons retain existing behavior',()=>{
  const p=parseGeoJSON({type:'Polygon',coordinates:[ring(1000,1000,5)]});
  assert.equal(p.bounds.width,5); assert.equal(p.totalFootprintArea,25);
  const q=parseGeoJSON({type:'Polygon',coordinates:[ring(72,19,.0001)]});
  const k=6378137*Math.PI/180; approx(q.totalFootprintArea,.0001**2*k*k*Math.cos(19*Math.PI/180),1e-6);
});
test('boundary-only fallback and defaults are preserved',()=>{
  const p=parseGeoJSON(collection([polygon([ring(1000,1000,4)],{type:'boundary'})]));
  assert.equal(p.buildings.length,1); assert.equal(p.boundaries.length,1);
  assert.equal(p.totalFootprintArea,16); assert.equal(p.buildings[0].defaultFloors,2); assert.equal(p.buildings[0].floorHeight,3);
});
