"""Regression for overlapping checkpoint identifiers in cloned scheduler plans."""
from scripts.prepare_cross_sqrt_experiment import replace


def test_checkpoint_name_is_not_replaced_again_inside_replacement():
    pairs=[('cross-step_50000','cross-sqrt-step_500000'),('step_50000','step_500000')]
    result=replace({'job':'cross-step_50000-train','deps':['cross-step_50000-export'],'tag':'step_50000'},pairs)
    assert result=={'job':'cross-sqrt-step_500000-train','deps':['cross-sqrt-step_500000-export'],'tag':'step_500000'}
