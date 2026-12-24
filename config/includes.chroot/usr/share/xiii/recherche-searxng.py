# SPDX-License-Identifier: AGPL-3.0-or-later
# OS XIII — pose des questions à SearXNG (AGPL-3.0, github.com/searxng/searxng, non modifié) sans ouvrir de serveur : le programme démarre,
# répond et s'arrête. Lancé par recherche.py dans l'environnement de SearXNG. Entrée : [{q, news, periode}] en JSON ; sortie : une liste par question.
# Application développée par Matthieu Lamotte.
import sys, json
from searx.webapp import app, init
init()
R = []; c = app.test_client()
for x in json.loads(sys.argv[1]):
    p = {"q": x["q"], "format": "json", "language": "fr", "safesearch": "1", "categories": "news" if x.get("news") else "general"}
    if x.get("periode"): p["time_range"] = x["periode"]
    d = c.get("/search", query_string=p, headers={"X-Forwarded-For": "127.0.0.1"}).get_json(silent=True) or {}
    R.append({"resultats": [{"url": r.get("url", ""), "titre": r.get("title", ""), "extrait": r.get("content") or "", "date": str(r.get("publishedDate") or "")[:10]} for r in d.get("results", [])[:20]], "muets": [e[0] for e in d.get("unresponsive_engines", [])]})
print("\nXIII:" + json.dumps(R))
