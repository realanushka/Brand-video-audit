# audit/models.py
from datetime import date
from typing import Any, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator

Source = Literal["speech", "screen", "visual", "caption", "sound", "gemini"]     # gemini: only a proof for a person; no code rule reads it
PERSON_CHECKS = {"paid_label", "claim", "product", "visual", "music", "other_brand"}


class Strict(BaseModel):
    """A field name we do not know is an error. A typing mistake is never ignored."""
    model_config = ConfigDict(extra="forbid")


class Item(Strict):
    """One piece of proof on the timeline."""
    id: str = ""                              # S1, T4, V2, C1, A1; set by timeline.py
    source: Source
    start: Optional[float] = None             # None for a caption
    end: Optional[float] = None
    text: str = ""
    readings: int = 1                         # how many frames or readers agree
    frame: Optional[str] = None               # image file used as proof
    box: Optional[list[int]] = None
    block: bool = False                       # neighbouring screen lines joined, to find split phrases
    replaces: Optional[str] = None            # close look: ID of the older reading


class Coverage(Strict):
    """What one reader did. Only 'done' and 'nothing' let a search count."""
    source: Source
    status: Literal["done",                   # read everything it should
                    "nothing",                # nothing there to read, e.g. silent video
                    "not_given",              # e.g. a draft has no caption yet
                    "wrong_language", "partial", "failed"]
    note: str = ""


class StageResult(Strict):
    """Every stage writes exactly this shape."""
    status: Literal["done", "failed", "skipped"]
    items: list[Item] = Field(default_factory=list)
    coverage: list[Coverage] = Field(default_factory=list)
    data: dict[str, Any] = Field(default_factory=dict)
    error: str = ""
    seconds: float = 0
    versions: dict[str, str] = Field(default_factory=dict)


class Rule(Strict):
    """One hard rule. Rules are data, so a new brand needs no new code."""
    id: str
    version: int = 1
    area: Literal["rules_safety", "product", "brief", "sound_picture"]
    check: Literal["banned_word", "required_word", "exact_code",
                   "paid_label", "claim", "product", "visual", "music", "other_brand", "unread"]
    text: str = ""                            # the rule in plain words, for the report
    words: list[str] = Field(default_factory=list)
    look_for: list[str] = Field(default_factory=list)  # only shown to a person; never a pass or a fail
    ban_type: Literal["word", "claim"] = "word"  # word: banned even in "does not cure"
    expected: Optional[str] = None            # exact code, price or date
    claim: str = ""                           # the plain claim, for Qwen: "The product cures pain."
    where: list[Source] = Field(default_factory=lambda: ["speech", "screen", "caption"])
    # Scope. "all" = everywhere. "unknown" = keep the rule and ask the brand.
    brand: str = "all"
    product: str = "all"
    campaign: str = "all"
    platform: str = "all"
    country: str = "all"
    language: str = "all"
    format: str = "all"                       # reel, story, long_video
    boosted_only: bool = False                # only for paid ads, e.g. words Meta flags
    needs_deal: bool = False                  # only when the creator has a deal with the brand
    valid_from: Optional[date] = None
    valid_until: Optional[date] = None
    source: str                               # where the rule comes from
    status: Literal["confirmed", "unconfirmed"] = "unconfirmed"
    approved_by: Optional[str] = None
    needs_person: bool = False
    critical: bool = True
    fixable: bool = True
    fix_type: Literal["caption", "edit", "voice_over", "reshoot",
                      "ask_brand", "person"] = "edit"

    @model_validator(mode="after")
    def safe(self):
        if self.check in PERSON_CHECKS or self.status == "unconfirmed":
            self.needs_person = True          # cannot be switched off by mistake
        if self.check in {"banned_word", "required_word", "paid_label"} and not self.words:
            raise ValueError("this check needs words")
        if self.check == "exact_code" and not self.expected:
            raise ValueError("this check needs the expected value")
        if self.check == "claim" and not self.claim:
            raise ValueError("this check needs the plain claim")
        return self


class CheckResult(Strict):
    """The answer for one rule. The defaults are the safe ones."""
    rule_id: str
    area: str
    result: Literal["met", "not_met", "unclear", "not_checkable"] = "unclear"
    evidence: Literal["clear", "check_this", "could_not_tell"] = "could_not_tell"
    basis: Literal["code", "ai", "person"] = "code"
    needs_person: bool = False
    critical: bool = True
    fixable: bool = True
    wait_for: Literal["listen", "look", "legal", "proof", "ask_brand"] = "look"
    proof_id: Optional[str] = None
    quote: str = ""
    start: Optional[float] = None
    end: Optional[float] = None
    reason: str = "This check did not run. It is not a pass."
    fix_type: str = "edit"
    review: Optional[Literal["problem", "no_problem"]] = None
    searched: bool = False                    # the search finished, without an error
    names: list[str] = Field(default_factory=list)      # other_brand: every name that the person must decide about
    quiet: Literal["", "nothing_found", "not_read", "reminder", "note"] = ""   # sort_out.py: shown, not asked, never a pass


class Music(Strict):
    """The 11 music questions. None = not answered yet; 'not sure' is allowed."""
    has_music: Optional[str] = None           # 1. music, singing, effects; added later?
    track: Optional[str] = None               # 2. title, artist, label, version
    came_from: Optional[str] = None           # 3. exact library
    covers_recording_and_song: Optional[str] = None      # 4
    licence_holder: Optional[str] = None      # 5. names this brand and campaign?
    platforms_and_countries: Optional[str] = None        # 6. reposts too?
    dates: Optional[str] = None               # 7. start, end, and what happens after
    paid_use: Optional[str] = None            # 8. boosting and ads
    editing_and_credit: Optional[str] = None  # 9
    made_with_ai: Optional[str] = None        # 10. tool, plan, voice consent
    other_voices: Optional[str] = None        # 11. people, TV, film, game


class Form(Strict):
    """What the user must tell us, because the video cannot."""
    state: Literal["draft", "published"]
    speech_languages: list[str]               # e.g. ["en"]
    text_languages: list[str]
    platform: str = "unknown"
    country: str = "unknown"
    format: str = "unknown"
    product: str = "unknown"
    campaign: str = "unknown"
    audience: str = Field(default="unknown", max_length=300)   # who the video is for, in the user's words
    outside_ok: Optional[bool] = None         # True: this video may be sent to Google (for this one video; only used when settings.toml says gemini)
    deal: Literal["paid", "gifted", "commission", "staff_or_family",
                  "none", "unknown"] = "unknown"
    boosted: Optional[bool] = None
    platform_label_on: Optional[bool] = None
    post_link: Optional[str] = None
    caption: Optional[str] = None
    hashtags: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    music: Music = Field(default_factory=Music)
    proof_files: list[str] = Field(default_factory=list)


class Tip(Strict):
    """Optional advice. It is never passed to decide.py."""
    part: str
    proof_id: Optional[str] = None
    quote: str = ""
    start: Optional[float] = None
    end: Optional[float] = None
    text: str
    kind: str = ""                            # which sentence in templates/en/sentences.toml
    by_ai: bool = False                       # AI's idea: the reviewer sees it, the creator message does not


class Point(Strict):
    """One thing that can be better: where, what to do, why, and how we know that it is done."""
    kind: str
    text: str
    why: str
    done: str
    start: Optional[float] = None
    end: Optional[float] = None
    by_ai: bool = False


class Check(Strict):
    """One small question about the story or the audience. 'missing' means: AI did not find it."""
    key: str
    name: str
    state: Literal["found", "missing", "unsure"]
    quote: str = ""
    start: Optional[float] = None
    end: Optional[float] = None
    read: bool = False                        # True: the quote is a line that our own reader read


class Area(Strict):
    """One improvement area. It never changes the decision."""
    key: str
    title: str
    state: Literal["good", "better", "unknown"]
    note: str = ""
    points: list[Point] = Field(default_factory=list)
    checks: list[Check] = Field(default_factory=list)   # only for AI areas
    by: str = ""                              # which AI answered; empty = measured


class Part(Strict):
    name: Literal["hook", "intro", "product", "claim", "ending",
                  "opening", "early", "middle", "other"]
    start: float
    end: float
