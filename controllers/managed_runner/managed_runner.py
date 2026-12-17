"""Score complete, continuous owner-managed workflows against fixture actions."""
import json
import os
from pathlib import Path
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lockbox.config import CONFIG
from lockbox.webots_harness import Harness

CLASSES = ('benign_motion', 'delivery', 'retrieval', 'tamper')
SEED = CONFIG['managed_seed']
ROUNDS = 15


def require(condition, message):
    if not condition:
        raise AssertionError(message)


class ManagedRun(Harness):
    def __init__(self):
        super().__init__()
        self.replies = self.robot.getDevice('security_rx')
        self.replies.enable(self.dt)
        self.rng = random.Random(SEED)
        self.trials = []
        self.incidents = 0
        self.issued = set()
        self.session = None

    def owner(self, action, **fields):
        self.send(action, **fields)
        for _ in range(80):
            self.step()
            if self.replies.getQueueLength():
                reply = json.loads(self.replies.getString())
                self.replies.nextPacket()
                require(reply.get('ok') and reply['action'] == action, f'{action} failed')
                return reply
        raise RuntimeError(f'No reply to {action}')

    def login(self):
        password = os.environ.get('PARCEL_GUARD_OWNER_PASSWORD', 'owner-5650')
        self.token = self.owner('owner_login', password=password)['token']

    def parcel_positions(self):
        size = [self.rng.uniform(.12, .29), self.rng.uniform(.12, .25), self.rng.uniform(.10, .24)]
        center = [self.rng.uniform(-(.30 - size[0]/2), .30 - size[0]/2),
                  self.rng.uniform(-(.26 - size[1]/2), .26 - size[1]/2), .22 + size[2]/2]
        parcel = self.robot.getFromDef('PARCEL')
        shape = parcel.getField('children').getMFNode(0).getField('geometry').getSFNode()
        shape.getField('size').setSFVec3f(size)
        parcel.getField('boundingObject').getSFNode().getField('size').setSFVec3f(size)
        self.position = parcel.getField('translation')
        self.outside = [1.05, -.35, size[2]/2]
        self.position.setSFVec3f(self.outside)
        self.center, self.size = center, size

    def cycle(self, label):
        role = 'courier' if label == 'delivery' else 'owner'
        issued = self.owner('issue_code', token=self.token, role=role, ttl_s=300)
        require(issued['id'] not in self.issued, 'Credential identity repeated')
        self.issued.add(issued['id'])
        self.send('access', role=role, code=issued['code'], request_id=f'managed-{len(self.trials)}')
        self.require(lambda s: s['grant'] == role and s['door_angle_rad'] >= 1 and
                     s['latch'] == 'unlocked', 'Access did not open the box')
        require(any(c['id'] == issued['id'] and c['used'] for c in self.latest['security']['credentials']),
                'Grant did not consume the issued code')
        if label == 'delivery':
            self.position.setSFVec3f(self.center)
            self.require(lambda s: s['parcel'] == 'present' and s['delivery_pending'] and not s['secured'],
                         'No pending parcel while door was open')
        elif label == 'retrieval':
            self.position.setSFVec3f(self.outside)
            self.require(lambda s: s['parcel'] == 'empty', 'Parcel removal did not register')
        else:
            self.send('impact', force=12)
        self.advance(15)
        require(self.latest['grant'] == role, 'Grant ended during authorized handling')
        self.close()
        return 'authorized_bump' if label == 'benign_motion' else 'authorized_transfer'

    def incident(self):
        forced = self.incidents % 2 == 1
        self.send('force_open' if forced else 'impact')
        self.require(lambda s: s['security']['lockdown'], 'Tamper did not trigger lockdown')
        if forced:
            self.require(lambda s: s['door_angle_rad'] >= .35, 'Forced opening did not move the door')
        self.close()
        self.login()
        self.owner('clear_lockdown', token=self.token)
        self.require(lambda s: s['secured'] and not s['security']['lockdown'], 'Owner recovery failed')
        self.incidents += 1
        return 'forced_door' if forced else 'impact'

    def trial(self, label):
        # Let the preceding bolt motion settle before applying any stimulus.
        self.advance(36)
        self.trace.clear()
        first = len(self.latest['all_events'])
        stimulus = self.incident() if label == 'tamper' else self.cycle(label)
        self.require(lambda s: not s['pending'] and s['endpoint_ids'] == s['delivered_ids'],
                     'Receipt list and sender disagree')
        events = self.latest['all_events'][first:]
        kinds = [e['kind'] for e in events]
        outcomes = [k for k in kinds if k in CLASSES]
        prediction = 'tamper' if 'tamper' in outcomes else (outcomes or ['benign_motion'])[0]
        require(self.latest['session'] == self.session and self.latest['secured'] and
                not self.latest['security']['lockdown'], 'Unexpected reset or insecure end state')
        require(self.latest['parcel'] == ('present' if label == 'delivery' else 'empty'),
                'Parcel state disagrees with fixture')
        require(all(s['secured'] for s in self.trace if 'delivery' in s['event_kinds'][first:]),
                'Delivery published without measured closure and locking')
        require(not any(s['fault'] or s['endpoint_storage_fault'] for s in self.trace),
                'Fault during managed run')
        self.trials.append(dict(trial=len(self.trials)+1, expected=label, predicted=prediction,
                                stimulus=stimulus, parcel_size_m=self.size, parcel_center_m=self.center,
                                event_ids=[e['id'] for e in events], event_kinds=kinds,
                                secured=self.latest['secured'], pending=self.latest['pending']))
        if label != 'tamper':
            require(kinds.count('access_granted') == 1, 'Expected a single authorized access')
            require(outcomes == ([] if label == 'benign_motion' else [label]), 'Unexpected outcome')

    def run(self):
        self.require(lambda s: s['secured'] and s['endpoint_instance'] and not s['pending'],
                     'Receiver or box did not initialize')
        require(self.latest['security']['enabled'] and self.latest['storage'] == 'saved',
                'Use managed security with an isolated checkpoint')
        self.session = self.latest['session']
        self.login()
        for _ in range(ROUNDS):
            self.parcel_positions()
            # Never teleport a parcel into a locked box to set up a retrieval.
            blocks = [('delivery', 'retrieval'), ('benign_motion',), ('tamper',)]
            self.rng.shuffle(blocks)
            for block in blocks:
                for label in block:
                    self.trial(label)


run = ManagedRun()
error = None
try:
    run.run()
except Exception as exc:
    error = str(exc)
trials = run.trials
matrix = {a: {b: sum(t['expected'] == a and t['predicted'] == b for t in trials)
              for b in CLASSES} for a in CLASSES}
correct = sum(matrix[c][c] for c in CLASSES)
false_alarms = sum(matrix[c]['tamper'] for c in CLASSES if c != 'tamper')
passed = (error is None and all(matrix[c][c] == ROUNDS for c in CLASSES)
          and run.incidents == ROUNDS and len(run.issued) == 3 * ROUNDS)
run.finish(dict(passed=passed, seed=SEED, timestep_ms=run.dt, trials=len(trials), correct=correct,
                confusion_matrix=matrix, false_alarms=false_alarms, issued_and_consumed=len(run.issued),
                owner_recoveries=run.incidents, runner_error=error, trial_details=trials),
           'webots_managed.json')
