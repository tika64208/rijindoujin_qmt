# -*- coding: utf-8 -*-
"""12-03 当日盈亏拆解：老仓涨跌 + 今日卖出 + 今日买入。"""
import io
import urllib.request

OLD = [  # 昨天就持有的（今日未卖）
    ('600468', 1900), ('603051', 300), ('603232', 600), ('603375', 200),
    ('603960', 400), ('605099', 300), ('688151', 600), ('688343', 200),
    ('688489', 200), ('688636', 500), ('000062', 500), ('000555', 1000),
    ('000859', 1200), ('002011', 800), ('002077', 700), ('002119', 400),
    ('002298', 1300), ('002403', 1000), ('002657', 700), ('002734', 1000),
    ('002885', 400), ('300053', 900), ('300520', 400), ('300531', 600),
    ('300984', 200), ('301046', 300), ('301575', 200), ('300209', 100),
]
SOLD = [('300617', 300, 26.56), ('000678', 400, 19.25)]      # 卖出价
NEW = [('000526', 300, 28.931), ('001382', 600, 14.466), ('301076', 400, 19.913),
       ('301256', 800, 11.009), ('688151', 600, 15.211), ('301090', 1600, 5.990),
       ('605099', 300, 26.160), ('688489', 200, 35.874), ('300836', 200, 37.624),
       ('002643', 800, 11.680)]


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


codes = [c for c, _ in OLD] + [c for c, _, _ in SOLD] + [c for c, _, _ in NEW]
q = sina(codes)
L = []
old_pnl = 0.0
for c, n in OLD:
    name, prev, last = q.get(c, ('?', 0, 0))
    d = (last - prev) * n
    old_pnl += d
sold_pnl = 0.0
for c, n, px in SOLD:
    name, prev, last = q.get(c, ('?', 0, 0))
    sold_pnl += (px - prev) * n
new_pnl = 0.0
for c, n, cost in NEW:
    name, prev, last = q.get(c, ('?', 0, 0))
    new_pnl += (last - cost) * n
L.append('老仓（%d 只）今日涨跌: %+.2f' % (len(OLD), old_pnl))
L.append('今日卖出（相对昨收）: %+.2f' % sold_pnl)
L.append('今日买入 10 只浮动:   %+.2f' % new_pnl)
L.append('=' * 30)
L.append('今日合计: %+.2f' % (old_pnl + sold_pnl + new_pnl))
io.open(r'F:\ai\deepseekharness\国金证券模拟账号\out\pnl_1203_day.txt', 'w',
        encoding='utf-8').write('\n'.join(L))
