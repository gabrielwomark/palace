import numpy as np

from palace.action import ActionDecoder, action_decoder, create_action_classes
from palace.dealer import PalaceDealer
from palace.player import PalacePlayer
from palace.round import PalaceRound


class PalaceGame:
    def __init__(self, allow_stepback: bool = False, num_players: int = 2) -> None:
        self.allow_stepback = allow_stepback
        self.np_random = np.random.RandomState()
        self.num_players = num_players
        self.payoffs = [0 for _ in range(num_players)]
        self.action_classes = create_action_classes(num_players)
        self.action_decoder: ActionDecoder = action_decoder(self.action_classes)

    def init_game(self) -> tuple[dict, int]:
        self.dealer = PalaceDealer(self.num_players, self.np_random)
        self.players = [PalacePlayer(i) for i in range(self.num_players)]

        for player in self.players:
            self.dealer.deal_player(player)

        # At this point every player has 3 face down cards
        # and 6 cards in their initial hand
        # The first three rounds will be a selection
        # of the face up cards, it is assumed that no player knows another persons face up cards at this point.
        self.round = PalaceRound(self.dealer, self.num_players, self.action_decoder)
        return (
            self.round.get_state(self.players, self.round.current_player),
            self.round.current_player,
        )

    def step(self, action: int) -> tuple[dict, int]:
        self.round.proceed_round(self.players, action)

        next_player = self.round.current_player
        state = self.round.get_state(self.players, next_player)
        return state, next_player
