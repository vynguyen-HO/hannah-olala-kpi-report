// Chụp ảnh report và gửi vào nhóm Zalo qua Zalo Bot.
//   node scripts/zalo-report.mjs screenshot <out.png>
//   node scripts/zalo-report.mjs send <photoUrl>
//   node scripts/zalo-report.mjs chats           (liệt kê chat id bot đã nhận tin)
import { chromium } from 'playwright';
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import path from 'node:path';

const API_BASE = (process.env.ZALO_API_BASE || 'https://bot-api.zaloplatforms.com').replace(/\/$/, '');
const TOKEN = process.env.ZALO_BOT_TOKEN;
const CHAT_ID = process.env.ZALO_CHAT_ID;
const REPORT_URL = process.env.REPORT_URL || 'https://vynguyen-ho.github.io/hannah-olala-kpi-report/';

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
  // Lấy ngày từ tiêu đề report, vd "THÁNG 12 · 08/12/2026"; không có thì dùng hôm nay (giờ VN)
  const html = readFileSync('index.html', 'utf8');
  const m = html.match(/(\d{1,2})\/(\d{1,2})\/(20\d{2})/);
  if (m) return `${Number(m[1])}/${Number(m[2])}`;
  const d = new Date(Date.now() + 7 * 3600e3);
  return `${d.getUTCDate()}/${d.getUTCMonth() + 1}`;
}

async function screenshot(out) {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 430, height: 900 }, deviceScaleFactor: 2 });
  await page.goto(pathToFileURL(path.resolve('index.html')).href, { waitUntil: 'networkidle' });
  await page.waitForTimeout(1500); // chờ biểu đồ vẽ xong
  await page.screenshot({ path: out, fullPage: true });
  await browser.close();
  console.log('Đã chụp', out);
}

async function send(photoUrl) {
  if (!CHAT_ID) throw new Error('Thiếu secret ZALO_CHAT_ID (chạy workflow "Zalo - lấy chat id" để lấy)');
  const caption = `Update pfm MTD ${reportDate()}\nLink report: ${REPORT_URL}`;
  const photo = await call('sendPhoto', { chat_id: CHAT_ID, photo: photoUrl, caption });
  if (photo.ok) return;
  console.log('Gửi ảnh không được, gửi tin nhắn kèm link thay thế.');
  const msg = await call('sendMessage', { chat_id: CHAT_ID, text: `${caption}\nẢnh report: ${photoUrl}` });
  if (!msg.ok) throw new Error('Zalo Bot từ chối tin nhắn, xem log phía trên.');
}

async function chats() {
  await call('getMe');
  const { json } = await call('getUpdates', { timeout: 0 });
  const list = [].concat(json.result || []);
  const seen = new Map();
  for (const u of list) {
    const msg = u.message || u.result?.message || u;
    const chat = msg && msg.chat;
    if (chat && chat.id && !seen.has(chat.id)) seen.set(chat.id, chat);
  }
  if (!seen.size) console.log('Chưa thấy chat nào. Hãy nhắn 1 tin cho bot (hoặc trong nhóm có bot) rồi chạy lại ngay.');
  for (const [id, c] of seen) console.log(`CHAT ID: ${id}  | loại: ${c.chat_type || c.type || '?'} | tên: ${c.display_name || c.title || c.name || ''}`);
}

const [cmd, arg] = process.argv.slice(2);
const run = { screenshot: () => screenshot(arg || 'report.png'), send: () => send(arg), chats }[cmd];
if (!run) { console.error('Lệnh: screenshot <out> | send <photoUrl> | chats'); process.exit(1); }
run().catch(e => { console.error(e.message); process.exit(1); });
