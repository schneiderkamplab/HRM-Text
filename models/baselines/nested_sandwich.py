"""Two outer passes of a shared core and suffix, with no auxiliary state."""
from models.baselines.sandwich import Sandwich


class NestedSandwich(Sandwich):
    def __init__(self, config_dict):
        super().__init__(config_dict)
        if self.injection_mode != 'none' or self.prelude_layers or not self.coda_layers:
            raise ValueError('NestedSandwich expects zero prefix, a suffix and no injection')
        # The inherited forward normalizes once, after both passes. Its cache
        # factory uses execution_order at call time, one slot per application.
        self.execution_order = self.execution_order * 2


class GroupedSandwich(NestedSandwich):
    """Match the two outer passes' layer counts, grouping both suffixes last."""

    def __init__(self, config_dict):
        super().__init__(config_dict)
        core = tuple(range(self.core_layers))
        suffix = tuple(range(self.core_layers, len(self.layers)))
        self.execution_order = core * (2 * self.recurrence) + suffix * 2
