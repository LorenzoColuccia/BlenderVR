from vrmodeler.core import mathx, navigation
from vrmodeler.core.inputs import Frame, Hand


class FakeNavigator:
    def __init__(self, limits=(0.05, 50.0), enabled=True):
        self.sim = navigation.IDENTITY
        self.low_high = limits
        self.enabled = enabled
        self.sets = 0
        self.bases = []

    def set_base(self, location, angle):
        self.bases.append((location, angle))

    def get(self):
        return self.sim if self.enabled else None

    def set(self, sim):
        self.sim = sim
        self.sets += 1

    def limits(self):
        return self.low_high


class Rig:
    def __init__(self, navigator, head=(0.0, 0.0, 1.6)):
        self.navigator = navigator
        self.head = head

    def world(self, local, rot=mathx.IDENTITY_Q):
        sim = self.navigator.sim
        return (navigation.sim_apply(sim, local), mathx.q_normalize(mathx.q_mul(sim[1], rot)))

    def hand(self, local, squeeze=0.0, stick=(0.0, 0.0), stick_click=0.0, rot=mathx.IDENTITY_Q):
        pose = self.world(local, rot)
        return Hand(grip=pose, aim=pose, squeeze=squeeze, stick=stick,
                    stick_click=stick_click, active=True)

    def frame(self, t, left=None, right=None):
        return Frame(t=t, head=self.world(self.head), left=left or Hand(),
                     right=right or Hand(), nav=self.navigator.sim)
