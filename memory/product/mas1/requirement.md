# MAS1 — Flat-type master library (reuse across towers and projects) · Add / Edit / Delete at every entry point

Version: mas1 (Dec 15 2026). Overview: [../overview.md](../overview.md) · Owner feedback: [../owner_feedback_meeting.md](../owner_feedback_meeting.md).

## Owner's words
"One model flat can be applied to a lot of other flats in that tower, or maybe in a lot of projects also. Model flat should not be created at that place. It should come from the master. There should be a place where I will create a flat, and then, while adding a flat type, I will just select from the master… Think deep, think flexible, think best." · "I do not see the edit button, add button, or delete button anywhere at all at the entry points."

## Facts (explore, Dec 14)
Masters: sites → towers → floors → units → `layouts` (flat types, 141). Each layout is tied to one `site_id`; flat types are created inside a project. Looks (HOT1), fitted options (FIT1), film links and plans (PRES1) hang off the flat type.

## Functional requirements
### Flat-type master library
- REQ-859 [always] The system shall keep one "Flat types" master library, independent of any project, where Owner / Designer create, edit and archive flat types (name, BHK, carpet area, rooms with sizes, doors / windows, 2D plan, 3D views).
- REQ-860 [always] The system shall keep every existing flat type working, listing the project it came from as "first used in".
- REQ-861 [event] When staff add a flat (or many flats) to a tower, the system shall let them pick its flat type from the master by search (name, BHK, area) instead of creating one there.
- REQ-862 [always] The system shall let one flat type be used by any number of flats in any towers and projects.
- REQ-863 [always] The system shall show on each flat type "Used by N flats in M projects", with the list.
- REQ-864 [event] When staff edit a flat type used by flats, the system shall warn "This changes N flats in M projects" and save it as a new plan revision, never changing chosen designs or frozen PDFs.
- REQ-865 [event] When staff press "Duplicate as new type", the system shall copy the flat type (rooms, plans) under a new name for a variant.
- REQ-866 [always] The system shall let staff mark a flat as a mirror of its flat type.
- REQ-867 [always] The system shall keep looks, fitted options, film links and plans flowing to every flat that uses the flat type, in every project.
### Add / Edit / Delete everywhere
- REQ-868 [always] The system shall show Add, Edit and Delete at each entry point: Projects, Towers, Floors, Flats, Flat types, Families, Films, Library items, Pictures, Mood boards / posters, People — for roles allowed to change them.
- REQ-869 [event] When staff delete something, the system shall archive it with "Undo" in the message and list it under "Recently deleted" for restore.
- REQ-870 [unwanted] If the thing is in use (e.g. a flat type used by flats, a flat with a family, a film linked to flats, an item in a confirmed Selection), then the system shall refuse and say where it is used.
- REQ-871 [always] The system shall keep the role rules of each module for who may add, edit and delete.
### All
- REQ-872 [always] The system shall build in the LG kit (light, no green), make no paid AI call, and keep HOT1 / FIT1 / PRES1–4 behaviour, chosen designs, active looks and frozen PDFs unchanged.

## Quality
```
Q-778  Tag: Reuse.Flow      Scale: flats of a reused flat type (in a 2nd project) missing looks / fitted options / film links / plans   Meter: script after reuse in 2 projects   Must: 0   Plan: 0
Q-779  Tag: Data.Safe       Scale: existing flat types, flats, families, chosen designs, active looks, frozen PDFs changed by the migration   Meter: before/after diff   Must: 0 (except new "first used in" / usage fields)   Plan: 0
Q-780  Tag: Ease.AddFlat    Scale: taps to add a flat to a tower using a master flat type   Meter: e2e   Must: ≤5   Plan: 4
Q-781  Tag: CRUD.Coverage   Scale: entry points (11 listed) missing Add, Edit or Delete for an allowed role   Meter: UI audit per role   Must: 0   Plan: 0
Q-782  Tag: Delete.Safe     Scale: in-use records deletable / archived records not restorable   Meter: e2e on 6 in-use cases + 6 restores   Must: 0   Plan: 0
Q-783  Tag: Speed.Library   Scale: s to open and search the flat-type library (141+ types)   Meter: 5 runs   Must: ≤1.0   Plan: ≤0.5
```
