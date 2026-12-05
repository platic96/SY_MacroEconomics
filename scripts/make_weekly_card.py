# -*- coding: utf-8 -*-
"""이번 주 시장 한 장 — daily_news/{YMD}_지표.json 의 weekly 섹션 → daily_news/{YMD}_주간한장.png
일요일에만 weekly 가 있으므로 다른 날은 아무것도 만들지 않고 끝난다. 숫자는 JSON 값만 사용.
사용: python scripts/make_weekly_card.py [YYMMDD]   (생략 시 KST 오늘)
"""
import json, sys, os, datetime
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import FancyBboxPatch, Rectangle

for f in ('NanumGothic', 'Malgun Gothic', 'Noto Sans CJK KR', 'AppleGothic'):
    if any(f == x.name for x in fm.fontManager.ttflist):
        plt.rcParams['font.family'] = f
        break
plt.rcParams['axes.unicode_minus'] = False

NAVY, GOLD, RED, GREEN, GRAY, INK = '#1F3864', '#C9A14A', '#C0392B', '#3F7A2A', '#6B7380', '#1E2533'
ALIAS = {'IRE': '아이렌 2배 ETF', 'DRAM': '메모리 ETF', '442580.KS': 'HBM반도체 ETF'}
FG_KO = [(25, '극단적 공포', '#B03A2E'), (45, '공포', '#E07B39'), (56, '중립', '#9A9A9A'), (75, '탐욕', '#7FA33A'), (101, '극단적 탐욕', '#3F7A2A')]
W, H = 1080, 1670


def fg_label(s):
    for hi, name, col in FG_KO:
        if s < hi:
            return name, col
    return FG_KO[-1][1], FG_KO[-1][2]


def md(s):
    try:
        d = datetime.date.fromisoformat(s)
        return f'{d.month}/{d.day}'
    except Exception:
        return '?'


def num(v, unit=''):
    if v is None:
        return '?'
    if unit == '원':
        return f'{v:,.0f}원'
    s = f'{v:,.0f}' if abs(v) >= 1000 else f'{v:,.2f}'
    return f'{unit}{s}'


def main():
    ymd = sys.argv[1] if len(sys.argv) > 1 else (datetime.datetime.utcnow() + datetime.timedelta(hours=9)).strftime('%y%m%d')
    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'daily_news')
    src = os.path.join(base, f'{ymd}_지표.json')
    if not os.path.exists(src):
        print('지표 JSON 없음 — 생략:', src); return
    d = json.load(open(src, encoding='utf-8'))
    wk = d.get('weekly')
    if not wk:
        print('weekly 없음(일요일 아님) — 생략'); return

    idx = [x for x in wk.get('indices') or [] if x.get('week_pct') is not None]
    ind = {x['name']: x for x in wk.get('indicators') or []}
    wl = [x for x in wk.get('watchlist') or [] if x.get('week_pct') is not None]
    wl.sort(key=lambda x: x['week_pct'], reverse=True)
    ref = (idx or wl or [{}])[0]
    s_md, e_md = md(ref.get('start_date', '')), md(ref.get('end_date', ''))

    fig = plt.figure(figsize=(W / 100, H / 100), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.axis('off')
    ax.add_patch(Rectangle((0, 0), W, 14, color=GOLD))
    ax.text(70, 95, '이번 주 시장 한 장', fontsize=46, fontweight='bold', color=NAVY, va='center')
    ax.text(70, 160, f'{s_md} 종가 → {e_md} 종가 · 주간 변화', fontsize=30, color=GRAY, va='center')

    # 공포·탐욕: 주초 → 주말 두 표시
    fg = wk.get('fear_greed') or {}
    a = (fg.get('week_start') or {}).get('score'); b = (fg.get('week_end') or {}).get('score')
    ax.text(70, 245, '공포·탐욕 지수', fontsize=32, fontweight='bold', color=INK, va='center')
    gx, gy, gw, gh = 70, 290, 940, 40
    lo = 0
    for hi, name, col in FG_KO:
        ax.add_patch(Rectangle((gx + gw * lo / 100, gy), gw * (min(hi, 100) - lo) / 100, gh, color=col, alpha=.85))
        lo = min(hi, 100)
    for t in (0, 25, 50, 75, 100):
        ax.text(gx + gw * t / 100, gy + gh + 34, str(t), fontsize=24, color=GRAY, ha='center', va='center')
    if b is not None:
        if a is not None:
            xa, xb = gx + gw * a / 100, gx + gw * b / 100
            ax.plot([xa, xa], [gy - 14, gy + gh + 6], color=INK, lw=3, ls=(0, (3, 2)))
            if abs(xb - xa) > 30:
                ax.annotate('', xy=(xb, gy - 16), xytext=(xa, gy - 16), arrowprops=dict(arrowstyle='->', lw=3, color=INK))
        xb = gx + gw * b / 100
        ax.plot([xb, xb], [gy - 18, gy + gh + 8], color=INK, lw=5)
        name, col = fg_label(b)
        txt = (f'{a} → {b}  {name}' if a is not None else f'{b}  {name}')
        ax.text(1010, 245, txt, fontsize=34, fontweight='bold', color=col, ha='right', va='center')
    else:
        ax.text(1010, 245, '조회 실패', fontsize=32, color=GRAY, ha='right', va='center')

    # 지표 타일 3개: 주초 → 주말
    def tile(name, unit=''):
        x = ind.get(name) or {}
        s, e, p = x.get('week_start'), x.get('week_end'), x.get('week_pct')
        if e is None:
            return '조회 실패', '', ''
        if unit == '%':
            main_ = f'{e:.2f}%'; sub = f'주초 {s:.2f}%' if s is not None else ''
        elif unit == '$':
            main_ = f'${e:.1f}'; sub = f'주초 ${s:.1f}' if s is not None else ''
        else:
            main_ = f'{e:.1f}'; sub = f'주초 {s:.1f}' if s is not None else ''
        chg = f'{"▲" if p >= 0 else "▼"}{abs(p):.1f}%' if p is not None else ''
        return main_, sub, chg
    tiles = [('VIX(변동성)',) + tile('VIX'), ('미 10년물 금리',) + tile('미 10년물', '%'), ('WTI 유가',) + tile('WTI', '$')]
    for i, (k, vv, sub, chg) in enumerate(tiles):
        x0 = 70 + i * 320
        ax.add_patch(FancyBboxPatch((x0, 420), 300, 232, boxstyle='round,pad=0,rounding_size=18', fc='#F2F4F8', ec='none'))
        ax.text(x0 + 24, 462, k, fontsize=26, color=GRAY, va='center')
        ax.text(x0 + 24, 528, vv, fontsize=44, fontweight='bold', color=NAVY, va='center')
        if chg:
            ax.text(x0 + 24, 626, '주간 ' + chg, fontsize=26, fontweight='bold', color=GREEN if chg[0] == '▲' else RED, va='center')
        if sub:
            ax.text(x0 + 24, 583, sub, fontsize=26, color=INK, va='center')

    # 지수·관심 종목 주간 등락 — 두 묶음이 같은 비율(1%당 길이)
    rows_all = idx + wl[:8]
    zx = 660
    up = max((x['week_pct'] for x in rows_all if x['week_pct'] > 0), default=0)
    dn = max((-x['week_pct'] for x in rows_all if x['week_pct'] < 0), default=0)
    fits = [room / v for room, v in ((W - 70 - zx - 175, up), (160, dn)) if v]
    unit_px = min(fits) if fits else 0
    rh = 56

    def bars(title, rows, y0, label):
        ax.text(70, y0, title, fontsize=32, fontweight='bold', color=INK, va='center')
        y0 += 40
        for i, x in enumerate(rows):
            y = y0 + i * rh + rh / 2
            ax.text(70, y, label(x), fontsize=26, color=INK, va='center')
            p = x['week_pct']; col = GREEN if p >= 0 else RED
            L = unit_px * abs(p)
            if p >= 0:
                ax.add_patch(Rectangle((zx, y - rh * .3), max(L, 3), rh * .6, color=col))
                ax.text(zx + L + 12, y, f'▲{p:.1f}%', fontsize=27, fontweight='bold', color=col, va='center')
            else:
                ax.add_patch(Rectangle((zx - L, y - rh * .3), max(L, 3), rh * .6, color=col))
                ax.text(zx + 12, y, f'▼{abs(p):.1f}%', fontsize=27, fontweight='bold', color=col, va='center')
        ax.plot([zx, zx], [y0, y0 + len(rows) * rh], color='#999', lw=2)
        return y0 + len(rows) * rh

    def lab_idx(x):
        return f"{x['name']} ({num(x.get('week_end'))})"

    def lab_wl(x):
        nm = ALIAS.get(x.get('symbol'), x['name'])
        unit = '원' if str(x.get('symbol', '')).endswith('.KS') else '$'
        return f"{nm} ({num(x.get('week_end'), unit)})"

    y = 720
    if idx:
        y = bars('주요 지수 주간 등락', idx, y, lab_idx) + 50
    if wl:
        bars('관심 종목 주간 등락 (높은 순)', wl[:8], y, lab_wl)

    ax.text(70, 1585, '자료: CNN 공포·탐욕, Yahoo Finance (자동 수집) · 투자 권유 아님', fontsize=22, color=GRAY, va='center')
    ax.add_patch(Rectangle((0, H - 60), W, 60, color=NAVY))
    ax.text(1010, H - 30, '지뜽', fontsize=32, fontweight='bold', color='white', ha='right', va='center')
    out = os.path.join(base, f'{ymd}_주간한장.png')
    fig.savefig(out, dpi=100, metadata={'Software': None})
    print('saved', out)


if __name__ == '__main__':
    main()
