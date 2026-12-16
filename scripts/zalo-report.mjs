// Chụp ảnh report và gửi vào nhóm Zalo qua Zalo Bot.
//   node scripts/zalo-report.mjs screenshot <out.png>
//   node scripts/zalo-report.mjs send <photoUrl>
//   node scripts/zalo-report.mjs chats           (liệt kê chat id bot đã nhận tin)
import { chromium } from 'playwright';
import { readFileSync, writeFileSync, existsSync, mkdirSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import path from 'node:path';

const API_BASE = (process.env.ZALO_API_BASE || 'https://bot-api.zaloplatforms.com').replace(/\/$/, '');
const TOKEN = process.env.ZALO_BOT_TOKEN;
const CHAT_ID_FILE = 'zalo-chat-id.txt';
// File trong repo được ưu tiên (đổi nhóm chỉ cần sửa file), secret ZALO_CHAT_ID là dự phòng
const CHAT_ID = process.env.ZALO_CHAT_ID_OVERRIDE || (existsSync(CHAT_ID_FILE) ? readFileSync(CHAT_ID_FILE, 'utf8').trim() : '') || process.env.ZALO_CHAT_ID || '';
// Report daily lấy từ EZS Dashboard (tab Report daily), từ 17/12/2026; trang KPI cũ để làm lưu trữ
const REPORT_URL = process.env.REPORT_URL || 'https://vynguyen-ho.github.io/ezs-dashboard/v2/#report';

async function upload(method, fields, fileField, filePath) {
  const form = new FormData();
  for (const [k, v] of Object.entries(fields)) form.append(k, String(v));
  form.append(fileField, new Blob([readFileSync(filePath)], { type: 'image/jpeg' }), path.basename(filePath));
  const res = await fetch(`${API_BASE}/bot${TOKEN}/${method}`, { method: 'POST', body: form });
  const text = await res.text();
  let json;
  try { json = JSON.parse(text); } catch { json = { raw: text }; }
  console.log(`${method} (upload file) -> HTTP ${res.status}: ${JSON.stringify(json).slice(0, 500)}`);
  return { ok: res.ok && json.ok !== false, json };
}

async function call(method, body) {
  if (!TOKEN) throw new Error('Thiếu secret ZALO_BOT_TOKEN');
  const res = await fetch(`${API_BASE}/bot${TOKEN}/${method}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body || {}),
  });
  const text = await res.text();
  let json;
  try { json = JSON.parse(text); } catch { json = { raw: text }; }
  console.log(`${method} -> HTTP ${res.status}: ${JSON.stringify(json).slice(0, 500)}`);
  return { ok: res.ok && json.ok !== false, json };
}

function reportDate() {
  // Ngày số tới của tab Report daily EZS (shots/report-date.txt, dd/mm/yyyy)
  if (existsSync('shots/report-date.txt')) { const m = readFileSync('shots/report-date.txt', 'utf8').match(/(\d{2})\/(\d{2})/); if (m) return `${Number(m[1])}/${Number(m[2])}`; }
  // Lấy ngày từ tiêu đề report, vd "THÁNG 12 · 08/12/2026"; không có thì dùng hôm nay (giờ VN)
  const html = readFileSync('index.html', 'utf8');
  const m = html.match(/(\d{1,2})\/(\d{1,2})\/(20\d{2})/);
  if (m) return `${Number(m[1])}/${Number(m[2])}`;
  const d = new Date(Date.now() + 7 * 3600e3);
  return `${d.getUTCDate()}/${d.getUTCMonth() + 1}`;
}

// Chụp 2 ảnh JPEG vào thư mục out: full.jpg (cả trang) và top.jpg (phần đầu, tỉ lệ gần màn hình điện thoại)
async function screenshot(out) {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 476, height: 932 }, deviceScaleFactor: 2 });
  await page.goto(pathToFileURL(path.resolve('index.html')).href, { waitUntil: 'networkidle' });
  await page.waitForTimeout(1500); // chờ biểu đồ vẽ xong
  mkdirSync(out, { recursive: true });
  await page.screenshot({ path: path.join(out, 'full.jpg'), fullPage: true, type: 'jpeg', quality: 85 });
  // top.jpg: từ đầu trang tới trước biểu đồ "TREND GMV" (giống ảnh gửi nhóm thường ngày)
  const cut = await page.evaluate(() => {
    const el = [...document.querySelectorAll('body *')].find(e => /^\s*TREND GMV/i.test(e.textContent) && e.children.length === 0);
    return el ? Math.round(el.getBoundingClientRect().top + window.scrollY - 8) : 0;
  });
  await page.screenshot({
    path: path.join(out, 'top.jpg'), type: 'jpeg', quality: 85,
    ...(cut > 300 ? { clip: { x: 0, y: 0, width: 476, height: cut }, fullPage: true } : {}),
  });
  await browser.close();
  console.log('Đã chụp', out);
}

// photoUrls: 1 hoặc nhiều link ảnh cách nhau bởi dấu phẩy, thử lần lượt tới khi Zalo nhận
async function send(photoUrls) {
  if (!CHAT_ID) throw new Error('Chưa có chat id: thêm bot vào nhóm và nhắn 1 tin, workflow "Zalo - lấy chat id" sẽ tự lưu.');
  const caption = `Update pfm MTD ${reportDate()}\nLink report: ${REPORT_URL}`;
  const urls = String(photoUrls || '').split(',').filter(Boolean);
  // 1) tải thẳng file ảnh (nếu có thư mục shots)
  for (const f of ['shots/report-top.jpg', 'shots/report-full.jpg', 'shots/top.jpg', 'shots/full.jpg']) {
    if (!existsSync(f)) continue;
    const up = await upload('sendPhoto', { chat_id: CHAT_ID, caption }, 'photo', f);
    if (up.ok) return sendExtras();
  }
  // 2) gửi bằng link ảnh
  for (const url of urls) {
    const photo = await call('sendPhoto', { chat_id: CHAT_ID, photo: url, caption });
    if (photo.ok) return;
  }
  console.log('Gửi ảnh không được, gửi tin nhắn kèm link thay thế.');
  const msg = await call('sendMessage', { chat_id: CHAT_ID, text: urls.length ? `${caption}\nẢnh report: ${urls[0]}` : caption });
  if (!msg.ok) throw new Error('Zalo Bot từ chối tin nhắn, xem log phía trên.');
}

// Ảnh gửi kèm sau report chính (bảng EZS Dashboard), lỗi ảnh nào thì bỏ qua ảnh đó
const EXTRAS = [
  ['shots/report-sh.jpg', d => `🟠 SHOPEE · PFM theo ngày từng kênh · tới ${d}`],
  ['shots/report-tt.jpg', d => `⚫ TIKTOK · PFM theo ngày · tới ${d}`],
  ['shots/ezs-1-tiktok-creator.jpg', d => `⚫ TIKTOK · PFM by Creator · MTD ${d}`],
  ['shots/ezs-2-shopee-id.jpg', d => `🟠 SHOPEE · PFM by Creator · MTD ${d}`],
];
async function sendExtras() {
  for (const [f, title] of EXTRAS) {
    if (!existsSync(f)) continue;
    const up = await upload('sendPhoto', { chat_id: CHAT_ID, caption: title(reportDate()) }, 'photo', f);
    if (!up.ok) console.log('Không gửi được', f);
  }
}

// save = true: nếu thấy chat nhóm thì ghi chat id vào zalo-chat-id.txt
async function chats(save) {
  await call('getMe');
  // Zalo chỉ trả tin đến trong lúc đang chờ → chờ liên tục tới POLL_MINUTES phút
  const until = Date.now() + Number(process.env.POLL_MINUTES || 0.5) * 60e3;
  const seen = new Map();
  const saveTo = process.env.SAVE_TO || CHAT_ID_FILE;
  const skip = new Set((process.env.SKIP_CHAT_IDS || '').split(',').map(x => x.trim()).filter(Boolean));
  const isGroup = c => /group/i.test(String(c.chat_type || c.type || '')) && !skip.has(String(c.id));
  do {
    const { json } = await call('getUpdates', { timeout: 30 });
    for (const u of [].concat(json.result || [])) {
      const msg = u.message || u.result?.message || u;
      const chat = msg && msg.chat;
      if (chat && chat.id && !seen.has(chat.id)) seen.set(chat.id, chat);
    }
    if ([...seen.values()].some(isGroup)) break;
  } while (Date.now() < until);
  if (!seen.size) console.log('Chưa thấy chat nào. Hãy nhắn 1 tin cho bot (hoặc trong nhóm có bot) rồi chạy lại ngay.');
  for (const [id, c] of seen) console.log(`CHAT ID: ${id}  | loại: ${c.chat_type || c.type || '?'} | tên: ${c.display_name || c.title || c.name || ''}`);
  if (!save) return;
  const groups = [...seen.values()].filter(isGroup);
  if (groups.length) {
    writeFileSync(saveTo, String(groups[groups.length - 1].id) + '\n');
    console.log('Đã lưu chat id nhóm vào', saveTo);
  } else if (seen.size) {
    console.log('Mới thấy chat riêng, chưa thấy nhóm. Thêm bot vào nhóm rồi nhắn 1 tin trong nhóm.');
  }
}

const [cmd, arg] = process.argv.slice(2);
const run = { screenshot: () => screenshot(arg || 'shots'), send: () => send(arg), chats: () => chats(arg === '--save') }[cmd];
if (!run) { console.error('Lệnh: screenshot <out> | send <photoUrl> | chats'); process.exit(1); }
run().catch(e => { console.error(e.message); process.exit(1); });
