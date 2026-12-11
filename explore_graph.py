# /// script
# requires-python = ">=3.10"
# dependencies = ["relate-db==1.2.0"]
# ///
"""Look inside the committed Relate graph, reinvent-2026.rl: no API key, no build, read-only.

Usage:
  uv run explore_graph.py                      # what's in the graph, and a few graph walks
  uv run explore_graph.py "MATCH (v:Venue) RETURN v.name AS venue"   # run your own Cypher
"""

import sys
from pathlib import Path

import relate

DATABASE = Path(__file__).with_name("reinvent-2026.rl")

WALKS = [
    ("Nodes by label",
     "MATCH (n) UNWIND labels(n) AS label RETURN label, count(*) AS nodes ORDER BY nodes DESC"),
    ("Relationships by type",
     "MATCH ()-[r]->() RETURN type(r) AS type, count(*) AS relationships ORDER BY relationships DESC"),
    ("Every run of a session (REPEAT_OF): COM317, with day, time, and venue",
     """MATCH (s:Session)-[:REPEAT_OF]->(:Series {code: 'COM317'})
        MATCH (s)-[:HAS_SLOT]->(sl:Slot)-[:AT_VENUE]->(v:Venue)
        RETURN s.code AS code, sl.date AS date, sl.start AS start, v.name AS venue ORDER BY date, start"""),
    ("Venues by travel minutes from the Venetian (TRAVEL)",
     """MATCH (:Venue {name: 'Venetian'})-[t:TRAVEL]->(v:Venue)
        RETURN v.name AS venue, t.minutes AS minutes ORDER BY minutes"""),
    ("Sessions that share the most topics and services with SEC407-R (HAS_TOPIC, MENTIONS_SERVICE)",
     """MATCH (a:Session {code: 'SEC407-R'})-[:HAS_TOPIC|MENTIONS_SERVICE]->(x)<-[:HAS_TOPIC|MENTIONS_SERVICE]-(b:Session)
        WHERE NOT (b)-[:REPEAT_OF]->()<-[:REPEAT_OF]-(a)
        RETURN b.code AS code, b.title AS title, count(x) AS shared ORDER BY shared DESC, code LIMIT 5"""),
    ("Full-text SEARCH over session text: 'Cedar'",
     """MATCH (c:SessionChunk)
        SEARCH c IN (FULLTEXT INDEX session_chunk_text FOR 'Cedar' LIMIT 20) SCORE AS score
        MATCH (c)-[:FROM_DOCUMENT]->(s:Session)
        RETURN DISTINCT s.code AS code, s.title AS title LIMIT 5"""),
]


def show(db, title, cypher):
    print(f"\n== {title}")
    try:
        rows = [row.data() for row in db.execute(cypher)]
    except Exception as err:  # keep going: one walk failing shouldn't hide the rest
        print(f"  (query failed: {err})")
        return
    for row in rows:
        print("  " + "  |  ".join(f"{k}: {v}" for k, v in row.items()))
    if not rows:
        print("  (no rows)")


def main():
    if not DATABASE.exists():
        sys.exit(f"{DATABASE.name} not found next to this script.")
    db = relate.connect(str(DATABASE), read_only=True)
    try:
        if len(sys.argv) > 1:
            show(db, sys.argv[1], sys.argv[1])
        else:
            print(f"Relate store: {DATABASE.name} (single file, opened read-only)")
            for title, cypher in WALKS:
                show(db, title, cypher)
    finally:
        db.close()


if __name__ == "__main__":
    main()
