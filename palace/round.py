from dataclasses import dataclass
from typing import Optional, Type, cast
from enum import StrEnum

from palace.action import (
    ActionClasses,
    ActionDecoder,
    ChanceAction,
    FaceDownAction,
    PalaceAction,
    PickUpAllAction,
    PlayHandAction,
    ReflectFlashAction,
    SetupAction,
)
from palace.card import Card
from palace.dealer import PalaceDealer
from palace.player import PalacePlayer


Players = list[PalacePlayer]


class Phase(StrEnum):
    SETUP = "setup"
    PLAY = "play"
    BLIND_FLASH = "blind_flash"
    FLASH = "flash_challenge"


@dataclass
class FlashState:
    initiator: int
    target: int
    n_3s_played: int = 0

    def play_3(self):
        self.n_3s_played += 1

    def swap_players(self):
        self.target, self.initiator = self.initiator, self.target


@dataclass
class PalaceRound:
    dealer: PalaceDealer
    num_players: int
    action_decoder: ActionDecoder
    action_classes: ActionClasses
    current_player: int = 0
    phase: Phase = Phase.SETUP
    flash_state: Optional[FlashState] = None

    def _next_player_in_order(self):
        self.current_player = (self.current_player + 1) % self.num_players

    def _get_worst_face_up_player_id(self, players: Players):
        evals = [(i, p.face_up_score) for i, p in enumerate(players)]
        return min(evals, key=lambda x: x[1])[0]

    def _handle_setup_action(self, players: Players, setup_action: SetupAction) -> None:
        players[self.current_player].move_hand_to_face_up(
            setup_action.hand_idx, setup_action.faceup_idx
        )

        # Move to next player when setup is complete for current player
        if players[self.current_player].setup_complete:
            self._next_player_in_order()

    def _initiate_flash(self, players: Players, action) -> None:
        initial_player = self.current_player
        target_player = action.player_id

        self.flash_state = FlashState(initial_player, target_player)
        self.flash_state.play_3()

        players[initial_player].remove_from_hand("3")

        # Setup next state
        self.current_player = target_player
        self.phase = Phase.FLASH
        return

    def _resolve_flash(self, players: Players) -> None:
        if self.flash_state is None:
            raise ValueError("Flash state must not be None in order to resolve flash")

        # Loser gets the whole active stack
        target_player = players[self.flash_state.target]
        for _ in range(len(self.dealer.active_stack)):
            target_player.add_hand(self.dealer.active_stack.pop())

        # player after loser goes next
        self.current_player = (self.flash_state.target + 1) % self.num_players
        self.flash_state = None
        self.phase = Phase.PLAY

    def _handle_flash_response(self, players: Players, action: PalaceAction) -> None:
        if self.flash_state is None:
            raise ValueError("Flash state must exist in order to reflect")
        match action.action_type:
            case "reflect":
                self.flash_state.swap_players()
                self.flash_state.play_3()
                players[self.flash_state.initiator].remove_from_hand("3")
                self.current_player = self.flash_state.target
            case "chance":
                card = self.dealer.pickup_card()
                if not card:
                    raise ValueError("Can't chance it when no cards left")
                if card.rank != "3":
                    # Add the newly drawn card to the players hand before picking up the active stack.
                    players[self.flash_state.target].add_hand(card)
                    self._resolve_flash(players)

                # Now we need to swap the initiator and the target
                self.flash_state.swap_players()
                self.flash_state.play_3()
                self.current_player = self.flash_state.target
            case "pick_up_all" | _:
                self._resolve_flash(players)

    def _handle_blind_card_play(self, curr_player: PalacePlayer, new_card: Card):
        # We have a blind flash.
        # Same players turn. Just limited actions
        # Early return
        if new_card.rank == "3":
            curr_player.hand.append(new_card)
            self.phase = Phase.BLIND_FLASH
            return

        # No matter what happens next let's increment the next player
        if not self.dealer.can_play_on_top_card(new_card):
            # Our chance it failed, we must take the new card
            # and pickup the whole stack
            curr_player.hand.append(new_card)
            curr_player.hand.extend(self.dealer.pickup_all_active())
            self._next_player_in_order()
            return

        # Our blind card worked, we can play it
        self.dealer.active_stack.append(new_card)
        if self.dealer.should_clear_active_stack:
            self.dealer.clear_active()
        else:
            self._next_player_in_order()

    def _handle_play_action(self, players: Players, action: PalaceAction) -> None:
        # Each branch here must determine the next player
        # on it's own.

        # No logic should exist after this match case.
        curr_player = players[self.current_player]
        match action.action_type:
            case "flash":
                self._initiate_flash(players, action)
            case "chance":
                new_card = self.dealer.pickup_card()
                if not new_card:
                    raise ValueError("Tried chancing it with no pickup stack")
                self._handle_blind_card_play(curr_player, new_card)
            case "facedown":
                face_down_action = cast(FaceDownAction, action)
                idx = face_down_action.facedown_idx

                face_down_card = curr_player.play_face_down(idx)
                if not face_down_card:
                    raise ValueError(
                        f"player {self.current_player} has no face down card in position {idx}"
                    )

                self._handle_blind_card_play(curr_player, face_down_card)
            case "pick_up_all":
                curr_player.hand.extend(self.dealer.pickup_all_active())
                self._next_player_in_order()
            case "play_hand":
                play_hand_action = cast(PlayHandAction, action)
                rank = play_hand_action.rank
                count = play_hand_action.count
                cards = curr_player.take_from_hand(rank, count)
                self.dealer.active_stack.extend(cards)

                # refill cards if necessary
                # if not move face up to hand
                if self.dealer.can_pickup:
                    while curr_player.less_than_3_in_hand:
                        card = cast(Card, self.dealer.pickup_card())
                        curr_player.add_hand(card)
                elif curr_player.empty_hand:
                    curr_player.move_face_up_to_hand()

                if self.dealer.should_clear_active_stack:
                    # If cleared the player stays the same
                    self.dealer.clear_active()
                else:
                    self._next_player_in_order()

    def proceed_round(self, players: Players, action: int) -> None:
        """
        Handles Action
        Determines next player
        """
        action_data = self.action_decoder(action)

        match self.phase:
            case Phase.SETUP:
                setup_action = cast(SetupAction, action_data)
                self._handle_setup_action(players, setup_action)

                # If all players are setup find the player with the lowest faceups
                # Set phase to play
                if all(p.setup_complete for p in players):
                    self.current_player = self._get_worst_face_up_player_id(players)
                    self.phase = Phase.PLAY
            case Phase.PLAY:
                self._handle_play_action(players, action_data)
            case Phase.BLIND_FLASH:
                self._initiate_flash(players, action_data)
            case Phase.FLASH:
                self._handle_flash_response(players, action_data)

    def is_over(self, players: Players):
        return self.phase != Phase.SETUP and any(p.no_cards_left for p in players)

    def _get_setup_legal_actions(self, player: PalacePlayer) -> list[int]:
        faceup_idxs = [i for i, c in enumerate(player.face_up) if c is None]
        hand_idxs = range(len(player.hand))
        results = []
        for hand_idx in hand_idxs:
            for faceup_idx in faceup_idxs:
                action_id = SetupAction(
                    hand_idx=hand_idx, faceup_idx=faceup_idx
                ).action_id
                results.append(action_id)
        return results

    def _get_flash_actions(self, player_id) -> list[int]:
        results = []
        for other_player_id in range(self.num_players):
            if other_player_id != player_id:
                FlashAction = self.action_classes.get_action_class("flash")
                action_id = FlashAction(other_player_id).action_id
                results.append(action_id)
        return results

    def _get_blind_flash_legal_actions(self, player: PalacePlayer) -> list[int]:
        return self._get_flash_actions(player.player_id)

    def _get_play_legal_actions(self, player: PalacePlayer) -> list[int]:
        results = []
        if self.dealer.has_active_cards:
            action_class = cast(
                Type[PickUpAllAction],
                self.action_classes.get_action_class("pick_up_all"),
            )
            action = action_class()
            results.append(action.action_id)

        if player.empty_hand and player.has_no_faceup:
            for idx in player.remaining_facedown:
                action_class = cast(
                    Type[FaceDownAction],
                    self.action_classes.get_action_class("facedown"),
                )
                action = action_class(facedown_idx=idx)
                results.append(action.action_id)
            return results

        if self.dealer.can_pickup:
            action_class = cast(
                Type[ChanceAction], self.action_classes.get_action_class("chance")
            )
            action = action_class()
            results.append(action.action_id)

        if player.has_a_3:
            results.extend(self._get_flash_actions(player.player_id))

        action_class = cast(
            Type[PlayHandAction], self.action_classes.get_action_class("play_hand")
        )
        for rank, count in player.rank_count.items():
            if rank == "3":
                continue

            example_card = Card("S", rank)
            if self.dealer.can_play_on_top_card(example_card):
                for num in range(1, count + 1):
                    action = action_class(rank=rank, count=num)
                    results.append(action.action_id)

        return results

    def _get_flash_legal_actions(self, player: PalacePlayer) -> list[int]:
        results = []
        if player.has_a_3:
            action_class = cast(
                Type[ReflectFlashAction],
                self.action_classes.get_action_class("reflect"),
            )
            action = action_class()
            results.append(action.action_id)

        if self.dealer.can_pickup:
            action_class = cast(
                Type[ChanceAction], self.action_classes.get_action_class("chance")
            )
            action = action_class()
            results.append(action.action_id)

        if self.dealer.has_active_cards:
            action_class = cast(
                Type[PickUpAllAction],
                self.action_classes.get_action_class("pick_up_all"),
            )
            action = action_class()
            results.append(action.action_id)

        return results

    def get_legal_actions(self, players: Players, player_id) -> list[int]:
        """
        Gets legal actions for current player based on state
        """
        current_player = players[player_id]
        match self.phase:
            case Phase.SETUP:
                return self._get_setup_legal_actions(current_player)
            case Phase.BLIND_FLASH:
                return self._get_blind_flash_legal_actions(current_player)
            case Phase.PLAY:
                return self._get_play_legal_actions(current_player)
            case Phase.FLASH:
                return self._get_flash_legal_actions(current_player)

    def get_state(self, players: Players, player_id: int) -> dict:
        return {}
