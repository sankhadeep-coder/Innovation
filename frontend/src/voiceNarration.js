/**
 * Spider-Man Voice Narration System
 * Two Layers: Event Stingers & Ambient Background Narration
 * 
 * Rules:
 * - Ambient lines: play random variant, wait 8-15s, never repeat same line back-to-back.
 * - Duck/pause ambient volume when an event stinger plays, resume after stinger ends.
 * - Ambient audio is noticeably quieter (vol ~0.35) than event stingers (vol ~0.85).
 * - Scope playback to actively viewed investigation only.
 * - Full mute toggle in UI - silence both layers immediately.
 * - Fail silently if any audio file is missing or browser blocks autoplay.
 */

// Voice file mappings
export const EVENT_STINGERS = {
  OBJECT_FIRST_SEEN: '/assets/audio/voice/object_first_seen.mp3',
  PERSON_APPROACHES_OBJECT: '/assets/audio/voice/person_approaches_object.mp3',
  PERSON_PICKS_UP_OBJECT: '/assets/audio/voice/person_picks_up_object.mp3',
  PERSON_CARRIES_OBJECT: '/assets/audio/voice/person_carries_object.mp3',
  OBJECT_PLACED_DOWN: '/assets/audio/voice/object_placed_down.mp3',
  OBJECT_TRANSFERRED: '/assets/audio/voice/object_transferred.mp3',
  PERSON_EXITS_WITH_OBJECT: '/assets/audio/voice/person_exits_with_object.mp3',
  OBJECT_LAST_SEEN: '/assets/audio/voice/object_last_seen.mp3',
  OBJECT_DISAPPEARS: '/assets/audio/voice/object_disappears.mp3',
  INVESTIGATION_QUEUED: '/assets/audio/voice/investigation_queued.mp3',
  INVESTIGATION_COMPLETE_CLEAR: '/assets/audio/voice/investigation_complete_clear.mp3',
  INVESTIGATION_COMPLETE_FOUND: '/assets/audio/voice/investigation_complete_found.mp3',
  TRACKING_LOST: '/assets/audio/voice/tracking_lost.mp3',
  CROSS_CAMERA_MATCH: '/assets/audio/voice/cross_camera_match.mp3',
  ERROR_PROCESSING_FAILED: '/assets/audio/voice/error_processing_failed.mp3',
};

export const AMBIENT_POOLS = {
  PARSING: [
    '/assets/audio/voice/ambient_parsing_1.mp3',
    '/assets/audio/voice/ambient_parsing_2.mp3',
  ],
  SCANNING: [
    '/assets/audio/voice/ambient_scanning_1.mp3',
    '/assets/audio/voice/ambient_scanning_2.mp3',
    '/assets/audio/voice/ambient_scanning_3.mp3',
  ],
  CORRELATING: [
    '/assets/audio/voice/ambient_correlating_1.mp3',
    '/assets/audio/voice/ambient_correlating_2.mp3',
  ],
  BUILDING_REPORT: [
    '/assets/audio/voice/ambient_building_report_1.mp3',
    '/assets/audio/voice/ambient_building_report_2.mp3',
  ],
  LONG_WAIT: [
    '/assets/audio/voice/ambient_long_wait_1.mp3',
    '/assets/audio/voice/ambient_long_wait_2.mp3',
  ],
};

class VoiceNarrationManager {
  constructor() {
    this.isMuted = false;
    this.stingerAudio = null;
    this.ambientAudio = null;
    this.ambientTimer = null;
    this.currentAmbientState = null;
    this.lastAmbientClip = null;
    this.activeInvId = null;
    this.stingerPlaying = false;
  }

  setMuted(muted) {
    this.isMuted = muted;
    if (muted) {
      this.stopAll();
    }
  }

  setActiveInvestigation(invId) {
    if (this.activeInvId !== invId) {
      this.activeInvId = invId;
      // Switch active scope: reset ambient state if switched
      this.stopAmbient();
    }
  }

  // Layer 1: Event Stingers
  playStinger(stingerKey, targetInvId = null) {
    if (this.isMuted) return;
    if (targetInvId && this.activeInvId && targetInvId !== this.activeInvId) {
      return; // Scoped to active investigation
    }

    const url = EVENT_STINGERS[stingerKey] || stingerKey;
    if (!url) return;

    try {
      if (this.stingerAudio) {
        this.stingerAudio.pause();
        this.stingerAudio = null;
      }

      const audio = new Audio(url);
      audio.volume = 0.85;
      this.stingerAudio = audio;
      this.stingerPlaying = true;

      // Duck ambient audio while stinger is playing
      if (this.ambientAudio && !this.ambientAudio.paused) {
        this.ambientAudio.volume = 0.08;
      }

      audio.onended = () => {
        this.stingerPlaying = false;
        this.stingerAudio = null;
        // Restore ambient volume
        if (this.ambientAudio && !this.ambientAudio.paused && !this.isMuted) {
          this.ambientAudio.volume = 0.35;
        }
      };

      audio.onerror = () => {
        // Fail silently
        this.stingerPlaying = false;
        this.stingerAudio = null;
        if (this.ambientAudio && !this.ambientAudio.paused && !this.isMuted) {
          this.ambientAudio.volume = 0.35;
        }
      };

      const playPromise = audio.play();
      if (playPromise !== undefined) {
        playPromise.catch(() => {
          this.stingerPlaying = false;
          this.stingerAudio = null;
        });
      }
    } catch (e) {
      // Fail silently
    }
  }

  // Layer 2: Ambient Narration Loop
  startAmbient(stateName, targetInvId = null) {
    if (this.isMuted) return;
    if (targetInvId && this.activeInvId && targetInvId !== this.activeInvId) {
      return;
    }

    this.currentAmbientState = stateName;
    this.scheduleNextAmbientClip(true);
  }

  stopAmbient() {
    if (this.ambientTimer) {
      clearTimeout(this.ambientTimer);
      this.ambientTimer = null;
    }
    if (this.ambientAudio) {
      this.ambientAudio.pause();
      this.ambientAudio = null;
    }
    this.currentAmbientState = null;
    this.lastAmbientClip = null;
  }

  stopAll() {
    if (this.stingerAudio) {
      this.stingerAudio.pause();
      this.stingerAudio = null;
      this.stingerPlaying = false;
    }
    this.stopAmbient();
  }

  scheduleNextAmbientClip(immediate = false) {
    if (this.ambientTimer) {
      clearTimeout(this.ambientTimer);
      this.ambientTimer = null;
    }

    const delay = immediate ? 600 : (Math.floor(Math.random() * 7000) + 8000); // 8-15 seconds

    this.ambientTimer = setTimeout(() => {
      this.playNextAmbientClip();
    }, delay);
  }

  playNextAmbientClip() {
    if (this.isMuted || !this.currentAmbientState) return;

    const pool = AMBIENT_POOLS[this.currentAmbientState];
    if (!pool || pool.length === 0) return;

    // Pick random variant without repeating the same back-to-back
    let candidate = pool[Math.floor(Math.random() * pool.length)];
    if (pool.length > 1 && candidate === this.lastAmbientClip) {
      const remaining = pool.filter(c => c !== this.lastAmbientClip);
      candidate = remaining[Math.floor(Math.random() * remaining.length)];
    }
    this.lastAmbientClip = candidate;

    try {
      if (this.ambientAudio) {
        this.ambientAudio.pause();
        this.ambientAudio = null;
      }

      const audio = new Audio(candidate);
      // Ambient audio noticeably quieter than stingers
      audio.volume = this.stingerPlaying ? 0.08 : 0.35;
      this.ambientAudio = audio;

      audio.onended = () => {
        this.ambientAudio = null;
        if (this.currentAmbientState) {
          this.scheduleNextAmbientClip(false);
        }
      };

      audio.onerror = () => {
        // Fail silently
        this.ambientAudio = null;
        if (this.currentAmbientState) {
          this.scheduleNextAmbientClip(false);
        }
      };

      const playPromise = audio.play();
      if (playPromise !== undefined) {
        playPromise.catch(() => {
          // Autoplay policy or missing file: fail silently and schedule next
          this.ambientAudio = null;
          if (this.currentAmbientState) {
            this.scheduleNextAmbientClip(false);
          }
        });
      }
    } catch (e) {
      // Fail silently
      if (this.currentAmbientState) {
        this.scheduleNextAmbientClip(false);
      }
    }
  }
}

export const spideyVoice = new VoiceNarrationManager();
