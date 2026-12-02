from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import sqlite3
rng=np.random.default_rng(42)
out=Path(__file__).resolve().parent/'outputs'; out.mkdir(exist_ok=True)
n=2200
expected=rng.uniform(20,200,n).round(2); units=rng.integers(1,80,n); issue=rng.random(n)<.12; billed=(expected+np.where(issue,rng.choice([-1,1],n)*rng.uniform(2,25,n),0)).round(2)
df=pd.DataFrame(dict(segment=rng.choice(['A','B','C'],n),expected=expected,billed=billed,units=units,injected_issue=issue.astype(int))); df['variance']=(df.billed-df.expected)*df.units; df['exposure']=df.variance.abs(); df['flag']=(df.exposure>=50).astype(int)
summary=df.groupby('segment')[['variance','exposure','flag']].sum(); df.sort_values('exposure',ascending=False).head(50).to_csv(out/'review_queue.csv',index=False)
rows=[]
for t in [10,50,100,250]:
 p=df.exposure>=t; y=df.injected_issue==1; tp=(p&y).sum(); rows.append(dict(threshold=t,precision=tp/max(p.sum(),1),recall=tp/y.sum(),review_count=p.sum()))
pd.DataFrame(rows).to_csv(out/'scenario.csv',index=False)

assert len(df)==n and not df.isna().any().any()
df.to_csv(out/'synthetic_data.csv',index=False); summary.to_csv(out/'summary.csv')
with sqlite3.connect(':memory:') as con:
 df.to_sql('records',con,index=False); pd.read_sql_query((Path(__file__).parent/'analysis.sql').read_text(),con).to_csv(out/'sql_summary.csv',index=False)
summary.iloc[:,:2].plot.bar(rot=0); plt.title('Contract analytics and decision support'); plt.ylabel('GBP'); plt.tight_layout(); plt.savefig(out/'overview.png',dpi=160); plt.close()
print(summary.to_string())
