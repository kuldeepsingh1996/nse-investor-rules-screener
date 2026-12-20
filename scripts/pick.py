import pandas as pd
S=pd.read_pickle('/tmp/summ.pkl'); df,m=pd.read_pickle('/tmp/base.pkl'); res=pd.read_pickle('/tmp/rules.pkl')
inv=[c[:-4] for c in S.columns if c.endswith('_all')]
S['full']=S[[i+'_all' for i in inv]].sum(1)
S['comp']=sum(S[i+'_p']/[len(res[s][i]) for s in S.sym] for i in inv)
S=S.merge(df,on='sym')
S['which']=S.apply(lambda r:[i for i in inv if r[i+'_all']],axis=1)
cand=S[(S.px>S.d200)&(S.full>=1)].sort_values(['full','comp'],ascending=False)
GRP={'CAMS':'RTA','KFINTECH':'RTA','CDSL':'DEP','BSE':'EXCH','MCX':'EXCH'}
picks=[];cnt={};ind=set()
for _,r in cand.iterrows():
    if cnt.get(r.sector,0)>=2 or GRP.get(r.sym,r.sym) in ind: continue
    ind.add(GRP.get(r.sym,r.sym))
    picks.append(r); cnt[r.sector]=cnt.get(r.sector,0)+1
    if len(picks)==10: break
P=pd.DataFrame(picks)
pd.to_pickle((S,P,inv),'/tmp/final.pkl')
pd.set_option('display.width',250)
print(P[['sym','name','sector','industry','full','comp','which','px','d50','d200','bh20','bl20','h52','rs','pe','mcap']].to_string())
