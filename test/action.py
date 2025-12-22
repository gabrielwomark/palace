import unittest
from dataclasses import dataclass
from palace.action import (
    create_action_classes,
    decode_action_id,
    STATIC_ACTIONS,
    NUM_SUITS,
)


@dataclass(kw_only=True)
class Case:
    action_id: int
    action_type: str


@dataclass(kw_only=True)
class FlashActionCase:
    min_id: int
    max_id: int


class TestActionClasses(unittest.TestCase):
    def test_static_player_action_classes(self):
        acs = [
            create_action_classes(2),
            create_action_classes(3),
            create_action_classes(7),
        ]

        cases = [
            Case(action_id=0, action_type="setup"),
            Case(action_id=17, action_type="setup"),
            Case(action_id=18, action_type="play_hand"),
            Case(action_id=65, action_type="play_hand"),
            Case(action_id=66, action_type="chance"),
            Case(action_id=67, action_type="facedown"),
            Case(action_id=69, action_type="facedown"),
        ]

        for ac in acs:
            for case in cases:
                expected = case.action_type
                actual = decode_action_id(case.action_id, ac).action_type
                case_str = f"{case}"
                encoded_action_id = decode_action_id(case.action_id, ac).action_id
                self.assertEqual(actual, expected, case_str)
                self.assertEqual(encoded_action_id, case.action_id, case_str)

    def test_flash_action(self):
        expected_min_action = (
            max(action_cls.action_id_max for action_cls in STATIC_ACTIONS) + 1
        )

        n_players = [2, 3, 7]

        action_classes_list = [create_action_classes(x) for x in n_players]
        expected_max_actions = [expected_min_action + x - 1 for x in n_players]

        flash_acs = [
            action_classes.get_action_class("flash")
            for action_classes in action_classes_list
        ]
        for i, flash_ac in enumerate(flash_acs):
            self.assertEqual(
                expected_min_action,
                flash_ac.action_id_min,
                f"num_players: {n_players[i]}",
            )
            self.assertEqual(
                expected_max_actions[i],
                flash_ac.action_id_max,
                f"num_players: {n_players[i]}",
            )
