"""Dựng trang KPI Daily (index.html, layout cũ) từ số của tab "Report daily" EZS Dashboard.
Nguồn: shots/ezs.json do `node scripts/ezs-shots.mjs <ezs> shots --report` xuất (window.__RP của tab Report daily),
thay cho việc đọc tay sheet GMV (sync_index.py / build_tabs.py cũ, giữ lại để tham khảo).
  python3 scripts/build_from_ezs.py shots/ezs.json
Shopee = GMV Buyer (tiền khách thực trả, ước tính); Live Mega = live ngày đôi + phiên megalive chứa ngày đôi.
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'index.html')
# Khuôn layout cố định: luôn dựng từ file này, để trang bị job khác ghi đè (vd 17/12 9h41) vẫn dựng lại đúng layout EZS
TPL = os.path.join(HERE, '..', 'templates', 'kpi_ezs_base.html')
J = json.load(open(sys.argv[1] if len(sys.argv) > 1 else 'shots/ezs.json', encoding='utf-8'))
R, DN, DIM = J['R'], J['dn'], J['dim']
import datetime
MON = int(R[5:7]); DD = f"{int(R[8:10]):02d}/{MON:02d}"; RANGE = f"(01–{int(R[8:10]):02d})"
NEXT = (datetime.date.fromisoformat(R) + datetime.timedelta(days=1)).strftime('%d/%m/%Y')   # ngày gửi report (hôm sau ngày số tới)
m, y, ytd, PL = J['m'], J['y'], J['ytd'], J['plan']
def money(x):
    if x is None: return "–"
    if abs(x) >= 1e9: return f"{x/1e9:.2f}B"
    if abs(x) >= 1e6: return f"{x/1e6:.0f}M"
    return f"{x:,.0f}"
def pct(a, b): return 100*a/b if b else 0.0
def rr(v, t): return pct(v, t) * DIM / DN
def pc(v):  return "#22c55e" if v >= 50 else ("#f59e0b" if v >= 25 else "#ef4444")
def rc(v):  return "#22c55e" if v >= 100 else ("#f59e0b" if v >= 80 else "#ef4444")
def psum(d, key=''): v = [x for k, x in d.items() if key in k]; return sum(v) if v else None
P_FB, P_TT, P_SP = PL['fb'], psum(PL['tt']), psum(PL['sp'])
P_ALL = sum(x for x in (P_FB, P_TT, P_SP) if x) or None
M_T = m['fb'] + m['tt'] + m['sp']; Y_T = y['fb'] + y['tt'] + y['sp']

# ---------- header, daily boxes, hero
today = None   # bỏ ô "Hôm nay · snapshot sáng" (16/12/2026)
# Ô "Hôm qua" theo tab: Tổng quan = 3 kênh, Shopee = Shopee (Live / Video), TikTok = TikTok (Live / Video)
TTY = [r for r in J['tiktok'] if r['d'] == R]
TT_L, TT_V, TT_X = (sum(r[k] for r in TTY) for k in ('l', 'v', 'x'))
def dbox(did, num, sub, hidden=False):
    return (f'<div class="daily-box" id="{did}"' + (' style="display:none;"' if hidden else '') + '>'
            f'<div class="daily-box-label" style="color:#94a3b8;">📅 Hôm qua · {DD}</div><div class="daily-box-num">{money(num)}</div>'
            f'<div class="daily-box-sub">{sub}</div></div>\n')
daily = (dbox('daily-tq', Y_T, f'FB {money(y["fb"])} · TT {money(y["tt"])} · SP {money(y["sp"])}')
         + dbox('daily-shopee', y['sp'], f'Live {money(y["mega"] + y["bau"])} · Video {money(y["vid"])}', True)
         + dbox('daily-tiktok', y['tt'], f'Live {money(TT_L)} · Video {money(TT_V)}' + (f' · Khác {money(TT_X)}' if TT_X >= 1e6 else ''), True))
if today:
    daily += (f'<div class="daily-box" id="today-box" style="border-color:#2d4a7a;"><div class="daily-box-label" style="color:#60a5fa;">⏰ Hôm nay · snapshot sáng</div>'
              f'<div class="daily-box-num" style="color:#60a5fa;">{money(today["fb"])}</div><div class="daily-box-sub">FB {money(today["fb"])} · TT – · SP –</div></div>\n')
def hero_html(label, mt, pt, color, extra='', cls='hero', hid=None, hidden=False):
    p = pct(mt, pt) if pt else 0; r = rr(mt, pt) if pt else 0
    return (f'<div class="{cls}"' + (f' id="{hid}"' if hid else '') + (' style="display:none;"' if hidden else '') + '>'
            f'<div class="hero-label">{label}</div>'
            f'<div class="hero-body"><div><div class="hero-num">{money(mt)}</div><div class="hero-sub">of {money(pt)} plan</div>'
            f'<div class="hero-yoy" style="background:{color}22;border:1px solid {color};color:{color};">RR {r:.0f}%</div></div>'
            f'<div style="text-align:right;"><div class="hero-pct" style="color:{color};border-color:{color};background:{color}22;">{p:.0f}%</div><div class="hero-pct-label">vs Plan</div></div></div>'
            f'{extra}<div class="hero-bar"><div class="hero-bar-fill" style="width:{min(p,100):.4f}%;"></div></div>\n</div>\n')
hero = hero_html(f'TỔNG GMV THÁNG {MON} {RANGE} · 3 KÊNH', M_T, P_ALL, '#f59e0b')
def box(name, v, tot):
    return (f'<div style="flex:1;background:#0f172a;border:1px solid #1e293b;border-radius:8px;padding:8px 12px;">'
            f'<div style="font-size:9px;letter-spacing:1px;color:#94a3b8;font-weight:700;">{name}</div>'
            f'<div style="font-size:15px;font-weight:800;color:#e2e8f0;">{v/1e9:.2f}B</div>'
            f'<div style="font-size:9px;color:#64748b;">{pct(v, tot):.0f}% MTD</div></div>')
sp_live = m['mega'] + m['bau']
HERO_VARS = (hero_html(f'TỔNG SHOPEE MTD THÁNG {MON} {RANGE}', m['sp'], P_SP, '#ee4d2d', f'<div style="display:flex;gap:8px;margin-top:14px;">{box("LIVE GMV", sp_live, m["sp"])}{box("VIDEO GMV", m["vid"], m["sp"])}</div>', 'hero hero-var', 'hero-shopee', True) +
             hero_html(f'TỔNG TIKTOK MTD THÁNG {MON} {RANGE}', m['tt'], P_TT, '#69C9D0', f'<div style="display:flex;gap:8px;margin-top:14px;">{box("LIVE GMV", m["ttl"], m["tt"])}{box("VIDEO GMV", m["ttv"], m["tt"])}</div>', 'hero hero-var', 'hero-tiktok', True))

# ---------- summary table
def row_cells(name, color, t, mv, yv):
    p, r = pct(mv, t), rr(mv, t)
    return (f'<tr><td style="color:{color};">{name}</td><td style="background:#1e3a5f66;color:#60a5fa;font-weight:800;">{money(mv)}</td><td>{money(yv)}</td><td>{money(t)}</td>'
            f'<td style="color:{pc(p)};">{p:.1f}%</td><td style="color:{rc(r)};">{r:.1f}%</td></tr>')
def sub_cells(name, t, mv, yv):
    p, r = pct(mv, t), rr(mv, t)
    return (f'<tr><td style="color:#f8a48a;padding-left:26px;font-weight:500;">{name}</td><td style="color:#cbd5e1;">{money(mv)}</td>'
            f'<td style="color:#cbd5e1;font-weight:400;">{money(yv)}</td><td style="color:#cbd5e1;font-weight:400;">{money(t)}</td>'
            f'<td style="color:{pc(p)};">{p:.1f}%</td><td style="color:{rc(r)};">{r:.1f}%</td></tr>')
rows = [row_cells("Facebook", "#1877f2", P_FB, m['fb'], y['fb']), row_cells("TikTok", "#69C9D0", P_TT, m['tt'], y['tt']),
        row_cells("Shopee", "#ee4d2d", P_SP, m['sp'], y['sp']),
        sub_cells("Live Mega", psum(PL['sp'], 'Live Mega'), m['mega'], y['mega']),
        sub_cells("Live BAU", psum(PL['sp'], 'Live BAU'), m['bau'], y['bau']),
        sub_cells("Video", psum(PL['sp'], 'Video'), m['vid'], y['vid'])]
p_t, r_t = pct(M_T, P_ALL), rr(M_T, P_ALL)
rows.append(f'<tr style="border-top:2px solid #1e293b;background:#0f172a;"><td>TOTAL</td><td style="background:#1e3a5f66;color:#60a5fa;font-weight:800;">{money(M_T)}</td><td>{money(Y_T)}</td>'
            f'<td>{money(P_ALL)}</td><td style="color:{pc(p_t)};">{p_t:.1f}%</td><td style="color:{rc(r_t)};">{r_t:.1f}%</td></tr>')
summary = ('<div class="card" style="overflow-x:auto;"><table><thead><tr><th>Kênh</th><th style="color:#60a5fa;">MTD</th><th>Yesterday</th><th>Target</th>'
           '<th>% Target</th><th>Runrate %</th></tr></thead><tbody>' + "".join(rows) + '</tbody></table></div>')

# ---------- YTD + monthly trend
YT = {"Facebook": ytd['fb'], "TikTok": ytd['tt'], "Shopee": ytd['sp']}; YTD_TOT = sum(YT.values())
def bil(x): return f"{x/1e9:,.2f}B"
ytd_rows = [f'<tr><td style="color:{c};">{n}</td><td>{bil(YT[n])}</td><td>{100*YT[n]/YTD_TOT:.1f}%</td></tr>' for n, c in [("Facebook", "#1877f2"), ("TikTok", "#69C9D0"), ("Shopee", "#ee4d2d")]]
ytd_rows.append(f'<tr><td style="color:#cbd5e1;padding-left:26px;font-weight:500;">Live Mega (Shopee)</td><td style="color:#cbd5e1;">{bil(ytd["mega"])}</td><td style="color:#cbd5e1;">{100*ytd["mega"]/YTD_TOT:.1f}%</td></tr>')
ytd_rows.append(f'<tr style="border-top:2px solid #1e293b;background:#0f172a;"><td>TOTAL</td><td>{bil(YTD_TOT)}</td><td>100.0%</td></tr>')
MS = J['months']; n = len(MS)
MAXB = max(max(x['fb'], x['tt'], x['sp']) for x in MS) / 1e9 * 1.08 or 1
def ypos(b): return 240 - b / MAXB * 200
def xpos(i): return 40 + i * (405 / max(n - 1, 1))
svg = ['<svg viewBox="0 0 460 280" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;">']
for nm, col, key in [("Shopee", "#ee4d2d", 'sp'), ("Facebook", "#1877f2", 'fb'), ("TikTok", "#69C9D0", 'tt')]:
    vals = [x[key] / 1e9 for x in MS]
    svg.append(f'<polyline points="{" ".join(f"{xpos(i):.1f},{ypos(v):.1f}" for i, v in enumerate(vals))}" fill="none" stroke="{col}" stroke-width="1.8"/>')
    for i, v in enumerate(vals):
        svg.append(f'<circle cx="{xpos(i):.1f}" cy="{ypos(v):.1f}" r="3" fill="{col if i < n-1 else "none"}" stroke="{col}" stroke-width="1.2"/>')
        svg.append(f'<text x="{xpos(i):.1f}" y="{ypos(v)-7:.1f}" text-anchor="middle" font-size="8" font-weight="700" fill="{col}">{v:.0f}B</text>')
for i, x in enumerate(MS):
    svg.append(f'<text x="{xpos(i):.1f}" y="258" text-anchor="middle" font-size="9" fill="#475569">T{int(x["month"][5:])}{"*" if i == n-1 else ""}</text>')
svg.append('</svg>')

# ---------- Shopee / TikTok tabs (per-day PFM with date filter)
shopee = {d['d']: d for d in J['days']}
NAMES = {'hannaholala': 'HannahOlala'}
tiktok = [dict(d=r['d'], h='@' + r['cr'], n=NAMES.get(r['cr'], r['cr']), c=round(r['l'] + r['v'] + r['x']), v=round(r['v']), l=round(r['l'])) for r in J['tiktok']]
MAX_DATE = R; MIN_DATE = J['days'][0]['d'] if J['days'] else R
ORDER = ['hannahteam1', 'olalamedia2', 'hannahteam2', 'hannahteam3']
IDS = sorted(J['ids'], key=lambda x: ORDER.index(x[0]) if x[0] in ORDER else 9)
DATA = json.dumps({'shopee': shopee, 'ids': IDS, 'tiktok': tiktok, 'maxDate': MAX_DATE, 'minDate': MIN_DATE}, ensure_ascii=False)
FILTER_HTML = ('<div class="pfm-filter" data-scope="{s}" style="margin:0 12px 10px;">'
  '<div style="display:flex;gap:6px;flex-wrap:wrap;">'
  '<button class="pf-btn" data-p="7" onclick="pfPreset(\'{s}\',7,this)">7 ngày</button>'
  '<button class="pf-btn" data-p="14" onclick="pfPreset(\'{s}\',14,this)">14 ngày</button>'
  '<button class="pf-btn" data-p="mtd" onclick="pfPreset(\'{s}\',\'mtd\',this)">MTD</button>'
  '<button class="pf-btn" data-p="lm" onclick="pfPreset(\'{s}\',\'lm\',this)">Tháng trước</button>'
  '<button class="pf-btn" data-p="ytd" onclick="pfPreset(\'{s}\',\'ytd\',this)">YTD</button>'
  '<button class="pf-btn" data-p="custom" onclick="pfCustom(\'{s}\',this)">Tuỳ chọn</button></div>'
  '<div class="pf-custom" style="display:none;margin-top:8px;gap:6px;align-items:center;font-size:11px;color:#94a3b8;">'
  'Từ <input type="date" class="pf-from" min="{minD}" max="{maxD}" onchange="pfApply(\'{s}\')"> '
  'đến <input type="date" class="pf-to" min="{minD}" max="{maxD}" onchange="pfApply(\'{s}\')"></div>'
  '<div class="pf-range" style="font-size:10px;color:#475569;margin-top:6px;"></div></div>')

CSS = ('<style>.pf-btn{background:#131c2e;border:1px solid #2d4a7a;color:#94a3b8;font-size:11px;font-weight:700;'
       'padding:5px 10px;border-radius:14px;cursor:pointer;}.pf-btn.on{background:#2563eb;border-color:#2563eb;color:#fff;}'
       '.pf-custom input{background:#0f172a;border:1px solid #2d4a7a;color:#e2e8f0;border-radius:6px;padding:3px 6px;font-size:11px;}'
       '.pfm-tbl{width:100%;border-collapse:collapse;font-size:9px;table-layout:auto;}'
       '.pfm-tbl th{font-size:8px;color:#475569;font-weight:700;padding:5px 1px;text-align:right;white-space:nowrap;}'
       '.pfm-tbl td{padding:5px 1px;text-align:right;white-space:nowrap;border-top:1px solid #1e293b;color:#e2e8f0;min-width:36px;}'
       '.pfm-tbl td:first-child,.pfm-tbl th:first-child{text-align:left;position:sticky;left:0;background:#0f172a;'
       'width:74px;min-width:74px;max-width:74px;white-space:normal;line-height:1.25;padding-left:4px;}'
       '.pfm-tbl .sub td:first-child{padding-left:12px;color:#94a3b8;font-weight:500;}'
       '.pfm-tbl tr.tot td{background:#1e3a5f;color:#fff;font-weight:800;font-size:10.5px;border-top:2px solid #60a5fa;border-bottom:2px solid #60a5fa;padding-top:8px;padding-bottom:8px;}'
       '.pfm-tbl tr.tot td.hl{background:#2563eb;color:#fff;}'
       '.pfm-tbl .hl{background:#1e3a5f66;color:#60a5fa;font-weight:800;}.pfm-tbl th.hl-th{color:#60a5fa;}'
       '.pfm-wrap{overflow-x:auto;margin:0 12px;-webkit-overflow-scrolling:touch;}</style>')

JS = r"""<script>
var PF = %(data)s;
var HL_TH = '<th class="hl-th">Tổng</th>';
var HL_TD = function(v){ return '<td class="hl">'+v+'</td>'; };
function go(id,el){ document.querySelectorAll('.tab-content').forEach(function(t){t.classList.remove('active');});
  document.querySelectorAll('.tab').forEach(function(t){t.classList.remove('active');});
  document.getElementById('tab-'+id).classList.add('active'); el.classList.add('active');
  var hm = document.querySelector('.hero:not(.hero-var)'); if (hm) hm.style.display = (id==='tq') ? '' : 'none';
  document.querySelectorAll('.hero-var').forEach(function(h){ h.style.display = (h.id==='hero-'+id) ? '' : 'none'; });
  ['tq','shopee','tiktok'].forEach(function(k){ var b = document.getElementById('daily-'+k); if (b) b.style.display = (k===id) ? '' : 'none'; }); }
var PFSTATE = {shopee: {mode:'7'}, tiktok: {mode:'7'}};
function pfFmt(d){ var m=d.getMonth()+1, dd=d.getDate(); return d.getFullYear()+'-'+(m<10?'0':'')+m+'-'+(dd<10?'0':'')+dd; }
function pfRange(scope){
  var st = PFSTATE[scope], end = PF.maxDate, start;
  var endD = new Date(end+'T00:00:00');
  if (st.mode === 'custom' && st.from && st.to) { start = st.from; end = st.to; }
  else if (st.mode === 'mtd') { start = PF.maxDate.slice(0,8)+'01'; }
  else if (st.mode === 'ytd') { start = PF.maxDate.slice(0,4)+'-01-01'; }
  else if (st.mode === 'lm') { var lm = new Date(endD.getFullYear(), endD.getMonth(), 0); end = pfFmt(lm); start = end.slice(0,8)+'01'; }
  else { var n = parseInt(st.mode,10) || 7; var sd = new Date(endD); sd.setDate(sd.getDate()-(n-1));
         start = pfFmt(sd); }
  var days = []; var d = new Date(start+'T00:00:00'), e = new Date(end+'T00:00:00');
  while (d <= e) { days.push(pfFmt(d)); d.setDate(d.getDate()+1); }
  return days;
}
function pfMoney(x){ if (x===null||x===undefined) return '–'; var a=Math.abs(x);
  if (a>=1e9) return (x/1e9).toFixed(2)+'B'; if (a>=1e6) return Math.round(x/1e6)+'M'; return Math.round(x).toLocaleString('vi-VN'); }
function pfHead(days){ return days.map(function(d){ return '<th style="color:#fbbf24;font-size:9px;">'+d.slice(8,10)+'/'+d.slice(5,7)+'</th>'; }).join(''); }
function pfSetBtns(scope){ var box = document.querySelector('.pfm-filter[data-scope="'+scope+'"]'); if(!box) return;
  box.querySelectorAll('.pf-btn').forEach(function(b){ b.classList.toggle('on', b.getAttribute('data-p')===String(PFSTATE[scope].mode)); });
  box.querySelector('.pf-custom').style.display = PFSTATE[scope].mode==='custom' ? 'flex' : 'none';
  var days = pfRange(scope); box.querySelector('.pf-range').textContent = 'Hiển thị '+days.length+' ngày: '+days[0]+' → '+days[days.length-1]; }
function pfPreset(scope, p, btn){ PFSTATE[scope] = {mode: String(p)}; pfRender(scope); }
function pfCustom(scope, btn){ PFSTATE[scope] = {mode:'custom', from: PF.minDate, to: PF.maxDate};
  var box = document.querySelector('.pfm-filter[data-scope="'+scope+'"]');
  box.querySelector('.pf-from').value = PF.minDate; box.querySelector('.pf-to').value = PF.maxDate; pfRender(scope); }
function pfApply(scope){ var box = document.querySelector('.pfm-filter[data-scope="'+scope+'"]');
  var f = box.querySelector('.pf-from').value, t = box.querySelector('.pf-to').value;
  if (f && t && f <= t) { PFSTATE[scope] = {mode:'custom', from:f, to:t}; pfRender(scope); } }
function pfRender(scope){
  var days = pfRange(scope).reverse(); pfSetBtns(scope);   // ngày gần nhất trước
  if (scope === 'shopee') {
    var html = '<thead><tr><th>Kênh / Metric</th>'+HL_TH+pfHead(days)+'</tr></thead><tbody>';
    var cell = function(v){ return '<td>'+(v===null?'–':pfMoney(v))+'</td>'; };
    PF.ids.forEach(function(x){
      var id = x[0];
      var get = function(k){ return days.map(function(d){ var o = PF.shopee[d]; return o ? ((o[k]||{})[id]||0) : null; }); };
      var L = get('sl'), V = get('sv'), T = L.map(function(v,i){ return v===null ? null : v + (V[i]||0); });
      var sum = function(a){ return a.reduce(function(s,v){ return s + (v||0); }, 0); };
      html += '<tr><td style="color:#ee4d2d;font-weight:700;">'+x[1]+(x[1]!==id?' <span style="color:#475569;font-weight:500;font-size:9px;">'+id+'</span>':'')+'</td>'+
              '<td class="hl"></td>'+days.map(function(){return '<td></td>';}).join('')+'</tr>';
      [['Live',L],['Video',V],['Tổng',T]].forEach(function(m){
        html += '<tr class="sub"><td>'+m[0]+'</td>'+HL_TD(pfMoney(sum(m[1])))+m[1].map(cell).join('')+'</tr>'; });
    });
    var tot = days.map(function(d){ var o = PF.shopee[d]; return o ? o.sp : null; });
    html += '<tr class="tot"><td>TỔNG Shopee</td>'+HL_TD(pfMoney(tot.reduce(function(s,v){ return s+(v||0); },0)))+tot.map(function(v){ return '<td>'+pfMoney(v)+'</td>'; }).join('')+'</tr></tbody>';
    document.getElementById('pf-shopee-body').innerHTML = html;
  } else {
    var byH = {}; PF.tiktok.forEach(function(r){ (byH[r.h] = byH[r.h] || {n:r.n, rows:{}}).rows[r.d] = r; });
    var handles = Object.keys(byH).sort(function(a,b){ return a==='@hannaholala' ? -1 : (b==='@hannaholala' ? 1 : a.localeCompare(b)); });
    var html = '<thead><tr><th>Kênh / Metric</th>'+HL_TH+pfHead(days)+'</tr></thead><tbody>';
    var colTot = days.map(function(){return 0;}), grand = 0;
    handles.forEach(function(h){
      var o = byH[h]; var hl = days.map(function(d){ return o.rows[d]; });
      var sum = function(k){ return hl.reduce(function(a,r){ return a + (r? r[k]:0); }, 0); };
      html += '<tr><td style="color:#69C9D0;font-weight:700;">'+o.n+' <span style="color:#475569;font-weight:500;font-size:9px;">'+h+'</span></td>'+
              '<td class="hl"></td>'+days.map(function(){return '<td></td>';}).join('')+'</tr>';
      [['Live','l'],['Video','v'],['Tổng','c']].forEach(function(m){
        html += '<tr class="sub"><td>'+m[0]+'</td>'+HL_TD(pfMoney(sum(m[1])))+hl.map(function(r){ return '<td>'+(r?pfMoney(r[m[1]]):'–')+'</td>'; }).join('')+'</tr>'; });
    });
    days.forEach(function(d,i){ var s=0; handles.forEach(function(h){ var r=byH[h].rows[d]; if(r) s+=r.c; }); colTot[i]=s; grand+=s; });
    html += '<tr class="tot"><td>TỔNG TikTok</td>'+HL_TD(pfMoney(grand))+colTot.map(function(v){return '<td>'+pfMoney(v)+'</td>';}).join('')+'</tr></tbody>';
    document.getElementById('pf-tiktok-body').innerHTML = html;
  }
}
document.addEventListener('DOMContentLoaded', function(){ pfRender('shopee'); pfRender('tiktok'); });
</script>""" % {'data': DATA}

def tab_shopee():
    return ('<div id="tab-shopee" class="tab-content">' + FILTER_HTML.format(s='shopee', minD=MIN_DATE, maxD=MAX_DATE) +
            '<div class="section-label">Shopee · PFM theo ngày (Live / Video)</div>'
            '<div class="pfm-wrap"><table class="pfm-tbl" id="pf-shopee-body"></table></div>'
            '<div style="font-size:10px;color:#475569;margin:10px 12px 0;">GMV Buyer (tiền khách thực trả, ước tính) · nguồn EZS Dashboard. MCN = hannahteam2 + hannahteam3.</div>'
            '</div>\n')
def tab_tiktok():
    return ('<div id="tab-tiktok" class="tab-content">' + FILTER_HTML.format(s='tiktok', minD=MIN_DATE, maxD=MAX_DATE) +
            '<div class="section-label">TikTok · PFM theo ngày (Live / Video)</div>'
            '<div class="pfm-wrap"><table class="pfm-tbl" id="pf-tiktok-body"></table></div></div>\n')
tabs_new = ('<div class="tabs"><div class="tab active" onclick="go(\'tq\',this)">Tổng quan</div>'
            '<div class="tab" onclick="go(\'shopee\',this)">Shopee</div><div class="tab" onclick="go(\'tiktok\',this)">TikTok</div></div>')

# ---------- splice into index.html (template = current page)
s = open(TPL if os.path.exists(TPL) else SRC, encoding='utf-8').read()
def splice(s, a, b, new): i = s.index(a); j = s.index(b, i); return s[:i] + new + s[j:]
s = re.sub(r'<div class="period-pill">[^<]*</div>', f'<div class="period-pill">THÁNG {MON} · {NEXT}</div>', s, count=1)
s = splice(s, '<div class="daily-totals">\n', '<div class="hero">', '<div class="daily-totals">\n' + daily + '</div>\n')
s = re.sub(r'<div class="hero hero-var".*?<div class="hero-bar"><div class="hero-bar-fill"[^>]*></div></div>\n?</div>\n', '', s, flags=re.S)
s = splice(s, '<div class="hero">', '<div class="tabs">', hero)
lines = s.split('\n')
k = [i for i, l in enumerate(lines) if l.startswith('<div class="tabs">')]; assert len(k) == 1
lines[k[0]] = HERO_VARS + tabs_new
idx = [i for i, l in enumerate(lines) if l.startswith('<div class="card" style="overflow-x:auto;"><table><thead><tr><th>Kênh</th>')]; assert len(idx) == 1
lines[idx[0]] = summary
s = '\n'.join(lines)
i = s.index('<th>GMV YTD (bil)</th>'); a = s.index('<tbody>', i) + len('<tbody>'); b = s.index('</tbody>', a)
s = s[:a] + "".join(ytd_rows) + s[b:]
s = re.sub(r'GMV YTD \(T1–T\d+/\d{4}\)', f'GMV YTD ({"T1" if MON == 1 else f"T1–T{MON}"}/{R[:4]})', s)
s = re.sub(r'% contribute \d{4}', f'% contribute {R[:4]}', s)
s = re.sub(r'\*Live Mega (?:chỉ tính|\(Shopee\) =)[^<]*', '*Live Mega (Shopee) = ' + ('live ngày 15.1 (theo plan T1/2027)' if R[:7] == '2027-01' else 'live ngày đôi + phiên megalive chứa ngày đôi hoặc chiếm ≥ 50% GMV live tháng của ID') + '; đã nằm trong Shopee, không cộng thêm vào TOTAL. Nguồn: EZS Dashboard.', s)
i = s.index('<svg viewBox="0 0 460 280"'); j = s.index('</svg>', i) + len('</svg>')
s = s[:i] + "".join(svg) + s[j:]
i = s.index('<div id="tab-shopee"'); j = s.index('<script>function go')
s = s[:i] + tab_shopee() + tab_tiktok() + s[j:]
s = re.sub(r'<style>\.pf-btn.*?</style>', '', s, flags=re.S)
s = re.sub(r'<script>\s*var PF = .*?</script>', '', s, flags=re.S)
s = s.replace('</head>', CSS + '\n</head>', 1).replace('</body>', JS + '\n</body>', 1)
open(SRC, 'w', encoding='utf-8').write(s)
print(f"KPI page từ EZS: số tới {R} · MTD {money(M_T)} / plan {money(P_ALL)} ({p_t:.1f}%, RR {r_t:.1f}%) · hôm qua {money(Y_T)}")
