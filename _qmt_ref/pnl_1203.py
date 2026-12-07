# -*- coding: utf-8 -*-
"""12-03 收盘核算：34 只在手 + 今日两笔止损。"""
import io
import urllib.request

HOLD = [
    ('600468', 1900, 5.178), ('603051', 300, 27.219), ('603232', 600, 15.015),
    ('603375', 200, 45.567), ('603960', 400, 21.172), ('605099', 300, 26.160),
    ('688151', 600, 15.211), ('688343', 200, 45.576), ('688489', 200, 35.874),
    ('688636', 500, 18.741), ('000062', 500, 17.190), ('000526', 300, 28.931),
    ('000555', 1000, 9.175), ('000859', 1200, 8.049), ('001382', 600, 14.466),
    ('002011', 800, 11.979), ('002077', 700, 13.182), ('002119', 400, 20.634),
    ('002298', 1300, 7.333), ('002403', 1000, 9.359), ('002643', 800, 11.680),
    ('002657', 700, 13.472), ('002734', 1000, 9.669), ('002885', 400, 20.216),
    ('300053', 900, 10.762), ('300520', 400, 21.147), ('300531', 600, 15.375),
    ('300836', 200, 37.624), ('300984', 200, 38.852), ('301046', 300, 24.998),
    ('301076', 400, 19.913), ('301090', 1600, 5.990), ('301256', 800, 11.009),
    ('301575', 200, 33.399),
]
SOLD = [('300617', 300, 26.898, 26.56), ('000678', 400, 20.126, 19.25)]


def sina(codes):
    q = ','.join(('sh' if c[0] in '56' else 'sz') + c for c in codes)
    req = urllib.request.Request('https://hq.sinajs.cn/list=' + q,
                                 headers={'User-Agent': 'Mozilla/5.0',
                                          'Referer': 'https://finance.sina.com.cn/'})
    t = urllib.request.urlopen(req, timeout=10).read().decode('gbk', 'ignore')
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


q = sina([c for c, _, _ in HOLD] + [c for c, _, _, _ in SOLD])
L = []
rows = []
tc = tv = 0.0
for c, n, cost in HOLD:
    name, prev, last = q.get(c, ('?', 0, 0))
    px = last or prev
    v = px * n
    tc += cost * n
    tv += v
    rows.append((c, name, n, cost, px, v, v - cost * n, (px / cost - 1) * 100))
L.append('%-8s %-10s %6s %8s %8s %10s %10s %8s' %
         ('code', 'name', 'qty', 'cost', 'close', 'value', 'pnl', 'pct'))
L.append('-' * 84)
for r in sorted(rows, key=lambda x: x[7]):
    L.append('%-8s %-10s %6d %8.3f %8.2f %10.2f %10.2f %7.2f%%' % r)
L.append('-' * 84)
L.append('%-8s %-10s %6d %8s %8s %10.2f %10.2f %7.2f%%' %
         ('合计', '', sum(n for _, n, _ in HOLD), '', '', tv, tv - tc,
          (tv / tc - 1) * 100))
L.append('')
L.append('今日止损:')
real = 0.0
for c, n, cost, px in SOLD:
    name = q.get(c, ('?',))[0]
    pnl = (px - cost) * n
    real += pnl
    L.append('  %-8s %-10s %5d 股 成本 %.3f 卖出约 %.2f 盈亏 %+.2f' % (c, name, n, cost, px, pnl))
L.append('  已实现 %+.2f' % real)
L.append('')
L.append('持仓浮动 %+.2f  成本 %.2f  市值 %.2f' % (tv - tc, tc, tv))
new10 = ['000526', '001382', '301076', '301256', '688151', '301090', '605099', '688489', '300836', '002643']
nc = nv = 0.0
for c, name, n, cost, px, v, pnl, pct in rows:
    if c in new10:
        nc += cost * n
        nv += v
L.append('今日新买 10 只: 成本 %.2f 市值 %.2f 盈亏 %+.2f (%.2f%%)' %
         (nc, nv, nv - nc, (nv / nc - 1) * 100 if nc else 0))
io.open(r'F:\ai\deepseekharness\国金证券模拟账号\out\pnl_1203.txt', 'w',
        encoding='utf-8').write('\n'.join(L))
