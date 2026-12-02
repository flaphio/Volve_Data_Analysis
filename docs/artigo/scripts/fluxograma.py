import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
fig,ax=plt.subplots(figsize=(10,4.6)); ax.set_xlim(0,10); ax.set_ylim(0,4.6); ax.axis("off")
def box(x,y,w,h,t,fc="#ffffff",ec="#333333",fs=8.5,bold=False):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.02,rounding_size=0.08",fc=fc,ec=ec,lw=1))
    ax.text(x+w/2,y+h/2,t,ha="center",va="center",fontsize=fs,fontweight="bold" if bold else "normal",wrap=True)
def arr(x1,y1,x2,y2): ax.annotate("",(x2,y2),(x1,y1),arrowprops=dict(arrowstyle="-|>",color="#333333",lw=1))
box(0.1,3.4,2.2,1.0,"Volve open data\nWITSML logs and daily\ndrilling reports (D1)\ndaily production (D2, D3)",fc="#eeeeee")
box(2.8,3.4,2.4,1.0,"Common split\nD1: whole well slots left out\nD2, D3: final period (time)\nrandom split only as reference",fc="#eeeeee")
box(5.7,3.4,1.9,1.0,"Exploratory and\nunsupervised analysis\n(k-means, DTW, correlations)",fc="#eeeeee")
arr(2.3,3.9,2.8,3.9); arr(5.2,3.9,5.7,3.9)
cols=[("Physical model","Bourgoyne-Young (D1)\nArps decline (D2)\nCRM (D3)","#dbe9f8"),
      ("Data-driven models","Ridge, k-NN, random forest,\nXGBoost / gradient boosting,\nMLP, LSTM, TCN","#fde3cf"),
      ("Hybrid models","physical model plus an\nML model of its residual\n(D1, D2)","#dcefd9")]
for i,(t,b,c) in enumerate(cols):
    x=0.4+i*3.15
    box(x,1.75,2.7,1.2,t+"\n"+b,fc=c)
    arr(4.0,3.4,x+1.35,2.95)
box(0.4,0.15,2.7,1.15,"Error on held-out wells or period\nMAE, RMSE, R²\nper test set",fc="#ffffff")
box(3.55,0.15,2.7,1.15,"Explanation versus physics\nSHAP, permutation importance,\npartial dependence vs exponents / gains",fc="#ffffff")
box(6.7,0.15,2.7,1.15,"Uncertainty\nquantile regression, conformal\ncorrection, ensembles; coverage",fc="#ffffff")
ax.plot([1.75,8.05],[1.52,1.52],color="#333333",lw=1)
for i in range(3):
    x=0.4+i*3.15+1.35; ax.plot([x,x],[1.75,1.52],color="#333333",lw=1); arr(x,1.52,x,1.3)
box(7.95,3.4,1.95,1.0,"Comparison across\nD1, D2 and D3",fc="#eeeeee",bold=True)
ax.plot([9.4,9.75],[0.72,0.72],color="#333333",lw=1); arr(9.75,0.72,9.75,3.4)
fig.tight_layout(); fig.savefig("../figs/fig03_workflow.png",dpi=200)
