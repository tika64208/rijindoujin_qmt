# -*- coding: utf-8 -*-
"""12-04 收盘核算：抓取/买入失败 + 16 笔止损成交 + 期末持仓。"""
import io
import re
import urllib.request

FLOG = r'D:\国金QMT交易端模拟\userdata\log\XtClient_FormulaOutput_20261204.log'
MLOG = r'D:\国金QMT交易端模拟\userdata\log\XtClient_20261204.log'
PREV = r'F:\ai\deepseekharness\国金证券模拟账号\out\pnl_1203.txt'
OUT = r'F:\ai\deepseekharness\国金证券模拟账号\out\pnl_1204.txt'

POS_RE = re.compile(r'pos: (\d{6})\.(\w{2}) (\d+) ([\d.]+)')
DEAL_RE = re.compile(r'deal:.*?\s(\d)_(\d{6})\s+biz:.*?bizvol: ([\d.]+)\s+prz: ([\d.]+)')


def read_init_positions(path):
    lines = io.open(path, encoding='utf-8', errors='replace').read().split('\n')
    start = -1
    for i, ln in enumerate(lines):
        if '09:30:55' in ln and 'positions now' in ln:
            start = i
            break
    out = []
    for ln in lines[start:start + 80]:
        m = POS_RE.search(ln)
        if m:
            out.append((m.group(1) + '.' + m.group(2), int(m.group(3)), float(m.group(4))))
        if 'snap init' in ln:
            break
    return out


def read_deals(path):
    out = []
    for ln in io.open(path, encoding='utf-8', errors='replace'):
        m = DEAL_RE.search(ln)
        if m:
            mk = '.SH' if m.group(1) == '1' else '.SZ'
            out.append((m.group(2) + mk, float(m.group(3)), float(m.group(4))))
    return out


def read_prev(path):
    """pnl_1203.txt 的 code name qty cost close ... 表"""
    out = {}
    for ln in io.open(path, encoding='utf-8'):
        f = ln.split()
        if len(f) >= 5 and re.match(r'^\d{6}$', f[0]):
            try:
                out[f[0] + ('.SH' if f[0][0] in '56' else '.SZ')] = (f[1], float(f[4]))
            except ValueError:
                pass
    return out


def sina(codes):
    q = ','.join(('sh' if c.endswith('.SH') else 'sz') + c[:6] for c in codes)
    req = urllib.request.Request('https://hq.sinajs.cn/list=' + q,
                                 headers={'User-Agent': 'Mozilla/5.0',
                                          'Referer': 'https://finance.sina.com.cn/'})
    t = urllib.request.urlopen(req, timeout=15).read().decode('gbk', 'ignore')
    out = {}
    for line in t.strip().split('\n'):
        if '="' not in line:
            continue
        head, rest = line.split('="', 1)
        key = head.split('_')[-1][2:]
        f = rest.split('",')[0].split(',')
        if len(f) >= 32:
            out[key] = (f[0], float(f[2] or 0), float(f[3] or 0))
    return out


pos = read_init_positions(FLOG)
cost_map = {c: (v, p) for c, v, p in pos}
deals = read_deals(MLOG)
prev = read_prev(PREV)

L = []
L.append('12-04 交易总结')
L.append('=' * 78)
L.append('开盘持仓 %d 只，成本合计 %.2f' % (len(pos), sum(v * p for _, v, p in pos)))
L.append('今日买入：0（09:26 抓取 16 只、下单 10 笔，全部被柜台 120141 拒绝）')

tot_amt = 0.0
real_cost = 0.0
real_prev = 0.0
L.append('')
L.append('今日卖出成交 %d 笔（X30 止损）：' % len(deals))
L.append('%-11s %-8s %6s %8s %8s %10s %10s' % ('代码', '名称', '股数', '成本', '成交价', '对成本', '对昨收'))
for code, vol, px in sorted(deals):
    c = cost_map.get(code, (0, 0.0))[1]
    p0 = prev.get(code, ('', c))[1]
    tot_amt += px * vol
    real_cost += (px - c) * vol
    real_prev += (px - p0) * vol
    nm = prev.get(code, ('', 0))[0] or ''
    L.append('%-11s %-8s %6d %8.3f %8.2f %+10.2f %+10.2f' %
             (code, nm, vol, c, px, (px - c) * vol, (px - p0) * vol))
L.append('%-11s %-8s %6s %8s %8s %+10.2f %+10.2f' %
         ('合计', '', '', '', '', real_cost, real_prev))
L.append('卖出回款 %.2f' % tot_amt)

held = {c: [v, p] for c, v, p in pos}
for code, vol, px in deals:
    if code in held:
        held[code][0] -= vol
        if held[code][0] <= 0:
            del held[code]

q = sina([c for c in held] + [c for c in prev])
L.append('')
L.append('期末持仓 %d 只：' % len(held))
L.append('%-11s %-8s %6s %8s %8s %10s %10s %8s' %
         ('代码', '名称', '股数', '成本', '收盘', '市值', '浮盈', '比例'))
tc = tv = 0.0
mv_prev = 0.0
for code in sorted(held):
    vol, cost = held[code]
    name, p, last = q.get(code[:6], ('?', 0, 0))
    close = last or p
    val = close * vol
    tc += cost * vol
    tv += val
    p0 = prev.get(code, ('', cost))[1]
    mv_prev += p0 * vol
    L.append('%-11s %-8s %6d %8.3f %8.2f %10.2f %+10.2f %7.2f%%' %
             (code, name, vol, cost, close, val, val - cost * vol,
              (close / cost - 1) * 100 if cost else 0))
L.append('%-11s %-8s %6d %8s %8s %10.2f %+10.2f %7.2f%%' %
         ('合计', '', sum(v for v, _ in held.values()), '', '', tv, tv - tc,
          (tv / tc - 1) * 100 if tc else 0))

float_chg = tv - mv_prev
L.append('')
L.append('剩余仓位昨收市值 %.2f → 今收 %.2f（浮动 %+.2f）' % (mv_prev, tv, float_chg))
L.append('已实现（对昨收）%+.2f' % real_prev)
L.append('当日盈亏（对昨收口径）%+.2f，占用资金 %.2f，收益率 %+.2f%%' %
         (real_prev + float_chg, mv_prev + tc, (real_prev + float_chg) / (mv_prev + tc) * 100))
L.append('累计浮盈（对成本）%+.2f (%.2f%%)' % (tv - tc, (tv / tc - 1) * 100))
L.append('=' * 78)

txt = '\n'.join(L)
io.open(OUT, 'w', encoding='utf-8').write(txt)
io.open(OUT, 'w', encoding='utf-8').write(txt)
print(txt)
