from . import color_ops, dyntopo_ops, multires_ops

STATES = (("paint", color_ops.state), ("multires", multires_ops.state),
          ("dyntopo", dyntopo_ops.state))


def add(state):
    for key, make in STATES:
        found = make()
        if found is not None:
            state[key] = found
    return state
