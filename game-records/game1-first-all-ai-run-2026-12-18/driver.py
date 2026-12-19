import json, sys, os
sys.path.insert(0, "/home/user/many-earths")
from many_earths import session
M = "7e" * 32; S = "c4" * 32
st = json.load(open("state.json")) if os.path.exists("state.json") else {"turns": []}
AI = ["X01", "X02", "X03", "X04", "X05"]
s = session.Session(5, "REGENT", 8, M, S, game_id="first-all-ai-run", ai_seats=AI)
s.labels.update({c: "claude-haiku (country seat)" for c in AI})
import glob
k = 2
while all(os.path.exists(f"notes/t{k}_{c}.txt") for c in AI + ["REGENT"]):
    st["turns"].append({c: open(f"notes/t{k}_{c}.txt").read() for c in AI + ["REGENT"]}); k += 1
for t in st["turns"]:
    out = s.play(t["REGENT"], {c: t[c] for c in AI})
    print("turn", out["turn"], "ai report", out["ai"])
if s.turn > s.turns:
    json.dump(json.loads(json.dumps(s.export())) if not isinstance(s.export(), str) else json.loads(s.export()), open("record.json", "w"), indent=1)
    print("DONE", json.dumps(s.final())); sys.exit()
os.makedirs("prompts", exist_ok=True)
for c in AI + ["REGENT"]:
    open(f"prompts/t{s.turn}_{c}.txt", "w").write(s.prompt(c))
print("next turn", s.turn)
