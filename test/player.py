import pytest

from palace.card import Card
from palace.player import PalacePlayer


def get_cards(rank: str, count: int):
    suits = ["S", "H", "C", "D"]
    return [Card(suits[i % 4], rank) for i in range(count)]


@pytest.fixture
def empty_player():
    return PalacePlayer(0)


@pytest.fixture
def full_face_up(empty_player):
    player = empty_player
    player.face_up[0] = Card("H", "4")
    player.face_up[1] = Card("H", "4")
    player.face_up[2] = Card("H", "4")
    return player


@pytest.fixture
def big_hand(empty_player):
    fours = get_cards("4", 3)
    kings = get_cards("K", 7)
    aces = get_cards("A", 1)
    empty_player.add_hand(*fours)
    empty_player.add_hand(*kings)
    empty_player.add_hand(*aces)
    return empty_player


def add_cards_to_player(player: PalacePlayer, hand=True, faceup=True, facedown=True):
    if hand:
        player.hand.append(Card("S", "4"))
    if faceup:
        player.face_up[0] = Card("D", "4")
    if facedown:
        player.face_down.append(Card("H", "4"))


def test_no_cards_left(empty_player):
    player = empty_player
    assert player.no_cards_left
    add_cards_to_player(player)
    assert not player.no_cards_left


def test_move_face_up_to_hand(full_face_up):
    full_face_up.move_face_up_to_hand()
    assert len(full_face_up.face_up) == 3
    assert all(c is None for c in full_face_up.face_up)
    assert len(full_face_up.hand) == 3


def test_take_from_hand(big_hand):
    with pytest.raises(ValueError):
        big_hand.take_from_hand("3", 3)

    with pytest.raises(ValueError):
        big_hand.take_from_hand("4", 5)

    exp_fours = get_cards("4", 3)
    exp_kings = get_cards("K", 7)
    exp_aces = get_cards("A", 1)

    act_fours = big_hand.take_from_hand("4", 3)
    assert exp_fours == act_fours
    with pytest.raises(ValueError):
        big_hand.take_from_hand("4", 3)

    assert all(c in big_hand.hand for c in exp_kings)
    assert all(c in big_hand.hand for c in exp_aces)
