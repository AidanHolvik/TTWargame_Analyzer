from abc import ABC, abstractmethod
from typing import Any
from numbers import Number
from .markov import Node, AttackStage

from warnings import warn

from enum import Enum, auto

class Stage(Enum):
    HIT = auto()
    WOUND = auto()
    SAVE = auto()
    DAMAGE = auto()
    FNP = auto()

def threshold_to_odds(lower: Number | None = None, upper: Number | None = None, num_sides: int = 6) -> float:
    """Convert threshold values to odds.

    Args:
        lower (Number | None): The lower threshold value (inclusive).
        upper (Number | None): The upper threshold value (exclusive).
        num_sides (int): The number of sides on the die (default is 6).

    Returns:
        float: The calculated odds based on the thresholds.
    """
    if num_sides <= 0:
        return 0.0

    upper_cap = min(num_sides + 1, upper) if upper is not None else num_sides + 1
    lower_cap = lower if lower is not None else 1

    range = max(0, upper_cap - lower_cap)

    return range / num_sides

class Strategy(ABC):
    @abstractmethod
    def execute(self, **data) -> Any:
        raise NotImplementedError(self.__class__.__name__ + " must implement execute(self, **data) -> Any")

class ValueStrategy(Strategy):
    @abstractmethod
    def execute(self, **data) -> Number:
        raise NotImplementedError(self.__class__.__name__ + " must implement execute(self, **data) -> Number")

class ConditionalValueStrategy(ValueStrategy):
    @abstractmethod
    def condition(self, **data) -> bool:
        raise NotImplementedError(self.__class__.__name__ + " must implement condition(self, **data) -> bool")


# Classes for constraining strategies to the appropriate attack stage
class OnCritStrategy(Strategy):
    pass

class OnSuccessStrategy(Strategy):
    pass

class OnFailStrategy(Strategy):
    pass


class AttackStageStrategies(ABC):
    def __init__(self):
        self._crit_odds_strategies = CritOddsStrategies()
        # match stage:
        #     case Stage.HIT:
        #         self._success_odds_strategies = HitOddsStrategies()
        #     case Stage.WOUND:
        #         self._success_odds_strategies = WoundOddsStrategies()
        #     case Stage.SAVE:
        #         self._success_odds_strategies = SaveOddsStrategies()
        #     case Stage.FNP:
        #         self._success_odds_strategies = FnpOddsStrategies()
        #     case _:
        #         self._success_odds_strategies = SuccessOddsStrategies()

        self._on_crit_strategies = OnCritStrategies()
        self._on_success_strategies = OnSuccessStrategies()
        self._on_fail_strategies = OnFailStrategies()

        self._success_odds = -1.0
        self._crit_odds = -1.0

    # Properties
    @property
    def crit_odds_strategies(self):
        return self._crit_odds_strategies

    @property
    def success_odds_strategies(self):
        return self._success_odds_strategies

    @property
    def on_crit_strategies(self):
        return self._on_crit_strategies

    @property
    def on_success_strategies(self):
        return self._on_success_strategies

    @property
    def on_fail_strategies(self):
        return self._on_fail_strategies

    # Other Methods

    def crit_odds(self, data) -> float:
        if self.crit_odds_strategies is None:
            return 0.0
        self._crit_odds = self._crit_odds_strategies.execute(data)
        warn(f'{self.__class__.__name__}.crit_odds(self, data)\t\tTODO: link nodes based on calculated odds?')
        return self._crit_odds
    
    def success_odds(self, data) -> float:
        if self.success_odds_strategies is None:
            return 0.0
        self._success_odds = self._success_odds_strategies.execute(data)
        warn(f'{self.__class__.__name__}.success_odds(self, data)\t\tTODO: link nodes based on calculated odds?')
        return self._success_odds

    def fail_odds(self, critData, successData) -> float:
        if self._crit_odds < 0:
            self._crit_odds = self.crit_odds(critData)
        if self._success_odds < 0:
            self._success_odds = self.success_odds(successData)
        warn(f'{self.__class__.__name__}.fail_odds(self, critData, successData)\t\tTODO: link nodes based on calculated odds?')
        return 1.0 - (self._success_odds + self._crit_odds)

    def on_crit(self, data):
        if self.on_crit_strategies is None:
            return None
        return self._on_crit_strategies.execute(data)

    def on_success(self, data):
        if self.on_success_strategies is None:
            return None
        return self._on_success_strategies.execute(data)

    def on_fail(self, data):
        if self.on_fail_strategies is None:
            return None
        return self._on_fail_strategies.execute(data)

class HitStageStrategies(AttackStageStrategies):
    def __init__(self):
        super().__init__()
        self._success_odds_strategies = HitSuccessOddsStrategies()

class WoundStageStrategies(AttackStageStrategies):
    def __init__(self):
        super().__init__()
        self._success_odds_strategies = WoundSuccessOddsStrategies()

class SaveStageStrategies(AttackStageStrategies):
    def __init__(self):
        super().__init__()
        self._success_odds_strategies = SaveSuccessOddsStrategies()

class DamageStageStrategies(AttackStageStrategies):
    def __init__(self):
        raise NotImplementedError(self.__class__.__name__ + " must implement __init__()")


class SuccessOddsStrategies(ValueStrategy, ABC):
    def __init__(self):
        self._roll_modifier = 0
        self.ignore_negative_roll_mods = False
        
        self._base_odds_strategy = None
        self._roll_modifier_strategies = []
        self._apply_modifiers_strategy = None
        self._result_cap_strategy = None

    # Properties
    @property
    def roll_modifier(self):
        return self._roll_modifier

    @property
    def ignore_negative_roll_mods(self):
        return self._ignore_negative_roll_mods

    @ignore_negative_roll_mods.setter
    def ignore_negative_roll_mods(self, value: bool):
        self._ignore_negative_roll_mods = value
    
    @property
    def base_odds_strategy(self):
        return self._base_odds_strategy

    @base_odds_strategy.setter
    def base_odds_strategy(self, strategy: ValueStrategy):
        self._base_odds_strategy = strategy

    @property
    def roll_modifier_strategies(self):
        return self._roll_modifier_strategies.copy()

    def append_roll_modifier_strategy(self, strategy: ValueStrategy):
        self._roll_modifier_strategies.append(strategy)
    
    def clear_roll_modifier_strategies(self):
        self._roll_modifier_strategies.clear()

    @property
    def apply_modifiers_strategy(self):
        return self._apply_modifiers_strategy

    @apply_modifiers_strategy.setter
    def apply_modifiers_strategy(self, strategy: ValueStrategy):
        self._apply_modifiers_strategy = strategy

    @property
    def result_cap_strategy(self):
        return self._result_cap_strategy

    @result_cap_strategy.setter
    def result_cap_strategy(self, strategy: ValueStrategy):
        self._result_cap_strategy = strategy

    # Other Methods
    def execute(self, node, ignore_negative_stat_mods=False, ignore_negative_roll_mods=False):
        raise NotImplementedError(self.__class__.__name__ + " must implement execute(self, node, ...)")
        # use base_odds_strategy to get initial success roll requirement
        # use calculate_modifiers to get stat_modifier and roll_modifier
        # use apply_modifiers_strategy to cap modifiers as necessary
        # use result_cap_strategy to constrain the final result within allowed limits

    def calculate_modifiers(self):
        raise NotImplementedError(self.__class__.__name__ + " must implement calculate_modifiers()")
        # for each strategy in stat_modifier_strategies, apply it to calculate stat_modifier, ignoring negative modifiers if ignore_negative_stat_mods is True
        # for each strategy in roll_modifier_strategies, apply it to calculate roll_modifier, ignoring negative modifiers if ignore_negative_roll_mods is True

class HitSuccessOddsStrategies(SuccessOddsStrategies):
    def __init__(self):
        super().__init__()
        self._skill_modifier = 0
        self._ignore_negative_skill_mods = False
        self._skill_modifier_strategies = []
    
    def cap_skill(skill: int) -> int:
        """Constrains the WS/BS stats to the valid range of (1,6].
        
        Args:
            skill (int): The skill value to be constrained.
        
        Returns:
            int: The constrained skill value within the range (1,6].
        
        Rules:
            [2.2.1]
                After all modifiers have been applied:
                    - WS cannot be 1+ (or better) or 7+ (or worse)
                    - BS cannot be 1+ (or better) or 7+ (or worse)
        """
        if skill <= 1:
            return 2
        elif skill > 6:
            return 6
        return skill

    @property
    def skill_modifier(self):
        return self._skill_modifier
    
    @skill_modifier.setter
    def skill_modifier(self, value: int):
        self._skill_modifier = value

    @property
    def ignore_negative_skill_mods(self):
        return self._ignore_negative_skill_mods

    @ignore_negative_skill_mods.setter
    def ignore_negative_skill_mods(self, value: bool):
        self._ignore_negative_skill_mods = value

    @property
    def skill_modifier_strategies(self):
        return self._skill_modifier_strategies.copy()

    def add_skill_modifier_strategy(self, strategy: ValueStrategy):
        self._skill_modifier_strategies.append(strategy)
    
    def clear_skill_modifier_strategies(self):
        self._skill_modifier_strategies.clear()
    


    
class WoundSuccessOddsStrategies(SuccessOddsStrategies):
    def __init__(self):
        super().__init__()
        self._strength_modifier = 0
        self._ignore_negative_strength_mods = False
        self._strength_modifier_strategies = []
        self._toughness_modifier = 0
        self._ignore_negative_toughness_mods = False
        self._toughness_modifier_strategies = []

    @property
    def strength_modifier(self):
        return self._strength_modifier

    @strength_modifier.setter
    def strength_modifier(self, value: int):
        self._strength_modifier = value

    @property
    def ignore_negative_strength_mods(self):
        return self._ignore_negative_strength_mods

    @ignore_negative_strength_mods.setter
    def ignore_negative_strength_mods(self, value: bool):
        self._ignore_negative_strength_mods = value

    @property
    def strength_modifier_strategies(self):
        return self._strength_modifier_strategies.copy()

    def add_strength_modifier_strategy(self, strategy: ValueStrategy):
        self._strength_modifier_strategies.append(strategy)

    def clear_strength_modifier_strategies(self):
        self._strength_modifier_strategies.clear()

    @property
    def toughness_modifier(self):
        return self._toughness_modifier

    @toughness_modifier.setter
    def toughness_modifier(self, value: int):
        self._toughness_modifier = value

    @property
    def ignore_negative_toughness_mods(self):
        return self._ignore_negative_toughness_mods

    @ignore_negative_toughness_mods.setter
    def ignore_negative_toughness_mods(self, value: bool):
        self._ignore_negative_toughness_mods = value

    @property
    def toughness_modifier_strategies(self):
        return self._toughness_modifier_strategies.copy()

    def add_toughness_modifier_strategy(self, strategy: ValueStrategy):
        self._toughness_modifier_strategies.append(strategy)

    def clear_toughness_modifier_strategies(self):
        self._toughness_modifier_strategies.clear()

class SaveSuccessOddsStrategies(SuccessOddsStrategies):
    def __init__(self):
        raise NotImplementedError(self.__class__.__name__ + " must implement __init__()")


class CritOddsStrategies(ValueStrategy):
    def __init__(self):
        self._threshold = 6
        self._conditional_odds_strategy = None

    @property
    def threshold(self):
        return self._threshold

    @threshold.setter
    def threshold(self, value: int):
        if value < 1:
            value = 1
        elif value > 6:
            value = 6
        self._threshold = value

    @property
    def conditional_odds_strategy(self):
        return self._conditional_odds_strategy

    @conditional_odds_strategy.setter
    def conditional_odds_strategy(self, strategy: ConditionalValueStrategy | None):
        self._conditional_odds_strategy = strategy
    
    def execute(self):
        threshold = self.threshold
        if self.conditional_odds_strategy is not None:
            raise NotImplementedError(self.__class__.__name__ + ".execute() must execute conditional odds strategy")
            # TODO: apply conditional odds strategy to adjust threshold

        return threshold


class OnSuccessStrategies:
    def __init__(self):
        self._dest_strategy = None

    @property
    def dest_strategy(self):
        return self._dest_strategy

    @dest_strategy.setter
    def dest_strategy(self, strategy: OnSuccessStrategy):
        self._dest_strategy = strategy

    def execute(self, data):
        if self._dest_strategy is None:
            raise ValueError("OnSuccess destination strategy not set")
        else:
            return self._dest_strategy.execute(data)

class OnFailStrategies:
    def __init__(self, current_stage: AttackStage):
        self._base_strategy = DefaultOnFailStrategy(current_stage)

    @property
    def base_strategy(self):
        return self._base_strategy

    @base_strategy.setter
    def base_strategy(self, strategy: OnFailStrategy):
        self._base_strategy = strategy

    def execute(self, data):
        if self._base_strategy is None:
            raise ValueError("OnFail base strategy not set")
        else:
            return self._base_strategy.execute()

class OnCritStrategies:
    def __init__(self):
        self._strategies = []

    @property
    def strategies(self):
        return self._strategies.copy()

    def add_strategy(self, strategy: OnCritStrategy):
        self._strategies.append(strategy)
    
    def clear_strategies(self):
        self._strategies.clear()

    def execute(self, data):
        if not self._strategies:
            raise ValueError("OnCrit strategies not set")
        results = []
        for strategy in self._strategies:
            results.append(strategy.execute(data))
        return results


# Attacks Roll Strategies?
class AttacksStatCap(ValueStrategy):
    def __init__(self):
        pass

    def execute(self, value: int):
        return value if value > 1 else 1

# Hit Roll Strategies
class HitRollModifierCap(ValueStrategy):
    def __init__(self):
        pass

    def execute(self, value: int):
        if value > 1:
            value = 1
        elif value < -1:
            value = -1
        return value

class SkillStatCap(ValueStrategy):
    def __init__(self):
        pass

    def execute(self, value: int):
        if value > 6:
            value = 6
        elif value < 2:
            value = 2
        return value

class HitThresholdCap(ValueStrategy):
    def __init__(self):
        pass

    def execute(self, value: int):
        if value > 6:
            value = 6
        elif value < 2:
            value = 2
        return value


# Wound Roll Strategies
class WoundRollModifierCap(ValueStrategy):
    def __init__(self):
        pass

    def execute(self, value: int):
        if value > 1:
            value = 1
        elif value < -1:
            value = -1
        return value

class ToughnessStatCap(ValueStrategy):
    def __init__(self):
        pass

    def execute(self, value: int):
        return value if value > 1 else 1

class StrengthStatCap(ValueStrategy):
    def __init__(self):
        pass

    def execute(self, value: int):
        return value if value > 1 else 1


# Save Roll Strategies
class ApStatCap(ValueStrategy):
    def __init__(self):
        pass

    def execute(self, value: int):
        return value if value > 0 else 0

class SaveThresholdCap(ValueStrategy):
    def __init__(self):
        pass

    def execute(self, value: int):
        if value > 7:
            value = 7
        elif value < 2:
            value = 2
        return value


# Damage Roll Strategies
class DamageStatCap(ValueStrategy):
    def __init__(self):
        pass

    def execute(self, value: int):
        return value if value > 1 else 1

# Generic Strategies
class BaseRollThreshold(ValueStrategy):
    def __init__(self, threshold: int):
        if threshold < 1:
            self.threshold = 1
        elif threshold > 6:
            self.threshold = 6
        else:
            self.threshold = threshold

    def execute(self):
        return self.threshold

# Stage Transition Strategies

class DefaultOnSuccessStrategy(OnSuccessStrategy):
    def __init__(self, stage: AttackStage):
        self._stage = stage

    def execute(self):
        self._stage.success_node.add_child(self._stage.next_stage.roll_node, 1.0)

class DefaultOnCritStrategy(OnCritStrategy):
    def __init__(self, stage: AttackStage):
        self._stage = stage

    def execute(self):
        self._stage.crit_node.add_child(self._stage.next_stage.roll_node, 1.0)

class DefaultOnFailStrategy(OnFailStrategy):
    def __init__(self, stage: AttackStage):
        self._stage = stage

    def execute(self):
        self._stage.fail_node.add_child(self._stage.sequence_fail_node, 1.0)



