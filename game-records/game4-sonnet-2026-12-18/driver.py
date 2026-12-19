"""Game 4: five Sonnet countries, Manwe as Regent and referee (show game, test branch rules).
Replays saved notes and referee answers each run, then writes what is needed next."""
import json, sys, os
sys.path.insert(0, "/tmp/claude-0/me-test")
from many_earths import session
os.chdir(os.path.dirname(os.path.abspath(__file__)))
AI = ["X01", "X02", "X03", "X04", "X05"]
code = open("world_code.txt").read().strip()
import hashlib
s = session.Session(5, "REGENT", 10, code, hashlib.sha256((code + ":web").encode()).hexdigest(), ai_seats=AI,
                    referee="ai", temperaments=True, world="worldbank")
s.labels = {k: "Claude Sonnet (subagent)" for k in AI}
s.labels["REGENT"] = "Claude (Manwe), non-blind"
s.labels["REFEREE"] = "Claude (Manwe), also the Regent"
t = 1
while all(os.path.exists(f"notes/t{t}_{c}.txt") for c in AI + ["REGENT"]):
    reg = open(f"notes/t{t}_REGENT.txt").read()
    ai = {c: open(f"notes/t{t}_{c}.txt").read() for c in AI}
    answers = {}
    for seat in s.referee_seats(reg, ai):
        a = f"refs/t{t}_{seat}_a.txt"
        if not os.path.exists(a):
            open(f"prompts/t{t}_referee_{seat}_a.txt", "w").write(s.referee_prompt(reg, ai, None, seat))
            print("NEED", a); continue
        answers[seat] = [open(a).read()]
        errs = s.referee_check(reg, ai, answers[seat][0], seat)
        if errs:
            b = f"refs/t{t}_{seat}_b.txt"
            if not os.path.exists(b):
                open(f"prompts/t{t}_referee_{seat}_b.txt", "w").write(s.referee_prompt(reg, ai, errs, seat))
                print("NEED", b, errs); continue
            answers[seat].append(open(b).read())
    if any(not os.path.exists(f"refs/t{t}_{x}_a.txt") for x in s.referee_seats(reg, ai)) or \
       any(s.referee_check(reg, ai, answers[x][0], x) and len(answers[x]) < 2 for x in answers):
        sys.exit(0)
    r = s.play(reg, ai, answers)
    print("turn", t, json.dumps(r.get("ai", {})))
    os.makedirs("summaries", exist_ok=True)
    if not os.path.exists(f"summaries/t{t}.txt"):
        rec = s.game.records[-1]
        lines = [f"TURN {t}"]
        for x in sorted(rec["rulings"], key=lambda x: (x["seat"], x["slot"])):
            if x["automatic"] or not x["possible"]:
                lines.append(f'{x["seat"]} {x["action"]} {x["target"]} ' + ("done" if x["possible"] else "IMPOSSIBLE") + (" reason=" + x.get("reason", "") if x["action"] == "attempt" else ""))
        for y in [y for y in s.game.rolls if y["turn"] == t]:
            lines.append(f'ROLL {y["seat"]} {y["action"]} {y["target"]} {y["dice"]} got {y["kept"]} need {y["dc"]} ({y["odds"]}%) -> {y["outcome"]}')
        for x in rec["rulings"]:
            if x["action"] == "attempt" and x["possible"]:
                lines.append(f'REFEREE {x["seat"]}: {x["reason"]}')
        for e in rec["events"]:
            lines.append("EVENT " + json.dumps(e))
        w = s.game.world
        for c in AI:
            lines.append(f'{c} gdp={w.values[c+".gdp"]/1e6/1e9:.2f}B unrest={w.values[c+".unrest"]/1e6:.1f} partners={w.values[c+".partners"]/1e6:.1f} mil={w.values[c+".military_spending"]/1e6/1e9:.2f}B')
        lines.append(f'WORLD oil={w.values["WORLD.oil_price"]/1e6:.1f} food={w.values["WORLD.food_price"]/1e6:.1f}')
        open(f"summaries/t{t}.txt", "w").write("\n".join(lines) + "\n")
    t += 1
if s.turn > s.turns:
    open("record.json", "w").write(s.export())
    print("done", s.game.head)
else:
    for c in AI:
        open(f"prompts/t{t}_{c}.txt", "w").write(((s.handout(c) + "\n\n") if t == 1 else "") + s.prompt(c))
    open(f"prompts/t{t}_REGENT.txt", "w").write(s.prompt("REGENT"))
    print("next turn", t)
