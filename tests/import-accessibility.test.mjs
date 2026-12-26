import assert from 'node:assert/strict';
import { test } from 'node:test';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { createServer } from 'vite';
import react from '@vitejs/plugin-react';
import { fileURLToPath } from 'node:url';

// Load the actual component with the existing Vite/React dev tooling.
// No WebGL, dataset, browser, or added dependency is needed for this semantic test.
test('import drop target is a native focus-visible button with a separate hidden file input', async () => {
  const server = await createServer({
    root: fileURLToPath(new URL('../', import.meta.url)), configFile: false,
    plugins: [react()], appType: 'custom', server: { middlewareMode: true, hmr: false, watch: null },
  });
  try {
    const { default: Sidebar } = await server.ssrLoadModule('/src/components/Sidebar.jsx');
    const noop = () => {};
    const props = {
      plotData: null, selectedSample: 'villa', onSelectSample: noop, onFileUpload: noop,
      floors: 2, setFloors: noop, floorHeight: 3.2, setFloorHeight: noop,
      wireframe: false, setWireframe: noop, materialStyle: 'clay', setMaterialStyle: noop,
      timeOfDay: 10.5, setTimeOfDay: noop, isPlayingSun: false, setIsPlayingSun: noop,
      cameraView: 'perspective', setCameraView: noop, isMeasuring: false, setIsMeasuring: noop,
      unit: 'm', setUnit: noop, measurements: [], setMeasurements: noop, onCaptureScreenshot: noop,
    };
    const html = renderToStaticMarkup(React.createElement(Sidebar, props));
    const buttons = [...html.matchAll(/<button\b[^>]*>[\s\S]*?<\/button>/g)].map(m => m[0]);
    const control = buttons.find(b => b.includes('Import GeoJSON or SVG'));
    assert.ok(control, 'visible import control must be a native button');
    assert.match(control, /<button\b[^>]*type="button"/);
    assert.match(control, /focus-visible:ring-2/);
    assert.doesNotMatch(control, /<input\b/);
    const fileInput = html.match(/<input\b[^>]*type="file"[^>]*\/>/)?.[0];
    assert.ok(fileInput, 'the file input remains available to the import handler');
    assert.match(fileInput, /hidden=""/);
    assert.match(fileInput, /accept="\.json,\.geojson,\.svg"/);
  } finally {
    await server.close();
  }
});
