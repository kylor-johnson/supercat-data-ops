"""Unit tests for rules/picture_match.py (rule 7a and 7b): every matching rule, its seeded wrong case and its opposite.
Pseudonymised names only.

    python3 -I agents/data_ops/rules/test_picture_match.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import picture_match as PM  # noqa: E402


def run() -> list[str]:
    bad = []

    def eq(what, got, want):
        if got != want:
            bad.append(f"{what}: got {got!r}, want {want!r}")

    m = PM.match_picture
    E = "ecat"
    # the products file names a picture: eCat matches without case, so the same name in other case is "same"
    eq("same without case", (m("AB-1", ["AB-1.jpg"], [("ab-1.JPG", E)]) or {}).get("kind"), "same")
    # a .png uploaded for a .jpg the file names: eCat asks for .jpg (force_jpg), so it is an extension mismatch
    eq("extension", (m("AB-1", ["AB-1.png"], [("AB-1.png", E)]) or {}).get("kind"), "extension")
    eq("extension, .jpeg in the folder", (m("AB-1", ["AB-1.jpg"], [("AB-1.jpeg", "ftp")]) or {}).get("kind"), "extension")
    eq("a .jpeg is never in eCat's record", m("AB-1", ["AB-1.jpg"], [("AB-1.jpeg", E)]), None)
    eq("extension, .tif", (m("AB-1", ["AB-1.jpg"], [("AB-1.tif", E)]) or {}).get("kind"), "extension")
    eq("spaces", (m("AB-1", ["AB-1 X.jpg"], [("AB-1-X.jpg", E)]) or {}).get("kind"), "spaces")
    eq("underscores", (m("AB-1", ["AB_1.jpg"], [("AB-1.jpg", E)]) or {}).get("kind"), "spaces")
    eq("suffix _1", (m("AB-1", ["AB-1.jpg"], [("AB-1_1.jpg", E)]) or {}).get("kind"), "suffix")
    eq("suffix -A", (m("AB-1", [], [("AB-1-A.jpg", E)]) or {}).get("kind"), "suffix")
    eq("another finish is not a suffix", m("AB-1", ["AB-1-78_1.jpg"], [("AB-1-77_1.jpg", E)]), None)
    eq("rename to the named picture", (m("AB-1", ["AB-1 X.jpg"], [("AB-1-X.jpg", E)]) or {}).get("by"), "want")
    eq("name the code's picture instead", (m("AB-1", ["promo.jpg"], [("AB-1_1.jpg", E)]) or {}).get("by"), "code")
    eq("suffix _W1", (m("AB-1", [], [("AB-1_W1.jpg", E)]) or {}).get("kind"), "suffix")
    eq("code itself", (m("AB-1", [], [("ab-1.jpg", E)]) or {}).get("kind"), "code")
    eq("code itself, another name in the file", (m("AB-1", ["AB-1-X-Y_1.jpg"], [("AB-1.jpg", E)]) or {}).get("kind"), "code")
    eq("code with a slash read as a dash", (m("AB-1/C2", [], [("AB-1-C2.jpg", E)]) or {}).get("kind"), "code")
    # the best wins: the same name over a suffix, a shorter name over a longer one
    eq("best", (m("AB-1", ["AB-1.jpg"], [("AB-1_2.jpg", E), ("AB-1.JPG", E)]) or {}).get("have"), "AB-1.JPG")
    eq("shorter", (m("AB-1", [], [("AB-1_10.jpg", E), ("AB-1_1.jpg", E)]) or {}).get("have"), "AB-1_1.jpg")
    # seeded wrong cases: none of these is the product's picture
    eq("another product's code", m("AB-1", [], [("AB-12.jpg", E)]), None)
    eq("a long tail is not a suffix", m("AB-1", [], [("AB-1_Front_Angle_Honey.jpg", E)]), None)
    eq("another product's picture with a suffix", m("AB-1", [], [("AB-1-S4_SP.jpg", E)], {"ab-1", "ab-1-s4"}), None)
    eq("a picture of a version, not of the base", m("AB-1", [], [("AB-1-S4.jpg", E)], {"ab-1", "ab-1-s4"}), None)
    eq("not a picture eCat reads", m("AB-1", [], [("AB-1.csv", E)]), None)
    eq("nothing", m("AB-1", ["AB-1.jpg"], []), None)
    eq("want is the forced .jpg", (m("AB-1", ["AB-1.png"], [("AB-1_1.jpg", E)]) or {}).get("want"), "AB-1.jpg")

    # the folder's leftovers
    L = PM.leftover
    eq("empty .failed", L("AB-1.jpg.failed", 0)["why"], "empty")
    eq("brackets .failed", L("AB-1 (2).jpg.failed", 500)["why"], "brackets")
    eq("other .failed", L("AB-1.jpg.failed", 500)["why"], "failed")
    eq(".jpeg never read", L("AB-1.jpeg", 500)["why"], "extension")
    eq("a .csv in the pictures folder", L("products.csv", 500)["why"], "not_picture")
    eq("a .jpg waiting", L("AB-1.jpg", 500)["why"], "waiting")
    eq("rename", PM.rename_to("AB-1 (2).jpeg"), "AB-1.jpg")

    # option combinations (7b)
    prods = {"B-1": {"desc": "Chair", "named": ["B-1.jpg"]},
             "B-1/F1": {"desc": "Chair", "named": []}, "B-1/F2": {"desc": "Chair", "named": []},
             "P-9/F1": {"desc": "Throw Pillow", "named": []}, "P-9/F2": {"desc": "Throw Pillow", "named": []},
             "P-9/F3": {"desc": "Throw Pillow", "named": ["P9-F3.jpg"]},
             "S-5": {"desc": "Sofa", "named": []}, "S-5-S2": {"desc": "Sofa set", "named": []},
             "S-5-S3": {"desc": "Sofa set", "named": []},
             "K-7": {"desc": "Replacement glass shade", "named": []},
             "G-8": {"desc": "Glass shade pendant", "named": []},
             "Z-1": {"desc": "Table", "named": []}}
    f = PM.families(prods, ["B-1/F1", "B-1/F2", "P-9/F1", "P-9/F2", "S-5-S2", "S-5-S3", "K-7", "G-8", "Z-1"])
    g = {x["base"]: x for x in f["groups"]}
    eq("slash family", g.get("B-1", {}).get("codes"), ["B-1/F1", "B-1/F2"])
    eq("its donor is the base", g.get("B-1", {}).get("donor"), "B-1")
    eq("donor from a sibling", g.get("P-9", {}).get("picture"), "P9-F3.jpg")
    eq("suffix family", g.get("S-5", {}).get("codes"), ["S-5-S2", "S-5-S3"])
    eq("no donor", g.get("S-5", {}).get("donor"), None)
    eq("parts by description", f["parts"], ["K-7"])
    eq("a lone code is no family", "Z-1" in {c for x in f["groups"] for c in x["codes"]}, False)
    eq("base of a code that only starts like another", PM.base_of("AB-12", {"AB-1", "AB-12"}), None)
    return bad


def main() -> int:
    bad = run()
    for b in bad:
        print("FAIL " + b)
    print(f"PICTURE MATCH: {'FAIL' if bad else 'PASS'} ({len(bad)} failures)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
