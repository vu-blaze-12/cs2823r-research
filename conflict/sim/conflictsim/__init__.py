"""conflictsim: exact Bayesian ideal answers for granular question answering over conflicting sources."""
from .hierarchy import Hierarchy, node_mass, node_out_mass, with_floor, from_boundaries, block_hierarchy, date_hierarchy, log_bin_hierarchy
from .model import Source, Spec, Item, generate, permute_item, exact_posterior, brute_posterior, source_factor, err_given_cell
from .decide import Scorer, es, ideal, regret, relation, min_level_mask, logical_claims, lex_set, greedy_set, logical_standard
from .baselines import BASELINES
from .conflict_types import TYPES, sample_item, base_prior
