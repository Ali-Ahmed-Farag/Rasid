import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, Rectangle, Circle, FancyArrowPatch
plt.rcParams["font.family"]=["Liberation Serif","DejaVu Serif"]
C="#2F5496"
def actor(ax,x,y,name):
    ax.add_patch(Circle((x,y+.42),.15,fill=False,ec="black",lw=1.3))
    for a,b in [((x,y+.27),(x,y-.15)),((x-.28,y+.12),(x+.28,y+.12)),((x,y-.15),(x-.24,y-.5)),((x,y-.15),(x+.24,y-.5))]:
        ax.plot([a[0],b[0]],[a[1],b[1]],color="black",lw=1.3)
    ax.text(x,y-.72,name,ha="center",va="top",fontsize=12,fontweight="bold")
def diagram(fname,H,left,right,cases,links,gen=()):
    fig,ax=plt.subplots(figsize=(8.6,H*.62)); ax.set_xlim(0,11); ax.set_ylim(0,H); ax.set_aspect("equal"); ax.axis("off")
    ax.add_patch(Rectangle((2.6,.15),5.8,H-.3,fill=False,ec=C,lw=1.5))
    ax.text(5.5,H-.45,"Rasid",ha="center",fontsize=14,fontweight="bold",color=C)
    pos={}; n=len(cases); step=(H-1.2)/n
    for i,c in enumerate(cases):
        y=H-.95-step*(i+.5); pos[c]=y
        ax.add_patch(Ellipse((5.5,y),4.6,min(step*.82,.85),fc="#EAF1FB",ec=C,lw=1.2))
        ax.text(5.5,y,c,ha="center",va="center",fontsize=11.5)
    A={}
    for name,y in left: actor(ax,1.1,y,name); A[name]=(1.45,y)
    for name,y in right: actor(ax,9.9,y,name); A[name]=(9.55,y)
    for a,cs in links.items():
        x,y=A[a]
        for c in cs: ax.plot([x,3.2 if x<5 else 7.8],[y,pos[c]],color="#555",lw=.9)
    for child,parent in gen:
        cx,cy=A[child]; px,py=A[parent]
        ax.add_patch(FancyArrowPatch((cx+.35,cy+.7),(px+.35,py-1.15),arrowstyle="-|>",mutation_scale=18,fc="white",ec="black",lw=1.2))
    fig.savefig(fname,dpi=220,bbox_inches="tight"); plt.close(fig)

diagram("figure6-usecase-general.png",11,[("User",6)],[("Reviewer",8),("Administrator",4.6),("AI Service",1.8)],
 ["Register and log in","Check text or link","Check screenshot","Manage scan history","Report suspicious content","Review reports","Manage alerts","View trends","Manage users and roles","Analyze content"],
 {"User":["Register and log in","Check text or link","Check screenshot","Manage scan history","Report suspicious content"],
  "Reviewer":["Review reports","Manage alerts","View trends"],"Administrator":["Manage users and roles"],
  "AI Service":["Analyze content"]},gen=[("Administrator","Reviewer")])
diagram("figure7-usecase-user.png",11,[("User",5.5)],[],
 ["Register","Log in and log out","Check text or link","Check screenshot","View result","View and delete history","Report suspicious content","Follow my reports","View alerts","Delete account data"],
 {"User":["Register","Log in and log out","Check text or link","Check screenshot","View result","View and delete history","Report suspicious content","Follow my reports","View alerts","Delete account data"]})
diagram("figure8-usecase-admin.png",8.5,[("Reviewer",5.6),("Administrator",2)],[],
 ["Review reports","Publish and remove alerts","View trend statistics","Manage users and roles","View audit logs","View model quality"],
 {"Reviewer":["Review reports","Publish and remove alerts","View trend statistics"],
  "Administrator":["Manage users and roles","View audit logs","View model quality"]},gen=[("Administrator","Reviewer")])
