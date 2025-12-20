from typing import NamedTuple, Optional
import pytest

import numpy as np
from palace.card import Card
from palace.dealer import PalaceDealer, init_standard_deck
from palace.player import MAX_FACE_DOWN, MAX_INITIAL_HAND, PalacePlayer


# Arrange
@pytest.fixture
def random_state():
    return np.random.default_rng(seed=42)


# Arrange
@pytest.fixture
def basic_dealer(random_state):
    return PalaceDealer(4, random_state)


@pytest.fixture
def dealer_with_active_cards(random_state):
    basic_dealer = PalaceDealer(4, random_state)
    basic_dealer.active_stack.append(basic_dealer.pickup_stack.pop())
    return basic_dealer


def test_dealer_init(basic_dealer):
    assert basic_dealer.num_decks == 2, "Dealer must have 2 decks for 4 players"
    assert len(basic_dealer.pickup_stack) == 2 * 52, (
        "Dealer must have 2 decks for 4 players"
    )
    # TODO: test shuffles?


def test_clear_active(dealer_with_active_cards):
    dealer = dealer_with_active_cards
    card = dealer.active_stack[0]
    dealer.clear_active()
    assert dealer.cleared_stack[0] == card
    assert dealer.active_stack == []


def test_deal_player(basic_dealer):
    player = PalacePlayer(0)
    basic_dealer.deal_player(player)
    assert len(player.face_down) == MAX_FACE_DOWN
    assert len(player.hand) == MAX_INITIAL_HAND


def test_last_card(basic_dealer, dealer_with_active_cards):
    assert basic_dealer.last_card is None
    assert dealer_with_active_cards.last_card is not None


def test_should_clear_active_stack(basic_dealer):
    cards = [c for c in init_standard_deck() if c.rank == "5"]
    assert len(cards) == 4
    basic_dealer.active_stack.extend(cards)
    assert basic_dealer.should_clear_active_stack, "4 cards in a row. Should be cleared"
    basic_dealer.clear_active()

    cards = [
        Card("D", "6"),
        Card("D", "5"),
        Card("S", "6"),
        Card("H", "6"),
        Card("C", "6"),
    ]
    basic_dealer.active_stack.extend(cards)
    assert not basic_dealer.should_clear_active_stack, (
        "Only 3 cards of same rank, should be false"
    )
    basic_dealer.clear_active()

    cards = [Card("D", "10")]
    basic_dealer.active_stack.extend(cards)
    assert basic_dealer.should_clear_active_stack, "4 cards in a row. Should be cleared"


def test_can_play_on_top_card(basic_dealer):
    class Case(NamedTuple):
        top_card: Optional[Card]
        candidate_card: Card
        expected_output: bool

    tc: list[Case] = [
        Case(Card("S", "4"), Card("D", "4"), True),
        Case(Card("S", "5"), Card("D", "4"), False),
        Case(Card("S", "4"), Card("D", "5"), True),
        Case(Card("S", "J"), Card("D", "2"), True),
        Case(Card("S", "J"), Card("D", "3"), True),
        Case(Card("S", "J"), Card("D", "7"), True),
        Case(Card("S", "J"), Card("D", "10"), True),
        Case(None, Card("D", "4"), True),
        Case(Card("S", "7"), Card("D", "4"), True),
        Case(Card("S", "7"), Card("D", "8"), False),
        Case(Card("S", "2"), Card("D", "4"), True),
        Case(Card("S", "2"), Card("D", "K"), True),
    ]

    for c in tc:
        if c.top_card:
            basic_dealer.active_stack.append(c.top_card)
        actual = basic_dealer.can_play_on_top_card(c.candidate_card)
        assert actual == c.expected_output
        basic_dealer.clear_active()
