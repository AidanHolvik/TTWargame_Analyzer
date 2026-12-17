from abc import ABC, abstractmethod
from copy import copy
from operator import ge
from typing import Any
from numbers import Number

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

class AttackStageStrategy:
    def __init__(self):
        self._crit_odds_strategies = None
        self._success_odds_strategies = None
        self._on_crit_strategies = None
        self._on_success_strategies = None
        self._on_fail_strategies = None

        self._success_odds = -1.0
        self._crit_odds = -1.0

    # Properties
    @property
    def crit_odds_strategies(self):
        return self._crit_odds_strategies
    
    @crit_odds_strategies.setter
    def crit_odds_strategies(self, strategy: CritOddsStrategies):
        self._crit_odds_strategies = strategy

    @property
    def success_odds_strategies(self):
        return self._success_odds_strategies

    @success_odds_strategies.setter
    def success_odds_strategies(self, strategy: SuccessOddsStrategies):
        self._success_odds_strategies = strategy

    @property
    def on_crit_strategies(self):
        return self._on_crit_strategies

    @on_crit_strategies.setter
    def on_crit_strategies(self, strategy: OnCritStrategies):
        self._on_crit_strategies = strategy

    @property
    def on_success_strategies(self):
        return self._on_success_strategies

    @on_success_strategies.setter
    def on_success_strategies(self, strategy: OnSuccessStrategies):
        self._on_success_strategies = strategy

    @property
    def on_fail_strategies(self):
        return self._on_fail_strategies

    @on_fail_strategies.setter
    def on_fail_strategies(self, strategy: OnFailStrategies):
        self._on_fail_strategies = strategy

    # Other Methods
    def crit_odds(self, data) -> float: # maybe different return type
        if self.crit_odds_strategies is None:
            return 0.0
        self._crit_odds = self._crit_odds_strategies.execute(data)
        return self._crit_odds
    
    def success_odds(self, data) -> float:
        if self.success_odds_strategies is None:
            return 0.0
        self._success_odds = self._success_odds_strategies.execute(data)
        return self._success_odds

    def fail_odds(self, critData, successData) -> float:
        if self._crit_odds < 0:
            self._crit_odds = self.crit_odds(critData)
        if self._success_odds < 0:
            self._success_odds = self.success_odds(successData)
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

class SuccessOddsStrategies(ValueStrategy):
    def __init__(self):
        self._stat_modifier = 0
        self._roll_modifier = 0
        self.ignore_negative_stat_mods = False
        self.ignore_negative_roll_mods = False
        
        self._base_odds_strategy = None
        self._stat_modifier_strategies = []
        self._roll_modifier_strategies = []
        self._apply_modifiers_strategy = None
        self._result_cap_strategy = None

    # Properties
    @property
    def stat_modifier(self):
        return self._stat_modifier

    @property
    def roll_modifier(self):
        return self._roll_modifier

    @property
    def ignore_negative_stat_mods(self):
        return self._ignore_negative_stat_mods

    @ignore_negative_stat_mods.setter
    def ignore_negative_stat_mods(self, value: bool):
        self._ignore_negative_stat_mods = value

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
    def stat_modifier_strategies(self):
        return copy(self._stat_modifier_strategies)

    def append_stat_modifier_strategy(self, strategy: ValueStrategy):
        self._stat_modifier_strategies.append(strategy)
    
    def clear_stat_modifier_strategies(self):
        self._stat_modifier_strategies.clear()

    @property
    def roll_modifier_strategies(self):
        return copy(self._roll_modifier_strategies)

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

class CritOddsStrategies(ValueStrategy):
    def __init__(self):
        self._base_odds_strategy = BaseRollThreshold(6)
        self._conditional_odds_strategy = None

    # Properties

    @property
    def base_odds_strategy(self):
        return self._base_odds_strategy

    @base_odds_strategy.setter
    def base_odds_strategy(self, strategy: ValueStrategy):
        self._base_odds_strategy = strategy

    @property
    def conditional_odds_strategy(self):
        return self._conditional_odds_strategy

    @conditional_odds_strategy.setter
    def conditional_odds_strategy(self, strategy: ConditionalValueStrategy | None):
        self._conditional_odds_strategy = strategy


class OnSuccessStrategies:
    def __init__(self):
        self._dest_strategy = None

    @property
    def dest_strategy(self):
        return self._dest_strategy

    @dest_strategy.setter
    def dest_strategy(self, strategy: Strategy):
        self._dest_strategy = strategy

    def execute(self, data):
        if self._dest_strategy is None:
            raise ValueError("OnSuccess destination strategy not set")
        else:
            return self._dest_strategy.execute(data)

class OnFailStrategies:
    def __init__(self):
        self._dest_strategy = None

    @property
    def dest_strategy(self):
        return self._dest_strategy

    @dest_strategy.setter
    def dest_strategy(self, strategy: Strategy):
        self._dest_strategy = strategy

    def execute(self, data):
        if self._dest_strategy is None:
            raise ValueError("OnFail destination strategy not set")
        else:
            return self._dest_strategy.execute(data)

class OnCritStrategies:
    def __init__(self):
        self._strategies = []

    @property
    def strategies(self):
        return copy(self._strategies)

    def add_strategy(self, strategy: Strategy):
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


# Strategy implementations


# ValueStrategy implementations
class BaseRollThreshold(ValueStrategy):
    def __init__(self, value: int):
        self._value = value

    def execute(self, **data):
        return self._value

# ConditionalValueStrategy implementations
