import re, subprocess, sys
s = open(sys.argv[1] if len(sys.argv) > 1 else "docs/feuille-de-route.html").read()
sc = re.findall(r'<script[^>]*>(.*?)</script>', s, re.S)[0]
open('/tmp/t2.js', 'w').write('const document={getElementById:()=>({innerHTML:"",append(){}}),createElement:()=>({})};\n' + sc +
    '\nfor(const p of P) for(const i of p[3]) if(i.length!=5||typeof i[3]!="string") console.log("MAUVAIS",i[0]);filtres();rendu();console.log("OK",P.length);')
r = subprocess.run(["node", "/tmp/t2.js"], capture_output=True, text=True); print(r.stdout, r.stderr[-400:]); sys.exit(0 if r.stdout.startswith("OK") else 1)
