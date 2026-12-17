import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":13,"savefig.bbox":"tight","axes.spines.top":False,"axes.spines.right":False})
PHY,ML,HYB="#1F5FA6","#C0621B","#0F8A78"
h=[1,7,15,30,45,60]
fig,a=plt.subplots(figsize=(8,5.6))
for lab,c,ls,v in [("Arps hyperbolic",PHY,"-",[68.82,84.05,99.27,98.68,98.80,102.44]),
                   ("XGBoost",ML,"-",[47.43,77.35,89.35,88.13,90.43,99.41]),
                   ("LSTM","#7A3E9D","--",[46.70,114.14,125.47,117.09,115.06,116.83]),
                   ("TCN","#8C8C8C",":",[70.97,155.19,151.68,136.22,140.94,112.76]),
                   ("Hybrid, additive",HYB,"-.",[48.15,85.10,96.02,96.11,96.41,102.54]),
                   ("Hybrid, balanced and damped","#5FB3A6","--",[54.92,88.33,101.13,100.20,99.75,104.82])]:
    a.plot(h,v,marker="o",ms=7,lw=2.4,color=c,ls=ls,label=lab)
a.set_xlabel("Forecast horizon (steps)"); a.set_ylabel("RMSE (m³/d)"); a.set_xticks(h); a.grid(axis="y",color="#E3E3E3"); a.legend(fontsize=11,frameon=False,ncol=2,loc="upper center",bbox_to_anchor=(0.5,-0.14))
fig.savefig("/home/claude/art/figs/fig10_d2_horizon.png",dpi=300); print("ok")
