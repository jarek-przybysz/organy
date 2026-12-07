"""Test symulacyjny silnika gry Bardzo Ostry Dyżur: py test_sim.py"""
import os
import random
import sys
from game import Game, GameError, ORGANS, ORGAN_INFO, AFFLICTIONS, build_attack_deck

ROOT = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(ROOT, "static")


def verify_deck_and_images():
    assert len(ORGANS) == 23, f"Expected 23 standard organs, got {len(ORGANS)}"
    for key, info in ORGAN_INFO.items():
        img_fp = os.path.join(STATIC, info["img"].lstrip("/").replace("/", os.sep))
        assert os.path.isfile(img_fp), f"Missing organ image for {key}: {img_fp}"

    for back in ("back_organ.jpg", "back_attack.jpg"):
        bfp = os.path.join(STATIC, "cards", back)
        assert os.path.isfile(bfp), f"Missing card back image: {bfp}"

    for key, name, *_ in ORGANS:
        matching = [a for a in AFFLICTIONS if key in a[3] or key in a[4]]
        assert len(matching) >= 3, f"Organ {name} ({key}) has only {len(matching)} afflictions (need >=3)"

    full = build_attack_deck(use_wilds=True)
    adv = build_attack_deck(use_wilds=False)
    assert len(full) == 102, f"Expected 102 cards in full WorkshopUpload deck, got {len(full)}"
    for c in full:
        img_fp = os.path.join(STATIC, c["img"].lstrip("/").replace("/", os.sep))
        assert os.path.isfile(img_fp), f"Missing card image for {c['slug']}: {img_fp}"

    print(
        f"Deck & image check OK: 24 organs + {len(full)} cards (normal) / {len(adv)} cards (advanced), "
        f"all 110 JPG files verified in static/cards/!"
    )
    return len(full), len(adv)


def legal_move(g, p):
    turn_playable = [
        c for c in p["hand"]
        if not c.get("instant") and g.playable(p, c)
        and not (g.options["play_all"] and c["kind"] in ("cold", "research", "chartmixup") and random.random() < 0.75)
    ]
    inst_playable = [c for c in p["hand"] if c.get("instant") and g.playable(p, c)]

    # Czasem zagraj kartę Natychmiastową 🔥 przed ruchem tury
    if inst_playable and random.random() < 0.35:
        c = random.choice(inst_playable)
    elif turn_playable:
        swappable = g.swappable_cards(p)
        if not g.options["play_all"] and swappable and random.random() < 0.08:
            return "discard", {"cards": [x["uid"] for x in random.sample(swappable, min(2, len(swappable)))]}
        c = random.choice(turn_playable)
    else:
        swappable = g.swappable_cards(p)
        if swappable and not (g.options["play_all"] and g.moves_this_turn > 0) and random.random() < 0.7:
            return "discard", {"cards": [x["uid"] for x in random.sample(swappable, min(2, len(swappable)))]}
        return "end_turn", {}

    d = {"card": c["uid"]}
    k = c["kind"]
    if k in ("affliction", "wild", "necrosis", "outbreak", "transplant"):
        t = random.choice(g.organ_targets_for(p, c))
        d.update(target_pid=t[0], target_organ=t[1])
    elif k == "vaccine":
        pass
    elif k in ("medicine", "miracle"):
        max_n = 1 if k == "medicine" else 2
        affs = [a["uid"] for o in p["organs"] for a in o["afflictions"]]
        d["afflictions"] = random.sample(affs, min(len(affs), random.randint(1, max_n)))
    elif k == "itsalive":
        d["discard_organ"] = random.choice(g.revivable_organs())["uid"]
    elif k in ("sedate", "narcolepsy"):
        d["target_pid"] = random.choice(g.opponents(p))["id"]
    elif k == "cold":
        opps = [q for q in g.opponents(p) if q["hand"]]
        d["target_pid"] = random.choice(opps)["id"]
    return "play", d


def run(mode, n_players, seed, n_full, n_adv):
    random.seed(seed)
    g = Game("TEST")
    ps = [g.add_player(f"P{i}") for i in range(n_players)]
    g.set_options(ps[0]["id"], {"mode": mode, "apply_preset": True})
    g.start(g.host)
    counts = {len(p["organs"]) for p in g.players}
    assert len(counts) == 1, f"Uneven organ deal: {counts}"
    steps = 0
    while g.phase == "play":
        steps += 1
        if steps > 25000:
            raise RuntimeError(f"game did not finish (mode={mode}, players={n_players}, seed={seed})")
        total = (
            len(g.deck) + len(g.discard) + len(g.exile)
            + sum(len(p["hand"]) + len(p.get("vaccine_cards", [])) for p in g.players)
            + sum(len(o["afflictions"]) for p in g.players for o in p["organs"])
            + (1 if g.pending else 0)
            + (1 if g.research_prompt else 0)
        )
        expected = n_full if g.options["use_wilds"] else n_adv
        assert total == expected, (total, expected, steps, mode, seed)
        organs = sum(len(p["organs"]) for p in g.players) + len(g.organ_discard) + len(g.organ_box)
        assert organs == 24, organs

        if g.pending:
            el = [e for e in g.eligible_blockers() if e not in g.pending["passed"]]
            if el:
                g.dispatch(el[0], "react", {"rid": g.pending["id"], "block": random.random() < 0.3})
            else:
                g.pending["deadline"] = 0
                g.progress()
            continue
        if g.audit_prompt:
            ap = g.audit_prompt
            picks = {}
            for qid in ap["targets"]:
                q = g.P(qid)
                if q["alive"] and q.get("cryo", 0) <= 0 and q["hand"]:
                    picks[qid] = random.choice(q["hand"])["uid"]
            g.dispatch(ap["actor"], "audit", {"picks": picks})
            continue
        if g.research_prompt:
            rp = g.research_prompt
            avail = g.researchable_cards()
            g.dispatch(rp["actor"], "research", {"card": random.choice(avail)["uid"]})
            continue
        if g.prompt:
            pr = g.prompt
            p = g.P(pr["actor"])
            if not g._prompt_still_valid(pr, p):
                g.progress()
                continue
            if pr["kind"] == "metastasis":
                q = g.P(pr["target_pid"])
                opts = [(q["id"], o["uid"]) for o in q["organs"] if o["uid"] != pr["exclude"]]
            else:
                opts = [(q["id"], o["uid"]) for q in g.opponents(p) for o in q["organs"]]
            if opts and random.random() < 0.7:
                t = random.choice(opts)
                rc = next(c for c in p["hand"] if c["kind"] == pr["kind"])
                g.dispatch(p["id"], "prompt", {"card": rc["uid"], "target_pid": t[0], "target_organ": t[1]})
            else:
                g.dispatch(p["id"], "prompt", {"skip": True})
            continue
        if g.poison_queue:
            q = g.P(g.poison_queue[0]["pid"])
            g.dispatch(q["id"], "poison", {"organ": random.choice(q["organs"])["uid"]})
            continue
        if g.turn_over or g.is_incapacitated(g.current()):
            g.progress()
            continue

        # Czasem losowy inny gracz zagra kartę Natychmiastową 🔥 poza swoją turą!
        played_oot = False
        if random.random() < 0.08:
            others = [q for q in g.alive() if q["id"] != g.current()["id"] and not g.is_incapacitated(q)]
            random.shuffle(others)
            for q in others:
                insts = [c for c in q["hand"] if c.get("instant") and g.playable(q, c)]
                if insts:
                    c = random.choice(insts)
                    d = {"card": c["uid"]}
                    if c["kind"] == "outbreak":
                        t = random.choice(g.organ_targets_for(q, c))
                        d.update(target_pid=t[0], target_organ=t[1])
                    elif c["kind"] == "narcolepsy":
                        d["target_pid"] = random.choice(g.opponents(q))["id"]
                    g.dispatch(q["id"], "play", d)
                    played_oot = True
                    break
        if played_oot:
            continue

        cur = g.current()
        a, d = legal_move(g, cur)
        try:
            g.dispatch(cur["id"], a, d)
        except GameError as e:
            raise RuntimeError(f"legal move rejected: {a} {d} -> {e}")
        g.view(cur["id"])
    return steps, g


if __name__ == "__main__":
    n_full, n_adv = verify_deck_and_images()
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    for mode in ("normal", "advanced"):
        tot = 0
        for s in range(N):
            steps, g = run(mode, 2 + s % 5, s, n_full, n_adv)
            tot += steps
        print(f"{mode}: {N} games OK, avg {tot / N:.0f} steps")
