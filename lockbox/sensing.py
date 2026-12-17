"""Combine independent overhead and side views without using scene positions."""
import math

from .config import CONFIG
from .core import Sensors


class SensorFilter:
    def __init__(self):
        self.present = False
        self.overhead_present = self.side_present = False
        self.candidate = False
        self.samples = self.good_samples = self.mismatch_samples = 0
        self.disagreement = False

    def check_parcel(self, distances, side_distances):
        # The two views have independent hysteresis. Neither can change the
        # reported parcel state until both see the same thing for three frames.
        overhead_limit = CONFIG['parcel_exit_distance_m' if self.present else 'parcel_enter_distance_m']
        side_limit = CONFIG['side_exit_distance_m' if self.present else 'side_enter_distance_m']
        self.overhead_present = min(distances) < overhead_limit
        self.side_present = min(side_distances) < side_limit
        if self.overhead_present != self.side_present:
            self.samples = 0
            self.mismatch_samples += 1
            # During a transfer the parcel may break one beam first.
            if self.mismatch_samples >= CONFIG['parcel_disagreement_samples']:
                self.disagreement = True
        else:
            self.mismatch_samples = 0
            self.samples = self.samples + 1 if self.candidate == self.overhead_present else 1
            self.candidate = self.overhead_present
            if self.samples >= CONFIG['parcel_debounce_samples']:
                self.present = self.candidate
                self.disagreement = False
                return 'agree'
        return 'disagree' if self.disagreement else 'checking'

    def read(self, door, bolt, distances, acceleration, side_distances):
        severe = (len(acceleration) == 3 and all(math.isfinite(x) for x in acceleration)
                  and max(abs(x) for x in acceleration) > CONFIG['severe_impact_threshold_m_s2'])
        ranges = [*distances, *side_distances]
        valid = (len(distances) == CONFIG['sensor_grid'] ** 2
                 and len(side_distances) == CONFIG['sensor_grid'] and len(acceleration) == 3
                 and all(math.isfinite(x) for x in [door, bolt, *ranges, *acceleration]))
        detail = 'device feedback unavailable or not yet stable'
        if valid:
            valid = (CONFIG['door_min_feedback_rad'] <= door <= CONFIG['door_max_feedback_rad']
                     and CONFIG['bolt_min_feedback_m'] <= bolt <= CONFIG['bolt_max_feedback_m']
                     and all(0 <= x <= CONFIG['distance_max_feedback_m'] for x in ranges))
            if not valid:
                detail = 'sensor reading outside the modeled physical range'
        if not valid:
            self.samples = self.good_samples = self.mismatch_samples = 0
            return Sensors(parcel_present=self.present, latch_locked=False, latch_unlocked=False,
                           door_closed=False, valid=False, fault_detail=detail, severe_impact=severe,
                           parcel_check='unavailable')
        self.good_samples += 1
        check = self.check_parcel(distances, side_distances)
        if self.good_samples < CONFIG['parcel_debounce_samples']:
            return Sensors(parcel_present=self.present, latch_locked=False, latch_unlocked=False,
                           door_closed=False, valid=False, severe_impact=severe, parcel_check='checking')
        # A parcel conflict leaves the hinge and bolt trustworthy. In particular
        # a locked box must not retract its bolt just because the views differ.
        return Sensors(door_open=door > CONFIG['door_open_rad'], door_closed=door < CONFIG['door_closed_rad'],
                       parcel_present=self.present, latch_locked=bolt >= CONFIG['bolt_locked_m'],
                       latch_unlocked=bolt <= CONFIG['bolt_unlocked_m'],
                       impact=max(abs(x) for x in acceleration) > CONFIG['impact_threshold_m_s2'],
                       severe_impact=severe, parcel_check=check,
                       fault_detail=('Overhead and side sensors disagree. Check the parcel and restore the sensors.'
                                     if check == 'disagree' else ''))
