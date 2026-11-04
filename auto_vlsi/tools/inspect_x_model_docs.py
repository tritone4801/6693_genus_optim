"""Read narrow installed Conformal command-reference sections, without EDA."""
import html
import json
import os
from pathlib import Path
import re
import time

os.sched_setaffinity(0, {0, 1, 2, 3})
root = Path("/tools/cadence/CONFRML/21.20/doc/Conformal_Ref")
result = []
path = root/"LEC_Ref_commands.html"
raw = path.read_text(errors="replace")
text = html.unescape(re.sub("<[^>]*>", " ", raw))
text = re.sub(r"\s+", " ", text)
for term in ("SET X CONVERSION", "REPORT UNMAPPED POINTS"):
    pattern = r"(?i)"+r"[ _]+".join(term.split())
    matches = list(re.finditer(pattern, text))
    def score(m):
        lead = text[m.end():m.end()+160]
        return (bool(re.search(pattern, lead)), "Setup" in lead or "LEC Mode" in lead, "[-" in lead)
    best = max(matches, key=score)
    result.append({"path": str(path), "command": term, "position": best.start(),
        "match_heads": [text[m.start():m.start()+170] for m in matches],
        "excerpt": text[best.start():best.start()+12500]})
feedback = list(re.finditer(r"(?i)(?:NO)?DFF[_ ]+TO[_ ]+DLAT[_ ]+FEEDBACK", text))
result.append({"path": str(path), "command": "DFF_TO_DLAT_FEEDBACK",
    "excerpts": [text[max(0, m.start()-180):m.start()+1900] for m in feedback]})
model_path = root/"modeling_messages.html"
model = re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]*>", " ", model_path.read_text(errors="replace"))))
for m in re.finditer(r"(?i)F\s*13\b", model):
    if "feedback" in model[m.start():m.start()+2000].lower():
        result.append({"path": str(model_path), "command": "F13", "excerpt": model[m.start():m.start()+4000]})
        break
print(json.dumps({"schema_version": "auto_vlsi.native_command_reference_observation.v1",
    "observed_utc": time.time(), "reference_root": str(root), "matches": result}, sort_keys=True))
