import json, time, play_model as P
names = ['Striped hyena', 'Striped hyena (yearling)', 'Striped hyena (yearling)']
out = []
for k in (1, 2, 4, 8, 16):
    t = time.time(); r = P.play(names, k, 120, 'sweep'); out.append((k, r)); print(k, r, round(time.time() - t), flush=True)
    if r['win'] >= 0.8: break
json.dump(['Hyena pack: adult + 2 yearlings', names, out], open('pack_sweep.json', 'w'))
