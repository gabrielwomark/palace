from typing import MutableSequence, Optional, cast
import numpy as np
from dataclasses import dataclass, field
from rlcard.utils.utils import init_standard_deck as rl_card_init_standard_deck

from palace.card import Card
from palace.player import MAX_INITIAL_HAND, PalacePlayer, MAX_FACE_DOWN


def init_standard_deck():
    return [Card(c.suit, c.rank) for c in rl_card_init_standard_deck()]


@dataclass
class PalaceDealer:
    num_players: int
    np_random: np.random.RandomState
    pickup_stack: list[Card] = field(default_factory=lambda: [])
    active_stack: list[Card] = field(default_factory=lambda: [])
    cleared_stack: list[Card] = field(default_factory=lambda: [])
    num_decks: int = 0

    def __post_init__(self) -> None:
        self._init_deck(self.num_players)

    def _init_deck(self, num_players: int):
        self.num_decks = 1
        if num_players > 3:
            self.num_decks = 2

        for _ in range(self.num_decks):
            self.pickup_stack.extend(init_standard_deck())
        self.np_random.shuffle(cast(MutableSequence, self.pickup_stack))

    @property
    def has_active_cards(self) -> bool:
        return len(self.active_stack) > 0

    def clear_active(self):
        self.cleared_stack.extend(self.active_stack)
        self.active_stack = []

    def pickup_all_active(self) -> list[Card]:
        cards = self.active_stack
        self.active_stack = []
        return cards

    def deal_player(self, player: PalacePlayer):
        for _ in range(MAX_FACE_DOWN):
            player.add_face_down(self.pickup_stack.pop())

        for _ in range(MAX_INITIAL_HAND):
            player.add_initial_hand(self.pickup_stack.pop())

    def pickup_card(self) -> Optional[Card]:
        if not self.pickup_stack:
            return None
        return self.pickup_stack.pop()

    @property
    def can_pickup(self) -> bool:
        return len(self.pickup_stack) > 0

    @property
    def should_clear_active_stack(self) -> bool:
        last_four = self.active_stack[-4:]
        if len(last_four) == 4 and len(set([c.rank for c in last_four])) == 1:
            return True

        if self.active_stack[-1].rank == "10":
            return True

        return False

    @property
    def last_card(self) -> Optional[Card]:
        if not self.active_stack:
            return None

        return self.active_stack[-1]

    def can_play_on_top_card(self, card: Card) -> bool:
        # If the active stack is empty we can always put a card on.
        last_card = self.last_card
        if not last_card:
            return True

        # Wilds can be played on anything
        if card.is_wild:
            return True

        # 2 is effectively a clear of the active stack
        if last_card.rank == "2":
            return True

        # Seven sets an upper bound on what we can play
        if last_card.rank == "7" and card.can_play_on_7:
            return True

        if card.score >= last_card.score:
            return True

        return False
