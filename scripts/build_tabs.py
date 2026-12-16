"""Builds the Shopee and TikTok tabs (per-day PFM with date filter) and the tab bar.
Removes the By Adset and Daily tabs. Reads daily_history.csv and tiktok_daily.csv next to this file."""
import csv, json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'index.html')

# Shopee daily (total, all sub-channels): Daily_History 'sp'; 15/12 overridden with GMV_Data yesterday
shopee = {}
with open(os.path.join(HERE, 'daily_history.csv'), encoding='utf-8') as f:
    rd = csv.reader(f); next(rd)
    for rec in rd:
        if not rec or not rec[0].startswith('2026-12-'): continue
        rec = (rec + ['', '', '', '', ''])[:5]
        shopee[rec[0]] = float(rec[4]) if rec[4].strip() not in ('', '-') else None
shopee['2026-12-15'] = 1054438768

tiktok = []
with open(os.path.join(HERE, 'tiktok_daily.csv'), encoding='utf-8') as f:
    for r in csv.DictReader(f):
        tiktok.append(dict(d=r['date'], h=r['handle'], n=r['name'],
                           c=int(r['creator_gmv']), v=int(r['video_gmv']), l=int(r['live_gmv'])))
MAX_DATE = max(max(shopee), max(x['d'] for x in tiktok))
MIN_DATE = min(x['d'] for x in tiktok)

DATA = json.dumps({'shopee': shopee, 'tiktok': tiktok, 'maxDate': MAX_DATE, 'minDate': MIN_DATE}, ensure_ascii=False)

FILTER_HTML = ('<div class="pfm-filter" data-scope="{s}" style="margin:0 12px 10px;">'
  '<div style="display:flex;gap:6px;flex-wrap:wrap;">'
  '<button class="pf-btn" data-p="7" onclick="pfPreset(\'{s}\',7,this)">7 ngày</button>'
  '<button class="pf-btn" data-p="14" onclick="pfPreset(\'{s}\',14,this)">14 ngày</button>'
  '<button class="pf-btn" data-p="mtd" onclick="pfPreset(\'{s}\',\'mtd\',this)">MTD</button>'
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
  document.querySelectorAll('.hero-var').forEach(function(h){ h.style.display = (h.id==='hero-'+id) ? '' : 'none'; }); }
var PFSTATE = {shopee: {mode:'7'}, tiktok: {mode:'7'}};
function pfFmt(d){ var m=d.getMonth()+1, dd=d.getDate(); return d.getFullYear()+'-'+(m<10?'0':'')+m+'-'+(dd<10?'0':'')+dd; }
function pfRange(scope){
  var st = PFSTATE[scope], end = PF.maxDate, start;
  var endD = new Date(end+'T00:00:00');
  if (st.mode === 'custom' && st.from && st.to) { start = st.from; end = st.to; }
  else if (st.mode === 'mtd') { start = PF.maxDate.slice(0,8)+'01'; }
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
  var days = pfRange(scope); pfSetBtns(scope);
  if (scope === 'shopee') {
    var cells = days.map(function(d){ var v = PF.shopee[d]; return '<td>'+pfMoney(v===undefined?null:v)+'</td>'; }).join('');
    var tot = days.reduce(function(a,d){ return a + (PF.shopee[d]||0); }, 0);
    document.getElementById('pf-shopee-body').innerHTML =
      '<thead><tr><th>Kênh</th>'+HL_TH+pfHead(days)+'</tr></thead><tbody>'+
      '<tr><td>Shopee · tổng GMV</td>'+HL_TD(pfMoney(tot))+cells+'</tr></tbody>';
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
            '<div class="section-label">Shopee · GMV theo ngày</div>'
            '<div class="pfm-wrap"><table class="pfm-tbl" id="pf-shopee-body"></table></div>'
            '<div style="font-size:10px;color:#475569;margin:10px 12px 0;">Chưa có dữ liệu Shopee theo từng sub-channel (HO / Olala / MCN) và theo Live / Video. Cần nguồn daily theo sub-channel để hiển thị.</div>'
            '</div>\n')

def tab_tiktok():
    return ('<div id="tab-tiktok" class="tab-content">' + FILTER_HTML.format(s='tiktok', minD=MIN_DATE, maxD=MAX_DATE) +
            '<div class="section-label">TikTok · PFM theo ngày (Live / Video)</div>'
            '<div class="pfm-wrap"><table class="pfm-tbl" id="pf-tiktok-body"></table></div></div>\n')

# ---- MTD overview per channel (GMV_Data): total / live / video
G = dict(  # Actual_GMV_MTD, target (đ) from GMV_Data
  fb=(14_202_295_490, 35_000_000_000), tt=(24_052_890_522, 42_000_000_000), sp=(58_905_503_816, 138_843_919_776))
TT_LIVE = 18_574_915_783 + 2_061_408_555; TT_VIDEO = 1_629_763_000 + 1_786_803_184
SP_LIVE = 5_587_575_011 + 4_593_306_382 + 42_178_722_151 + 2_609_215_483 + 501_463_593 + 1_212_869_765
SP_VIDEO = 1_858_759_582 + 315_447_506 + 48_144_342
def hero_var(hid, label, mtd, target, live, video, color):
    pct = 100 * mtd / target; rr = pct * 31 / 15
    def box(name, v):
        return (f'<div style="flex:1;background:#0f172a;border:1px solid #1e293b;border-radius:8px;padding:8px 12px;">'
                f'<div style="font-size:9px;letter-spacing:1px;color:#94a3b8;font-weight:700;">{name}</div>'
                f'<div style="font-size:15px;font-weight:800;color:#e2e8f0;">{v/1e9:.2f}B</div>'
                f'<div style="font-size:9px;color:#64748b;">{100*v/mtd:.0f}% MTD</div></div>')
    return (f'<div class="hero hero-var" id="hero-{hid}" style="display:none;">'
            f'<div class="hero-label">{label}</div>'
            f'<div class="hero-body"><div><div class="hero-num">{mtd/1e9:.2f}B</div><div class="hero-sub">of {target/1e9:.2f}B plan</div>'
            f'<div class="hero-yoy" style="background:{color}22;border:1px solid {color};color:{color};">RR {rr:.0f}%</div></div>'
            f'<div style="text-align:right;"><div class="hero-pct" style="color:{color};border-color:{color};background:{color}22;">{pct:.0f}%</div><div class="hero-pct-label">vs Plan</div></div></div>'
            f'<div style="display:flex;gap:8px;margin-top:14px;">{box("LIVE GMV", live)}{box("VIDEO GMV", video)}</div>'
            f'<div class="hero-bar"><div class="hero-bar-fill" style="width:{min(pct,100):.4f}%;"></div></div>'
            f'</div>\n')
HERO_VARS = (hero_var('shopee', 'TỔNG SHOPEE MTD THÁNG 12 (01–15)', G['sp'][0], G['sp'][1], SP_LIVE, SP_VIDEO, '#ee4d2d') +
             hero_var('tiktok', 'TỔNG TIKTOK MTD THÁNG 12 (01–15)', G['tt'][0], G['tt'][1], TT_LIVE, TT_VIDEO, '#69C9D0'))

tabs_new = ('<div class="tabs"><div class="tab active" onclick="go(\'tq\',this)">Tổng quan</div>'
            '<div class="tab" onclick="go(\'shopee\',this)">Shopee</div>'
            '<div class="tab" onclick="go(\'tiktok\',this)">TikTok</div></div>')

s = open(SRC, encoding='utf-8').read()
s = re.sub(r'<div class="hero hero-var".*?<div class="hero-bar"><div class="hero-bar-fill"[^>]*></div></div>\n</div>\n', '', s, flags=re.S)
# tab bar
lines = s.split('\n')
k = [n for n, l in enumerate(lines) if l.startswith('<div class="tabs">')]
assert len(k) == 1
lines[k[0]] = HERO_VARS + tabs_new
s = '\n'.join(lines)
# replace everything from the first old tab (adset/daily/shopee/tiktok) up to the script
starts = [m for m in ('<div id="tab-adset"', '<div id="tab-daily"', '<div id="tab-shopee"') if m in s]
i = min(s.index(m) for m in starts)
j = s.index('<script>function go')
s = s[:i] + tab_shopee() + tab_tiktok() + s[j:]
# CSS + data/JS just before </body>, once
s = re.sub(r'<style>\.pf-btn.*?</style>', '', s, flags=re.S)
s = re.sub(r'<script>\s*var PF = .*?</script>', '', s, flags=re.S)
s = s.replace('</head>', CSS + '\n</head>', 1)
s = s.replace('</body>', JS + '\n</body>', 1)
open(SRC, 'w', encoding='utf-8').write(s)
print('ok: shopee days', len(shopee), 'tiktok rows', len(tiktok), 'max', MAX_DATE)
