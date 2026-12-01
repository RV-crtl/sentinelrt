#!/usr/bin/env python3
"""Generate a paired, seeded holdout plan. Numeric format: id h b defect then 8 triples."""
import argparse, random, pathlib

def generate(seed=60217, pairs=24):
    if not 2 <= pairs <= 80: raise ValueError('pairs must be 2..80')
    rng=random.Random(seed); cases=[]
    for i in range(pairs):
        steps=[[0,0,1] for _ in range(8)]
        # Matched clean and deliberately defective application controls, plus held-out mixtures.
        defect=int(i==1)
        if i>=2:
            for j in rng.sample(range(3,7),rng.choice([1,2,3])):
                role=rng.randrange(2); steps[j][role]=rng.randint(1,5)
            for j in range(3,8):steps[j][2]=int(rng.random()<0.75)
        cases.append((defect,steps))
    order=[(i,b) for i in range(pairs) for b in (1,2)];rng.shuffle(order)
    rows=[]; mapping=[]
    for n,(i,b) in enumerate(order):
        defect,steps=cases[i];rows.append([n,3,b,defect]+[x for t in steps for x in t]);mapping.append({'run':n,'pair':i,'budget':b,'defect':defect})
    return rows,mapping

def main():
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=60217);p.add_argument('--pairs',type=int,default=24);p.add_argument('--out',type=pathlib.Path,default=pathlib.Path('configs/scenarios.srt6'));a=p.parse_args();rows,mapping=generate(a.seed,a.pairs);a.out.write_text(''.join(' '.join(map(str,r))+'\n' for r in rows));import json;a.out.with_suffix('.json').write_text(json.dumps(dict(seed=a.seed,pairs=a.pairs,mapping=mapping),indent=2)+'\n')
if __name__=='__main__':main()
