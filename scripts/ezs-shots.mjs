// Chụp 2 bảng của EZS Dashboard (v2) để gửi kèm report Zalo:
//   - TikTok: bảng "Creator"          → shots/ezs-1-tiktok-creator.jpg
//   - Shopee: bảng "PFM theo ID kênh" → shots/ezs-2-shopee-id.jpg
// Cách chạy: node scripts/ezs-shots.mjs <thư mục repo ezs-dashboard> <thư mục ảnh> [--report]
// --report: chụp tab "Report daily" (cần khoá shopee + tiktok + website + common) thành report-top.jpg (thẻ đầu + bảng tóm tắt),
//   report-full.jpg (cả tab), report-sh.jpg / report-tt.jpg (PFM theo ngày Shopee từng kênh / TikTok) và report-date.txt
//   (ngày số tới, dd/mm/yyyy); chỉ chạy phần này, không chụp 2 bảng ở SHOTS.
// Dashboard mã hoá dữ liệu theo kênh và chỉ trả khoá sau khi đăng nhập Google. Bot không đăng nhập được,
// nên dùng khoá kênh lưu trong GitHub secret (EZS_KEY_TIKTOK, EZS_KEY_SHOPEE, EZS_KEY_COMMON) và thay
// crypt.js (phần đăng nhập) bằng bản chỉ giải mã. Thiếu khoá kênh nào thì bỏ qua bảng của kênh đó.
import { chromium } from 'playwright';
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';

const [root = 'ezs-dashboard', out = 'shots'] = process.argv.slice(2).filter(a => !a.startsWith('--'));
const REPORT = process.argv.includes('--report');
const KEYS = Object.fromEntries(Object.entries({
  tiktok: process.env.EZS_KEY_TIKTOK, shopee: process.env.EZS_KEY_SHOPEE, common: process.env.EZS_KEY_COMMON, website: process.env.EZS_KEY_WEBSITE,
}).filter(([, v]) => v && v.trim()).map(([k, v]) => [k, v.trim()]));

const SHOTS = [
  { ch: 'tiktok', hash: 'tiktok', table: 'tt-cr', file: 'ezs-1-tiktok-creator.jpg', label: 'TIKTOK', color: '#000000' },
  { ch: 'shopee', hash: 'shopee', table: 'sh-id', file: 'ezs-2-shopee-id.jpg', label: 'SHOPEE', color: '#EE4D2D' },
];

// crypt.js thay thế: cùng giao diện window.EZ nhưng lấy khoá từ trang (không Firebase)
const STUB = `(()=>{const TD=new TextDecoder();const ub=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
const metaP=fetch('../keys.json').then(r=>r.json());const K=window.__EZS_KEYS||{};const CK={};
class NoKey extends Error{}
const ckey=ch=>CK[ch]||(CK[ch]=crypto.subtle.importKey('raw',ub(K[ch]),'AES-GCM',false,['decrypt']));
async function text(p){const M=await metaP,ch=M.files[p];if(!ch||!K[ch])throw new NoKey(p);
 const r=await fetch('../enc/'+p+'.bin');if(!r.ok)throw new Error(p);const b=new Uint8Array(await r.arrayBuffer());
 const pt=await crypto.subtle.decrypt({name:'AES-GCM',iv:b.slice(4,16)},await ckey(ch),b.slice(16));
 return await new Response(new Blob([pt]).stream().pipeThrough(new DecompressionStream('gzip'))).text()}
window.EZ={ready:Promise.resolve({}),NoKey,text,meta:()=>metaP,db:null,has:ch=>!!K[ch],perm:()=>false,
 name:()=>'bot',isAdmin:()=>false,logout(){}};})();`;

const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png' };
const server = createServer(async (req, res) => {
  const p = path.join(root, decodeURIComponent(new URL(req.url, 'http://x').pathname));
  if (!path.resolve(p).startsWith(path.resolve(root))) { res.writeHead(403).end(); return; }
  const f = p.endsWith(path.sep) || p.endsWith('/') ? path.join(p, 'index.html') : p;
  try { const b = await readFile(f); res.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' }).end(b); }
  catch { res.writeHead(404).end(); }
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const base = `http://127.0.0.1:${server.address().port}/v2/`;

async function newPage(browser) {
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 2 });
  await page.addInitScript(k => { window.__EZS_KEYS = k; }, KEYS);
  await page.route('**/v2/crypt.js*', r => r.fulfill({ contentType: 'text/javascript', body: STUB }));
  await page.route(/gstatic\.com\/firebasejs|firebase-config\.js/, r => r.fulfill({ contentType: 'text/javascript', body: '' }));
  page.on('pageerror', e => console.log('Lỗi trang:', e.message));
  return page;
}

if (REPORT) {
  const miss = ['shopee', 'tiktok', 'website'].filter(c => !KEYS[c]);
  if (miss.length) { console.log('Thiếu secret ' + miss.map(c => 'EZS_KEY_' + c.toUpperCase()).join(', ') + ' → không chụp được Report daily'); server.close(); process.exit(3); }
  mkdirSync(out, { recursive: true });
  const browser = await chromium.launch();
  const page = await newPage(browser);
  await page.goto(base + '#report', { waitUntil: 'networkidle' });
  const sum = page.locator('#rp-sum');
  try { await sum.waitFor({ timeout: 90000 }); } catch { console.log('Không thấy tab Report daily'); await browser.close(); server.close(); process.exit(4); }
  await page.waitForTimeout(2000);   // chờ biểu đồ vẽ xong
  const date = await page.evaluate(() => (document.querySelector('#content').innerText.match(/số tới\s+(\d{2}\/\d{2}\/\d{4})/) || [])[1] || '');
  writeFileSync(path.join(out, 'report-date.txt'), date);
  // số của tab (window.__RP) → build_from_ezs.py dựng trang KPI layout cũ
  writeFileSync(path.join(out, 'ezs.json'), JSON.stringify(await page.evaluate(() => window.__RP || null)));
  const content = page.locator('#content');
  const cb = await content.boundingBox(), sb = await sum.boundingBox();
  await page.screenshot({ path: path.join(out, 'report-top.jpg'), type: 'jpeg', quality: 88, fullPage: true, clip: { x: cb.x, y: cb.y, width: cb.width, height: sb.y + sb.height - cb.y + 12 } });
  await content.screenshot({ path: path.join(out, 'report-full.jpg'), type: 'jpeg', quality: 80 });
  for (const [t, f] of [['rp-sh', 'report-sh.jpg'], ['rp-tt', 'report-tt.jpg']]) {
    const el = page.locator(`.table-wrap:has(th[data-t="${t}"])`).first();
    try { await el.screenshot({ path: path.join(out, f), type: 'jpeg', quality: 88 }); } catch (e) { console.log('Không chụp được', t); }
  }
  console.log('Đã chụp Report daily, số tới', date);
  await browser.close(); server.close(); process.exit(0);
}

const todo = SHOTS.filter(s => KEYS[s.ch]);
for (const s of SHOTS) if (!KEYS[s.ch]) console.log(`Thiếu secret EZS_KEY_${s.ch.toUpperCase()} → bỏ qua bảng ${s.table}`);
if (todo.length) {
  mkdirSync(out, { recursive: true });
  const browser = await chromium.launch();
  for (const s of todo) {
    const page = await newPage(browser);
    await page.goto(base + '#' + s.hash, { waitUntil: 'networkidle' });
    const el = page.locator(`.table-wrap:has(th[data-t="${s.table}"])`).first();
    try {
      await el.waitFor({ timeout: 60000 });
      await page.waitForTimeout(800);
      // Bảng co theo nội dung (không giãn hết chiều ngang màn hình) để các cột sát nhau
      await el.evaluate((w, s) => {
        w.style.width = 'max-content'; w.style.maxWidth = 'none';
        const sc = w.querySelector('.tscroll'); if (sc) sc.style.overflow = 'visible';
        const t = w.querySelector('table');
        if (t) {
          t.style.tableLayout = 'auto'; t.style.width = 'auto'; t.style.minWidth = '0';
          t.querySelectorAll('colgroup').forEach(c => c.remove());
          t.querySelectorAll('th,td').forEach(c => { c.style.width = 'auto'; c.style.paddingLeft = '14px'; c.style.paddingRight = '14px'; c.style.whiteSpace = 'nowrap'; });
        }
      }, { label: s.label, color: s.color });
      await page.waitForTimeout(200);
      await el.screenshot({ path: path.join(out, s.file), type: 'jpeg', quality: 88 });
      console.log('Đã chụp', s.file);
    } catch (e) { console.log(`Không thấy bảng ${s.table} trên #${s.hash}: ${e.message.split('\n')[0]}`); }
    await page.close();
  }
  await browser.close();
}
server.close();
