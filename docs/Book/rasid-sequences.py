import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
plt.rcParams["font.family"]=["Liberation Serif","DejaVu Serif"]
C="#2F5496"
def seq(name,parts,msgs):
    W=10; gap=W/len(parts); xs=[gap*(i+.5) for i in range(len(parts))]
    H=1.5+sum(.95 if m[0]==m[1] else .7 for m in msgs)
    fig,ax=plt.subplots(figsize=(W*.8,H*.8)); ax.set_xlim(0,W); ax.set_ylim(0,H); ax.axis("off")
    for x,p in zip(xs,parts):
        ax.add_patch(FancyBboxPatch((x-gap*.4,H-.75),gap*.8,.6,boxstyle="round,pad=0.02",fc="#EAF1FB",ec=C,lw=1.3))
        ax.text(x,H-.45,p,ha="center",va="center",fontsize=12,fontweight="bold")
        ax.plot([x,x],[.15,H-.77],ls=(0,(4,4)),color="#999",lw=.9)
    y=H-1.25
    for n,(a,b,t) in enumerate(msgs,1):
        ret=t.startswith("~"); t=f"{n}. {t.lstrip('~')}"
        if a==b:
            x=xs[a]
            ax.plot([x,x+.4,x+.4],[y,y,y-.3],color="black",lw=1.1)
            ax.annotate("",xy=(x,y-.3),xytext=(x+.4,y-.3),arrowprops=dict(arrowstyle="-|>",color="black",lw=1.1,shrinkA=0,shrinkB=0))
            left=a==len(parts)-1
            ax.text(x-.1 if left else x+.5,y-.15,t,ha="right" if left else "left",va="center",fontsize=11,bbox=dict(fc="white",ec="none",pad=1))
            y-=.95
        else:
            ax.annotate("",xy=(xs[b],y),xytext=(xs[a],y),arrowprops=dict(arrowstyle="->" if ret else "-|>",ls="--" if ret else "-",color="black",lw=1.1,shrinkA=0,shrinkB=0))
            ax.text((xs[a]+xs[b])/2,y+.07,t,ha="center",va="bottom",fontsize=11,bbox=dict(fc="white",ec="none",pad=1))
            y-=.7
    fig.savefig(name+".png",dpi=220,bbox_inches="tight"); plt.close(fig)

A=["User","Client App","Backend API","Database"]
seq("figure9-seq-register",A,[(0,1,"Enter registration data"),(1,2,"POST /api/auth/register"),(2,2,"Validate data"),(2,3,"Save new account"),(3,2,"~Account saved"),(2,1,"~201 Created with tokens"),(1,0,"~Show home screen")])
seq("figure10-seq-login",A,[(0,1,"Enter email and password"),(1,2,"POST /api/auth/login"),(2,3,"Find user account"),(3,2,"~Account data"),(2,2,"Verify password"),(2,1,"~200 OK with tokens (401 if invalid)"),(1,0,"~Show result")])
S=["User","Client App","Backend API","Worker","AI Service"]
seq("figure11-seq-scan-text",S,[(0,1,"Submit text or link"),(1,2,"POST /api/scans"),(2,2,"Save scan job"),(2,1,"~202 Accepted with scan ID"),(3,2,"Pick up pending job"),(3,4,"Analyze content"),(4,3,"~Verdict, reasons, sources"),(3,2,"Save result"),(1,2,"GET /api/scans/{id}"),(2,1,"~Scan result"),(1,0,"~Show verdict")])
seq("figure12-seq-scan-image",S,[(0,1,"Select screenshot"),(1,2,"POST /api/scans/image"),(2,2,"Validate and store temporarily"),(2,1,"~202 Accepted with scan ID"),(3,2,"Pick up pending job"),(3,4,"Analyze image (OCR)"),(4,3,"~Verdict, reasons, sources"),(3,2,"Save result, delete image"),(1,2,"GET /api/scans/{id}"),(2,1,"~Scan result"),(1,0,"~Show verdict")])
seq("figure13-seq-history",A,[(0,1,"Open scan history"),(1,2,"GET /api/scans"),(2,3,"Read user scans"),(3,2,"~Scan list"),(2,1,"~200 OK"),(0,1,"Delete a scan"),(1,2,"DELETE /api/scans/{id}"),(2,3,"Delete scan"),(2,1,"~204 No Content")])
R=["User","Client App","Backend API","Database","Reviewer"]
seq("figure14-seq-report",R,[(0,1,"Report content"),(1,2,"POST /api/reports"),(2,2,"Remove sensitive data"),(2,3,"Save report"),(2,1,"~201 Created"),(4,2,"GET /api/admin/reports"),(2,4,"~Report list"),(4,2,"PUT /api/admin/reports/{id}/review"),(2,3,"Save review decision"),(2,4,"~200 OK")])
seq("figure15-seq-delete-data",A,[(0,1,"Request data deletion"),(1,2,"DELETE /api/users/me/data"),(2,2,"Verify request"),(2,3,"Delete user data"),(3,2,"~Deleted"),(2,1,"~200 OK"),(1,0,"~Show confirmation")])
