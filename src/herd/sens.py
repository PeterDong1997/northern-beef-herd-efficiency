from dataclasses import replace
from herd.model import run, SCENARIOS, BASE, ACHIEVABLE
from herd import emissions as em
import pandas as pd

def delta(**kw):
    bc = replace(BASE, **kw); sc = replace(BASE, cull_empty=SCENARIOS[3].cull_empty, **ACHIEVABLE, **kw)
    b = run(bc); s = run(sc)
    i_b = em.intensity(em.inventory(bc, res=b)); i_s = em.intensity(em.inventory(sc, res=s))   # all sources, AR5
    return s["gross_margin"]-b["gross_margin"], (i_s/i_b-1)*100, b["gm_per_ae"]
base_dgm, base_di, base_gm = delta()
tests = {
 "Steer price 3.20 / 4.80": [dict(p_steer=3.2), dict(p_steer=4.8)],
 "Cull cow ratio 0.50 / 0.70": [dict(cull_ratio=0.5), dict(cull_ratio=0.7)],
 "Direct cost $/hd 45 / 120": [dict(cost_per_head=45), dict(cost_per_head=120)],
 "Youngstock mortality 1% / 6%": [dict(mort_youngstock=0.01), dict(mort_youngstock=0.06)],
 "Cull age 9 / 12": [dict(cull_age=9), dict(cull_age=12)],
 "Steer sale weight 300 / 360": [dict(w_steer=300), dict(w_steer=360)],
 "Bull ratio 0.03 / 0.04": [dict(bull_ratio=0.03), dict(bull_ratio=0.04)],
}
rows=[]
for k,(lo,hi) in tests.items():
    l=delta(**lo); h=delta(**hi)
    rows.append([k, round(l[0]/1e6,2), round(h[0]/1e6,2), round(l[1],1), round(h[1],1), round(l[2]), round(h[2])])
print("Base: dGM $M", round(base_dgm/1e6,2), " d-intensity %", round(base_di,1), " base GM/AE", round(base_gm))
print(pd.DataFrame(rows, columns=["test","dGM_lo $M","dGM_hi $M","dInt_lo %","dInt_hi %","GM/AE lo","GM/AE hi"]).to_string(index=False))
# NF fix check
nf = SCENARIOS[4]
for ce in (BASE.cull_empty, nf.cull_empty):
    try:
        r = run(replace(nf, cull_empty=ce)); print("NF cull_empty", ce, "self_replacing:", r["self_replacing"])
    except ValueError as err:
        print("NF cull_empty", ce, "rejected:", err)
