from pathlib import Path
import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.ensemble import IsolationForest
from sklearn.metrics import precision_score, recall_score, average_precision_score
from sklearn.model_selection import train_test_split
ROOT=Path(__file__).resolve().parent

def save(p, tables, headline, narrative):
    out=p/'outputs'; fig, axes=plt.subplots(1,len(tables),figsize=(5*len(tables),4.5),squeeze=False)
    for ax,(name,t) in zip(axes[0],tables.items()):
        t.to_csv(out/(name+'.csv')); t.plot(ax=ax,kind='bar',rot=25,title=name.replace('_',' ').title(),color=['#176b87','#e49b45','#607d8b','#82b5a5'][:len(t.columns)]); ax.grid(axis='y',alpha=.2); ax.set_axisbelow(True); ax.legend(fontsize=8)
    fig.suptitle(headline,fontsize=16); fig.tight_layout(); fig.savefig(out/'dashboard.png',dpi=150); plt.close(fig)
    html='<!doctype html><meta charset="utf-8"><title>'+headline+'</title><style>body{font:16px system-ui;max-width:1100px;margin:40px auto;padding:20px;color:#17334a}img{width:100%}table{border-collapse:collapse;width:100%;margin:20px 0}td,th{padding:9px;border-bottom:1px solid #ddd;text-align:right}h2{margin-top:35px}</style><h1>'+headline+'</h1><p>Synthetic demonstration | GBP | Not actual company data</p><p>'+narrative+'</p><img src="dashboard.png" alt="Analytical dashboard">'
    for name,t in tables.items(): html+='<h2>'+name.replace('_',' ').title()+'</h2>'+t.round(3).to_html()
    (out/'dashboard.html').write_text(html)
    (p/'FINDINGS.md').write_text('# '+headline+'\n\n'+narrative+'\n\n![Dashboard](outputs/dashboard.png)\n\n'+ '\n\n'.join('### '+n.replace('_',' ').title()+'\n\n'+t.round(3).to_markdown() for n,t in tables.items()))

p=ROOT/'commercial-pricing-analytics'; d=pd.read_csv(p/'outputs/synthetic_data.csv'); assert np.allclose(d.profit,d.revenue-d.units*d.unit_cost)
base=d.profit.sum(); rows=[]
for cap in [.10,.15,.20,.25,.30]:
 for elasticity in [0,1,2,4]:
    old=d.list_price*(1-d.discount); new=d.list_price*(1-d.discount.clip(upper=cap)); q=d.units*(new/old)**(-elasticity); profit=(q*(new-d.unit_cost)).sum(); rows.append((cap,elasticity,profit,profit-base))
s=pd.DataFrame(rows,columns=['cap','elasticity','profit','delta']); s.to_csv(p/'outputs/elasticity_scenarios.csv',index=False)
t=s.pivot(index='cap',columns='elasticity',values='delta')/1000; t.columns=['Elasticity '+str(x) for x in t.columns]; g=d.groupby('region')[['revenue','profit']].sum()/1000
loss=d.loc[d.profit<0,'profit'].sum(); best=s.groupby('cap').delta.min().idxmax(); save(p,{'regional_gbp_thousands':g,'profit_change_gbp_thousands':t},'Pricing and profitability',f'Baseline gross profit £{base:,.0f}; loss-making lines contribute £{loss:,.0f}. Under the four assumed demand elasticities, the cap with the best worst-case profit change is {best:.0%}. This is a sensitivity exercise, not an estimated causal demand model. Pilot any tighter cap with matched customer groups; monitor volume, retention and gross profit before rollout.')

p=ROOT/'revenue-operations-intelligence'; d=pd.read_csv(p/'outputs/synthetic_data.csv'); assert np.allclose(d.actual,d.amount*d.won)
# independent holdout split; empirical stage probabilities fitted only on training
train,test=train_test_split(d,test_size=.35,random_state=17,stratify=d.stage); test=test.copy(); test['calibrated_probability']=test.stage.map(train.groupby('stage').won.mean()); test['calibrated']=test.amount*test.calibrated_probability
q=test.groupby('quarter')[['actual','weighted','calibrated']].sum(); errors=(q[['weighted','calibrated']].subtract(q.actual,axis=0)).abs().sum()/q.actual.sum(); brier={k:float(((test[k]-test.won)**2).mean()) for k in ['probability','calibrated_probability']}; pd.DataFrame({'weighted_absolute_error':errors}).to_csv(p/'outputs/forecast_validation.csv'); pd.Series(brier).to_csv(p/'outputs/brier_scores.csv'); stage=test.groupby('stage')[['won','probability','calibrated_probability']].mean(); save(p,{'holdout_revenue_gbp_thousands':q/1000,'stage_conversion':stage},'Revenue operations intelligence',f'Holdout weighted absolute revenue error: baseline {errors.weighted:.1%}, calibrated {errors.calibrated:.1%}. Brier scores: baseline {brier["probability"]:.3f}, calibrated {brier["calibrated_probability"]:.3f} (lower is better). Use the better validated baseline, review stage conversion and monitor forecast bias. Random holdout is appropriate only for these undated synthetic records; production validation must be chronological with snapshot data.')

p=ROOT/'contract-analytics-decision-support'; d=pd.read_csv(p/'outputs/synthetic_data.csv'); assert np.allclose(d.variance,(d.billed-d.expected)*d.units)
train,test=train_test_split(d,test_size=.4,random_state=17,stratify=d.injected_issue); test=test.copy(); features=['expected','billed','units','variance','exposure']; model=IsolationForest(n_estimators=150,random_state=17,contamination='auto').fit(train[features]); test['ai_score']=-model.score_samples(test[features]); y=test.injected_issue; rows=[]
for budget in [25,50,100,150]:
 for method,col in [('Rules','exposure'),('Isolation forest','ai_score')]:
    pred=test.index.isin(test.nlargest(budget,col).index); rows.append((budget,method,precision_score(y,pred),recall_score(y,pred),test.loc[pred,'exposure'].sum()))
r=pd.DataFrame(rows,columns=['budget','method','precision','recall','exposure_reviewed']); r.to_csv(p/'outputs/holdout_comparison.csv',index=False); test.sort_values('ai_score',ascending=False).head(50).drop(columns='injected_issue').to_csv(p/'outputs/ai_review_queue.csv',index=False); ap={c:average_precision_score(y,test[c]) for c in ['exposure','ai_score']}; save(p,{'recall_by_review_budget':r.pivot(index='budget',columns='method',values='recall'),'precision_by_review_budget':r.pivot(index='budget',columns='method',values='precision')},'Contract analytics and AI decision support',f'Holdout average precision: rules {ap["exposure"]:.3f}; isolation forest {ap["ai_score"]:.3f}. Prefer the simpler exposure rule unless AI demonstrates incremental value. Route exceptions to a human reviewer; never issue credits automatically. Synthetic labels are generated from billing differences, making rules unusually strong; real data requires contract-effective dates, tolerances and independently adjudicated labels.')
