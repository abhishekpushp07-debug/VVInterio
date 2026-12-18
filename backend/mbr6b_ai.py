"""BC2c (CTO): PORTRAIT / square AI photos for room-board slots (mbr6/needs.json). Own Owner switch "mbr6b" (default OFF, OFF after each batch),
own ledger kind "mbr6b_image", own hard cap ₹800. Same guard as VIBE2/VIBE3/MBR6: never under tests, switch on, next call stays under the cap."""
import vibe2_ai as _A

KIND, SWITCH, CAP_INR = "mbr6b_image", "mbr6b", 800.0
SOURCE, CREDIT, LICENCE, per_image = _A.SOURCE, _A.CREDIT, _A.LICENCE, _A.per_image


async def spend():
    return await _A.spend(KIND, CAP_INR)


async def switch(on):
    await _A.switch(on, SWITCH)


async def guard():
    await _A.guard(KIND, SWITCH, CAP_INR)


async def gen(prompt, tag, canvas=None):
    return await _A.gen(prompt, tag, KIND, SWITCH, CAP_INR, canvas)
