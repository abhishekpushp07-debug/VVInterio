"""CUR1 step 4: targeted free sourcing for weak rooms / Indian styles (curation env). Same sourcing gates as pictures_job; the v2 auto-apply + dedupe are
skipped (they may touch shown pictures) — new Candidates go through cur1.py gates + visual sheets instead. Resumable (job cursor in db.picture_jobs)."""
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import pictures_job as J  # noqa: E402

ROOMS = {"pooja": ["pooja room", "mandir unit", "puja room design", "home temple mandir", "wooden pooja unit", "puja corner home", "mandir design"],
         "utility": ["laundry room", "utility room", "washing machine cabinet", "laundry cabinet home", "utility area"],
         "balcony": ["balcony garden", "balcony seating", "small balcony decor", "terrace garden home", "apartment balcony"],
         "ceiling": ["false ceiling living room", "gypsum ceiling design", "cove lighting ceiling", "wooden ceiling living room"],
         "foyer": ["entryway console", "entrance hall home", "foyer design", "shoe cabinet entrance"],
         "tv_wall": ["tv unit", "tv wall panel", "tv cabinet living room"]}
STYLES = {"kerala": ["kerala home interior", "kerala traditional house interior", "nalukettu courtyard", "kerala wooden house"],
          "chettinad": ["chettinad house interior", "athangudi tiles", "chettinad mansion"],
          "rajasthani": ["rajasthani interior", "jaipur haveli interior", "jharokha window", "jaali screen interior"],
          "indian-traditional": ["indian traditional living room", "indian home interior", "indian traditional bedroom", "carved wooden swing jhula"],
          "indo-boho": ["boho living room", "bohemian bedroom", "indian boho decor", "boho balcony"]}


ROUND2 = {"rooms": {"pooja": ["pooja room design", "puja room", "mandir for home", "marble mandir", "wooden mandir", "temple room home", "pooja cabinet",
                             "home altar hindu", "brass diya mandir", "pooja niche"]},
          "styles": {"kerala": ["kerala interior", "kerala style living room", "kerala house hall", "red oxide floor", "kerala heritage home", "tharavad"],
                     "chettinad": ["chettinad interior", "chettinad living room", "karaikudi house", "athangudi floor", "chettinad pillars"],
                     "rajasthani": ["rajasthani living room", "haveli interior", "rajasthani bedroom", "jodhpur interior", "rajasthan palace room"],
                     "indian-traditional": ["indian living room", "indian bedroom interior", "traditional indian home", "indian ethnic decor", "carved wooden furniture india"]}}


def plan2():
    rows = [{"style": None, "room": r, "q": q, "short": q} for r, qs in ROUND2["rooms"].items() for q in qs]
    return rows + [{"style": s, "room": "living", "q": q, "short": q} for s, qs in ROUND2["styles"].items() for q in qs]


ROUND3 = {"rooms": {"pooja": ["household shrine india", "hindu home shrine", "puja ghar", "home mandir wall", "ganesha shrine home", "prayer room india",
                             "altar room house india", "diya shelf prayer corner"]},
          "styles": {"kerala": ["kerala house living room", "nalukettu interior", "kerala bedroom wooden", "traditional kerala home inside", "padmanabhapuram palace interior"],
                     "chettinad": ["chettinad home hall", "chettinad bedroom", "kanadukathan mansion interior", "chettinad courtyard pillars"],
                     "indian-traditional": ["indian traditional interior", "indian heritage home interior", "indian brass decor living room",
                                            "traditional indian dining room", "indian wooden jhoola living room"]}}


def plan3():
    rows = [{"style": None, "room": r, "q": q, "short": q} for r, qs in ROUND3["rooms"].items() for q in qs]
    return rows + [{"style": s, "room": "living", "q": q, "short": q} for s, qs in ROUND3["styles"].items() for q in qs]


def plan():
    rows = [{"style": None, "room": r, "q": q, "short": q} for r, qs in ROOMS.items() for q in qs]
    rows += [{"style": s, "room": "living", "q": q, "short": q} for s, qs in STYLES.items() for q in qs]
    return rows


if __name__ == "__main__":
    orig = J.settings
    J.settings = lambda: {**orig(), "pre_approval": False}
    rnd = sys.argv[2] if len(sys.argv) > 2 else "round1"
    job, pl = {"round1": ("cur1_src", plan), "round2": ("cur1_src2", plan2), "round3": ("cur1_src3", plan3)}[rnd]
    print(J.run(job, pl(), target_new=int(sys.argv[1]) if len(sys.argv) > 1 else 400))
