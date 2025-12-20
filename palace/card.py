from rlcard.games.base import Card as RLCard


WILDS: dict[str, int] = {"2": 50, "3": 150, "7": 75, "10": 100}
NORMALS: dict[str, int] = {
    rank: score
    for score, rank in enumerate(["4", "5", "6", "8", "9", "J", "Q", "K", "A"])
}


class Card(RLCard):
    def __init__(self, suit, rank):
        super().__init__(suit, rank)

    def __repr__(self) -> str:
        return "Card(" + str(self) + ")"

    @property
    def rank_idx(self):
        return self.valid_rank.index(str(self.rank))

    @classmethod
    def seven_card(cls):
        return cls("S", "7")

    @property
    def is_wild(self):
        return self.rank in WILDS

    @property
    def score(self) -> int:
        if self.is_wild:
            return WILDS[str(self.rank)]

        return NORMALS[str(self.rank)]

    @property
    def can_play_on_7(self) -> bool:
        less_than_7 = self.rank_idx < self.seven_card().rank_idx
        return less_than_7 or self.is_wild
