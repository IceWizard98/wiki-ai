from dataclasses import dataclass, field


@dataclass
class Section:
    titolo: str
    focus: str
    key_points: list[str] = field(default_factory=list)


@dataclass
class Outline:
    title: str
    slug: str
    sezioni: list[Section] = field(default_factory=list)
