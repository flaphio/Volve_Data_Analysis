import matplotlib.pyplot as plt, numpy as np
P=["F-1 C","F-11","F-12","F-14","F-15 D"]
rows={"Ridge, permutation":[0,0,1,1,1],"Gradient boosting, permutation":[1,0,1,0,None],"Gradient boosting, SHAP (LOPO)":[0,0,0,0,0]}
raw=[40,1,21,55,4]; conf=[85,7,29,58,66]
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":8,"axes.spines.top":False,"axes.spines.right":False})
fig,ax=plt.subplots(1,2,figsize=(7.4,2.6),gridspec_kw={"width_ratios":[1.15,1]})
for r,(lab,v) in enumerate(rows.items()):
    for j,x in enumerate(v):
        if x is None: ax[0].text(j,r,"n/a",ha="center",va="center",color="#9AA3AD",fontsize=7)
        elif x: ax[0].plot(j,r,"o",ms=9,color="#0F8A78")
        else: ax[0].plot(j,r,"X",ms=9,color="#B22222")
ax[0].set_yticks(range(3)); ax[0].set_yticklabels(list(rows)); ax[0].set_xticks(range(5)); ax[0].set_xticklabels(P)
ax[0].set_ylim(-0.6,2.6); ax[0].set_xlim(-0.5,4.5); ax[0].set_title("(a) Dominant injector agrees with the CRM",loc="left",fontsize=8)
x=np.arange(5); w=0.38
b1=ax[1].bar(x-w/2,raw,w,color="#A7B1BC",label="Quantile regression")
b2=ax[1].bar(x+w/2,conf,w,color="#C0621B",label="With conformal adjustment")
for b in list(b1)+list(b2): ax[1].text(b.get_x()+b.get_width()/2,b.get_height()+1.5,f"{b.get_height():.0f}",ha="center",fontsize=6.5)
ax[1].axhline(80,ls="--",color="#1F5FA6",lw=1); ax[1].text(4.45,82,"nominal 80%",ha="right",color="#1F5FA6",fontsize=6.5)
ax[1].set_xticks(x); ax[1].set_xticklabels(P); ax[1].set_ylim(0,100); ax[1].set_ylabel("Coverage of P10–P90 (%)")
ax[1].set_title("(b) Interval coverage on the test period",loc="left",fontsize=8); ax[1].legend(fontsize=6.5,frameon=False,loc="upper center",bbox_to_anchor=(0.5,-0.13),ncol=2)
fig.tight_layout(); fig.savefig("/home/claude/art/figs/fig12_d3_agreement_coverage.png",dpi=300,bbox_inches="tight")
