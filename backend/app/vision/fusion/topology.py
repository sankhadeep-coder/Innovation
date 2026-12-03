from typing import Dict, Tuple, Optional
import math

class CameraTopologyGraph:
    """
    Spatio-temporal camera transition graph.
    Models physical layout between cameras, enforcing travel feasibility:
      - Valid transitions between camera viewpoints.
      - Min and max plausible transit durations [T_min, T_max].
      - Calibrated camera clock offset adjustments.
    """
    def __init__(self):
        # Edges: (from_cam_id, to_cam_id) -> {"min_sec": float, "max_sec": float, "distance_m": float}
        self.transitions: Dict[Tuple[str, str], Dict[str, float]] = {}

    def add_transition(
        self,
        from_camera_id: str,
        to_camera_id: str,
        min_sec: float,
        max_sec: float,
        distance_m: float = 10.0,
        bidirectional: bool = True
    ):
        """Registers a physical transit path between two cameras."""
        self.transitions[(from_camera_id, to_camera_id)] = {
            "min_sec": min_sec,
            "max_sec": max_sec,
            "distance_m": distance_m
        }
        if bidirectional:
            self.transitions[(to_camera_id, from_camera_id)] = {
                "min_sec": min_sec,
                "max_sec": max_sec,
                "distance_m": distance_m
            }

    def is_transition_feasible(
        self,
        from_camera_id: str,
        to_camera_id: str,
        exit_time_sec: float,
        entry_time_sec: float,
        tolerance_sec: float = 2.0
    ) -> Tuple[bool, str]:
        """
        Validates whether movement from Camera A to Camera B is physically feasible.
        Args:
            from_camera_id: Origin camera ID.
            to_camera_id: Destination camera ID.
            exit_time_sec: Calibrated timestamp when target/carrier left Camera A.
            entry_time_sec: Calibrated timestamp when candidate entered Camera B.
            tolerance_sec: Clock jitter / detection onset tolerance.
        Returns:
            (is_feasible, reason_string)
        """
        if from_camera_id == to_camera_id:
            return True, "Same camera viewpoint"

        delta_t = entry_time_sec - exit_time_sec

        # Causality check: Entry into next camera cannot precede departure
        if delta_t < -tolerance_sec:
            return False, f"Causality violation: entry at {entry_time_sec:.1f}s precedes exit at {exit_time_sec:.1f}s (delta = {delta_t:.1f}s)"

        edge = (from_camera_id, to_camera_id)
        if edge in self.transitions:
            rule = self.transitions[edge]
            t_min = rule["min_sec"] - tolerance_sec
            t_max = rule["max_sec"] + tolerance_sec

            if delta_t < t_min:
                return False, f"Transition too fast: took {delta_t:.1f}s, min required is {rule['min_sec']}s (teleportation rejection)"
            if delta_t > t_max:
                return False, f"Transition expired: took {delta_t:.1f}s, max allowable is {rule['max_sec']}s (exceeded transition window)"

            return True, f"Valid transition: delta_t={delta_t:.1f}s within [{rule['min_sec']}s, {rule['max_sec']}s]"

        # Default spatial constraint: assume average walking velocity [0.5 m/s, 4.0 m/s]
        # For unregistered pairs, require reasonable forward temporal ordering within 300s
        if 0.0 <= delta_t <= 300.0:
            return True, f"Default temporal feasibility: forward transition delta_t={delta_t:.1f}s within 300s limit"
        
        return False, f"Unregistered camera pair with excessive time delta: {delta_t:.1f}s"
