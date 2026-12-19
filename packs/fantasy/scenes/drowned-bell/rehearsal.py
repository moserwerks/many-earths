"""Rehearsal: round 1 of the Drowned Bell bar fight, with the referee (Manwe) playing every side.

This is a demonstration for the watch page and the review, not the real game: in the real fight four seats play
the party and Dredd plays the locals. Run it from the repo root:

    python3 packs/fantasy/scenes/drowned-bell/rehearsal.py

It writes demo-record.json next to itself (the watch page's default record) and prints the record.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..", "..")))
from packs.fantasy.combat.table import Table  # noqa: E402

SEED = "drowned-bell-rehearsal-1"
A = "text/actionsInCombat.txt"
IA = "text/initiativeAndAoO.txt"
LOCALS = ["Dockhand Bolt", "Dockhand Mags", "Card cheat Pell", "Big Ottilie", "Bard Lisle"]


def load():
    with open(os.path.join(HERE, "map.json"), encoding="utf-8") as f:
        spec = json.load(f)
    with open(os.path.join(HERE, "tokens.json"), encoding="utf-8") as f:
        tokens = json.load(f)
    return spec, tokens


def main():
    spec, tokens = load()
    t = Table(SEED, spec, tokens)
    t.start({x["name"]: x["sheet"]["initiative"] for x in tokens}, [IA + ": Initiative"],
            "Each fighter rolls d20 plus the Initiative modifier on the sheet (the Dexterity modifier; nobody here "
            "has Improved Initiative). Nobody has acted yet, so everyone is flat-footed until their first turn.")
    for step in ROUND_1:
        if step == "end":
            t.end_turn()
            continue
        if callable(step):  # a ruling the referee writes from the state at that moment (never from the dice)
            step = step(t)
        if step:
            t.rule(step)
    with open(os.path.join(HERE, "demo-record.json"), "w", encoding="utf-8") as f:
        json.dump(t.export(), f, indent=1)
    for e in t.record:
        print(f"{e['n']:>3} {e['text']}")
    print(t.view())


def CONDS(t, name):
    return [c["name"] for c in t.tokens[name]["conditions"]]


def FELL(t, name):
    return any(c in CONDS(t, name) for c in ("dying", "dead", "unconscious (nonlethal)", "stable"))


ROUND_1 = [
    # Pell: draws the hidden dagger while moving, and stabs the flat-footed cleric.
    {"actor": "Card cheat Pell", "uses": ["move", "standard"], "path": ["G7", "F7"],
     "cite": [A + ": Draw or Sheathe a Weapon", A + ": Move", A + ": Attack", IA + ": Flat-Footed",
              "text/rogue.txt: Sneak Attack"],
     "why": "With a base attack bonus of +1 a drawn weapon comes out as part of a move. Oswin has not acted yet, "
            "so he is flat-footed (AC 16, no Dexterity bonus to lose) and cannot make attacks of opportunity; "
            "a flat-footed target is open to sneak attack (+1d6). Dagger +3, threat 19-20, x2; on a confirmed "
            "critical the dagger's 1d4 is rolled again (sneak attack dice are not multiplied).",
     "say": "Pell's hand comes up from under the card table with a blade in it.",
     "rolls": [{"for": "hidden dagger against Oswin", "dice": "1d20+3", "vs": 16, "natural_1_and_20": True,
                "threat": 19,
                "hit": [{"target": "Oswin", "hp": "-1d4"}, {"target": "Oswin", "hp": "-1d6", "source": "sneak attack"}],
                "confirm": {"dice": "1d20+3", "vs": 16, "hit": [{"target": "Oswin", "hp": "-1d4"}]}}]},
    "end",
    # Lisle: starts playing. Inspire courage reaches every ally who can hear, the bard included.
    {"actor": "Bard Lisle", "uses": ["standard"],
     "cite": ["text/bard.txt: Inspire Courage", "text/bard.txt: Bardic Music"],
     "why": "Starting bardic music is a standard action. Inspire courage gives allies who hear it, the bard "
            "included, +1 morale on saves against charm and fear and +1 morale on attack and weapon damage rolls, "
            "while he plays and for 5 rounds after. "
            "He is on the side of the locals, so the locals get it. The referee removes it when he stops.",
     "say": "Lisle kicks a stool aside and strikes up a fighting jig.",
     "effects": [{"target": n, "add": "inspired (+1 attack, weapon damage, saves against charm and fear)"} for n in LOCALS]},
    "end",
    # Rook: two arrows into Pell. Precise Shot removes the penalty for shooting into melee.
    {"actor": "Rook", "uses": ["full"],
     "cite": [A + ": Full Attack", "text/ranger.txt: Combat Style", "text/featsAll.txt: RAPID SHOT",
              "text/featsAll.txt: POINT BLANK SHOT", "text/featsAll.txt: PRECISE SHOT",
              "text/ranger.txt: Favored Enemy", A + ": Shooting or Throwing into a Melee", A + ": Critical Hits"],
     "why": "No enemy threatens Rook at E9, so shooting provokes nothing. Rapid Shot gives two arrows at -2 each "
            "(+4/+4 on the sheet), Point Blank Shot adds +1 to hit and damage within 30 feet, and Precise Shot "
            "cancels the -4 for shooting at Pell, who is in melee with Oswin. Pell is human, Rook's favored "
            "enemy: +2 damage. Each arrow: +5 to hit, 1d8+3, against Pell's AC 12. A longbow threatens on a 20 and "
            "multiplies by 3: on a confirmed critical, roll the damage twice more (favored enemy damage multiplies "
            "too in 3.5, so 2d8+6 extra).",
     "rolls": [{"for": "first arrow at Pell", "dice": "1d20+5", "vs": 12, "natural_1_and_20": True, "threat": 20,
                "hit": [{"target": "Card cheat Pell", "hp": "-1d8-3"}],
                "confirm": {"dice": "1d20+5", "vs": 12,
                            "hit": [{"target": "Card cheat Pell", "hp": "-2d8-6", "source": "critical x3"}]}},
               {"for": "second arrow at Pell", "dice": "1d20+5", "vs": 12, "natural_1_and_20": True, "threat": 20,
                "hit": [{"target": "Card cheat Pell", "hp": "-1d8-3"}],
                "confirm": {"dice": "1d20+5", "vs": 12,
                            "hit": [{"target": "Card cheat Pell", "hp": "-2d8-6", "source": "critical x3"}]}}]},
    # The referee adds what the numbers do not: a creature that drops falls prone. (Disabled, dying and dead are
    # set by the table from hit points.)
    lambda t: None if not FELL(t, "Card cheat Pell") else
    {"actor": "Card cheat Pell", "uses": ["none"],
     "cite": ["text/abilitiesAndConditions.txt: Unconscious", "text/abilitiesAndConditions.txt: Prone"],
     "why": "Pell is unconscious, so he drops where he stands.",
     "effects": [{"target": "Card cheat Pell", "add": "prone"}]},
    "end",
    # Corvo: begins sleep. Its casting time is 1 round, so it goes off just before his next turn.
    {"actor": "Corvo", "uses": ["full"],
     "cite": [A + ": Cast a Spell", A + ": Casting Time", "text/spellsS.txt: Sleep"],
     "why": "Sleep has a casting time of 1 round: a full-round action now, and the spell takes effect just "
            "before Corvo's next turn. Nobody threatens Corvo at C9, so casting provokes nothing. He will "
            "choose the burst point when it goes off (10-foot-radius burst, 4 Hit Dice, fewest first, Will DC 15: "
            "10 + spell level 1 + Int 3 + Spell Focus (enchantment) 1).",
     "say": "Corvo starts a low, droning chant and draws a pinch of sand from his sleeve.",
     "effects": [{"target": "Corvo", "add": "casting sleep", "rounds": 1}]},
    "end",
    # Mags: steps up and punches the cleric.
    {"actor": "Dockhand Mags", "uses": ["move", "standard"], "path": ["E6"],
     "cite": [A + ": Unarmed Attacks", A + ": Unarmed Strike Damage", IA + ": Flat-Footed",
              "text/bard.txt: Inspire Courage"],
     "why": "An unarmed attack without Improved Unarmed Strike provokes an attack of opportunity from the "
            "target, but Oswin is still flat-footed and cannot make one. Unarmed +4, inspired +1 = +5 against "
            "Oswin's flat-footed AC 16. Damage 1d3+2 Str +1 inspired, nonlethal.",
     "say": "Mags shoulders between the tables and swings at the priest.",
     "rolls": [{"for": "punch at Oswin", "dice": "1d20+5", "vs": 16, "natural_1_and_20": True, "threat": 20,
                "hit": [{"target": "Oswin", "nonlethal": "-1d3-3"}],
                "confirm": {"dice": "1d20+5", "vs": 16, "hit": [{"target": "Oswin", "nonlethal": "-1d3-3"}]}}]},
    "end",
    # Ottilie: comes out from behind the bar at a run, toward the archer.
    {"actor": "Big Ottilie", "uses": ["move", "move"], "path": ["H3", "G4", "G5", "G6", "G7", "F8"],
     "cite": [A + ": Move", "text/movement.txt: Measuring Distance"],
     "why": "Two move actions: 12 squares. The gap in the bar is at H3. Diagonals cost 5, 10, 5: the path "
            "costs 7 squares. Nobody who threatens her is passed (Oswin is flat-footed; Rook holds a bow, "
            "which threatens nothing).",
     "say": "\"NOT. IN. MY. TAVERN.\" Ottilie comes over the gap in the bar with a ladle still in one fist."},
    "end",
    # Tamsin: a sucker punch on the drunk dockhand. Sneak attack can be nonlethal only unarmed or with a sap.
    {"actor": "Tamsin", "uses": ["move", "standard"], "path": ["C6"],
     "cite": [A + ": Unarmed Attacks", "text/rogue.txt: Sneak Attack", IA + ": Flat-Footed",
              "text/races.txt: HALFLINGS"],
     "why": "Bolt has not acted, so he is flat-footed (AC 10) and open to sneak attack; he cannot make the "
            "attack of opportunity an unarmed attack would draw. A rogue may make a nonlethal sneak attack "
            "only unarmed or with a sap, not with a lethal weapon at -4. Unarmed +7 (Weapon Finesse, Dex 4, "
            "size 1, BAB 2). Small unarmed damage 1d2, sneak attack 2d6, all nonlethal.",
     "say": "Tamsin ducks under a table edge and drives a small fist into the back of Bolt's knee.",
     "rolls": [{"for": "sucker punch at Bolt", "dice": "1d20+7", "vs": 10, "natural_1_and_20": True,
                "threat": 20,
                "hit": [{"target": "Dockhand Bolt", "nonlethal": "-1d2-2d6"}],
                "confirm": {"dice": "1d20+7", "vs": 10, "hit": [{"target": "Dockhand Bolt", "nonlethal": "-1d2"}]}}]},
    "end",
    # Bolt: still on his feet. Grabs the stool beside him and swings it at the halfling.
    {"actor": "Dockhand Bolt", "uses": ["move", "standard"],
     "cite": [A + ": Manipulate an Item", A + ": Attack", "text/weapons.txt: Improvised Weapons",
              "text/bard.txt: Inspire Courage"],
     "why": "Picking up an item is a move action (the stool at D4 is next to him). A stool is an improvised "
            "weapon: -4 to hit, already in the sheet's +0. Inspired +1: +1 against Tamsin's AC 17 (she has "
            "acted, so her Dexterity counts). Damage 1d4+2 Str +1 inspired, lethal. The map does not change: the "
            "stool is in Bolt's hands now, which the referee notes in words.",
     "say": "Bolt, swaying, rips the stool off the floor and brings it round in a wide arc.",
     "rolls": [{"for": "stool at Tamsin", "dice": "1d20+1", "vs": 17, "natural_1_and_20": True, "threat": 20,
                "hit": [{"target": "Tamsin", "hp": "-1d4-3"}],
                "confirm": {"dice": "1d20+1", "vs": 17, "hit": [{"target": "Tamsin", "hp": "-1d4-3"}]}}],
     "effects": [{"target": "Dockhand Bolt", "note": "holds the stool from D4 (the square is now clear floor)"}]},
    "end",
    # Oswin: casts bless defensively, because the cook threatens him.
    {"actor": "Oswin", "uses": ["standard"],
     "cite": [A + ": Cast a Spell", "text/magicOverview.txt: Casting Defensively", "text/featsAll.txt: COMBAT CASTING",
              "text/spellsAtoB.txt: Bless", A + ": Unarmed Attacks"],
     "why": "Big Ottilie at F8 has Improved Unarmed Strike, so she threatens Oswin; Mags has no such feat and "
            "threatens nothing. Casting would provoke Ottilie, so Oswin casts defensively: Concentration DC 15 + "
            "spell level 1 = 16, Concentration +8 and Combat Casting +4 = +12. On a failure the spell is lost. "
            "Bless: allies in a 50-foot burst get +1 morale on attack rolls and on saves against fear for 3 "
            "minutes (30 rounds).",
     "say": "Oswin raises the holy symbol and keeps his shield between himself and the cook.",
     "rolls": [{"for": "Concentration to cast defensively", "dice": "1d20+12", "vs": 16,
                "hit": [{"target": n, "add": "blessed (+1 attack, +1 saves against fear)", "rounds": 30}
                        for n in ("Tamsin", "Oswin", "Corvo", "Rook")],
                "miss": [{"target": "Oswin", "note": "the bless spell is lost"}]}]},
    "end",
    # Round 2 opens on Pell. If he is dying, the stabilise roll; the table marks him dead at -10.
    lambda t: None if "dying" not in CONDS(t, "Card cheat Pell") else
    {"actor": "Card cheat Pell", "uses": ["none"],
     "cite": ["text/injuryAndDeath.txt: STABLE CHARACTERS AND RECOVERY"],
     "why": "On each of his turns a dying character rolls d%: 10% to become stable (91-100 here), otherwise "
            "he loses 1 hit point. At -10 he is dead.",
     "rolls": [{"for": "stabilise", "dice": "1d100", "vs": 91,
                "hit": [{"target": "Card cheat Pell", "add": "stable"}],
                "miss": [{"target": "Card cheat Pell", "hp": -1}]}]},
    "end",
]

if __name__ == "__main__":
    main()
