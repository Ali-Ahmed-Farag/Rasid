import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Ellipse
plt.rcParams["font.family"]=["Liberation Serif","DejaVu Serif"]
C="#2F5496"; F="#EAF1FB"
def fig(w,h):
    f,ax=plt.subplots(figsize=(w*.8,h*.8)); ax.set_xlim(0,w); ax.set_ylim(0,h); ax.set_aspect("equal"); ax.axis("off"); return f,ax
def box(ax,x,y,t,w=1.8,h=.7):
    ax.add_patch(Rectangle((x-w/2,y-h/2),w,h,fc=F,ec=C,lw=1.4)); ax.text(x,y,t,ha="center",va="center",fontsize=12,fontweight="bold")
def arrow(ax,a,b,t="",pos=.5):
    ax.annotate("",xy=b,xytext=a,arrowprops=dict(arrowstyle="-|>",lw=1,color="#333",shrinkA=0,shrinkB=0))
    if t: ax.text(a[0]+(b[0]-a[0])*pos,a[1]+(b[1]-a[1])*pos,t,ha="center",va="center",fontsize=10,bbox=dict(fc="white",ec="none",pad=1))
# Context diagram
f,ax=fig(11,8)
ax.add_patch(Ellipse((5.5,4.4),2.6,2.6,fc=F,ec=C,lw=1.6)); ax.text(5.5,4.4,"0\nRasid System",ha="center",va="center",fontsize=13,fontweight="bold")
box(ax,1.1,4.4,"User"); box(ax,9.9,6.6,"Reviewer"); box(ax,9.9,2.2,"Administrator"); box(ax,5.5,.6,"AI Service")
arrow(ax,(2.0,4.65),(4.22,4.65)); ax.text(3.1,5.05,"account data,\ncontent, reports",ha="center",fontsize=10)
arrow(ax,(4.22,4.15),(2.0,4.15)); ax.text(3.1,3.45,"verdicts, history,\nalerts",ha="center",fontsize=10)
arrow(ax,(9.0,6.85),(6.0,5.62),"review decisions, alerts",.4)
arrow(ax,(6.45,5.3),(9.3,6.25),"reports, trends",.45)
arrow(ax,(9.0,1.95),(6.0,3.18),"role changes",.4)
arrow(ax,(6.45,3.5),(9.3,2.55),"users, audit logs,\nmodel quality",.45)
arrow(ax,(5.1,3.16),(5.1,.95)); arrow(ax,(5.9,.95),(5.9,3.16)); ax.text(4.45,2.0,"content",ha="center",fontsize=10); ax.text(6.85,2.0,"analysis result",ha="center",fontsize=10)
f.savefig("figure17-context.png",dpi=220,bbox_inches="tight"); plt.close(f)
# DFD level 1
f,ax=fig(12,13)
def proc(y,t): ax.add_patch(Ellipse((6,y),2.9,1.25,fc=F,ec=C,lw=1.4)); ax.text(6,y,t,ha="center",va="center",fontsize=11.5,fontweight="bold")
def store(y,t):
    ax.plot([9.6,11.9],[y+.35,y+.35],color=C,lw=1.4); ax.plot([9.6,11.9],[y-.35,y-.35],color=C,lw=1.4); ax.plot([9.6,9.6],[y-.35,y+.35],color=C,lw=1.4)
    ax.text(10.75,y,t,ha="center",va="center",fontsize=11.5)
P=[12,9.4,6.6,3.9,1.2]
for y,t in zip(P,["1. Manage accounts","2. Check content","3. Manage reports","4. Manage alerts\nand trends","5. Administration"]): proc(y,t)
store(12,"D1  Users"); store(9.4,"D2  Scans"); store(6.6,"D3  Reports"); store(3.9,"D4  Alerts, trends")
box(ax,1,9.4,"User",1.6,.8); box(ax,1,5.2,"Reviewer",1.6,.8); box(ax,1,1.2,"Administrator",1.7,.8); box(ax,10.75,8,"AI Service",1.8,.7)
arrow(ax,(1.2,9.8),(4.6,12.2),"credentials")
arrow(ax,(1.8,9.6),(4.6,9.6),"text, link, image"); arrow(ax,(4.6,9.2),(1.8,9.2),"verdict, history")
arrow(ax,(1.6,9.0),(4.7,6.95),"report",.3); arrow(ax,(4.55,6.6),(1.5,8.99),"report status",.28)
arrow(ax,(1.8,5.4),(4.6,6.4),"decision"); arrow(ax,(1.8,5.0),(4.6,4.1),"alert")
arrow(ax,(4.6,3.75),(.6,8.99),"alerts",.22)
arrow(ax,(7.45,9.6),(9.6,9.6)); arrow(ax,(9.6,9.3),(7.45,9.3))
arrow(ax,(7.3,8.95),(9.85,8.15),"content"); arrow(ax,(9.85,7.85),(7.0,8.8),"result",.45)
arrow(ax,(7.45,12),(9.6,12),"accounts"); arrow(ax,(7.45,6.6),(9.6,6.6),"reports"); arrow(ax,(7.45,3.9),(9.6,3.9),"alerts, trends")
arrow(ax,(6.9,8.9),(9.7,4.3),"anonymous facts",.62)
arrow(ax,(1.85,1.2),(4.55,1.2),"role change"); arrow(ax,(7.2,1.55),(9.6,11.7),"role",.2)
arrow(ax,(4.75,6.25),(1.8,5.22),"reports",.6)
arrow(ax,(4.7,3.55),(1.3,4.79),"trends",.3)
arrow(ax,(4.75,.85),(1.85,.9)); ax.text(3.3,.45,"users, audit logs, model quality",ha="center",fontsize=10)
ax.text(8.5,9.75,"scan data",ha="center",fontsize=10)
f.savefig("figure18-dfd-level1.png",dpi=220,bbox_inches="tight"); plt.close(f)
