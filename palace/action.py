from dataclasses import dataclass, make_dataclass, field
from typing import Callable, ClassVar, Iterable, Type
from functools import partial


NUM_SUITS = 4

RANK = ["4", "5", "6", "7", "8", "9", "T", "J", "Q", "K", "A", "2", "3"]
FLASH = ["3"]


@dataclass
class PalaceAction:
    action_type: ClassVar[str] = "undefined"
    action_id_min: ClassVar[int] = 0  # inclusive
    action_id_max: ClassVar[int] = 0

    @classmethod
    def action_in_range(cls, action_id: int) -> bool:
        return cls.action_id_min <= action_id <= cls.action_id_max

    @classmethod
    def zero_action_id(cls, action_id: int) -> int:
        return action_id - cls.action_id_min

    @classmethod
    def from_action_id(cls, action_id: int) -> "PalaceAction":
        return cls()

    @property
    def action_id(self) -> int:
        return self.action_id_min


@dataclass(kw_only=True)
class SetupAction(PalaceAction):
    action_type: ClassVar[str] = "setup"
    action_id_min: ClassVar[int] = 0
    action_id_max: ClassVar[int] = 17
    hand_idx: int
    faceup_idx: int

    @classmethod
    def from_action_id(cls, action_id: int) -> "PalaceAction":
        hand_idx = action_id % 6
        faceup_idx = action_id // 6
        return cls(hand_idx=hand_idx, faceup_idx=faceup_idx)

    @property
    def action_id(self) -> int:
        return super().action_id + self.faceup_idx * 6 + self.hand_idx


@dataclass(kw_only=True)
class PlayHandAction(PalaceAction):
    action_type: ClassVar[str] = "play_hand"
    action_id_min: ClassVar[int] = 18
    action_id_max: ClassVar[int] = 65
    rank: str
    count: int

    @classmethod
    def from_action_id(cls, action_id: int) -> "PalaceAction":
        action_id = cls.zero_action_id(action_id)
        rank_idx = action_id % 12
        rank = RANK[rank_idx]
        count = action_id // 12 + 1
        return PlayHandAction(rank=rank, count=count)

    @property
    def action_id(self) -> int:
        return super().action_id + (self.count - 1) * 12 + RANK.index(self.rank)


@dataclass(kw_only=True)
class ChanceAction(PalaceAction):
    action_type: ClassVar[str] = "chance"
    action_id_min: ClassVar[int] = 66
    action_id_max: ClassVar[int] = 66

    @classmethod
    def from_action_id(cls, action_id: int) -> "PalaceAction":
        return cls()


@dataclass(kw_only=True)
class FaceDownAction(PalaceAction):
    action_type: ClassVar[str] = "facedown"
    action_id_min: ClassVar[int] = 67
    action_id_max: ClassVar[int] = 69
    facedown_idx: int

    @classmethod
    def from_action_id(cls, action_id: int) -> "PalaceAction":
        facedown_idx = cls.zero_action_id(action_id)
        return cls(facedown_idx=facedown_idx)

    @property
    def action_id(self) -> int:
        return super().action_id + self.facedown_idx


@dataclass(kw_only=True)
class PickUpAllAction(PalaceAction):
    action_type: ClassVar[str] = "pick_up_all"
    action_id_min: ClassVar[int] = 70
    action_id_max: ClassVar[int] = 70

    @classmethod
    def from_action_id(cls, action_id: int) -> "PalaceAction":
        return cls()


@dataclass(kw_only=True)
class ReflectFlashAction(PalaceAction):
    action_type: ClassVar[str] = "reflect"
    action_id_min: ClassVar[int] = 71
    action_id_max: ClassVar[int] = 71

    @classmethod
    def from_action_id(cls, action_id: int) -> "PalaceAction":
        return cls()


STATIC_ACTIONS: list[Type[PalaceAction]] = [
    SetupAction,
    PlayHandAction,
    ChanceAction,
    FaceDownAction,
    PickUpAllAction,
    ReflectFlashAction,
]


@dataclass
class ActionClasses:
    action_classes: dict[str, Type[PalaceAction]] = field(
        default_factory=lambda: {cls.action_type: cls for cls in STATIC_ACTIONS}
    )

    def add_action_class(self, name: str, action_class: Type[PalaceAction]):
        self.action_classes[name] = action_class

    def get_action_class(self, name: str) -> Type[PalaceAction]:
        return self.action_classes[name]

    @property
    def num_actions(self) -> int:
        return self.next_action_boundary

    @property
    def next_action_boundary(self) -> int:
        max_action_id = max(
            [action_cls.action_id_max for action_cls in self.action_classes.values()]
        )
        return max_action_id + 1

    @property
    def classes(self) -> Iterable[Type[PalaceAction]]:
        return self.action_classes.values()


def create_flash_action_class(
    num_players: int, action_classes: ActionClasses
) -> Type[PalaceAction]:
    flash_min_id = action_classes.next_action_boundary
    flash_max_id = flash_min_id + num_players - 1

    @classmethod
    def from_action_id(cls, action_id: int) -> "PalaceAction":
        player_id = cls.zero_action_id(action_id)
        return cls(player_id=player_id)

    def to_action_id(self) -> int:
        return flash_min_id + self.player_id

    flash_fields = {
        "player_id": int,
    }
    class_vars = {
        "action_type": "flash",
        "action_id_min": flash_min_id,
        "action_id_max": flash_max_id,
        "from_action_id": from_action_id,
        "action_id": to_action_id,
    }

    return make_dataclass(
        "FlashAction",
        fields=list(flash_fields.items()),
        bases=(PalaceAction,),
        namespace=class_vars,
    )


ActionDecoder = Callable[[int], PalaceAction]


def create_action_classes(num_players: int) -> ActionClasses:
    """
    Allows us to create dynamically sized actions wrt to game
    configuration vars like num players.

    For example, the flash card '3' allows you to pick any player you want to apply the action to, so we dynamically add a class for it.
    """
    action_classes = ActionClasses()
    FlashAction = create_flash_action_class(num_players, action_classes)
    action_classes.add_action_class("flash", FlashAction)
    return action_classes


def decode_action_id(action_id: int, action_classes: ActionClasses) -> PalaceAction:
    for action_cls in action_classes.classes:
        if not action_cls.action_in_range(action_id):
            continue

        return action_cls.from_action_id(action_id)
    raise ValueError("Couldn't decode action")


def action_decoder(action_classes: ActionClasses) -> ActionDecoder:
    return partial(decode_action_id, action_classes=action_classes)
