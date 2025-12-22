from typing import Optional, cast
from dataclasses import dataclass, field

# from rlcard.games.base import Card
from palace.card import WILDS, NORMALS, Card
from collections import defaultdict


MAX_FACE_UP = 3
MAX_FACE_DOWN = 3
MAX_INITIAL_HAND = 6


def valid_face_up_pos(pos: int) -> bool:
    return pos >= 0 and pos < MAX_FACE_UP


@dataclass
class PalacePlayer:
    player_id: int
    hand: list[Card] = field(default_factory=lambda: [])
    face_up: list[Optional[Card]] = field(default_factory=lambda: [None, None, None])
    face_down: list[Optional[Card]] = field(default_factory=lambda: [])
    setup_complete: bool = False

    @property
    def no_cards_left(self) -> bool:
        no_faceup = all([c is None for c in self.face_up])
        no_facedown = all([c is None for c in self.face_down])
        return len(self.hand) == 0 and no_facedown and no_faceup

    @property
    def empty_hand(self) -> bool:
        return len(self.hand) == 0

    @property
    def less_than_3_in_hand(self) -> bool:
        return len(self.hand) < 3

    @property
    def face_up_full(self) -> bool:
        return all(c is not None for c in self.face_up)

    @property
    def remaining_faceup(self) -> list[Card]:
        return [c for c in self.face_up if c is not None]

    @property
    def has_no_faceup(self) -> bool:
        return not self.remaining_faceup

    @property
    def ranks(self) -> list[str]:
        return [cast(str, c.rank) for c in self.hand]

    @property
    def rank_to_positions(self) -> dict[str, list[int]]:
        pos_map = defaultdict(list)
        for i, rank in enumerate(self.ranks):
            pos_map[rank].append(i)
        return pos_map

    @property
    def rank_count(self) -> dict[str, int]:
        return {rank: len(pos) for rank, pos in self.rank_to_positions.items()}

    @property
    def face_up_score(self) -> tuple[int, int]:
        face_up = self.remaining_faceup

        normals = [
            NORMALS[c.rank] for c in face_up if c is not None and c.rank in NORMALS
        ] + [0]
        wild_count = sum(1 for c in face_up if c.rank in WILDS) if face_up else 0
        highest_normal = max(normals)
        return (wild_count, highest_normal)

    @property
    def remaining_facedown(self) -> list[int]:
        return [i for i, c in enumerate(self.face_down) if c]

    @property
    def has_a_3(self) -> bool:
        return any(c.rank == "3" for c in self.hand)

    def add_face_down(self, card: Card):
        if len(self.face_down) < MAX_FACE_DOWN:
            self.face_down.append(card)

    def add_initial_hand(self, card: Card):
        if len(self.hand) < MAX_INITIAL_HAND:
            self.hand.append(card)

    def add_hand(self, *card: Card):
        self.hand.extend(card)

    def remove_from_hand(self, rank: str) -> Optional[Card]:
        idx = [i for i, c in enumerate(self.hand) if c.rank == rank]
        if not idx:
            return None

        return self.hand.pop(idx[0])

    def take_from_hand(self, rank: str, count: int) -> list[Card]:
        positions = self.rank_to_positions.get(rank)
        if not positions:
            raise ValueError(f"player {self.player_id}: no cards of rank {rank}")

        if len(positions) < count:
            raise ValueError(
                f"player {self.player_id}: {len(positions)} cards of rank {rank} requested {count}"
            )

        cards_to_rem = positions[:count]
        result = [self.hand[idx] for idx in cards_to_rem]
        self.hand = [c for idx, c in enumerate(self.hand) if idx not in cards_to_rem]

        return result

    def play_face_down(self, idx: int) -> Optional[Card]:
        face_down_card = self.face_down[idx]
        if face_down_card:
            self.face_down[idx] = None

        return face_down_card

    def move_face_up_to_hand(self):
        for i, c in enumerate(self.face_up):
            if c is not None:
                self.hand.append(c)
                self.face_up[i] = None

    def move_hand_to_face_up(self, hand_idx: int, faceup_idx: int):
        if self.setup_complete:
            return

        if not valid_face_up_pos(faceup_idx):
            return

        new_card = self.hand.pop(hand_idx)
        self.face_up[faceup_idx] = new_card
        if self.face_up_full:
            self.setup_complete = True
