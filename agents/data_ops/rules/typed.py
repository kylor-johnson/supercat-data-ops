"""Typed facts for a rule's sentences (moved from rules/bc_do_11_customers_refused.py, main track step 1, so A1 and
CR1 share one shape). A Book is the facts dict templates fill from, with the typed registry (rules/facts.py) behind
every value; Book.say() fills a template and returns a Said: the sentence with the fact ids it cites, for the claim
check (rules/claim_check.py)."""

from __future__ import annotations

from common import fill
from facts import Registry


class CardFailed(ValueError):
    """The claim check dropped a part check.yml marks required: the card is not shown."""


class Said(str):
    cites: tuple = ()


def said(text: str, cites) -> Said:
    s = Said(text)
    s.cites = tuple(dict.fromkeys(cites))
    return s


class Book:
    """The facts dict the templates fill from, with the typed registry behind every value in it."""

    def __init__(self, as_of: str, org: str):
        self.reg, self.facts, self.alias, self.as_of, self.org = Registry(), {}, {}, as_of, org

    def _set(self, path: str, shown) -> None:
        node = self.facts
        *head, last = path.split(".")
        for k in head:
            node = node.setdefault(k, {})
        node[last] = shown

    def put(self, path: str, shown, *, raw=None, fid: str | None = None, kind: str, metric: str, scope: str,
            source: str, as_of: str | None = None, name: str | None = None, frm: str | None = None) -> None:
        fid = fid or path
        if fid not in self.reg:
            period = {"as_of": as_of or self.as_of, **({"from": frm} if frm else {})}
            self.reg.register(id=fid, value=shown if raw is None else raw, subject_kind=kind,
                              subject_name=name or self.org, metric=metric, scope=scope, period=period, source=source)
        self.alias[path] = fid
        self._set(path, shown)

    def word(self, path: str, shown) -> None:
        """Grammar the templates need (plural words, pronouns): never a fact, so it can't carry a digit."""
        if any(c.isdigit() for c in str(shown)) and not isinstance(shown, Said):
            raise ValueError(f"a word with a digit must be a fact: {path}={shown!r}")
        self.alias.pop(path, None)
        self._set(path, shown)

    def get(self, path: str):
        node = self.facts
        for k in path.split("."):
            node = node[k]
        return node

    def say(self, text: str, extra=()) -> Said:
        out, used = fill(text, self.facts)
        cites = list(extra)
        for p in used:
            v = self.get(p)
            if isinstance(v, Said):
                cites += v.cites
            if p in self.alias:
                cites.append(self.alias[p])
        return said(out, cites)


def join(parts, sep: str = "") -> Said:
    """Concatenate Said pieces, keeping every cite."""
    cites = [c for p in parts for c in getattr(p, "cites", ())]
    return said(sep.join(str(p) for p in parts), cites)
