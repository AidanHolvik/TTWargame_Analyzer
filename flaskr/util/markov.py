import numpy as np
from numpy import ndarray
from scipy.fft import rfft, irfft, next_fast_len
from abc import ABC, abstractmethod

from flaskr.util.strategies import AttackStageStrategy


# Classes for representing a Markov tree
class AbstractNode(ABC):
    def __init__(self, damage: int | tuple[int, int, int]):
        if isinstance(damage, int):
            self.min = damage
            self.max = damage
        else:
            self.min = damage[0] + damage[2]  # min = num_dice + modifier
            self.max = (
                damage[0] * damage[1] + damage[2]
            )  # max = num_dice * num_sides + modifier

    @abstractmethod
    def dfs(
        self, probability: float
    ) -> (
        ndarray
    ):  # this class' implementation of dfs should only include debug statements
        pass


class Node(AbstractNode):
    def __init__(self, damage: int | tuple[int, int, int]):
        super().__init__(damage)
        self.children = []  # array of 2-tuples of type (Node, float)

    def add_child(self, new_child: AbstractNode, probability: float):
        self.children.append((new_child, probability))

    def dfs(self, probability: float) -> ndarray:
        super().dfs(probability)
        damage = np.zeros(self.max + 1)
        for node, success_chance in self.children:
            damage += node.dfs(probability * success_chance)

        return damage


class FailureNode(AbstractNode):
    def __init__(self, damage: int | tuple[int, int, int]):
        super().__init__(damage)
        self.child = None

    def dfs(self, probability: float) -> ndarray:
        super().dfs(probability)
        damage = np.zeros(self.max + 1)
        damage += self.child.complement(probability)
        return damage


class DamageNode(AbstractNode):
    def __init__(self, damage: int | tuple[int, int, int]):
        super().__init__(damage)
        if isinstance(damage, int):
            self.raw_pmf = np.zeros(self.max + 1, dtype=float)
            self.raw_pmf[damage] = 1.0
        else:
            num_dice = damage[0]
            num_sides = damage[1]
            modifier = damage[2]
            # Calculate distribution assuming all other rolls succeed
            fft_size = next_fast_len(self.max + 1, real=True)
            self.raw_pmf = np.zeros(fft_size)
            for i in range(1, num_sides + 1):
                self.raw_pmf[i] = 1

            cf = rfft(self.raw_pmf, n=fft_size)
            cf **= num_dice
            self.raw_pmf = irfft(cf, n=fft_size)
            self.raw_pmf = np.round(self.raw_pmf)

            self.raw_pmf = self.raw_pmf[: self.max + 1]
            self.raw_pmf /= num_sides**num_dice

    def dfs(self, probability: float) -> ndarray:
        super().dfs(probability)
        damage = np.zeros_like(self.raw_pmf)
        for i in range(self.min, self.max + 1):
            damage[i] = probability * self.raw_pmf[i]
        return damage

    def complement(self, probability) -> ndarray:
        damage = np.zeros_like(self.raw_pmf)
        damage[0] = probability
        return damage

# class MarkovTree:
#     def __init__(self, weapon: dict, defender: dict):
#         self.core_attacks = weapon["attacks"]

class AttackStage:
    def __init__(self, damage: int | tuple[int, int, int], strategy: AttackStageStrategy, extra_die: bool = False, sequence_fail_node: Node | None = None):
        self._next_stage = None
        self._branch_stage = None
        self._sequence_fail_node = sequence_fail_node
        self._roll_node = Node()
        self._reroll_node = Node()
        self._fail_node = Node()
        self._success_node = Node()
        self._crit_node = Node()

        self._strategy = strategy
        self._extra_die = extra_die
    
    @property
    def next_stage(self) -> AttackStage | None:
        return self._next_stage
    
    @next_stage.setter
    def next_stage(self, value: AttackStage | None):
        self._next_stage = value
    
    @property
    def branch_stage(self) -> AttackStage | None:
        return self._branch_stage

    @branch_stage.setter
    def branch_stage(self, value: AttackStage | None):
        self._branch_stage = value
    
    @property
    def sequence_fail_node(self) -> Node | None:
        return self._sequence_fail_node

    @sequence_fail_node.setter
    def sequence_fail_node(self, value: Node | None):
        self._sequence_fail_node = value
    
    @property
    def roll_node(self) -> Node:
        return self._roll_node

    @property
    def success_node(self) -> Node:
        return self._success_node

    @property
    def reroll_node(self) -> Node:
        return self._reroll_node

    @property
    def fail_node(self) -> Node:
        return self._fail_node

    @property
    def crit_node(self) -> Node:
        return self._crit_node

    @property
    def extra_die(self) -> bool:
        return self._extra_die
    
    @property
    def strategy(self) -> AttackStageStrategy:
        return self._strategy
    
    @strategy.setter
    def strategy(self, value: AttackStageStrategy):
        self._strategy = value

class HitStage(AttackStage):
    def __init__(self, damage: int | tuple[int, int, int], strategy: AttackStageStrategy, extra_die: bool = False, sequence_fail_node: Node | None = None):
        super().__init__(damage, strategy, extra_die, sequence_fail_node)