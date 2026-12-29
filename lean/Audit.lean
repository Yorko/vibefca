import Frontier

-- Run `lake build` first. `#print axioms` follows transitive dependencies.
#check Frontier.finite_correct
#check Frontier.lattice_correct
#print axioms Frontier.finite_correct
#print axioms Frontier.lattice_correct
#print axioms Frontier.frontier_correct
#print axioms Frontier.sieve_correct
#print axioms Frontier.paths_agree
#print axioms Frontier.Holes.decode_iff
#print axioms Frontier.Holes.step_idem
#print axioms Frontier.Terminals.triple_iff_extent
#print axioms Frontier.inherited_rejection
#print axioms Frontier.live_suffix
#print axioms Frontier.grouped_meet
#print axioms Frontier.rank_attributes
#print axioms Frontier.repack_rows
#print axioms Frontier.thin_residual
