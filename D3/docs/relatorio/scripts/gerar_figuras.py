import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.dates as mdates
import pickle
class _U(pickle.Unpickler):
    def find_class(self,m,n):
        try: return super().find_class(m,n)
        except Exception: return type(n,(),{'__setstate__':lambda s,x:None})
def load(p): return _U(open(p,'rb')).load()
st=load(__import__('pathlib').Path(__file__).resolve().parent/'estado_d3.pkl')
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":8,"axes.spines.top":False,"axes.spines.right":False})
PHY,ML,HYB,GRY="#1F5FA6","#C0621B","#0F8A78","#9AA5B1"
O=str(__import__('pathlib').Path(__file__).resolve().parents[1]/'figuras')+'/'
prods=["15/9-F-1 C","15/9-F-11","15/9-F-12","15/9-F-14","15/9-F-15 D"]; short=[p.replace("15/9-","") for p in prods]
# 1 injection and liquid rate
inj=st["inj_mat"]; pm=st["prod_mat"]
fig,(a1,a2)=plt.subplots(2,1,figsize=(7.2,3.8),sharex=True)
for c,col in zip(inj.columns,[PHY,"#6BAED6"]): a1.plot(inj.index,inj[c],lw=0.6,color=col,label=str(c).replace("15/9-",""))
a1.set_ylabel("Injected water (m³/d)"); a1.legend(fontsize=6.5,frameon=False,ncol=2)
cols=["#C0621B","#7A3E9D","#0F8A78","#1F5FA6","#8C8C8C"]
for p,col in zip(prods,cols):
    if p in pm.columns: a2.plot(pm.index,pm[p],lw=0.6,color=col,label=p.replace("15/9-",""))
a2.set_ylabel("Liquid rate (m³/d)"); a2.legend(fontsize=6.5,frameon=False,ncol=5)
a2.xaxis.set_major_locator(mdates.YearLocator()); a2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
fig.tight_layout(); fig.savefig(O+"d3_series.png",dpi=300); plt.close()
print(list(pm.columns), list(inj.columns))
# 2 correlation and CRM gains
mc=st["mapa_corr"].loc[prods]; g=st["matriz_ganhos_crm"][prods]
fig,ax=plt.subplots(1,2,figsize=(7.2,2.6))
im=ax[0].imshow(mc.T.values,cmap="Blues",vmin=0,vmax=0.65,aspect="auto")
for i in range(2):
    for j in range(5): ax[0].text(j,i,f"{mc.T.values[i,j]:.2f}",ha="center",va="center",fontsize=7,color="white" if mc.T.values[i,j]>0.4 else "black")
ax[0].set_xticks(range(5),short); ax[0].set_yticks(range(2),["F-4","F-5"]); ax[0].set_title("(a) Best lagged Pearson correlation",fontsize=8,loc="left")
fig.colorbar(im,ax=ax[0],fraction=0.04)
im=ax[1].imshow(g.values,cmap="Oranges",vmin=0,vmax=0.4,aspect="auto")
for i in range(2):
    for j in range(5): ax[1].text(j,i,f"{g.values[i,j]:.3f}",ha="center",va="center",fontsize=7,color="white" if g.values[i,j]>0.25 else "black")
ax[1].set_xticks(range(5),short); ax[1].set_yticks(range(2),["F-4","F-5"]); ax[1].set_title("(b) CRM gain $\\lambda_{ij}$",fontsize=8,loc="left")
fig.colorbar(im,ax=ax[1],fraction=0.04)
for a in ax: a.set_xlabel("Producer"); a.spines[:].set_visible(False)
ax[0].set_ylabel("Injector")
fig.tight_layout(); fig.savefig(O+"d3_corr_crm.png",dpi=300); plt.close()
print(mc.round(2).to_string()); print(g.round(3).to_string())
# 3 agreement and coverage (reported values of the notebook run)
fig,ax=plt.subplots(1,2,figsize=(7.2,2.4))
agree={"Ridge":[0,0,1,1,1],"Gradient boosting":[1,0,1,0,None]}
for k,(lab,v) in enumerate(agree.items()):
    for j,x in enumerate(v):
        if x is None: ax[0].text(j,k,"n/a",ha="center",va="center",fontsize=7,color=GRY); continue
        ax[0].scatter(j,k,s=140,marker="o" if x else "X",color=HYB if x else "#B22222")
ax[0].set_xticks(range(5),short); ax[0].set_yticks([0,1],list(agree)); ax[0].set_ylim(-0.6,1.6); ax[0].set_xlim(-0.6,4.6)
ax[0].set_title("(a) Dominant injector: permutation = CRM",fontsize=8,loc="left")
cov=[76,3,21,54,17]
ax[1].bar(short,cov,color=ML); ax[1].axhline(80,color=PHY,ls="--",lw=1); ax[1].text(4.4,82,"nominal 80%",ha="right",fontsize=6.5,color=PHY)
for j,c in enumerate(cov): ax[1].text(j,c+2,f"{c}%",ha="center",fontsize=7)
ax[1].set_ylim(0,100); ax[1].set_ylabel("Coverage of P10–P90 (%)"); ax[1].set_title("(b) Interval coverage on the test period",fontsize=8,loc="left")
fig.tight_layout(); fig.savefig(O+"d3_agreement_coverage.png",dpi=300); plt.close()
# lag curves
cv=st["curvas"]
fig,ax=plt.subplots(1,2,figsize=(7.2,2.5),sharey=True)
for k,inj in enumerate(["15/9-F-4","15/9-F-5"]):
    for p,c in zip(prods,cols):
        g2=cv[(cv.injetor==inj)&(cv.produtor==p)]
        if len(g2): ax[k].plot(g2.lag_dias,g2.correlacao_pearson,color=c,lw=1,label=p.replace("15/9-",""))
    ax[k].set_title(f"Injector {inj.replace('15/9-','')}",fontsize=8); ax[k].set_xlabel("Lag (days)"); ax[k].axhline(0,color="#999",lw=0.6)
ax[0].set_ylabel("Pearson correlation"); ax[1].legend(fontsize=6.5,frameon=False)
fig.tight_layout(); fig.savefig(O+"d3_lag_curves.png",dpi=300); plt.close()
# oil, last 90 days
pv=st["E7_previsoes_df"]
fig,ax=plt.subplots(1,2,figsize=(7.2,2.6))
for k,p in enumerate(["15/9-F-12","15/9-F-14"]):
    g2=pv[(pv.alvo=="Óleo")&(pv.produtor==p)]; obs=g2[g2.modelo=="Ridge"]
    ax[k].plot(obs.data,obs.observado,"o",ms=2,color="black",label="Observed")
    for m,c,lab in [("Ridge","#1F5FA6","Ridge"),("Gradient Boosting","#C0621B","Gradient boosting"),("Híbrido Ridge-Gradient Boosting","#0F8A78","Weighted hybrid")]:
        gg=g2[g2.modelo==m]; ax[k].plot(gg.data,gg.previsto,"-",lw=1,color=c,label=lab)
    ax[k].set_title(p.replace("15/9-",""),fontsize=8); ax[k].xaxis.set_major_locator(mdates.MonthLocator()); ax[k].xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
ax[0].set_ylabel("Oil rate (m³/d)"); ax[0].legend(fontsize=6.5,frameon=False)
fig.tight_layout(); fig.savefig(O+"d3_oil_90d.png",dpi=300); plt.close()
# RMSE random versus temporal (values of the original Databricks run, README of D3)
labs=["Training mean","Ridge","Gradient boosting"]; rnd=[833.3,723.9,454.4]; tmp=[1175.5,1021.8,1111.3]
x=np.arange(3); w=0.36
fig,a=plt.subplots(figsize=(3.8,2.5))
b1=a.bar(x-w/2,rnd,w,color="#C9CED6",label="Random split"); b2=a.bar(x+w/2,tmp,w,color="#C0621B",label="Temporal split (final 30%)")
for b in list(b1)+list(b2): a.text(b.get_x()+b.get_width()/2,b.get_height()+15,f"{b.get_height():.0f}",ha="center",fontsize=6.5)
a.set_xticks(x,labs); a.set_ylabel("Mean RMSE of liquid rate (m³/d)"); a.legend(fontsize=6.5,frameon=False,loc="upper left")
fig.tight_layout(); fig.savefig(O+"d3_rmse_split.png",dpi=300); plt.close()
print("figuras do D3 gravadas em", O)
