from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import sqlite3
rng=np.random.default_rng(42)
out=Path(__file__).resolve().parent/'outputs'; out.mkdir(exist_ok=True)
n=1800
stage=rng.choice(['Discovery','Proposal','Negotiation'],n); amount=rng.integers(2000,90000,n); quarter=rng.choice(['Q1','Q2','Q3','Q4'],n); prob=pd.Series(stage).map({'Discovery':.15,'Proposal':.40,'Negotiation':.70}).to_numpy()
df=pd.DataFrame(dict(stage=stage,amount=amount,quarter=quarter,probability=prob)); df['weighted']=df.amount*df.probability; df['won']=rng.binomial(1,prob); df['actual']=df.amount*df.won
summary=df.groupby('quarter')[['amount','weighted','actual']].sum(); summary['coverage']=summary.amount/15000000; summary['forecast_error']=summary.weighted-summary.actual
pd.DataFrame([{'probability_multiplier':m,'forecast':(df.amount*(df.probability*m).clip(upper=1)).sum()} for m in [.8,1,1.2]]).to_csv(out/'scenario.csv',index=False)

assert len(df)==n and not df.isna().any().any()
df.to_csv(out/'synthetic_data.csv',index=False); summary.to_csv(out/'summary.csv')
with sqlite3.connect(':memory:') as con:
 df.to_sql('records',con,index=False); pd.read_sql_query((Path(__file__).parent/'analysis.sql').read_text(),con).to_csv(out/'sql_summary.csv',index=False)
summary.iloc[:,:2].plot.bar(rot=0); plt.title('Revenue operations intelligence'); plt.ylabel('GBP'); plt.tight_layout(); plt.savefig(out/'overview.png',dpi=160); plt.close()
print(summary.to_string())
