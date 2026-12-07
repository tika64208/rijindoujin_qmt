# -*- coding: utf-8 -*-
"""复盘所有止损单：卖出后是继续跌（止损正确）还是反弹（错杀）。"""
import io
import urllib.request

# code, qty, cost, sell_px(触发时价), date, breach
TRADES = [
    ('000017', 1800, 5.222, 5.58, '11-30', -1.58),
    ('001337', 200, 33.059, 34.51, '11-30', -1.63),
    ('603681', 700, 13.080, 13.32, '12-01', -0.91),
    ('688061', 200, 37.072, 36.71, '12-01', -0.03),
    ('688221', 800, 12.200, 11.63, '12-02', -2.15),
    ('688238', 1500, 6.530, 6.14, '12-02', -0.28),
    ('688382', 800, 12.119, 11.45, '12-02', -2.46),
    ('688639', 500, 17.420, 14.82, '12-02', -1.15),
    ('002187', 1600, 5.910, 5.51, '12-02', -8.76),
    ('300358', 1100, 8.326, 7.89, '12-02', -2.42),
    ('000766', 900, 10.952, 12.12, '12-02', -0.51),
    ('688513', 200, 42.575, 40.14, '12-02', -0.09),
    ('300617', 300, 26.898, 26.56, '12-03', -0.66),
    ('000678', 400, 20.126, 19.25, '12-03', -0.48),
]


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


q = sina([t[0] for t in TRADES])
L = []
L.append('%-6s %-10s %-6s %5s %8s %8s %8s %9s %9s %8s' %
         ('date', 'code', 'name', 'qty', 'cost', 'sell', 'now', 'realized', 'if_held', 'verdict'))
L.append('-' * 100)
tot_real = tot_hold = 0.0
right = wrong = 0
for code, qty, cost, sell, date, breach in TRADES:
    name, prev, last = q.get(code, ('?', 0, 0))
    now = last or prev
    realized = (sell - cost) * qty
    if_held = (now - cost) * qty
    gain_from_stop = realized - if_held       # >0 说明止损避免了亏损
    verdict = '止损正确' if gain_from_stop > 0 else '错杀'
    if gain_from_stop > 0:
        right += 1
    else:
        wrong += 1
    tot_real += realized
    tot_hold += if_held
    L.append('%-6s %-10s %-6s %5d %8.3f %8.2f %8.2f %9.2f %9.2f %8s' %
             (date, code, name[:6], qty, cost, sell, now, realized, if_held, verdict))
L.append('-' * 100)
L.append('合计：已实现 %+.2f   如果没卖 %+.2f   止损避免/错过 %+.2f' %
         (tot_real, tot_hold, tot_real - tot_hold))
L.append('卖出后继续跌（止损正确）: %d 笔   卖出后反弹（错杀）: %d 笔' % (right, wrong))
io.open(r'F:\ai\deepseekharness\国金证券模拟账号\out\stop_review.txt', 'w',
        encoding='utf-8').write('\n'.join(L))
