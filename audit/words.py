# audit/words.py
"""All sentences a person reads come from templates/LANGUAGE/sentences.toml. AI never writes them."""
import tomllib
from functools import cache
from jinja2 import Environment, StrictUndefined
from audit.settings import ROOT

ENV = Environment(undefined=StrictUndefined)   # a missing value stops the text; report.py makes it safe for a page


@cache
def sentences(language: str = "en") -> dict:
    return tomllib.loads((ROOT / "templates" / language / "sentences.toml").read_text(encoding="utf-8"))


def say(key: str, language: str = "en", **values) -> str:
    group, name = key.split(".")
    return ENV.from_string(sentences(language)[group][name]).render(**values)


def approved_by(language: str = "en") -> str:
    return sentences(language)["about"]["approved_by"]


def clock(t) -> str:
    return "" if t is None else f"{int(t // 60)}:{int(t % 60):02d}"
