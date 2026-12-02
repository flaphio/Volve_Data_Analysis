import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.dates as mdates
import pickle
class _U(pickle.Unpickler):
    def find_class(self,m,n):
        try: return super().find_class(m,n)
        except Exception: return type(n,(),{'__setstate__':lambda s,x:None})
def load(p): return _U(open(p,'rb')).load()
st=load(__import__('pathlib').Path(__file__).resolve().parent/'estado_d2.pkl')
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":8,"axes.spines.top":False,"axes.spines.right":False})
PHY,ML,HYB,GRY,DL="#1F5FA6","#C0621B","#0F8A78","#9AA5B1","#7A3E9D"
O=str(__import__('pathlib').Path(__file__).resolve().parents[1]/'figuras')+'/'
df_ml,tr,te=st["df_ml"],st["train_data"],st["test_data"]
def hyp(t,qi,D,b): return qi/np.power(1+b*D*t,1/b)
def ex(t,qi,D): return qi*np.exp(-D*t)
# 1 history and split
fig,a=plt.subplots(figsize=(7.2,2.6))
a.plot(tr.DATEPRD,tr.BORE_OIL_VOL,".",ms=2.5,color="#555555",label="Training (first 80%)")
a.plot(te.DATEPRD,te.BORE_OIL_VOL,".",ms=2.5,color="#000000",label="Test (last 20%)")
alld=pd.concat([tr,te])
a.plot(alld.DATEPRD,hyp(alld.DIAS_PRODUCAO.values,*st["popt_hyp"]),"-",color=PHY,lw=1.4,label="Arps hyperbolic (fitted on training)")
a.plot(alld.DATEPRD,ex(alld.DIAS_PRODUCAO.values,*st["popt_exp"]),"--",color=PHY,lw=1,label="Arps exponential")
a.axvline(te.DATEPRD.min(),color=GRY,ls=":",lw=1)
a.set_ylabel("Oil rate (m³/d)"); a.legend(fontsize=6.5,frameon=False,ncol=2); a.xaxis.set_major_locator(mdates.MonthLocator(interval=3)); a.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
fig.tight_layout(); fig.savefig(O+"d2_history_split.png",dpi=300); plt.close()
# 2 test forecasts + residuals
teh=st["te_h"]; y=st["y_real_te"]
fig,(a1,a2)=plt.subplots(2,1,figsize=(7.2,4.2),sharex=True,gridspec_kw={"height_ratios":[1.3,1]})
a1.plot(teh.DATEPRD,y,"o",ms=2.5,color="black",label="Observed")
a1.plot(teh.DATEPRD,teh.ARPS_HYP,"--",color=PHY,lw=1.4,label="Arps hyperbolic")
a1.plot(teh.DATEPRD,st["pred_xgb"],"-",color=ML,lw=1.1,label="XGBoost")
a1.plot(teh.DATEPRD,st["pred_h1_opt"],"-",color=HYB,lw=1.4,label="Tuned additive hybrid")
a1.set_ylabel("Oil rate (m³/d)"); a1.legend(fontsize=6.5,frameon=False,ncol=4,loc="upper center",bbox_to_anchor=(0.5,1.15))
a2.axhline(0,color="black",lw=0.8)
a2.plot(teh.DATEPRD,st["res_arps"],"--",color=PHY,lw=1,label=f"Arps residual (mean {st['res_arps'].mean():.1f} m³/d)")
a2.plot(teh.DATEPRD,st["res_hib_opt"],"-",color=HYB,lw=1.2,label=f"Hybrid residual (mean {st['res_hib_opt'].mean():.1f} m³/d)")
a2.set_ylabel("Observed − predicted (m³/d)"); a2.legend(fontsize=6.5,frameon=False); a2.xaxis.set_major_locator(mdates.MonthLocator()); a2.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
fig.tight_layout(); fig.savefig(O+"d2_test_forecast.png",dpi=300); plt.close()
# 3 horizons
h=[1,7,15,30,45,60]; w=st["df_wf_final"]; hz=st["df_horizonte"]
fig,a=plt.subplots(figsize=(3.6,2.6))
for lab,c,ls,v in [("Arps hyperbolic",PHY,"-",w.iloc[:,1]),("XGBoost",ML,"-",w.iloc[:,2]),("LSTM",DL,"--",w.iloc[:,4]),("TCN","#8C8C8C",":",hz.iloc[:,4]),("Tuned hybrid",HYB,"-.",w.iloc[:,3])]:
    a.plot(h,np.asarray(v,float),marker="o",ms=3,color=c,ls=ls,label=lab)
a.set_xlabel("Forecast horizon (days)"); a.set_ylabel("RMSE (m³/d)"); a.set_xticks(h); a.legend(fontsize=6,frameon=False); fig.tight_layout(); fig.savefig(O+"d2_horizon.png",dpi=300); plt.close()
print(w.columns.tolist(), hz.columns.tolist())
# 4 SHAP
names={"DIAS_PRODUCAO":"Days on production","OIL_LAG_1":"Oil rate, lag 1 d","OIL_LAG_7":"Oil rate, lag 7 d","OIL_LAG_30":"Oil rate, lag 30 d","OIL_ROLLING_MEAN_7":"Oil rate, 7 d mean","OIL_ROLLING_STD_7":"Oil rate, 7 d std","ON_STREAM_HRS_LAG_1":"On-stream hours, lag 1","AVG_DOWNHOLE_PRESSURE_LAG_1":"Downhole pressure, lag 1","AVG_DOWNHOLE_TEMPERATURE_LAG_1":"Downhole temperature, lag 1","AVG_WHP_P_LAG_1":"Wellhead pressure, lag 1","AVG_CHOKE_SIZE_P_LAG_1":"Choke size, lag 1"}
sv=np.abs(st["shap_values"]).mean(0); f=st["features_ml"]; o=np.argsort(sv)
fig,a=plt.subplots(figsize=(3.6,2.6)); a.barh([names[f[i]] for i in o],sv[o],color=ML)
a.set_xlabel("Mean |SHAP| (m³/d)"); fig.tight_layout(); fig.savefig(O+"d2_shap.png",dpi=300); plt.close()
# 5 P10-P90
yt=st["y_test"].values; q10,q50,q90=st["q10"],st["q50"],st["q90"]; cov=((yt>=q10)&(yt<=q90)).mean()*100
fig,a=plt.subplots(figsize=(7.2,2.4))
a.fill_between(te.DATEPRD,q10,q90,color=ML,alpha=0.2,label=f"P10–P90 (coverage {cov:.1f}%)")
a.plot(te.DATEPRD,q50,"-",color=ML,lw=1.2,label="P50"); a.plot(te.DATEPRD,yt,"o",ms=2.5,color="black",label="Observed")
a.set_ylabel("Oil rate (m³/d)"); a.legend(fontsize=6.5,frameon=False,ncol=3); a.xaxis.set_major_locator(mdates.MonthLocator()); a.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
fig.tight_layout(); fig.savefig(O+"d2_intervals.png",dpi=300); plt.close()
# 6 DTW
fig,ax=plt.subplots(1,2,figsize=(7.2,2.5),sharey=True)
cols=["#1F5FA6","#C0621B","#0F8A78"]
for k in (0,1):
    j=0
    for i,s in enumerate(st["X_ts_norm"]):
        if st["labels_dtw"][i]!=k: continue
        sc=s[~np.isnan(s)]; t=np.linspace(0,100,len(sc))
        ax[k].plot(t,sc,lw=0.9,color=cols[j%3],label=st["nomes_pocos"][i].replace("NO 15/9-","")); j+=1
    ax[k].set_title(f"DTW cluster {k}"); ax[k].set_xlabel("Normalized producing life (%)"); ax[k].legend(fontsize=6.5,frameon=False)
ax[0].set_ylabel("Normalized oil rate")
fig.tight_layout(); fig.savefig(O+"d2_dtw.png",dpi=300); plt.close()
print("ok cov",cov)
