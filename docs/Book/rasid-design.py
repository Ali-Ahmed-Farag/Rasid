import subprocess
H='graph [dpi=220, fontname="Liberation Serif", pad=0.2, %s]; node [fontname="Liberation Serif", fontsize=13, color="#2F5496", style=filled, fillcolor="#EAF1FB"]; edge [fontname="Liberation Serif", fontsize=11, color="#333333"];'
def render(name,attrs,body,kind="digraph"):
    src=f"{kind} G {{ {H % attrs}\n{body}\n}}"
    open(name+".dot","w").write(src)
    subprocess.run(["dot","-Tpng",name+".dot","-o",name+".png"],check=True)

render("figure16-architecture",'rankdir=TB, nodesep=0.4, ranksep=0.55',r'''
node [shape=box, style="rounded,filled", width=2.1, height=0.6];
web [label="Web App (React)\n[planned]", style="rounded,filled,dashed"];
app [label="Android App (Flutter)\n[planned]", style="rounded,filled,dashed"];
api [label="Backend API\n(ASP.NET Core 8)"]; worker [label="Background Worker"];
sql [label="SQL Server", shape=cylinder, style=filled];
ai [label="AI Service (Python)\n[real analysis planned]", style="rounded,filled,dashed"];
qd [label="Qdrant\n(knowledge base)\n[planned]", shape=cylinder, style="filled,dashed"];
llm [label="External LLM Provider\n[planned]", style="rounded,filled,dashed"];
de [label="Data Pipelines\n[partly implemented]", style="rounded,filled,dashed"];
pg [label="PostgreSQL\n[planned]", shape=cylinder, style="filled,dashed"];
{rank=same; web; app} {rank=same; api; worker; sql} {rank=same; qd; llm; pg}
web -> api [label=" HTTPS"]; app -> api [label=" HTTPS"];
api -> sql [constraint=false, style=invis];
api -> worker [style=invis];
api:s -> sql:s [dir=both, constraint=false];
worker -> sql [dir=both]; worker -> ai [label=" analysis request"];
ai -> qd [dir=both]; ai -> llm [dir=both]; de -> qd; de -> pg [dir=both]; de -> api [label=" accepted reports", style=dashed];
''')

render("figure17-context",'layout=neato, overlap=false',r'''
s [label="0\nRasid System", shape=circle, width=2, pos="0,0!"];
node [shape=box, width=1.7, height=0.6];
u [label="User", pos="-4.2,0!"]; r [label="Reviewer", pos="4.2,1.7!"]; a [label="Administrator", pos="4.2,-1.7!"]; ai [label="AI Service", pos="0,-3.3!"];
u -> s [label="account data,\ncontent, reports\n\n", dir=forward]; s -> u [label="\n\nverdicts, history,\nalerts"];
r -> s [label="review decisions,\nalerts     "]; s -> r [label="\n\n     reports, trends"];
a -> s [label="role changes"]; s -> a [label="users, audit logs,\n\nmodel quality"];
s -> ai [label="content   "]; ai -> s [label="   analysis result"];
''')

render("figure18-dfd-level1",'rankdir=LR, nodesep=0.3, ranksep=1.1',r'''
node [shape=box, width=1.3];
u [label="User"]; r [label="Reviewer"]; a [label="Administrator"]; ai [label="AI Service"];
node [shape=ellipse, width=2];
p1 [label="1. Manage accounts"]; p2 [label="2. Check content"]; p3 [label="3. Manage reports"]; p4 [label="4. Manage alerts\nand trends"]; p5 [label="5. Administration"];
node [shape=record, fillcolor=white];
d1 [label="D1|Users"]; d2 [label="D2|Scans"]; d3 [label="D3|Reports"]; d4 [label="D4|Alerts and trends"];
u -> p1 [label="credentials"]; p1 -> d1 [dir=both];
u -> p2 [label="text, link, image"]; p2 -> u [label="verdict"]; p2 -> ai [label="content"]; ai -> p2 [label="result"]; p2 -> d2 [dir=both];
u -> p3 [label="report"]; r -> p3 [label="decision"]; p3 -> d3 [dir=both];
r -> p4 [label="alert"]; p4 -> d4 [dir=both]; p4 -> u [label="alerts"]; p2 -> d4 [label="anonymous facts"];
a -> p5 [label="role change"]; p5 -> d1 [dir=both];
''')

def cls(n,attrs,ops=""):
    a="\\l".join(attrs)+"\\l"
    o=("|"+"\\l".join(ops.split())+"\\l") if ops else ""
    return f'{n} [label="{{{n}|{a}{o}}}"];\n'
body='node [shape=record];\n'
body+=cls("User",["Email","DisplayName","PasswordHash","Role","Status"],"ChangeRole()")
body+=cls("Scan",["InputType","Status","Content","DeadlineAt"],"StartProcessing() Complete() Fail() Cancel()")
body+=cls("ScanJob",["State","AttemptCount","NextAttemptAt"],"Complete() Fail() Cancel()")
body+=cls("ScanResult",["Verdict","Category","Confidence","Summary","Reasons"])
body+=cls("Evidence",["Type","Title","Url","Ordinal"])
body+=cls("Report",["Status","CleanedText","Category","ConsentGiven"],"Accept() Reject() MarkIngested()")
body+=cls("ReviewDecision",["ReviewerId","Decision","DecidedAt"])
body+=cls("Device",["Platform","Token"],"Register()")
body+=cls("RefreshToken",["TokenHash","ExpiresAt","RevokedAt"],"IsActive() Revoke()")
body+='''edge [arrowhead=none];
User -> Scan [taillabel="1", headlabel="*"]; User -> Report [taillabel="0..1", headlabel="*"]; User -> Device [taillabel="1", headlabel="*"]; User -> RefreshToken [taillabel="1", headlabel="*"];
Scan -> ScanResult [taillabel="1", headlabel="0..1", arrowtail=diamond, dir=back]; Scan -> ScanJob [taillabel="1", headlabel="0..1", arrowtail=diamond, dir=back];
Scan -> Evidence [taillabel="1", headlabel="*", arrowtail=diamond, dir=back]; Scan -> Report [taillabel="0..1", headlabel="*"]; Report -> ReviewDecision [taillabel="1", headlabel="*"];'''
render("figure19-class",'rankdir=TB, nodesep=0.45, ranksep=0.8',body)

def tbl(n,rows):
    r="".join(f'<TR><TD ALIGN="LEFT">{x}</TD></TR>' for x in rows)
    return f'{n} [label=<<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" COLOR="#2F5496"><TR><TD BGCOLOR="#2F5496"><FONT COLOR="white"><B>{n}</B></FONT></TD></TR>{r}</TABLE>>];\n'
e='node [shape=plain, style=""];\n'
for n,r in [("Users",["PK Id","Email","DisplayName","PasswordHash","Role","Status","CreatedAt"]),
 ("Scans",["PK Id","FK UserId","InputType","Status","Content","CreatedAt"]),
 ("ScanResults",["PK, FK ScanId","Verdict","Category","Confidence","Summary","Reasons"]),
 ("ScanJobs",["PK Id","FK ScanId","State","AttemptCount","LeaseUntil"]),
 ("Evidence",["PK Id","FK ScanId","Type","Title","Url"]),
 ("Reports",["PK Id","FK UserId","FK ScanId","Status","CleanedText","CreatedAt"]),
 ("ReviewDecisions",["PK Id","FK ReportId","ReviewerId","Decision","DecidedAt"]),
 ("Devices",["PK Id","FK UserId","Platform","Token"]),
 ("RefreshTokens",["PK Id","FK UserId","TokenHash","ExpiresAt"])]: e+=tbl(n,r)
e+='''edge [dir=both, arrowtail=tee, arrowhead=crow];
Users -> Scans; Users -> Reports; Users -> Devices; Users -> RefreshTokens;
Scans -> ScanResults [arrowhead=teeodot]; Scans -> ScanJobs [arrowhead=teeodot]; Scans -> Evidence; Scans -> Reports; Reports -> ReviewDecisions;'''
render("figure20-erd",'rankdir=LR, nodesep=0.3, ranksep=0.9',e)
