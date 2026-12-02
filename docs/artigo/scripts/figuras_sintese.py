# Figuras de síntese do artigo (4 e 10). As figuras 9, 11 e 12 vêm de D2/docs/relatorio/scripts e D3/docs/relatorio/scripts; as do D1, de D1/docs/relatorio/gerar_figuras.py.
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":8,"axes.spines.top":False,"axes.spines.right":False})
PHY,ML,HYB,GRY="#1F5FA6","#C0621B","#0F8A78","#9AA5B1"
# Main block figure
fig,ax=plt.subplots(1,3,figsize=(7.2,3.0))
a=ax[0]; x=np.arange(2); w=0.26
for i,(lab,c,v) in enumerate([("Bourgoyne-Young",PHY,[10.44,8.39]),("Random forest (tuned)",ML,[11.32,9.70]),("Hybrid (B-Y + Ridge)",HYB,[10.25,8.50])]):
    b=a.bar(x+(i-1)*w,v,w,color=c,label=lab); a.bar_label(b,fmt="%.2f",fontsize=6)
a.set_xticks(x,["Common test","2013-2014\ncampaign"]); a.set_ylabel("MAE (m/h)"); a.set_title("(a) D1 rate of penetration",fontsize=8); a.legend(fontsize=6,frameon=False,loc="upper center",bbox_to_anchor=(0.5,-0.22),ncol=1)
a=ax[1]
labs=["Arps\nhyp.","Ridge","XGB","LSTM","TCN","Hybrid\nadd."]; vals=[94.61,73.71,61.88,85.26,94.58,72.27]; cols=[PHY,ML,ML,ML,ML,HYB]
b=a.bar(range(6),vals,color=cols); a.bar_label(b,fmt="%.1f",fontsize=6); a.set_xticks(range(6),labs,fontsize=6); a.set_ylabel("RMSE (m³/d)"); a.set_title("(b) D2 oil rate, F-1 C, one step",fontsize=8)
a=ax[2]
labs=["Train\nmean","Ridge","Gradient\nboosting"]; r=[833.3,723.9,454.4]; t=[1175.5,1021.8,1111.3]; x=np.arange(3)
b1=a.bar(x-0.18,r,0.36,color=GRY,label="Random split"); b2=a.bar(x+0.18,t,0.36,color=[GRY,ML,ML],edgecolor="k",linewidth=0.3,label="Temporal split")
for bb in (b1,b2): a.bar_label(bb,fmt="%.0f",fontsize=6)
b2[0].set_color("#5B6770")
a.set_xticks(x,labs,fontsize=6); a.set_ylabel("RMSE (m³/d)"); a.set_title("(c) D3 liquid rate, producers",fontsize=8); a.legend(fontsize=6,frameon=False,loc="upper center",bbox_to_anchor=(0.5,-0.22),ncol=2)
fig.tight_layout(); fig.savefig("../figs/fig04_main_comparison.png",dpi=300)
# D2 horizons
h=[1,7,15,30,45,60]
fig,a=plt.subplots(figsize=(3.5,2.5))
for lab,c,ls,v in [("Arps hyperbolic",PHY,"-",[68.82,84.05,99.27,98.68,98.80,102.44]),("XGBoost",ML,"-",[47.43,77.35,89.35,88.13,90.43,99.41]),("LSTM","#7A3E9D","--",[46.70,114.14,125.47,117.09,115.06,116.83]),("TCN","#8C8C8C",":",[70.97,155.19,151.68,136.22,140.94,112.76]),("Hybrid (Arps + residual), optimized",HYB,"-.",[40.81,81.51,110.42,124.73,139.68,147.46])]:
    a.plot(h,v,marker="o",ms=3,color=c,ls=ls,label=lab)
a.set_xlabel("Forecast horizon (days)"); a.set_ylabel("RMSE (m³/d)"); a.set_xticks(h); a.legend(fontsize=6,frameon=False); fig.tight_layout(); fig.savefig("../figs/fig10_d2_horizon.png",dpi=300)
print("ok")
