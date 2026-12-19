"""Assemble a cube state from photo readings, validate it and solve it."""
from itertools import product

import kociemba

COLOR_TO_FACE = {"W": "U", "R": "R", "G": "F", "Y": "D", "O": "L", "B": "B"}
FACE_TO_COLOR = {v: k for k, v in COLOR_TO_FACE.items()}
ORDER = "URFDLB"  # kociemba facelet order
# (left-visible centre, right-visible centre) in a white-on-top corner view
SIDE_PAIRS = {("G", "R"), ("R", "B"), ("B", "O"), ("O", "G")}


class CubeError(ValueError):
    pass


def rot(g):
    """Rotate a 3x3 grid 90 degrees clockwise."""
    return [list(r) for r in zip(*g[::-1])]


def rotations(g):
    out = []
    for _ in range(4):
        out.append(g)
        g = rot(g)
    return out


def facelets(net):
    return "".join(COLOR_TO_FACE[c] for f in ORDER for row in net[f] for c in row)


def check(net):
    """Return (ok, message)."""
    flat = [c for f in ORDER for row in net[f] for c in row]
    for col in "WYROGB":
        n = flat.count(col)
        if n != 9:
            return False, f"Expected 9 {col} stickers but found {n}."
    for f in ORDER:
        if net[f][1][1] != FACE_TO_COLOR[f]:
            return False, f"The centre of face {f} should be {FACE_TO_COLOR[f]}."
    try:
        kociemba.solve(facelets(net))
    except Exception:
        return False, ("These colors can't form a real cube. A sticker is probably "
                       "misread - please check the highlighted net and fix it.")
    return True, ""


def solve(net):
    ok, msg = check(net)
    if not ok:
        raise CubeError(msg)
    return kociemba.solve(facelets(net)).split()


def _place(photo, base):
    left, right = photo["left"][1][1], photo["right"][1][1]
    if (left, right) not in SIDE_PAIRS:
        raise CubeError(
            f"Side faces seen as {left} (left) and {right} (right). With white on top, "
            "a corner view should show green/red, red/blue, blue/orange or orange/green.")
    base[COLOR_TO_FACE[left]] = photo["left"]
    base[COLOR_TO_FACE[right]] = photo["right"]


def assemble(p1, p2, p3):
    """p1, p2: {'top','left','right'} grids; p3: {'face'} grid. Returns (net, verified)."""
    for p in (p1, p2):
        if p["top"][1][1] != "W":
            raise CubeError("The white-centre face must be on top in photos 1 and 2.")
    if p3["face"][1][1] != "Y":
        raise CubeError("Photo 3 must show the yellow-centre face.")
    base = {}
    _place(p1, base)
    _place(p2, base)
    if set(base) != set("FRBL"):
        raise CubeError("Photos 1 and 2 must show opposite corners (turn the cube 180 degrees).")
    ucands = rotations(p1["top"]) + rotations(p2["top"])
    for u, d in product(ucands, rotations(p3["face"])):
        net = {**base, "U": u, "D": d}
        if check(net)[0]:
            return net, True
    return {**base, "U": p1["top"], "D": p3["face"]}, False
