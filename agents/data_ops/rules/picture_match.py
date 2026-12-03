"""Pictures: is a product's picture there under another name, what a picture left in the FTP pictures folder says, and
which item codes are versions of one base item (Kylor's read of the 11-20d pages, rule 7a and 7b; plan/tasks/PLUMBING.md,
last section). Every matching rule lives here, in one function each, with unit tests (rules/test_picture_match.py).
Nothing here names a client: every rule reads the client's own products file, its FTP listing and eCat's picture record.

How eCat matches a picture to a product (supercat_server origin/master 2989a5e11, git show only):
- the products file's ImageFileName column names the pictures, comma-separated; each name is forced to .jpg
  (Images.force_jpg_extension, app/models/images.rb:190-194; product_importer_orig.rb:509-513, transforms.rb:102-109);
- a blank column names no picture, and nothing else gives one: there is no default by item code
  (products_missing_images says "product record doesn't specify an image file name", app/models/images.rb:46-53);
- a picture is found by its name without case (ProductImage.for_org_id_filename, app/models/product_image.rb:9-12);
  an uploaded picture keeps its own name with its extension in lower case (product_image.rb:66-72, images.rb:196-201),
  so a picture uploaded as .png is never the .jpg the products file asks for;
- the pictures folder takes only .jpg, .png, .gif, .tif and .tiff (OrgImporter.valid_image_extension?,
  app/models/importer/org_importer.rb:1439-1443): any other name waits there and is never read;
- a picture eCat can't process is renamed <name>.failed in the folder (org_importer.rb:574, 1712, 1723);
- a picture name with a slash or a bracket is refused for a product (Product::VALID_IMAGE_REGEX, product.rb:73).
"""

from __future__ import annotations

import re

VALID_EXT = (".jpg", ".png", ".gif", ".tif", ".tiff")  # org_importer.rb:1439-1443
OTHER_PICTURE_EXT = (".jpeg", ".jpe", ".bmp", ".webp", ".heic", ".jfif", ".psd")  # pictures the folder never reads
CODE = {
    "force_jpg": "app/models/images.rb:190-194",
    "no_default": "app/models/images.rb:46-53",
    "no_case": "app/models/product_image.rb:9-12",
    "upload_name": "app/models/product_image.rb:66-72",
    "valid_ext": "app/models/importer/org_importer.rb:1439-1443",
    "failed": "app/models/importer/org_importer.rb:574, 1712, 1723",
    "refused_name": "app/models/product.rb:73",
}
# One suffix token after the item code: a number (_1, -1, _01, _100), a letter or two with an optional number (_A, -B,
# _W1, _L2), as picture names add for a second view. One token only: "-77_1" after a code is another finish's picture.
SUFFIX = re.compile(r"[-_ ](?:\d{1,3}|[a-z]{1,2}\d{0,2})")
KIND_RANK = ("same", "extension", "spaces", "code", "suffix")


SHOWN_EXT = (".jpg", ".jpeg", ".png", ".gif")  # what the iPad shows; a .tif or .psd under the right name still shows nothing


def force_jpg(name: str) -> str:
    """eCat's Images.force_jpg_extension: a name with another extension is asked for as .jpg."""
    if len(name) < 4 or name.endswith(".jpg") or not re.search(r"\.[^.]+$", name):
        return name
    return re.sub(r"\.[^.]+$", ".jpg", name)


def split_ext(name: str) -> tuple[str, str]:
    m = re.match(r"^(.*?)(\.[A-Za-z0-9]{2,4})?$", name)
    return m.group(1), (m.group(2) or "")


def norm(stem: str) -> str:
    """A stem as the matching reads it: lower case, spaces and underscores read as dashes."""
    return re.sub(r"[ _]", "-", stem.strip().lower())


def code_stems(code: str) -> list[str]:
    """The stems a picture named for this item code can have: the code itself, and where the code holds a "/" (which a
    picture name can't, product.rb:73) the code with it read as a dash or left out."""
    c = norm(code)
    return list(dict.fromkeys([c, c.replace("/", "-"), c.replace("/", "")] if "/" in c else [c]))


def _other_code(stem_n: str, own: set[str], codes: set[str]) -> bool:
    """The picture stem is another product's item code, or another product's code plus one suffix: its picture, not
    this one's."""
    for c in codes:
        if c in own or not stem_n.startswith(c):
            continue
        rest = stem_n[len(c):]
        if rest == "" or SUFFIX.fullmatch(rest):
            if len(c) > max(len(o) for o in own):
                return True
    return False


def same_version(code: str, name: str) -> bool:
    """A candidate picture can be this version's: for a code with option or fabric parts after a slash
    (1913-075/Pumice), a picture whose name adds words after the base code must carry one of those parts (1913-075_Pumice,
    not 1913-075_AgedBarrel). A code without a slash, or a picture named for the base alone, always can."""
    if "/" not in code:
        return True
    base, rest = code.split("/", 1)
    parts = [norm(x) for x in rest.split("/") if len(norm(x)) >= 3]
    stem = norm(split_ext(name)[0])
    nb = norm(base)
    extra = stem[len(nb):] if stem.startswith(nb) else stem
    if not re.search(r"[a-z]{3,}", extra) or not parts:
        return True
    return any(p in stem for p in parts)


def match_picture(code: str, named: list[str], have: list[tuple[str, str]], codes: set[str] | None = None) -> dict | None:
    """The product's picture under another name, or None.

    code   the product's item code
    named  the picture names the products file gives it (empty: none named)
    have   (name, source) for every picture that could be it: eCat's record of pictures it took ("ecat") and the FTP
           pictures folder's leftovers ("ftp")
    codes  every item code in the products file, normalised (norm): a picture named for another product is that
           product's, never this one's

    Returns {"have": name, "source": src, "kind": kind, "want": the name the products file asks for or None, "by":
    "want" when the name is the named picture's own (rename it to the named one) or "code" when it is named for the
    item code (name it in the products file instead)}, the best
    by KIND_RANK, then the shorter name, then eCat before the folder, then by name. Kinds:
      same       the name the products file asks for, without case (eCat has it: the product should show it)
      extension  that name with another extension (.png, .JPEG, .tif): the products file asks for .jpg
      spaces     that name with spaces or underscores where it has dashes (or the other way)
      code       a picture named for the item code itself
      suffix     the code, or the named picture's stem, plus a suffix (_1, -1, _A, _W1)"""
    codes = codes or set()
    own = set(code_stems(code))
    wants = [force_jpg(n.strip()) for n in named if n.strip()]
    want = wants[0] if wants else None
    best = None
    for name, src in have:
        stem, ext = split_ext(name)
        sn = norm(stem)
        kind, by = None, "want"
        if want:
            wstem, wext = split_ext(want)
            if name.lower() == want.lower():
                kind = "same"
            elif stem.lower() == wstem.lower():
                kind = "extension"
            elif sn == norm(wstem):
                kind = "spaces"
            elif sn.startswith(norm(wstem)) and SUFFIX.fullmatch(sn[len(norm(wstem)):]):
                kind = "suffix"
        if kind is None:
            by = "code"
            for c in own:
                if sn == c:
                    kind = "code"
                elif sn.startswith(c) and SUFFIX.fullmatch(sn[len(c):]):
                    kind = "suffix"
                if kind:
                    break
        if kind is None or ext.lower() not in VALID_EXT + (OTHER_PICTURE_EXT if src == "ftp" else ()):
            continue
        if ext.lower() not in VALID_EXT and kind == "same":  # never read by the folder: it needs its .jpg name
            kind = "extension"
        if kind in ("suffix", "code") and _other_code(sn, own, codes):
            continue
        key = (KIND_RANK.index(kind), len(name), 0 if src == "ecat" else 1, name)
        if best is None or key < best[0]:
            best = (key, {"have": name, "source": src, "kind": kind, "want": want, "by": by})
    return best[1] if best else None


# ------------------------------------------------------------------------------------------------ the folder's leftovers

def leftover(name: str, size: int) -> dict:
    """What a file left in the FTP pictures folder says, from its name and size alone. Returns {"why", "fix", "code"}:
      empty      a .failed picture of 0 bytes: the upload carried nothing; upload it again
      brackets   a .failed picture whose name has a slash or a bracket: eCat refuses that name for a product
                 (product.rb:73); rename it without them and upload it again
      failed     any other .failed picture: eCat couldn't process it (org_importer.rb:574, 1712); open it, save it
                 again as a .jpg and upload it under the same name
      extension  a picture eCat never reads: its extension isn't one the folder takes (.jpeg, .bmp, .webp ...);
                 rename it to .jpg
      not_picture  a file that isn't a picture at all (a .csv in the pictures folder): it is never read there
      waiting    a picture eCat takes, not yet picked up"""
    if name.endswith(".failed"):
        base = name[: -len(".failed")]
        if size == 0:
            return {"why": "empty", "base": base, "code": CODE["failed"]}
        if re.search(r"[/()]", base):
            return {"why": "brackets", "base": base, "code": CODE["refused_name"]}
        return {"why": "failed", "base": base, "code": CODE["failed"]}
    _stem, ext = split_ext(name)
    if ext.lower() in VALID_EXT:
        return {"why": "waiting", "base": name, "code": CODE["valid_ext"]}
    if ext.lower() in OTHER_PICTURE_EXT:
        return {"why": "extension", "base": name, "code": CODE["valid_ext"]}
    return {"why": "not_picture", "base": name, "code": CODE["valid_ext"]}


def rename_to(base: str) -> str:
    """The name a leftover picture should carry: .jpg, without the brackets eCat refuses."""
    stem, _ext = split_ext(base)
    stem = re.sub(r"\s*\([^)]*\)\s*", " ", stem).strip()
    stem = re.sub(r"[/()]", "-", stem)
    return stem + ".jpg"


# ------------------------------------------------------------------------------------------------ option combinations

# Words a description uses for an accessory or a spare part rather than a product of its own (general furniture and
# lighting words; no client's list)
PART_WORDS = re.compile(r"\b(?:parts?|accessor(?:y|ies)|replacement|kit|hardware|swatch(?:es)?|samples?)\b", re.I)


def base_of(code: str, codes) -> tuple[str, str] | None:
    """The base item a code is a version of, from the code alone: (base, how).
      slash   the part before a "/" (a base plus an option or fabric code: 0040-007NW/0371-91)
      suffix  another item code in the same products file, plus a separator and a short tail (225221KE-S4 of
              225221KE); the longest such code wins
    codes: the products file's item codes (a set, or a dict of lower case code -> code)."""
    if "/" in code:
        b = code.split("/", 1)[0].strip()
        return (b, "slash") if b else None
    lower = codes if isinstance(codes, dict) else {c.lower(): c for c in codes}
    c = code.lower()
    for i in range(len(c) - 1, 2, -1):
        if c[i] in "-_ ." and len(c) - i <= 14 and c[:i] in lower and c[:i] != c:
            return lower[c[:i]], "suffix"
    return None


def families(products: dict[str, dict], missing: list[str]) -> dict:
    """Of the products without a picture, the ones that are versions of one base item, grouped under it, and the ones
    whose description says accessory or part. products: code -> {"desc": str, "named": [picture names]}, the whole
    products file. Returns {"groups": [{"base", "how", "codes", "donor", "picture"}], "parts": [codes]}: a group's donor
    is the base itself, or else a version of it, that has a picture named (the one with the same description first), and
    picture is that picture's name; None when no version has one."""
    codes = set(products)
    lower = {c.lower(): c for c in codes}
    miss = set(missing)
    base = {c: (base_of(c, lower) or ("",))[0] for c in codes}
    by_base: dict[str, dict] = {}
    for c in missing:
        b = base_of(c, lower)
        if b:
            by_base.setdefault(b[0], {"base": b[0], "how": b[1], "codes": []})["codes"].append(c)
    by_sib: dict[str, list] = {}
    for c in codes:
        by_sib.setdefault(base[c], []).append(c)
        by_sib.setdefault(c, []).append(c)
    groups = []
    for b, g in sorted(by_base.items(), key=lambda x: (-len(x[1]["codes"]), x[0])):
        if len(g["codes"]) < 2 and b not in codes:  # one code under a base no product has: not a family
            continue
        sibs = [c for c in by_sib.get(b, []) if c not in miss]
        descs = {(products.get(c) or {}).get("desc", "").strip().lower() for c in g["codes"]}
        sibs.sort(key=lambda c: (c != b, (products[c].get("desc") or "").strip().lower() not in descs, c))
        donor = next((c for c in sibs if products[c].get("named")), None)
        g.update(codes=sorted(g["codes"]), donor=donor,
                 picture=force_jpg(products[donor]["named"][0]) if donor else None)
        groups.append(g)
    grouped = {c for g in groups for c in g["codes"]}
    parts = sorted(c for c in missing if c not in grouped and PART_WORDS.search((products.get(c) or {}).get("desc") or ""))
    return {"groups": groups, "parts": parts}
