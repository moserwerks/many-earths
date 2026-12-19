"""Game 3: first game with the AI referee. Replays saved notes and referee answers, then writes the next prompts."""
import json, sys, os
sys.path.insert(0, "/home/user/many-earths")
from many_earths import session
AI = ["X01", "X02", "X03", "X04"]
s = session.Session(4, "REGENT", 8, "7e" * 32, "b1" * 32, ai_seats=AI, referee="ai", temperaments=True)
s.labels = {k: "Claude Haiku" for k in AI}
s.labels["REGENT"] = "Claude (Manwe), non-blind"
t = 1
while all(os.path.exists(f"notes/t{t}_{c}.txt") for c in AI + ["REGENT"]):
    reg = open(f"notes/t{t}_REGENT.txt").read()
    ai = {c: open(f"notes/t{t}_{c}.txt").read() for c in AI}
    rp = s.referee_prompt(reg, ai)
    answers = []
    if rp:
        if not os.path.exists(f"refs/t{t}_a.txt"):
            open(f"prompts/t{t}_referee_a.txt", "w").write(rp)
            print("NEED referee a for turn", t); sys.exit(0)
        answers.append(open(f"refs/t{t}_a.txt").read())
        errs = s.referee_check(reg, ai, answers[0])
        if errs:
            if not os.path.exists(f"refs/t{t}_b.txt"):
                open(f"prompts/t{t}_referee_b.txt", "w").write(s.referee_prompt(reg, ai, errs))
                print("NEED referee b for turn", t, errs); sys.exit(0)
            answers.append(open(f"refs/t{t}_b.txt").read())
    r = s.play(reg, ai, answers)
    print("turn", t, json.dumps(r.get("ai", {})))
    t += 1
if s.turn > s.turns:
    open("record.json", "w").write(s.export())
    print("done", s.game.head)
else:
    for c in AI:
        prev = open(f"notes/t{t-1}_{c}.txt").read() if t > 1 else ""
        p = (s.handout(c) if t == 1 else "") + "\n\n" + s.prompt(c)
        if prev:
            p += "\n\nYour own note from last turn, for memory:\n```\n" + prev + "\n```\n"
        open(f"prompts/t{t}_{c}.txt", "w").write(p)
    print("next turn", t, "inbox:", json.dumps(s.game.inbox))
    print(s.prompt("REGENT")[-2500:])
