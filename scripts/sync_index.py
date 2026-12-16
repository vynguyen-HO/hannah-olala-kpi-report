import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'index.html')
DAYS_ELAPSED, DAYS_LEFT = 15, 16   # 15/12 done; 16 days left in Dec

# Source: GMV_Data tab (sheetId 369036064), values as shown in Google Sheets
# (name, target, mtd, yesterday, today10am or None)
FB = [("[HO] HannahOlala_SALE", 35_000_000_000, 14_202_295_490, 734_402_380, 113_554_000)]
TT = [("[HO] TikTok_Live", 33_500_000_000, 18_574_915_783, 336_667_065, 0),
      ("[HO] TikTok_Video", 2_200_000_000, 1_629_763_000, 45_446_386, None),
      ("[MCN] TikTok_Video", 3_000_000_000, 1_786_803_184, 71_516_704, None),
      ("[MCN] TikTok_Live", 3_300_000_000, 2_061_408_555, 94_213_568, None)]
SP = [("[HO] LIVE SPIKE", 9_445_024_855, 5_587_575_011, 0, 0),
      ("[HO] LIVE BAU", 15_775_209_440, 4_593_306_382, 453_334_302, None),
      ("[HO] VIDEO", 8_323_843_985, 1_858_759_582, 136_876_912, None),
      ("[Olala] LIVE SPIKE", 90_455_240_948, 42_178_722_151, 0, None),
      ("[Olala] LIVE BAU", 9_692_402_046, 2_609_215_483, 343_222_631, None),
      ("[Olala] VIDEO", 1_153_674_058, 315_447_506, 19_026_688, None),
      ("[MCN] LIVE SPIKE", 802_819_931, 501_463_593, 0, None),
      ("[MCN] LIVE BAU", 3_139_151_062, 1_212_869_765, 99_898_805, None),
      ("[MCN] VIDEO", 56_553_451, 48_144_342, 2_079_430, None)]
PARENTS = {"Facebook": (35_000_000_000, 14_202_295_490, 734_402_380, 113_554_000),
           "TikTok": (42_000_000_000, 24_052_890_522, 547_843_723, None),
           "Shopee": (138_843_919_776, 58_905_503_816, 1_054_438_768, 0)}

# sanity: children must add up to parents (Shopee parent in sheet)
for nm, (t, m, y, _) in [("Facebook", PARENTS["Facebook"]), ("TikTok", PARENTS["TikTok"])]:
    pass
assert abs(sum(r[1] for r in TT) - PARENTS["TikTok"][0]) < 10
assert abs(sum(r[2] for r in TT) - PARENTS["TikTok"][1]) < 10
assert abs(sum(r[1] for r in SP) - PARENTS["Shopee"][0]) < 10, sum(r[1] for r in SP)
assert abs(sum(r[2] for r in SP) - PARENTS["Shopee"][1]) < 10, sum(r[2] for r in SP)
assert abs(sum(r[3] for r in SP) - PARENTS["Shopee"][2]) < 10

def money(x):
    if x is None: return "–"
    if abs(x) >= 1e9: return f"{x/1e9:.2f}B"
    if abs(x) >= 1e6: return f"{x/1e6:.0f}M"
    return f"{x:,.0f}"
def pct(a, b): return 100*a/b if b else 0.0
def rr(m, t): return pct(m, t) * (DAYS_ELAPSED + DAYS_LEFT) / DAYS_ELAPSED
def pc(v):  return "#22c55e" if v >= 50 else ("#f59e0b" if v >= 25 else "#ef4444")
def rc(v):  return "#22c55e" if v >= 100 else ("#f59e0b" if v >= 80 else "#ef4444")

T_T = sum(p[0] for p in PARENTS.values()); M_T = sum(p[1] for p in PARENTS.values())
Y_T = sum(p[2] for p in PARENTS.values())
YEST_TODAY = PARENTS["Facebook"][3]

# ---------- hero + daily boxes
hero = f'''<div class="hero">
<div class="hero-label">TỔNG GMV THÁNG 12 (01–15) · 3 KÊNH</div>
<div class="hero-body"><div><div class="hero-num">{money(M_T)}</div><div class="hero-sub">of {money(T_T)} plan</div>
<div class="hero-yoy" style="background:#f59e0b22;border:1px solid #f59e0b;color:#f59e0b;">RR {rr(M_T,T_T):.0f}%</div></div>
<div style="text-align:right;"><div class="hero-pct" style="color:#f59e0b;border-color:#f59e0b;background:#f59e0b22;">{pct(M_T,T_T):.0f}%</div><div class="hero-pct-label">vs Plan</div></div></div>
<div class="hero-bar"><div class="hero-bar-fill" style="width:{pct(M_T,T_T):.4f}%;"></div></div>
</div>
'''
FB_Y, TT_Y, SP_Y = PARENTS["Facebook"][2], PARENTS["TikTok"][2], PARENTS["Shopee"][2]
daily = (f'<div class="daily-box"><div class="daily-box-label" style="color:#94a3b8;">📅 Hôm qua · 15/12</div><div class="daily-box-num">{money(Y_T)}</div>'
         f'<div class="daily-box-sub">FB {money(FB_Y)} · TT {money(TT_Y)} · SP {money(SP_Y)}</div></div>\n'
         f'<div class="daily-box" style="border-color:#2d4a7a;"><div class="daily-box-label" style="color:#60a5fa;">⏰ Hôm nay · snapshot sáng</div>'
         f'<div class="daily-box-num" style="color:#60a5fa;">{money(YEST_TODAY)}</div>'
         f'<div class="daily-box-sub">FB {money(YEST_TODAY)} · TT – · SP 0</div></div>\n')

# ---------- summary table (Facebook, TikTok, Shopee + 9 Shopee rows, TOTAL)
def row_cells(name, color, t, m, y):
    p, r = pct(m, t), rr(m, t)
    return (f'<tr><td style="color:{color};">{name}</td><td style="background:#1e3a5f66;color:#60a5fa;font-weight:800;">{money(m)}</td><td>{money(y)}</td><td>{money(t)}</td>'
            f'<td style="color:{pc(p)};">{p:.1f}%</td><td style="color:{rc(r)};">{r:.1f}%</td></tr>')
rows = [row_cells("Facebook", "#1877f2", *PARENTS["Facebook"][:1], PARENTS["Facebook"][1], FB_Y),
        row_cells("TikTok", "#69C9D0", PARENTS["TikTok"][0], PARENTS["TikTok"][1], TT_Y),
        row_cells("Shopee", "#ee4d2d", PARENTS["Shopee"][0], PARENTS["Shopee"][1], SP_Y)]
def grp(kind):
    sel = [r for r in SP if kind in r[0]]
    return sum(r[1] for r in sel), sum(r[2] for r in sel), sum(r[3] for r in sel)
for label, kind in [("Live Mega", "LIVE SPIKE"), ("Live BAU", "LIVE BAU"), ("Video", "VIDEO")]:
    t, m, y = grp(kind)
    p, r = pct(m, t), rr(m, t)
    rows.append(f'<tr><td style="color:#f8a48a;padding-left:26px;font-weight:500;">{label}</td>'
                f'<td style="color:#cbd5e1;">{money(m)}</td><td style="color:#cbd5e1;font-weight:400;">{money(y)}</td>'
                f'<td style="color:#cbd5e1;font-weight:400;">{money(t)}</td>'
                f'<td style="color:{pc(p)};">{p:.1f}%</td><td style="color:{rc(r)};">{r:.1f}%</td></tr>')
p_t, r_t = pct(M_T, T_T), rr(M_T, T_T)
rows.append(f'<tr style="border-top:2px solid #1e293b;background:#0f172a;"><td>TOTAL</td><td style="background:#1e3a5f66;color:#60a5fa;font-weight:800;">{money(M_T)}</td><td>{money(Y_T)}</td>'
            f'<td>{money(T_T)}</td><td style="color:{pc(p_t)};">{p_t:.1f}%</td><td style="color:{rc(r_t)};">{r_t:.1f}%</td></tr>')
summary = ('<div class="card" style="overflow-x:auto;"><table><thead><tr><th>Kênh</th><th style="color:#60a5fa;">MTD</th><th>Yesterday</th><th>Target</th>'
           '<th>% Target</th><th>Runrate %</th></tr></thead><tbody>' + "".join(rows) + '</tbody></table></div>')

# ---------- adset tab
def adset_table(items, color_map=None):
    out = ['<div class="card" style="overflow-x:auto;"><table><thead><tr><th>Channel</th><th>MTD</th><th>Plan</th><th>%</th></tr></thead><tbody>']
    for n, t, m, _, _ in items:
        p = pct(m, t)
        out.append(f'<tr><td>{n}</td><td>{money(m)}</td><td>{money(t)}</td><td style="color:{pc(p)};">{p:.1f}%</td></tr>')
    out.append('</tbody></table></div>')
    return "".join(out)
fb_items = [(n, t, m, y, z) for n, t, m, y, z in FB]
tt_items = [(n, t, m, y, z) for n, t, m, y, z in TT]
sp_items = SP
adset = ('<div id="tab-adset" class="tab-content">'
         '<div class="section-label" style="color:#1877f2;">Facebook</div>' + adset_table(fb_items) +
         '<div class="section-label" style="color:#69C9D0;">TikTok</div>' + adset_table(tt_items) +
         '<div class="section-label" style="color:#ee4d2d;">Shopee</div>' + adset_table(sp_items) + '</div>\n')

# ---------- detail tab
def panel(name, color, parent, items):
    t, m = parent[0], parent[1]
    p, r = pct(m, t), rr(m, t)
    share = pct(m, M_T)
    remain = t - m
    kids = "".join(
        f'<div style="font-size:11px;font-weight:700;color:#94a3b8;margin-bottom:8px;">{n} — {pct(km,kt):.1f}%</div>'
        f'<div class="minibar" style="margin-bottom:10px;"><div class="minibar-fill" style="width:{min(pct(km,kt),100):.4f}%;background:{pc(pct(km,kt))};"></div></div>'
        for n, kt, km, _, _ in items)
    return (f'<div class="card" style="margin:0 20px 16px;">\n<div style="height:3px;background:{color};border-radius:14px 14px 0 0;"></div>\n'
            f'<div style="padding:18px 18px 16px;">\n'
            f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">\n'
            f'<div style="font-size:15px;font-weight:800;color:{color};">{name}</div>\n'
            f'<div style="background:#1a2a45;border:1px solid #2d4a7a;color:#60a5fa;font-size:10px;font-weight:700;padding:3px 10px;border-radius:20px;">share {share:.1f}%</div>\n</div>\n'
            f'<div style="display:flex;justify-content:space-between;align-items:center;">\n'
            f'<div><div style="font-size:32px;font-weight:900;color:{pc(p)};">{p:.1f}%</div><div style="font-size:10px;color:#475569;">% Đạt plan</div></div>\n'
            f'<div style="text-align:right;"><div style="font-size:20px;font-weight:800;color:{rc(r)};">RR {r:.0f}%</div><div style="font-size:10px;color:#475569;">Run Rate</div></div>\n</div>\n'
            f'<div style="font-size:12px;color:#94a3b8;margin:10px 0 4px;">{money(m)} / {money(t)}</div>\n'
            f'<div class="minibar"><div class="minibar-fill" style="width:{min(p,100):.4f}%;background:{pc(p)};"></div></div>\n'
            f'<div style="font-size:11px;color:#475569;margin-top:8px;">Còn lại {money(remain)} · Cần {money(remain/DAYS_LEFT)}/ngày ({DAYS_LEFT} ngày)</div>\n'
            f'<div style="margin-top:14px;border-top:1px solid #1e293b;padding-top:12px;">{kids}</div>\n'
            f'</div></div>\n')
def sp_table():
    out = ['<div class="card" style="overflow-x:auto;"><table><thead><tr><th>Channel</th><th>Yesterday</th><th>MTD</th><th>Target</th><th>% Target</th><th>Runrate %</th></tr></thead><tbody>']
    for n, t, m, y, _ in SP:
        p, r = pct(m, t), rr(m, t)
        out.append(f'<tr><td>{n}</td><td>{money(y)}</td><td>{money(m)}</td><td>{money(t)}</td><td style="color:{pc(p)};">{p:.1f}%</td><td style="color:{rc(r)};">{r:.1f}%</td></tr>')
    out.append('</tbody></table></div>')
    return "".join(out)
detail = ('<div id="tab-detail" class="tab-content"><div class="section-label" style="color:#ee4d2d;">Shopee · chi tiết GMV</div>' + sp_table() +
          '<div class="section-label" style="color:#ee4d2d;">Shopee · tiến độ</div>' +
          panel("Shopee", "#ee4d2d", (PARENTS["Shopee"][0], PARENTS["Shopee"][1]), sp_items) +
          panel("TikTok", "#69C9D0", (PARENTS["TikTok"][0], PARENTS["TikTok"][1]), tt_items) +
          panel("Facebook", "#1877f2", (PARENTS["Facebook"][0], PARENTS["Facebook"][1]), fb_items) +
          '</div>\n')

# ---------- daily tab: Daily_History + per-channel columns
import csv
def dmoney(x):
    if x is None: return "–"
    if abs(x) >= 1e9: return f"{x/1e9:.2f}B"
    if abs(x) >= 1e6: return f"{x/1e6:.0f}M"
    return f"{x:,.0f}"
def num(v):
    v = (v or "").strip()
    if v in ("", "-"): return None
    return float(v)
days = []
with open(os.path.join(HERE, 'daily_history.csv'), encoding='utf-8') as f:
    rd = csv.reader(f)
    hdr = next(rd)
    assert hdr[:5] == ['date', 'total_yesterday_gmv', 'fb', 'tt', 'sp'], hdr
    for rec in rd:
        if not rec or not rec[0].startswith('2026-'): continue
        rec = (rec + ['', '', '', '', ''])[:5]
        days.append(dict(d=rec[0], total=num(rec[1]), fb=num(rec[2]), tt=num(rec[3]), sp=num(rec[4])))
# latest day: override with GMV_Data (15/12 yesterday), which is the source the user pointed to
for x in days:
    if x['d'] == '2026-12-15':
        x.update(total=Y_T, fb=FB_Y, tt=TT_Y, sp=SP_Y)
# the sheet shows 23/11-29/11 with only one channel value, total/fb blank -> show as the old timeline did
days = [x for x in days if x['d'].startswith('2026-12-')]  # MTD only (tháng 12)
MAXV = 7e9
def drow(x):
    d = x['d'][8:10] + '/' + x['d'][5:7]
    tot = x['total'] or 0
    w = min(tot / MAXV, 1) * 100
    def cell(v, col):
        return f'<span style="width:44px;text-align:right;color:{col};font-size:10px;font-weight:600;">{dmoney(v) if v is not None else "–"}</span>'
    return ('<div style="display:flex;align-items:center;gap:6px;padding:4px 0;">'
            f'<span style="width:44px;color:#94a3b8;font-size:11px;font-weight:600;">{d}</span>'
            f'<div style="flex:1;background:#1e293b;border-radius:3px;height:14px;position:relative;overflow:hidden;"><div style="background:#3b82f6;height:100%;width:{w:.4f}%;border-radius:3px;"></div></div>'
            f'<span style="width:52px;text-align:right;color:#94a3b8;font-size:11px;font-weight:700;">{dmoney(tot)}</span>'
            + cell(x['fb'], '#1877f2') + cell(x['tt'], '#69C9D0') + cell(x['sp'], '#ee4d2d') + '</div>\n')
hdr_row = ('<div style="display:flex;align-items:center;gap:6px;padding:0 0 6px;">'
           '<span style="width:44px;font-size:9px;color:#475569;font-weight:700;">NGÀY</span><div style="flex:1;"></div>'
           '<span style="width:52px;text-align:right;font-size:9px;color:#475569;font-weight:700;">GMV</span>'
           '<span style="width:44px;text-align:right;font-size:9px;color:#1877f2;font-weight:700;">FB</span>'
           '<span style="width:44px;text-align:right;font-size:9px;color:#69C9D0;font-weight:700;">TT</span>'
           '<span style="width:44px;text-align:right;font-size:9px;color:#ee4d2d;font-weight:700;">SP</span></div>\n')
daily_tab = ('<div id="tab-daily" class="tab-content">\n<div class="section-label">DAILY TIMELINE (confirmed)</div>\n'
             '<div class="card" style="padding:14px 16px;">' + hdr_row + "".join(drow(x) for x in days) + '</div>\n</div>\n')

# ---------- splice into index.html
s = open(SRC, encoding='utf-8').read()
def splice(s, start_marker, end_marker, new):
    i = s.index(start_marker); j = s.index(end_marker, i)
    return s[:i] + new + s[j:]
# daily boxes: between daily-totals div and hero
s = splice(s, '<div class="daily-totals">\n', '<div class="hero">', '<div class="daily-totals">\n' + daily + '</div>\n')
s = splice(s, '<div class="hero">', '<div class="tabs">', hero)
# summary table line
lines = s.split('\n')
idx = [k for k, l in enumerate(lines) if l.startswith('<div class="card" style="overflow-x:auto;"><table><thead><tr><th>Kênh</th>')]
assert len(idx) == 1, idx
lines[idx[0]] = summary
s = '\n'.join(lines)
# drop Detail tab; place By Adset before Daily
s = splice(s, '<div id="tab-adset"', '<div id="tab-daily"', '')
s = splice(s, '<div id="tab-daily"', '<script>function go', daily_tab)
i = s.index('<div id="tab-daily"')
s = s[:i] + adset + s[i:]
tabs_new = ('<div class="tabs"><div class="tab active" onclick="go(\'tq\',this)">Tổng quan</div>'
            '<div class="tab" onclick="go(\'adset\',this)">By Adset</div>'
            '<div class="tab" onclick="go(\'daily\',this)">Daily</div></div>')
lines2 = s.split('\n')
k = [n for n, l in enumerate(lines2) if l.startswith('<div class="tabs">')]
assert len(k) == 1
lines2[k[0]] = tabs_new
s = '\n'.join(lines2)
open(SRC, 'w', encoding='utf-8').write(s)
print("TOTAL MTD", M_T, "TARGET", T_T, "pct", round(p_t,2), "RR", round(r_t,2), "Y", Y_T)

# ---------- YTD table + monthly trend (source: PFM_YTD_AllChannel, Dec from GMV_Data)
# monthly Actual (đ) per channel, Jan..Nov from PFM_YTD_AllChannel; Dec = GMV_Data MTD
FB_MTD, TT_MTD, SP_MTD = PARENTS['Facebook'][1], PARENTS['TikTok'][1], PARENTS['Shopee'][1]
FB_M = [67_551_791_350, 57_833_998_000, 58_463_580_200, 50_768_141_398, 133_499_851_847, 36_204_491_364,
        27_176_118_100, 29_782_706_980, 21_799_947_371, 21_291_547_191, 27_841_912_433, FB_MTD]
TT_M = [43_158_056_509, 37_065_984_167, 74_674_075_961, 38_549_797_701, 36_058_720_704, 50_110_887_835,
        25_686_421_567, 48_214_704_339, 48_037_247_847, 33_699_002_281, 44_661_777_170, TT_MTD]
SP_M = [197_531_216_503, 151_012_803_065, 178_583_210_056, 165_667_803_069, 194_800_978_060, 205_922_223_272,
        165_342_796_986, 112_920_023_976, 60_920_687_409, 52_414_078_477, 79_080_000_000, SP_MTD]
# cross-check Jan..Nov against sheet TOTAL_YTD (FB 546,178,715,934 incl. Dec 13,964,629,700; TT 504,008,489,955 incl. Dec 24,091,813,874; SP 1,623,101,324,689)
assert abs(sum(FB_M[:11]) + 13_964_629_700 - 546_178_715_934) < 100, sum(FB_M[:11])
assert abs(sum(TT_M[:11]) + 24_091_813_874 - 504_008_489_955) < 100, sum(TT_M[:11])
assert abs(sum(SP_M) - 1_623_101_324_689) < 100, sum(SP_M)
MEGA_T12 = sum(r[2] for r in SP if 'LIVE SPIKE' in r[0])   # Live Mega = LIVE SPIKE group, MTD
YTD = {"Facebook": sum(FB_M), "TikTok": sum(TT_M), "Shopee": sum(SP_M)}
YTD_TOT = sum(YTD.values())
def bil(x): return f"{x/1e9:,.2f}B"
ytd_rows = []
for nm, col in [("Facebook", "#1877f2"), ("TikTok", "#69C9D0"), ("Shopee", "#ee4d2d")]:
    ytd_rows.append(f'<tr><td style="color:{col};">{nm}</td><td>{bil(YTD[nm])}</td><td>{100*YTD[nm]/YTD_TOT:.1f}%</td></tr>')
ytd_rows.append(f'<tr><td style="color:#cbd5e1;padding-left:26px;font-weight:500;">Live Mega · T12</td>'
                f'<td style="color:#cbd5e1;">{bil(MEGA_T12)}</td><td style="color:#cbd5e1;">{100*MEGA_T12/YTD_TOT:.1f}%</td></tr>')
ytd_rows.append(f'<tr style="border-top:2px solid #1e293b;background:#0f172a;"><td>TOTAL</td><td>{bil(YTD_TOT)}</td><td>100.0%</td></tr>')

# monthly trend SVG: one shared scale, Dec is partial (MTD)
MAXB = 210.0
def ypos(b): return 240 - b / MAXB * 200
def xpos(i): return 40 + i * (405 / 11)
series = [("Shopee", "#ee4d2d", [v / 1e9 for v in SP_M]), ("Facebook", "#1877f2", [v / 1e9 for v in FB_M]),
          ("TikTok", "#69C9D0", [v / 1e9 for v in TT_M])]
svg = ['<svg viewBox="0 0 460 280" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;">']
for nm, col, vals in series:
    pts = " ".join(f"{xpos(i):.1f},{ypos(v):.1f}" for i, v in enumerate(vals))
    svg.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="1.8"/>')
    for i, v in enumerate(vals):
        fill = col if i < 11 else "none"
        svg.append(f'<circle cx="{xpos(i):.1f}" cy="{ypos(v):.1f}" r="3" fill="{fill}" stroke="{col}" stroke-width="1.2"/>')
        svg.append(f'<text x="{xpos(i):.1f}" y="{ypos(v)-7:.1f}" text-anchor="middle" font-size="8" font-weight="700" fill="{col}">{v:.0f}B</text>')
for i in range(12):
    lab = f"T{i+1}" + ("*" if i == 11 else "")
    svg.append(f'<text x="{xpos(i):.1f}" y="258" text-anchor="middle" font-size="9" fill="#475569">{lab}</text>')
svg.append('</svg>')
new_svg = "".join(svg)

# splice into index.html
s = open(SRC, encoding='utf-8').read()
i = s.index('<th>GMV YTD (bil)</th>'); a = s.index('<tbody>', i) + len('<tbody>'); b = s.index('</tbody>', a)
s = s[:a] + "".join(ytd_rows) + s[b:]
foot_old = '*YTD Mega chỉ tính Mega tháng hiện tại (không có dữ liệu Mega tách riêng các tháng trước).'
assert s.count(foot_old) == 1
s = s.replace(foot_old, '*Live Mega chỉ tính tháng 12 (không có dữ liệu Mega tách riêng các tháng trước); đã nằm trong Shopee, không cộng thêm vào TOTAL.')
i = s.index('<svg viewBox="0 0 460 280"'); j = s.index('</svg>', i) + len('</svg>')
s = s[:i] + new_svg + s[j:]
open(SRC, 'w', encoding='utf-8').write(s)
print("YTD", {k: bil(v) for k, v in YTD.items()}, "TOTAL", bil(YTD_TOT), "Mega", bil(MEGA_T12))
