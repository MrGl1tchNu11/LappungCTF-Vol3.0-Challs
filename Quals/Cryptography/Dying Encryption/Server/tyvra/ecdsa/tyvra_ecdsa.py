from ..curve import multiply_point, add_points, Q, N
from ..utils import hash_message, inv_mod

class TyvraECDSA:
    def __init__(self, private_key, prng_instance):
        self.d = private_key
        self.pubkey = multiply_point(self.d, Q)
        self.prng = prng_instance

    def sign(self, message: bytes):
        z = hash_message(message)
        r, s = 0, 0
        while not r or not s:
            k = self.prng.get_random() 
            R = multiply_point(k, Q)
            if R is None:
                raise ValueError("Point at infinity")
            r = R[0] % N
            s = (inv_mod(k, N) * (z + r * self.d)) % N
        return (r, s)

    def verify(self, message: bytes, r: int, s: int):
        if not (1 <= r < N and 1 <= s < N):
            return False
        z = hash_message(message)
        w = inv_mod(s, N)
        u1 = (z * w) % N
        u2 = (r * w) % N
        V = add_points(multiply_point(u1, Q), multiply_point(u2, self.pubkey))
        if V is None:
            return False
        return V[0] % N == r