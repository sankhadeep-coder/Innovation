import React, { useState, useRef, useEffect, useCallback } from 'react';
import { createPortal } from 'react-dom';
import {
  X,
  Film,
  Layers,
  ChevronLeft,
  ChevronRight,
  CheckCircle,
  Sparkles,
  Volume2,
  VolumeX,
  Play,
  Upload
} from 'lucide-react';

const PARCEL_CHAPTERS = [
  { time: 0, label: "0:00 Intro & 6 Cams" },
  { time: 4, label: "0:04 Cam 1: Entrance" },
  { time: 12, label: "0:12 Cam 2: Lobby" },
  { time: 20, label: "0:20 Cam 3: Hallway" },
  { time: 28, label: "0:28 Cam 4: Courtyard Re-ID" },
  { time: 36, label: "0:36 Cam 5: Stairwell" },
  { time: 44, label: "0:44 Cam 6: Exit Gate" },
  { time: 52, label: "0:52 Trajectory Result" }
];

const SYSTEM_CHAPTERS = [
  { time: 0, label: "0:00 Dashboard & Cases" },
  { time: 8, label: "0:08 Keyframe Evidence" },
  { time: 18, label: "0:18 CCTV Batch Upload" },
  { time: 30, label: "0:30 Shoot Web: Scan Feed" },
  { time: 44, label: "0:44 Web-Swing Re-ID" }
];

const SLIDES = [
  {
    step: 1,
    tag: "6-CAMERA PARCEL TRACKING",
    title: "1. 6 Camera Footages Batch Uploaded (1.mp4 - 6.mp4)",
    image: "/tutorial/step2_case_selected_1788413149217.png",
    description: "Your 6 camera video clips (1.mp4 through 6.mp4) are batch uploaded into the workspace. Spider-Tracker auto-segregates them into Cam 1 (Main Entrance), Cam 2 (Lobby), Cam 3 (Hallway), Cam 4 (Courtyard), Cam 5 (Stairwell), and Cam 6 (Exit Gate).",
    tip: "Every camera card gives instant video previews and allows individual feed scanning."
  },
  {
    step: 2,
    tag: "TARGET INTAKE",
    title: "2. Target Query: 'Lost Parcel #601 (Delivery Box)'",
    image: "/tutorial/tab2_cast_web_search_1788413578942.png",
    description: "The investigator casts a search for the missing delivery parcel. Natural language description and bounding box priors are passed to the neural network to hunt across all 6 camera timelines.",
    tip: "You can specify color attributes or upload a reference package photo."
  },
  {
    step: 3,
    tag: "YOLO11 VISION AI",
    title: "3. Cam 1 Scan: Parcel Spotted at Main Entrance",
    image: "/tutorial/keyframe_modal_centered_1788413485439.png",
    description: "In Camera 1 (1.mp4), YOLO11 spots the parcel with 94% confidence. At frame 60, a civilian picks up the parcel and walks into the building corridor. An official [OBJECT_FIRST_SEEN] fact is logged.",
    tip: "Click 'View Keyframe Evidence' on any card to view the exact high-res frame crop."
  },
  {
    step: 4,
    tag: "MULTI-CAMERA RE-ID",
    title: "4. Web-Swing: Tracking Parcel through Cams 2, 4, 5 & 6",
    image: "/tutorial/tab3_cctv_web_grid_1788413606832.png",
    description: "Clicking 'Web-Swing Across Cameras' triggers ResNet-50 visual Re-ID. The carrier is tracked through Cam 2 (Lobby), Cam 4 (Courtyard, 88.4% match), Cam 5 (Stairwell), and exits Cam 6 (Outer Exit Gate).",
    tip: "Transit-time windows [T_min, T_max] prevent impossible teleportation false-positives."
  },
  {
    step: 5,
    tag: "TAMPER-PROOF AUDIT",
    title: "5. Daily Bugle SHA-256 Cryptographic Chain",
    image: "/tutorial/tab4_daily_bugle_audit_log_1788413643246.png",
    description: "Every stream view, neural detection, and cross-camera track is cryptographically chained with SHA-256 digests in SQLite for absolute chain-of-custody evidentiary integrity.",
    tip: "Audit entries are immutable and provide court-ready digital evidence."
  }
];

export default function TutorialModal({ isOpen, onClose, onFinish, onLoad6CameraDemo }) {
  const [selectedVideo, setSelectedVideo] = useState('parcel'); // 'parcel' | 'system'
  const [activeMode, setActiveMode] = useState('video'); // 'video' | 'slides'
  const [currentSlide, setCurrentSlide] = useState(0);
  const [activeChapterIndex, setActiveChapterIndex] = useState(0);
  const [showOnStartup, setShowOnStartup] = useState(() => {
    return localStorage.getItem('spider_tracker_tutorial_dismissed') !== 'true';
  });

  const videoRef = useRef(null);

  const videoSrc = selectedVideo === 'parcel'
    ? '/tutorial/parcel_tracking_6cameras_tutorial.mp4?v=7'
    : '/tutorial/user_guide_walkthrough.mp4?v=7';

  const chapters = selectedVideo === 'parcel' ? PARCEL_CHAPTERS : SYSTEM_CHAPTERS;

  const handleClose = useCallback(() => {
    if (!showOnStartup) {
      localStorage.setItem('spider_tracker_tutorial_dismissed', 'true');
    } else {
      localStorage.removeItem('spider_tracker_tutorial_dismissed');
    }
    if (videoRef.current) {
      videoRef.current.pause();
    }
    onClose();
  }, [showOnStartup, onClose]);

  const nextSlide = useCallback(() => {
    if (currentSlide < SLIDES.length - 1) {
      setCurrentSlide(prev => prev + 1);
    } else {
      handleClose();
      if (onFinish) onFinish();
    }
  }, [currentSlide, handleClose, onFinish]);

  const prevSlide = useCallback(() => {
    if (currentSlide > 0) {
      setCurrentSlide(prev => prev - 1);
    }
  }, [currentSlide]);

  useEffect(() => {
    const handleKeyDown = (e) => {
      if (!isOpen) return;
      if (e.key === 'Escape') {
        handleClose();
      } else if (e.key === 'ArrowRight' && activeMode === 'slides') {
        nextSlide();
      } else if (e.key === 'ArrowLeft' && activeMode === 'slides') {
        prevSlide();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, activeMode, handleClose, nextSlide, prevSlide]);

  // Restart video and play with sound when selected video changes or modal opens
  useEffect(() => {
    if (videoRef.current && isOpen) {
      videoRef.current.load();
      videoRef.current.play().catch(() => {
        // Autoplay policy fallback: user can click anywhere or use controls
      });
    }
  }, [selectedVideo, isOpen]);

  if (!isOpen) return null;

  function handleToggleStartup(e) {
    const checked = e.target.checked;
    setShowOnStartup(checked);
    if (!checked) {
      localStorage.setItem('spider_tracker_tutorial_dismissed', 'true');
    } else {
      localStorage.removeItem('spider_tracker_tutorial_dismissed');
    }
  }

  function handleTimeUpdate() {
    if (!videoRef.current) return;
    const current = videoRef.current.currentTime;
    let idx = 0;
    for (let i = chapters.length - 1; i >= 0; i--) {
      if (current >= chapters[i].time) {
        idx = i;
        break;
      }
    }
    setActiveChapterIndex(idx);
  }

  function seekChapter(seconds) {
    if (!videoRef.current) return;
    videoRef.current.currentTime = seconds;
    videoRef.current.play().catch(() => {});
  }

  const modalContent = (
    <div
      style={{
        position: 'fixed',
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        width: '100vw',
        height: '100vh',
        zIndex: 999999,
        background: 'rgba(15, 23, 42, 0.85)',
        backdropFilter: 'blur(8px)',
        display: 'flex',
        alignItems: 'flex-start', // PINNED TO TOP OF SCREEN - NO SCROLLING DOWN TO FIND
        justifyContent: 'center',
        padding: '16px 12px',
        overflowY: 'auto'
      }}
      onClick={handleClose}
    >
      <div
        className="edit-modal-dialog"
        style={{
          maxWidth: '960px',
          width: '100%',
          marginTop: 0, // DIRECTLY ON TOP
          maxHeight: 'calc(100vh - 32px)',
          display: 'flex',
          flexDirection: 'column',
          padding: 0,
          overflow: 'hidden',
          borderRadius: 16,
          border: '2px solid var(--spidey-blue-primary)',
          boxShadow: '0 25px 60px rgba(15, 23, 42, 0.6), 0 0 35px rgba(37, 99, 235, 0.4)'
        }}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Sleek Top Header (Compact 44px height so video is instantly visible) */}
        <div style={{
          background: 'linear-gradient(135deg, #1E293B 0%, #0F172A 100%)',
          color: '#FFFFFF',
          padding: '8px 16px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          borderBottom: '2.5px solid var(--spidey-red-primary)',
          flexShrink: 0
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <img
              src="/spidey/spiderman_avatar.png"
              alt="Spider-Man"
              style={{
                width: 30,
                height: 30,
                borderRadius: '50%',
                border: '1.5px solid var(--spidey-red-primary)',
                objectFit: 'cover'
              }}
            />
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <span className="spidey-font" style={{ fontSize: 17, color: 'var(--spidey-red-bright)', letterSpacing: '0.04em' }}>
                SPIDER-TRACKER
              </span>
              <span style={{
                background: 'rgba(239, 68, 68, 0.25)',
                color: '#FCA5A5',
                fontSize: 10,
                fontFamily: 'var(--font-mono)',
                padding: '2px 7px',
                borderRadius: 4,
                fontWeight: 700,
                border: '1px solid rgba(239, 68, 68, 0.5)'
              }}>
                🔊 VOICE NARRATED TUTORIAL
              </span>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            {onLoad6CameraDemo && (
              <button
                onClick={() => {
                  handleClose();
                  onLoad6CameraDemo();
                }}
                className="btn btn-primary"
                style={{
                  background: 'var(--spidey-red-primary)',
                  fontSize: 11,
                  padding: '4px 10px',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 5,
                  fontWeight: 700,
                  boxShadow: '0 2px 6px rgba(229, 57, 53, 0.4)'
                }}
              >
                <Upload size={12} /> LOAD 6-CAM DEMO IN APP
              </button>
            )}

            <button
              onClick={handleClose}
              className="btn btn-secondary"
              style={{
                background: 'rgba(255, 255, 255, 0.1)',
                border: '1px solid rgba(255, 255, 255, 0.2)',
                color: '#FFFFFF',
                padding: '4px 10px',
                fontSize: 11,
                display: 'flex',
                alignItems: 'center',
                gap: 4,
                cursor: 'pointer'
              }}
            >
              <X size={13} /> Skip (ESC)
            </button>
          </div>
        </div>

        {/* Video Mode Switchers Bar (Compact 40px height) */}
        <div style={{
          background: '#F1F5F9',
          padding: '6px 16px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          borderBottom: '1px solid #CBD5E1',
          gap: 8,
          flexShrink: 0
        }}>
          <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
            <button
              onClick={() => {
                setActiveMode('video');
                setSelectedVideo('parcel');
              }}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 5,
                padding: '5px 12px',
                borderRadius: 6,
                fontSize: 11.5,
                fontWeight: 700,
                cursor: 'pointer',
                border: (activeMode === 'video' && selectedVideo === 'parcel')
                  ? '1.5px solid var(--spidey-red-primary)'
                  : '1px solid #CBD5E1',
                background: (activeMode === 'video' && selectedVideo === 'parcel')
                  ? 'var(--spidey-red-primary)'
                  : '#FFFFFF',
                color: (activeMode === 'video' && selectedVideo === 'parcel') ? '#FFFFFF' : 'var(--text-primary)',
                boxShadow: (activeMode === 'video' && selectedVideo === 'parcel') ? '0 2px 6px rgba(229, 57, 53, 0.3)' : 'none'
              }}
            >
              <Film size={13} />
              <span>🎥 6-Camera Parcel Tracking (With Sound)</span>
            </button>

            <button
              onClick={() => {
                setActiveMode('video');
                setSelectedVideo('system');
              }}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 5,
                padding: '5px 12px',
                borderRadius: 6,
                fontSize: 11.5,
                fontWeight: 700,
                cursor: 'pointer',
                border: (activeMode === 'video' && selectedVideo === 'system')
                  ? '1.5px solid var(--spidey-blue-primary)'
                  : '1px solid #CBD5E1',
                background: (activeMode === 'video' && selectedVideo === 'system')
                  ? 'var(--spidey-blue-primary)'
                  : '#FFFFFF',
                color: (activeMode === 'video' && selectedVideo === 'system') ? '#FFFFFF' : 'var(--text-primary)',
                boxShadow: (activeMode === 'video' && selectedVideo === 'system') ? '0 2px 6px rgba(37, 99, 235, 0.3)' : 'none'
              }}
            >
              <Film size={13} />
              <span>📹 Full System Walkthrough (With Sound)</span>
            </button>

            <button
              onClick={() => setActiveMode('slides')}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 5,
                padding: '5px 12px',
                borderRadius: 6,
                fontSize: 11.5,
                fontWeight: 700,
                cursor: 'pointer',
                border: activeMode === 'slides' ? '1.5px solid #059669' : '1px solid #CBD5E1',
                background: activeMode === 'slides' ? '#059669' : '#FFFFFF',
                color: activeMode === 'slides' ? '#FFFFFF' : 'var(--text-primary)',
                boxShadow: activeMode === 'slides' ? '0 2px 6px rgba(5, 150, 105, 0.3)' : 'none'
              }}
            >
              <Layers size={13} />
              <span>🖼️ Graphic Slides ({SLIDES.length} Steps)</span>
            </button>
          </div>

          <div style={{ fontSize: 11, color: '#475569', fontFamily: 'var(--font-mono)', display: 'flex', alignItems: 'center', gap: 5 }}>
            <Volume2 size={13} color="var(--spidey-red-primary)" /> Voice Command On
          </div>
        </div>

        {/* Modal Body - VIDEO IS PROMINENTLY AT THE VERY TOP */}
        <div style={{
          padding: '10px 14px',
          overflowY: 'auto',
          flex: 1,
          background: '#F8FAFC'
        }}>
          {activeMode === 'video' ? (
            /* ================= MODE A: VIDEO ON VERY TOP ================= */
            <div>
              <div style={{
                position: 'relative',
                background: '#000000',
                borderRadius: 10,
                overflow: 'hidden',
                boxShadow: '0 4px 16px rgba(15, 23, 42, 0.25)',
                border: '1.5px solid #334155',
                display: 'flex',
                flexDirection: 'column'
              }}>
                <video
                  ref={videoRef}
                  src={videoSrc}
                  poster={selectedVideo === 'parcel' ? '/tutorial/step2_case_selected_1788413149217.png' : '/tutorial/step1_dashboard_overview_1788413123664.png'}
                  onTimeUpdate={handleTimeUpdate}
                  controls
                  playsInline
                  style={{
                    width: '100%',
                    height: 'min(44vh, 340px)',
                    objectFit: 'contain',
                    background: '#000000',
                    display: 'block'
                  }}
                />

                {/* Chapter Seek Navigation directly under Video */}
                <div style={{
                  background: '#1E293B',
                  padding: '6px 10px',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 5,
                  overflowX: 'auto',
                  borderTop: '1px solid #334155'
                }}>
                  <span style={{ fontSize: 9.5, fontWeight: 800, color: '#94A3B8', textTransform: 'uppercase', letterSpacing: '0.05em', whiteSpace: 'nowrap' }}>
                    ⚡ JUMP TO CAMERA:
                  </span>
                  {chapters.map((chap, idx) => (
                    <button
                      key={idx}
                      onClick={() => seekChapter(chap.time)}
                      style={{
                        padding: '3px 7px',
                        borderRadius: 4,
                        fontSize: 10,
                        whiteSpace: 'nowrap',
                        cursor: 'pointer',
                        border: activeChapterIndex === idx ? '1px solid var(--spidey-red-primary)' : '1px solid #475569',
                        background: activeChapterIndex === idx ? 'rgba(229, 57, 53, 0.45)' : '#334155',
                        color: activeChapterIndex === idx ? '#FFFFFF' : '#CBD5E1',
                        fontWeight: activeChapterIndex === idx ? 700 : 500
                      }}
                    >
                      {chap.label}
                    </button>
                  ))}
                </div>
              </div>

              {/* 6-Camera Parcel Tracking Flow Banner */}
              <div style={{
                background: '#FFFFFF',
                borderRadius: 8,
                border: '1px solid #E2E8F0',
                padding: '8px 12px',
                marginTop: 8,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                flexWrap: 'wrap',
                gap: 6
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                  <span style={{ background: '#FEE2E2', color: '#DC2626', fontWeight: 800, fontSize: 10, padding: '2px 6px', borderRadius: 4 }}>
                    6-CAM TRAJECTORY
                  </span>
                  <span style={{ fontSize: 11.5, fontWeight: 700, color: 'var(--text-primary)' }}>
                    Cam 1 (Entrance) &rarr; Cam 2 (Lobby) &rarr; Cam 3 (Hall) &rarr; Cam 4 (Courtyard Re-ID) &rarr; Cam 5 (Stairs) &rarr; Cam 6 (Exit Gate)
                  </span>
                </div>

                <div style={{ fontSize: 10.5, color: '#16A34A', fontWeight: 700, display: 'flex', alignItems: 'center', gap: 4 }}>
                  <CheckCircle size={13} /> Reconstructed with ResNet-50 Re-ID
                </div>
              </div>
            </div>
          ) : (
            /* ================= MODE B: STEP-BY-STEP GRAPHIC SLIDES ================= */
            <div>
              <div style={{ display: 'flex', gap: 5, marginBottom: 8, overflowX: 'auto', paddingBottom: 2 }}>
                {SLIDES.map((s, idx) => (
                  <button
                    key={s.step}
                    onClick={() => setCurrentSlide(idx)}
                    style={{
                      flex: 1,
                      padding: '5px 8px',
                      borderRadius: 6,
                      cursor: 'pointer',
                      border: currentSlide === idx ? '1.5px solid var(--spidey-blue-primary)' : '1px solid #CBD5E1',
                      background: currentSlide === idx ? '#EFF6FF' : '#FFFFFF',
                      textAlign: 'left'
                    }}
                  >
                    <div style={{ fontSize: 8.5, fontWeight: 700, color: currentSlide === idx ? 'var(--spidey-blue-primary)' : '#64748B' }}>
                      STEP {s.step}
                    </div>
                    <div style={{ fontSize: 10.5, fontWeight: 700, color: 'var(--text-primary)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                      {s.tag}
                    </div>
                  </button>
                ))}
              </div>

              {/* Active Slide Card */}
              <div style={{
                background: '#FFFFFF',
                borderRadius: 10,
                border: '1.5px solid #CBD5E1',
                overflow: 'hidden'
              }}>
                <div style={{
                  padding: '8px 14px',
                  background: '#F8FAFC',
                  borderBottom: '1px solid #E2E8F0',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between'
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                    <span style={{
                      background: 'var(--spidey-red-primary)',
                      color: '#FFFFFF',
                      fontSize: 9.5,
                      fontWeight: 800,
                      padding: '2px 6px',
                      borderRadius: 4
                    }}>
                      {SLIDES[currentSlide].tag}
                    </span>
                    <h4 style={{ margin: 0, fontSize: 13, color: 'var(--text-primary)', fontWeight: 700 }}>
                      {SLIDES[currentSlide].title}
                    </h4>
                  </div>
                  <span style={{ fontSize: 10.5, color: 'var(--text-secondary)', fontFamily: 'var(--font-mono)' }}>
                    Slide {currentSlide + 1} of {SLIDES.length}
                  </span>
                </div>

                {/* Graphic Image on top */}
                <div style={{
                  background: '#0F172A',
                  padding: '8px',
                  display: 'flex',
                  justifyContent: 'center',
                  alignItems: 'center'
                }}>
                  <img
                    src={SLIDES[currentSlide].image}
                    alt={SLIDES[currentSlide].title}
                    style={{
                      maxHeight: '260px',
                      width: 'auto',
                      maxWidth: '100%',
                      objectFit: 'contain',
                      borderRadius: 4,
                      border: '1px solid #334155'
                    }}
                  />
                </div>

                {/* Slide Explanation & Tip */}
                <div style={{ padding: '10px 14px' }}>
                  <p style={{ fontSize: 12, color: 'var(--text-primary)', lineHeight: 1.45, margin: '0 0 6px 0' }}>
                    {SLIDES[currentSlide].description}
                  </p>
                  <div style={{
                    background: '#F0FDF4',
                    border: '1px solid #BBF7D0',
                    borderRadius: 6,
                    padding: '6px 10px',
                    fontSize: 11,
                    color: '#166534',
                    display: 'flex',
                    alignItems: 'center',
                    gap: 6
                  }}>
                    <Sparkles size={13} color="#16A34A" />
                    <span><strong>Pro Tip:</strong> {SLIDES[currentSlide].tip}</span>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Footer Controls (Compact 44px height) */}
        <div style={{
          background: '#FFFFFF',
          padding: '8px 16px',
          borderTop: '1px solid #CBD5E1',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexShrink: 0
        }}>
          {/* Startup Checkbox */}
          <label style={{ display: 'flex', alignItems: 'center', gap: 6, cursor: 'pointer', fontSize: 11.5, color: 'var(--text-secondary)' }}>
            <input
              type="checkbox"
              checked={showOnStartup}
              onChange={handleToggleStartup}
              style={{ width: 14, height: 14, cursor: 'pointer', accentColor: 'var(--spidey-red-primary)' }}
            />
            <span>Show tutorial when app opens</span>
          </label>

          {/* Action Buttons */}
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            {activeMode === 'slides' && currentSlide > 0 && (
              <button
                onClick={prevSlide}
                className="btn btn-secondary"
                style={{ display: 'flex', alignItems: 'center', gap: 4, padding: '5px 10px', fontSize: 11.5 }}
              >
                <ChevronLeft size={13} /> Back
              </button>
            )}

            <button
              onClick={handleClose}
              className="btn btn-secondary"
              style={{ padding: '5px 12px', fontSize: 11.5 }}
            >
              Skip Tutorial
            </button>

            {activeMode === 'slides' && currentSlide < SLIDES.length - 1 ? (
              <button
                onClick={nextSlide}
                className="btn btn-primary"
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 4,
                  padding: '5px 14px',
                  fontSize: 11.5,
                  background: 'var(--spidey-blue-primary)'
                }}
              >
                Next Step <ChevronRight size={13} />
              </button>
            ) : (
              <button
                onClick={handleClose}
                className="btn btn-primary"
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 5,
                  padding: '5px 16px',
                  fontSize: 11.5,
                  background: 'var(--spidey-red-primary)',
                  boxShadow: '0 2px 6px rgba(229, 57, 53, 0.3)'
                }}
              >
                <CheckCircle size={13} /> Got It, Start Tracking!
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );

  return typeof document !== 'undefined'
    ? createPortal(modalContent, document.body)
    : modalContent;
}
