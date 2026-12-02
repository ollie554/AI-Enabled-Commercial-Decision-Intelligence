from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import sqlite3
rng=np.random.default_rng(42)
out=Path(__file__).resolve().parent/'outputs'; out.mkdir(exist_ok=True)
n=2400
region=rng.choice(['North','South','Central'],n); units=rng.integers(1,100,n); price=rng.uniform(40,180,n).round(2); cost=(price*rng.uniform(.45,.85,n)).round(2); discount=rng.uniform(0,.30,n).round(3)
df=pd.DataFrame(dict(region=region,units=units,list_price=price,unit_cost=cost,discount=discount)); df['revenue']=df.units*df.list_price*(1-df.discount); df['profit']=df.revenue-df.units*df.unit_cost
summary=df.groupby('region')[['revenue','profit']].sum(); summary['margin_pct']=100*summary.profit/summary.revenue
scenario=pd.DataFrame([{'discount_cap':cap,'profit':(df.units*(df.list_price*(1-df.discount.clip(upper=cap))-df.unit_cost)).sum()} for cap in [.10,.15,.20,.30]])
scenario.to_csv(out/'scenario.csv',index=False)

assert len(df)==n and not df.isna().any().any()
df.to_csv(out/'synthetic_data.csv',index=False); summary.to_csv(out/'summary.csv')
with sqlite3.connect(':memory:') as con:
 df.to_sql('records',con,index=False); pd.read_sql_query((Path(__file__).parent/'analysis.sql').read_text(),con).to_csv(out/'sql_summary.csv',index=False)
summary.iloc[:,:2].plot.bar(rot=0); plt.title('Commercial pricing and profitability'); plt.ylabel('GBP'); plt.tight_layout(); plt.savefig(out/'overview.png',dpi=160); plt.close()
print(summary.to_string())
