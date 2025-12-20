from typing import List
import random
from dataclasses import dataclass, field

from palace.card import RANKS, SUITS, Card


def make_french_deck():
    result = []
    for rank in RANKS:
        for suit in SUITS:
            result.append(Card(rank=rank, suit=suit))
    return result


@dataclass
class Deck:
    cards: List[Card] = field(default_factory=make_french_deck)

    def __repr__(self):
        cards = ", ".join(f"{c!s}" for c in self.cards)
        return f"{self.__class__.__name__}({cards})"

    def __len__(self) -> int:
        return len(self.cards)

    def shuffle(self) -> None:
        random.shuffle(self.cards)

    def draw(self, n: int = 1) -> List[Card]:
        result = []
        for _ in range(n):
            result.append(self.cards.pop(0))
        return result

    def draw_one(self, face_down=False) -> Card:
        card = self.cards.pop(0)
        card.face_down = face_down
        return card
