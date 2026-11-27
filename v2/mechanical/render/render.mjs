// Render STL scenes to PNG with three.js in headless Chromium (Playwright).
// usage: node render.mjs scene.json out.png   (paths in scene are relative to the scene file)
import http from 'http';
import fs from 'fs';
import path from 'path';
import { createRequire } from 'module';
const require = createRequire(import.meta.url);
const { chromium } = require('playwright');

const [,, sceneFile, outFile] = process.argv;
const sceneDir = path.dirname(path.resolve(sceneFile));
const threeDir = process.env.THREE_DIR || '/tmp/claude-0/render/node_modules/three';
const scene = JSON.parse(fs.readFileSync(sceneFile, 'utf8'));

const html = `<!doctype html><html><head><style>html,body{margin:0;background:${scene.background || '#f3f2ee'}}</style>
<script type="importmap">{"imports":{"three":"/three/build/three.module.js","three/addons/":"/three/examples/jsm/"}}</script></head>
<body><script type="module">
import * as THREE from 'three';
import { STLLoader } from 'three/addons/loaders/STLLoader.js';
const S = ${JSON.stringify(scene)};
const W = S.width || 1600, H = S.height || 1000;
const r = new THREE.WebGLRenderer({antialias:true, preserveDrawingBuffer:true});
r.setSize(W, H); r.setPixelRatio(1);
r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFSoftShadowMap;
document.body.appendChild(r.domElement);
const sc = new THREE.Scene(); sc.background = new THREE.Color(S.background || '#f3f2ee');
let cam;
const c = S.camera;
if (c.ortho) { const h = c.ortho/2, w = h*W/H; cam = new THREE.OrthographicCamera(-w,w,h,-h,-5000,5000); }
else cam = new THREE.PerspectiveCamera(c.fov||30, W/H, 1, 20000);
cam.up.set(...(c.up||[0,1,0])); cam.position.set(...c.pos); cam.lookAt(new THREE.Vector3(...c.target));
sc.add(new THREE.HemisphereLight(0xffffff, 0x9a9a9a, 1.4));
const d = new THREE.DirectionalLight(0xffffff, 2.2); d.position.set(...(S.light||[-300,500,800])); d.castShadow = true;
d.shadow.mapSize.set(2048,2048); const sh = S.shadowSize||400;
Object.assign(d.shadow.camera,{left:-sh,right:sh,top:sh,bottom:-sh,near:1,far:5000}); sc.add(d);
const d2 = new THREE.DirectionalLight(0xffffff, 0.6); d2.position.set(400,-200,300); sc.add(d2);
const loader = new STLLoader();
const geoms = {};
async function geo(p){ if(!geoms[p]) geoms[p] = await new Promise((res,rej)=>loader.load('/scene/'+p, g=>{g.computeVertexNormals(); res(g);}, undefined, rej)); return geoms[p]; }
const deg = Math.PI/180;
function mat(it){ return new THREE.MeshStandardMaterial({color: it.color||'#cccccc', roughness: it.rough ?? 0.75, metalness: it.metal ?? 0.0, transparent: (it.opacity??1)<1, opacity: it.opacity??1, side: THREE.DoubleSide}); }
for (const it of S.items) {
  const g = await geo(it.stl);
  const inst = it.instances || [[...(it.pos||[0,0,0]), ...(it.rot||[0,0,0])]];
  const m = new THREE.InstancedMesh(g, mat(it), inst.length);
  const o = new THREE.Object3D();
  inst.forEach((p,i)=>{ o.position.set(p[0],p[1],p[2]); o.rotation.set((p[3]||0)*deg,(p[4]||0)*deg,(p[5]||0)*deg, 'XYZ'); o.updateMatrix(); m.setMatrixAt(i,o.matrix); });
  m.castShadow = it.shadow !== false; m.receiveShadow = true; sc.add(m);
  if (it.edges) { const eg = new THREE.EdgesGeometry(g, 30); for (const p of inst) { const l = new THREE.LineSegments(eg, new THREE.LineBasicMaterial({color: it.edges})); l.position.set(p[0],p[1],p[2]); l.rotation.set((p[3]||0)*deg,(p[4]||0)*deg,(p[5]||0)*deg); sc.add(l);} }
}
r.render(sc, cam);
window.DONE = true;
</script></body></html>`;

const srv = http.createServer((req, res) => {
  let u = decodeURIComponent(req.url.split('?')[0]);
  let f;
  if (u === '/' ) { res.writeHead(200, {'content-type':'text/html'}); return res.end(html); }
  if (u.startsWith('/three/')) f = path.join(threeDir, u.slice(7));
  else if (u.startsWith('/scene/')) f = path.join(sceneDir, u.slice(7));
  if (!f || !fs.existsSync(f)) { res.writeHead(404); return res.end(); }
  const type = f.endsWith('.js') ? 'text/javascript' : 'application/octet-stream';
  res.writeHead(200, {'content-type': type}); fs.createReadStream(f).pipe(res);
});
await new Promise(r => srv.listen(0, r));
const port = srv.address().port;
const browser = await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const page = await browser.newPage({viewport:{width: scene.width||1600, height: scene.height||1000}});
page.on('console', m => { if (m.type()==='error') console.error('page:', m.text()); });
page.on('pageerror', e => console.error('pageerror:', e.message));
await page.goto(`http://127.0.0.1:${port}/`);
await page.waitForFunction('window.DONE === true', null, {timeout: 600000});
await page.locator('canvas').screenshot({path: outFile, timeout: 300000});
await browser.close(); srv.close();
console.log('wrote', outFile);
