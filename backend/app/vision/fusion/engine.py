from typing import List, Dict, Any, Optional, Tuple
import numpy as np
from dataclasses import dataclass
from backend.app.vision.reid.extractor import AppearanceFeatureExtractor
from backend.app.vision.fusion.topology import CameraTopologyGraph
from backend.app.core.security_context import SecurityContext, SecurityContextError
from backend.app.governance.audit import log_audit_event
from sqlalchemy.orm import Session

@dataclass
class CameraTrackSummary:
    camera_id: str
    camera_name: str
    track_id: int
    class_name: str
    first_seen_sec: float
    last_seen_sec: float
    keyframe_crops: List[np.ndarray]  # Representative crops for visual embedding
    events: List[Dict[str, Any]]
    carrier_track_id: Optional[int] = None  # Track ID of the person carrying this object (if any)

class MultiCameraFusionEngine:
    """
    Spatio-temporal multi-camera fusion engine with multi-signal candidate ranking.
    Associates tracks across multiple cameras by combining:
      1. Calibrated timestamps via camera clock offsets.
      2. Topology reachability and travel window [T_min, T_max].
      3. Appearance feature embedding matching (and optional reference image matching).
      4. Multi-signal ranking: appearance + topology + temporal + trajectory continuity.
      5. Dual tracking: Maintains both OBJECT_ID and CARRIER_ID across transitions.
    """
    def __init__(
        self,
        topology_graph: Optional[CameraTopologyGraph] = None,
        feature_extractor: Optional[AppearanceFeatureExtractor] = None,
        reid_similarity_threshold: float = 0.65
    ):
        self.topology = topology_graph or CameraTopologyGraph()
        self.extractor = feature_extractor or AppearanceFeatureExtractor(device="cuda")
        self.reid_threshold = reid_similarity_threshold

    def compute_multi_signal_score(
        self,
        appearance_sim: float,
        from_cam_id: str,
        to_cam_id: str,
        delta_t_sec: float
    ) -> Tuple[float, Dict[str, float]]:
        """
        Computes weighted multi-signal association score:
          Score = w_app * S_app + w_top * S_top + w_temp * S_temp
        Penalizes visual twins unless topological and temporal constraints validate the path.
        """
        # Topology score
        edge = (from_cam_id, to_cam_id)
        if edge in self.topology.transitions:
            rule = self.topology.transitions[edge]
            t_min, t_max = rule["min_sec"], rule["max_sec"]
            if t_min <= delta_t_sec <= t_max:
                top_score = 1.0
                # Temporal fit: peak around midpoint of expected transit
                mid_t = (t_min + t_max) / 2.0
                temp_score = max(0.0, 1.0 - abs(delta_t_sec - mid_t) / (t_max - t_min + 1e-5))
            else:
                top_score = 0.3
                temp_score = 0.1
        else:
            top_score = 0.5
            temp_score = max(0.0, 1.0 - (delta_t_sec / 300.0))

        # Weights
        w_app, w_top, w_temp = 0.50, 0.30, 0.20
        total_score = (w_app * max(0.0, appearance_sim)) + (w_top * top_score) + (w_temp * temp_score)
        signals = {
            "appearance_sim": float(appearance_sim),
            "topology_score": float(top_score),
            "temporal_score": float(temp_score),
            "composite_score": float(total_score)
        }
        return total_score, signals

    def fuse_investigation_tracks(
        self,
        camera_summaries: List[CameraTrackSummary],
        carrier_query_camera_id: str,
        carrier_query_track_id: int,
        reference_crop: Optional[np.ndarray] = None,
        security_context: Optional[SecurityContext] = None,
        db: Optional[Session] = None,
        investigation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Fuses multi-camera tracks beginning from a known carrier or target object.
        Supports optional reference image to bias and verify candidate matching.
        MANDATES verified SecurityContext to prevent unauthorized cross-camera tracking.
        """
        if not security_context or not isinstance(security_context, SecurityContext):
            raise SecurityContextError(
                "Audit-Bypass Rejected: fuse_investigation_tracks requires an explicit, verified SecurityContext."
            )

        security_context.validate_roles(["ADMIN", "INVESTIGATOR"])

        # Optional service-layer audit logging
        if db and investigation_id:
            log_audit_event(
                db=db,
                user_id=security_context.user_id,
                investigation_id=investigation_id,
                action="CROSS_CAMERA_REID_FUSION_START",
                resource_accessed=f"investigation:{investigation_id}:multi_camera",
                details=f"User '{security_context.username}' initiated cross-camera fusion across {len(camera_summaries)} track summaries."
            )
        # 1. Locate root track summary
        root_track = None
        for summary in camera_summaries:
            if summary.camera_id == carrier_query_camera_id and summary.track_id == carrier_query_track_id:
                root_track = summary
                break

        if not root_track or not root_track.keyframe_crops:
            return {
                "status": "NO_ORIGIN_TRACK",
                "trajectory": [],
                "linked_cameras": [carrier_query_camera_id],
                "cross_camera_events": []
            }

        # 2. Extract visual embedding for query track (and optional reference crop)
        query_embeddings = self.extractor.extract_features(root_track.keyframe_crops)
        query_centroid = np.mean(query_embeddings, axis=0)
        query_centroid /= np.linalg.norm(query_centroid)

        if reference_crop is not None:
            ref_emb = self.extractor.extract_features([reference_crop])[0]
            # Blend root observation with user reference image (70% observed CCTV, 30% user photo)
            query_centroid = (0.7 * query_centroid) + (0.3 * ref_emb)
            query_centroid /= np.linalg.norm(query_centroid)

        # 3. Chain through cameras chronologically
        is_person_target = (root_track.class_name == "person")
        trajectory = [{
            "camera_id": root_track.camera_id,
            "camera_name": root_track.camera_name,
            "track_id": root_track.track_id,
            "object_id": f"OBJ_{root_track.class_name.upper()}_{root_track.track_id}",
            "carrier_id": f"CARRIER_{root_track.carrier_track_id}" if root_track.carrier_track_id else (f"PERSON_{root_track.track_id}" if is_person_target else None),
            "class_name": root_track.class_name,
            "first_seen_sec": root_track.first_seen_sec,
            "last_seen_sec": root_track.last_seen_sec,
            "reid_score": 1.0,
            "composite_score": 1.0,
            "feasibility_reason": "Origin camera observation"
        }]

        current_departure_time = root_track.last_seen_sec
        current_camera_id = root_track.camera_id
        cross_camera_events = []

        # Group candidates by camera to evaluate all competing tracks in the target camera
        # rather than locking onto the earliest timestamp track.
        cams_in_order = []
        cams_candidates: Dict[str, List[CameraTrackSummary]] = {}
        for s in camera_summaries:
            if s.camera_id != current_camera_id and s.class_name == root_track.class_name and s.keyframe_crops:
                if s.camera_id not in cams_candidates:
                    cams_candidates[s.camera_id] = []
                    cams_in_order.append(s.camera_id)
                cams_candidates[s.camera_id].append(s)

        # Sort cameras by earliest candidate observation
        cams_in_order.sort(key=lambda cid: min(s.first_seen_sec for s in cams_candidates[cid]))

        visited_cameras = {root_track.camera_id}

        for target_cam_id in cams_in_order:
            if target_cam_id in visited_cameras:
                continue

            best_candidate = None
            best_comp_score = -1.0
            best_sim = 0.0
            best_signals = {}
            best_reason = ""
            best_delta_t = 0.0

            for cand in cams_candidates[target_cam_id]:
                delta_t = cand.first_seen_sec - current_departure_time
                is_feasible, reason = self.topology.is_transition_feasible(
                    from_camera_id=current_camera_id,
                    to_camera_id=cand.camera_id,
                    exit_time_sec=current_departure_time,
                    entry_time_sec=cand.first_seen_sec
                )

                if not is_feasible:
                    continue

                # Check Re-ID appearance similarity
                cand_embs = self.extractor.extract_features(cand.keyframe_crops)
                cand_centroid = np.mean(cand_embs, axis=0)
                cand_centroid /= np.linalg.norm(cand_centroid)

                sim = AppearanceFeatureExtractor.compute_similarity(query_centroid, cand_centroid)

                comp_score, signals = self.compute_multi_signal_score(
                    appearance_sim=sim,
                    from_cam_id=current_camera_id,
                    to_cam_id=cand.camera_id,
                    delta_t_sec=delta_t
                )

                if sim >= self.reid_threshold and comp_score >= 0.55:
                    if comp_score > best_comp_score:
                        best_comp_score = comp_score
                        best_candidate = cand
                        best_sim = sim
                        best_signals = signals
                        best_reason = reason
                        best_delta_t = delta_t

            if best_candidate is not None:
                visited_cameras.add(best_candidate.camera_id)
                cross_camera_events.append({
                    "event_type": "OBJECT_TRANSIT_LINK" if not is_person_target else "CARRIER_CROSS_CAMERA_MATCH",
                    "from_camera_id": current_camera_id,
                    "to_camera_id": best_candidate.camera_id,
                    "from_time_sec": current_departure_time,
                    "to_time_sec": best_candidate.first_seen_sec,
                    "transit_duration_sec": round(best_delta_t, 2),
                    "reid_similarity": round(float(best_sim), 3),
                    "composite_score": round(float(best_comp_score), 3),
                    "signals": best_signals,
                    "confidence_band": "HIGH" if best_comp_score >= 0.75 else "MEDIUM",
                    "description": f"Target ({best_candidate.class_name}) tracked from {current_camera_id} to {best_candidate.camera_name} (similarity {best_sim:.2f}, composite score {best_comp_score:.2f}, transit {best_delta_t:.1f}s)."
                })

                trajectory.append({
                    "camera_id": best_candidate.camera_id,
                    "camera_name": best_candidate.camera_name,
                    "track_id": best_candidate.track_id,
                    "object_id": f"OBJ_{best_candidate.class_name.upper()}_{best_candidate.track_id}",
                    "carrier_id": f"CARRIER_{best_candidate.carrier_track_id}" if best_candidate.carrier_track_id else (f"PERSON_{best_candidate.track_id}" if is_person_target else None),
                    "class_name": best_candidate.class_name,
                    "first_seen_sec": best_candidate.first_seen_sec,
                    "last_seen_sec": best_candidate.last_seen_sec,
                    "reid_score": round(float(best_sim), 3),
                    "composite_score": round(float(best_comp_score), 3),
                    "feasibility_reason": best_reason
                })

                current_departure_time = best_candidate.last_seen_sec
                current_camera_id = best_candidate.camera_id

        return {
            "status": "COMPLETED",
            "origin_camera_id": carrier_query_camera_id,
            "origin_track_id": carrier_query_track_id,
            "trajectory": trajectory,
            "linked_camera_count": len(trajectory),
            "cross_camera_events": cross_camera_events
        }

