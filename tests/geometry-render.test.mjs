import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import { test } from 'node:test';
import * as THREE from 'three';
import { parseGeoJSON } from '../src/utils/geojson.js';
import { createThreeShape } from '../src/utils/extrusion.js';

function triangleArea(geometry) {
  const p=geometry.getAttribute('position'), ind=geometry.getIndex();
  let area=0;
  for(let i=0;i<(ind?ind.count:p.count);i+=3) {
    const [a,b,c]=[0,1,2].map(k=>ind?ind.getX(i+k):i+k);
    area+=Math.abs((p.getX(b)-p.getX(a))*(p.getY(c)-p.getY(a))-
                   (p.getY(b)-p.getY(a))*(p.getX(c)-p.getX(a)))/2;
  }
  return area;
}
test('actual Three.js triangulated footprints match independently known net areas',()=>{
  for(const [name,expected] of [['villa-plot',372],['commercial-tower',668],['penthouse-floorplan',354]]) {
    const p=parseGeoJSON(JSON.parse(readFileSync(new URL(`../public/samples/${name}.json`,import.meta.url),'utf8')));
    let renderedArea=0;
    for(const b of p.buildings) {
      const shape=createThreeShape(b.outerRing,b.innerHoles);
      const g=new THREE.ShapeGeometry(shape);
      renderedArea+=triangleArea(g);g.dispose();
    }
    assert.ok(Math.abs(renderedArea-expected)<1e-7,name);
    assert.equal(renderedArea,p.totalFootprintArea,name);
  }
});
test('actual bevel-enabled extrusion leaves a courtyard open through its height',()=>{
  const g=parseGeoJSON({type:'FeatureCollection',properties:{coordinateSpace:'meters'},features:[{
    type:'Feature',geometry:{type:'Polygon',coordinates:[
      [[0,0],[10,0],[10,10],[0,10],[0,0]],
      [[4,4],[6,4],[6,6],[4,6],[4,4]]
    ]}
  }]});
  const b=g.buildings[0];assert.equal(b.area,96);
  const geometry=new THREE.ExtrudeGeometry(createThreeShape(b.outerRing,b.innerHoles),{
    steps:1,depth:6,bevelEnabled:true,bevelThickness:.08,bevelSize:.05,bevelOffset:0,bevelSegments:2
  });
  const material=new THREE.MeshBasicMaterial({side:THREE.DoubleSide});
  const mesh=new THREE.Mesh(geometry,material); mesh.updateMatrixWorld();
  const ray=(x,y)=>new THREE.Raycaster(new THREE.Vector3(x,y,10),new THREE.Vector3(0,0,-1)).intersectObject(mesh);
  assert.equal(ray(0,0).length,0,'courtyard center must remain empty');
  assert.ok(ray(-3,-3).length>0,'solid shell control must intersect');
  geometry.dispose();material.dispose();
});
