import json, sand_final
import sand_tune2 as T, roster_final as F
n = 'Cheetah'; F.R[n]['tier'] = 'Boss'; c = (0, 1, 0, 0); v = T.variant(n, *c)
m = T.run(n, v, 1500, T.seed(n, 'confirm2'))
o = dict(v, p=round(m['win_a'], 3), surprise=round(m.get('surprise_rate', 0), 2), death=round(m['a_death_any'], 2), stall=round(m['timeout'], 3))
o['head'] = round(T.run(n, v, 800, T.seed(n, 'head2'), amb=False)['win_a'], 3)
o['solo'] = round(T.run(n, v, 600, T.seed(n, 'solo2'), amb=False, kp=1)['win_a'], 3)
o['firm'] = round(T.run(n, v, 800, T.seed(n, 'firm2'), sand=False)['win_a'], 3)
print(o); json.dump(o, open('cheetah_confirm.json', 'w'))
