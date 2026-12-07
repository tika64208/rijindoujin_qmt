# -*- coding: utf-8 -*-
"""12-01 收盘核算：24 只持仓（688061 已止损卖出）+ 今日两笔止损。"""
import io
import urllib.request

HOLD = [
    ('603051', 300, 27.221), ('603960', 400, 21.172), ('688221', 800, 12.200),
    ('688238', 1500, 6.531), ('688343', 200, 45.576), ('688382', 800, 12.120),
    ('688513', 200, 42.577), ('688636', 500, 18.741), ('688639', 500, 17.421),
    ('000062', 500, 17.190), ('000555', 1000, 9.175), ('000766', 900, 10.952),
    ('000859', 1200, 8.049), ('002077', 700, 13.182), ('002119', 400, 20.635),
    ('002187', 1600, 5.910), ('002298', 1300, 7.333), ('002403', 1000, 9.359),
    ('002657', 700, 13.472), ('002734', 1000, 9.669), ('300358', 1100, 8.326),
    ('300520', 400, 21.148), ('300531', 600, 15.375), ('301046', 300, 24.998),
]
SOLD = [('603681', 700, 13.080, 13.32), ('688061', 200, 37.072, 36.71)]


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
L.append('%-8s %-10s %6s %8s %8s %10s %10s %8s' %
         ('code', 'name', 'qty', 'cost', 'close', 'value', 'pnl', 'pct'))
L.append('-' * 84)
tc = tv = 0.0
rows = []
for c, n, cost in HOLD:
    name, prev, last = q.get(c, ('?', 0, 0))
    px = last or prev
    v = px * n
    tc += cost * n
    tv += v
    rows.append((c, name, n, cost, px, v, v - cost * n, (px / cost - 1) * 100))
for r in sorted(rows, key=lambda x: x[7]):
    L.append('%-8s %-10s %6d %8.3f %8.2f %10.2f %10.2f %7.2f%%' % r)
L.append('-' * 84)
L.append('%-8s %-10s %6d %8s %8s %10.2f %10.2f %7.2f%%' %
         ('合计', '', sum(n for _, n, _ in HOLD), '', '', tv, tv - tc,
          (tv / tc - 1) * 100))
L.append('')
L.append('今日止损卖出（按检查时价格估算成交）:')
real = 0.0
for c, n, cost, px in SOLD:
    name = q.get(c, ('?',))[0]
    pnl = (px - cost) * n
    real += pnl
    L.append('  %-8s %-10s %5d 股 成本 %.3f 成交约 %.2f 盈亏 %+.2f' % (c, name, n, cost, px, pnl))
L.append('  已实现合计 %+.2f' % real)
L.append('')
L.append('持仓浮动 %+.2f + 已实现 %+.2f' % (tv - tc, real))
L.append('持仓成本合计 %.2f  市值合计 %.2f' % (tc, tv))
io.open(r'F:\ai\deepseekharness\国金证券模拟账号\out\pnl_1201.txt', 'w',
        encoding='utf-8').write('\n'.join(L))
