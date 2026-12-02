from ..curve import multiply_point, Q

__DEBUG_E = 0x190b4f34dbadc0ffee
P_point = multiply_point(__DEBUG_E, Q)

class TyvraPRNG:
    def __init__(self, seed):
        self.state = seed

    def get_random(self):
        next_state_point = multiply_point(self.state, P_point)
        if next_state_point is None:
            raise ValueError("TYVRA: Point at infinity")

        self.state = next_state_point[0]
        
        out_point = multiply_point(self.state, Q)
        if out_point is None:
            raise ValueError("TYVRA: Point at infinity")
        return out_point[0]