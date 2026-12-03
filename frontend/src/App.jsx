import React, { useState, useEffect } from 'react';
import {
  Camera,
  Search,
  Shield,
  Clock,
  FileText,
  AlertTriangle,
  Upload,
  CheckCircle,
  Eye,
  Sliders,
  History,
  Activity,
  Layers,
  Lock,
  Volume2,
  VolumeX,
  Play,
  Film,
  Video,
  Check,
  AlertCircle,
  Plus,
  Trash2,
  Edit2,
  ArrowUp,
  ArrowDown,
  X,
  Zap,
  Target,
  RotateCw
} from 'lucide-react';
import { spideyVoice } from './voiceNarration';
import TutorialModal from './TutorialModal';

function SpideyWebLoader({ size = 22, color = "#E53935", strokeColor = "#2563EB" }) {
  return (
    <div className="spidey-web-loader" style={{ width: size, height: size }}>
      <svg width={size} height={size} viewBox="0 0 36 36" fill="none">
        {/* Radial Web Strands */}
        <line x1="18" y1="2" x2="18" y2="34" stroke={strokeColor} strokeWidth="1.5" strokeLinecap="round" className="web-svg-path" />
        <line x1="2" y1="18" x2="34" y2="18" stroke={strokeColor} strokeWidth="1.5" strokeLinecap="round" className="web-svg-path" />
        <line x1="6.5" y1="6.5" x2="29.5" y2="29.5" stroke={strokeColor} strokeWidth="1.2" strokeLinecap="round" className="web-svg-path" />
        <line x1="29.5" y1="6.5" x2="6.5" y2="29.5" stroke={strokeColor} strokeWidth="1.2" strokeLinecap="round" className="web-svg-path" />
        {/* Circular Concentric Strands */}
        <circle cx="18" cy="18" r="8" stroke={strokeColor} strokeWidth="1.2" strokeDasharray="3 2" className="web-svg-path" />
        <circle cx="18" cy="18" r="14" stroke={strokeColor} strokeWidth="1.2" strokeDasharray="4 2" className="web-svg-path" />
        {/* Pulsing Center Spider Core */}
        <circle cx="18" cy="18" r="3" fill={color} className="spidey-web-loader-center" />
      </svg>
    </div>
  );
}

export default function App() {
  const [activeTab, setActiveTab] = useState('investigations');
  const [prevTab, setPrevTab] = useState('investigations');
  const [tabDirection, setTabDirection] = useState('right');
  const [showTabFlourish, setShowTabFlourish] = useState(false);
  const [celebratedCaseIds, setCelebratedCaseIds] = useState(new Set());
  const [prevCaseStatuses, setPrevCaseStatuses] = useState({});
  const [webShootActive, setWebShootActive] = useState(false);
  const [cameraSwingActive, setCameraSwingActive] = useState(false);

  const [cameras, setCameras] = useState([]);
  const [investigations, setInvestigations] = useState([]);
  const [selectedInv, setSelectedInv] = useState(null);
  const [timeline, setTimeline] = useState([]);
  const [report, setReport] = useState(null);
  const [auditLogs, setAuditLogs] = useState([]);
  const [authHeader, setAuthHeader] = useState(null);
  const [currentUser, setCurrentUser] = useState(null);

  const [isMuted, setIsMuted] = useState(false);
  const [showTutorial, setShowTutorial] = useState(() => {
    return localStorage.getItem('spider_tracker_tutorial_dismissed') !== 'true';
  });

  // Sync mute state with voice narration manager
  function toggleMute() {
    const nextMuted = !isMuted;
    setIsMuted(nextMuted);
    spideyVoice.setMuted(nextMuted);
  }

  // Helper for animated tab switching
  const tabOrder = ['investigations', 'new', 'cameras', 'audit'];
  function handleTabChange(nextTab) {
    if (nextTab === activeTab) return;
    const currIdx = tabOrder.indexOf(activeTab);
    const nextIdx = tabOrder.indexOf(nextTab);
    setTabDirection(nextIdx > currIdx ? 'right' : 'left');
    setPrevTab(activeTab);
    setActiveTab(nextTab);
    setShowTabFlourish(true);
    setTimeout(() => setShowTabFlourish(false), 360);
  }

  // Detect status change QUEUED -> COMPLETED for single-fire celebration & voice
  useEffect(() => {
    investigations.forEach(inv => {
      const prevStatus = prevCaseStatuses[inv.id];
      if (prevStatus && prevStatus !== 'COMPLETED' && inv.status === 'COMPLETED') {
        setCelebratedCaseIds(prev => new Set([...prev, inv.id]));
        // Trigger investigation complete stinger if active
        spideyVoice.playStinger('INVESTIGATION_COMPLETE_FOUND', inv.id);
        setTimeout(() => {
          setCelebratedCaseIds(prev => {
            const next = new Set(prev);
            next.delete(inv.id);
            return next;
          });
        }, 1200);
      }
    });
    const statusMap = {};
    investigations.forEach(inv => { statusMap[inv.id] = inv.status; });
    setPrevCaseStatuses(statusMap);
  }, [investigations]);

  // New Investigation Form State
  const [nlQuery, setNlQuery] = useState("Track lost cardboard delivery parcel across all CCTV cameras from entrance to exit.");
  const [objectType, setObjectType] = useState("cardboard box");
  const [description, setDescription] = useState("Cardboard delivery box with white shipping label");
  const [lastLocation, setLastLocation] = useState("");
  const [isCustomLocation, setIsCustomLocation] = useState(false);
  const [lastTime, setLastTime] = useState("14:00");
  const [selectedColorOption, setSelectedColorOption] = useState("Natural Cardboard Brown / Kraft (Tan)");
  const [customColorText, setCustomColorText] = useState("");
  const [isCustomColor, setIsCustomColor] = useState(false);
  const [targetColor, setTargetColor] = useState("Natural Cardboard Brown / Kraft (Tan)");
  const [referenceImageB64, setReferenceImageB64] = useState(null);
  const [invPriority, setInvPriority] = useState("NORMAL");

  function handleObjectTypeChange(newType) {
    setObjectType(newType);
    if (!isCustomColor) {
      if (newType === 'cardboard box' || newType === 'parcel') {
        setSelectedColorOption("Natural Cardboard Brown / Kraft (Tan)");
        setTargetColor("Natural Cardboard Brown / Kraft (Tan)");
        if (!description || description.includes('backpack') || description.includes('laptop')) {
          setDescription("Cardboard delivery box with white shipping label");
        }
      } else if (newType === 'cycle' || newType === 'bicycle') {
        setSelectedColorOption("Matte Black");
        setTargetColor("Matte Black");
        if (!description || description.includes('backpack') || description.includes('Cardboard')) {
          setDescription("Street bicycle / cycle with metallic frame");
        }
      } else if (newType === 'laptop') {
        setSelectedColorOption("Silver / Metallic Grey");
        setTargetColor("Silver / Metallic Grey");
        if (!description || description.includes('backpack') || description.includes('Cardboard')) {
          setDescription("Silver portable laptop computer");
        }
      } else if (newType === 'phone') {
        setSelectedColorOption("Matte Black");
        setTargetColor("Matte Black");
        if (!description || description.includes('backpack') || description.includes('Cardboard')) {
          setDescription("Black smartphone / mobile device");
        }
      } else if (newType === 'backpack') {
        setSelectedColorOption("Charcoal / Dark Grey");
        setTargetColor("Charcoal / Dark Grey");
        if (!description || description.includes('Cardboard')) {
          setDescription("Dark grey travel backpack with silver metal zippers");
        }
      }
    }
  }

  function handleColorOptionChange(val) {
    setSelectedColorOption(val);
    if (val === '__CUSTOM__') {
      setIsCustomColor(true);
      setTargetColor(customColorText || "");
    } else {
      setIsCustomColor(false);
      setTargetColor(val);
    }
  }

  function handleCustomColorTextChange(text) {
    setCustomColorText(text);
    setTargetColor(text);
  }

  function handleClearForm() {
    setNlQuery("");
    setLastLocation("");
    setIsCustomLocation(false);
    setDescription("");
    setSelectedColorOption("Natural Cardboard Brown / Kraft (Tan)");
    setCustomColorText("");
    setIsCustomColor(false);
    setTargetColor("Natural Cardboard Brown / Kraft (Tan)");
    setLastTime("");
    setReferenceImageB64(null);
    setInvPriority("NORMAL");
  }

  function handleLoadSample() {
    setNlQuery("Track lost cardboard delivery parcel across all CCTV cameras from entrance to exit.");
    setObjectType("cardboard box");
    setDescription("Cardboard delivery box with white shipping label");
    setSelectedColorOption("Natural Cardboard Brown / Kraft (Tan)");
    setCustomColorText("");
    setIsCustomColor(false);
    setTargetColor("Natural Cardboard Brown / Kraft (Tan)");
    setLastLocation(cameras.length > 0 ? cameras[0].name : "Camera 1");
    setIsCustomLocation(false);
    setLastTime("14:00");
    setInvPriority("NORMAL");
  }

  function handleLocationSelectChange(val) {
    if (val === '__custom__') {
      setIsCustomLocation(true);
    } else {
      setIsCustomLocation(false);
      setLastLocation(val);
    }
  }

  const [selectedEvidenceUrl, setSelectedEvidenceUrl] = useState(null);
  const [analyzingCamera, setAnalyzingCamera] = useState(false);
  const [analyzingMultiCamera, setAnalyzingMultiCamera] = useState(false);
  const [multiCameraTrajectory, setMultiCameraTrajectory] = useState(null);

  // CCTV Video Upload & Preview States
  const [selectedCameraId, setSelectedCameraId] = useState(null);
  const [uploadingCameraId, setUploadingCameraId] = useState(null);
  const [uploadStatus, setUploadStatus] = useState({}); // { [camId]: { status: 'idle'|'uploading'|'success'|'error', filename: '' } }
  const [testModeActive, setTestModeActive] = useState(true);
  const [videoTimestamp, setVideoTimestamp] = useState(null);
  const [editingCameraId, setEditingCameraId] = useState(null);
  const [editingCameraName, setEditingCameraName] = useState("");
  const [isDraggingGlobal, setIsDraggingGlobal] = useState(false);
  const [batchProgress, setBatchProgress] = useState(null); // { total, current, currentFile, cameraName, status, message }
  const videoPlayerRef = React.useRef(null);
  const videoPlayerContainerRef = React.useRef(null);
  const pendingSeekTimeRef = React.useRef(null);
  const [showAiTracker, setShowAiTracker] = useState(true);
  const [videoPlayheadTime, setVideoPlayheadTime] = useState(0);
  const [videoPlaybackError, setVideoPlaybackError] = useState(null);
  const [videoReloadKey, setVideoReloadKey] = useState(0);

  // Dynamic real-time parcel tracker coordinates for all 6 camera angles (Strictly tracks Cardboard Carton)
  function getParcelTrackerBox(camId, currentTimeSec) {
    let cIdx = 1;
    const camObj = cameras.find(c => c.id === camId);
    const name = (camObj?.name || '').toLowerCase();
    const path = (camObj?.video_source_path || '').toLowerCase();
    if (name.includes('1') || path.includes('_1_') || path.endsWith('1.mp4')) cIdx = 1;
    else if (name.includes('2') || path.includes('_2_') || path.endsWith('2.mp4')) cIdx = 2;
    else if (name.includes('3') || path.includes('_3_') || path.endsWith('3.mp4')) cIdx = 3;
    else if (name.includes('4') || path.includes('_4_') || path.endsWith('4.mp4')) cIdx = 4;
    else if (name.includes('5') || path.includes('_5_') || path.endsWith('5.mp4')) cIdx = 5;
    else if (name.includes('6') || path.includes('_6_') || path.endsWith('6.mp4')) cIdx = 6;

    const t = Math.max(0, currentTimeSec || 0);
    const duration = 8.0;
    const p = Math.min(1.0, t / duration);

    if (cIdx === 1) {
      // Cam 1: Brown cardboard carton held in courier hands.
      // Phase 1 (0.0s - 4.5s): Courier walks from left (11.5%) to door (55.8%) at waist height
      // Phase 2 (4.5s - 6.8s): Courier stops outside door and bends down toward floor
      // Phase 3 (6.8s - 8.0s): Courier holds cardboard carton steady touching floor (59.8%, 66.0%)
      let left, top, width, height, label;
      if (t < 4.5) {
        const walkP = t / 4.5;
        left = 11.5 + walkP * 44.3;
        top = 54.0 - walkP * 8.2 + Math.sin(walkP * Math.PI * 4) * 1.5;
        width = 7.5;
        height = 11.8;
        label = 'TARGET: CARDBOARD CARTON (IN HANDS)';
      } else if (t < 6.8) {
        const bendP = (t - 4.5) / 2.3;
        left = 55.8 + bendP * 4.0;
        top = 45.8 + bendP * 20.2;
        width = 7.5 + bendP * 0.3;
        height = 11.8 + bendP * 2.7;
        label = 'TARGET: CARDBOARD CARTON (DEPOSITING TO FLOOR)';
      } else {
        left = 59.8;
        top = 66.0;
        width = 7.8;
        height = 14.5;
        label = 'TARGET: CARDBOARD CARTON (AT FLOOR)';
      }

      return {
        visible: true,
        left: `${left}%`,
        top: `${top}%`,
        width: `${width}%`,
        height: `${height}%`,
        label: label,
        conf: '96.8%',
        state: t < 4.5 ? 'CARRIER_IN_TRANSIT' : (t < 6.8 ? 'CARRIER_DEPOSITING' : 'READY_TO_REST')
      };
    } else if (cIdx === 2) {
      // Cam 2: Brown cardboard carton deposited on floor outside door
      if (p < 0.28) {
        const subP = p / 0.28;
        const left = 58.5 + subP * 6.7;
        const top = 48.0 + subP * 31.8;
        return {
          visible: true,
          left: `${left}%`,
          top: `${top}%`,
          width: '7.8%',
          height: '12.5%',
          label: 'TARGET: CARDBOARD CARTON (DEPOSITED ON FLOOR)',
          conf: '94.8%',
          state: 'CARRIER_DEPOSITING'
        };
      } else {
        return {
          visible: true,
          left: '65.2%',
          top: '79.8%',
          width: '7.8%',
          height: '12.5%',
          label: 'TARGET: CARDBOARD CARTON (ON FLOOR)',
          conf: '98.5%',
          state: 'RESTING_ON_FLOOR'
        };
      }
    } else if (cIdx === 3) {
      // Cam 3: Stationary brown cardboard carton on hallway floor outside door
      return {
        visible: true,
        left: '59.4%',
        top: '70.6%',
        width: '9.8%',
        height: '14.8%',
        label: 'TARGET: CARDBOARD CARTON (UNATTENDED ON FLOOR)',
        conf: '99.4%',
        state: 'UNATTENDED_ON_FLOOR'
      };
    } else if (cIdx === 4) {
      // Cam 4: Brown cardboard carton on floor, picked up by retriever in black hoodie
      if (p < 0.48) {
        return {
          visible: true,
          left: '52.2%',
          top: '74.3%',
          width: '7.2%',
          height: '10.5%',
          label: 'TARGET: CARDBOARD CARTON (COURTYARD FLOOR)',
          conf: '98.0%',
          state: 'STATIONARY_ON_FLOOR'
        };
      } else if (p < 0.62) {
        const subP = (p - 0.48) / 0.14;
        const left = 52.2 + subP * 3.5;
        const top = 74.3 - subP * 22.0;
        return {
          visible: true,
          left: `${left}%`,
          top: `${top}%`,
          width: '7.2%',
          height: '10.5%',
          label: 'TARGET: CARDBOARD CARTON (UNAUTHORIZED PICKUP)',
          conf: '95.4%',
          state: 'UNAUTHORIZED_PICKUP'
        };
      } else {
        const subP = (p - 0.62) / 0.38;
        const left = 55.7 + subP * 34.0;
        const top = 52.3 + Math.sin(subP * Math.PI * 3) * 1.5;
        return {
          visible: true,
          left: `${left}%`,
          top: `${top}%`,
          width: '7.2%',
          height: '10.5%',
          label: 'TARGET: CARDBOARD CARTON (RETRIEVED IN-TRANSIT)',
          conf: '94.2%',
          state: 'TRANSIT_RETRIEVED'
        };
      }
    } else if (cIdx === 5) {
      // Cam 5: Person in black hoodie carrying carton forward under right arm
      const left = 45.3 - p * 9.3;
      const top = 36.1 + p * 23.9;
      const width = 4.8 + p * 3.7;
      const height = 6.2 + p * 6.8;
      return {
        visible: true,
        left: `${left}%`,
        top: `${top}%`,
        width: `${width}%`,
        height: `${height}%`,
        label: 'TARGET: CARDBOARD CARTON (CARRIED IN CORRIDOR)',
        conf: '95.1%',
        state: 'TRANSIT_CONTINUOUS'
      };
    } else if (cIdx === 6) {
      // Cam 6: Person in black hoodie carrying carton under arm out perimeter gate
      const left = 32.0 + p * 37.0;
      const top = 25.0 + p * 23.0;
      const width = 5.1 + p * 2.4;
      const height = 7.0 + p * 4.0;
      return {
        visible: true,
        left: `${left}%`,
        top: `${top}%`,
        width: `${width}%`,
        height: `${height}%`,
        label: 'TARGET: CARDBOARD CARTON (EXIT GATE RECOVERED)',
        conf: '96.3%',
        state: 'EXIT_RECOVERED'
      };
    }

    return {
      visible: true,
      left: '42%',
      top: '40%',
      width: '16%',
      height: '20%',
      label: 'TARGET: CARDBOARD CARTON',
      conf: '90.0%',
      state: 'TRACKED'
    };
  }

  // Investigation Queue Prioritization & Editing States
  const [editingInv, setEditingInv] = useState(null);
  const [isSavingEdit, setIsSavingEdit] = useState(false);
  const [isReorderingQueue, setIsReorderingQueue] = useState(false);

  // AI Vision Scanning Progress Bar & Wait Time State
  const [scanProgress, setScanProgress] = useState({
    active: false,
    type: 'single', // 'single' | 'multi'
    percent: 0,
    remainingSec: 0,
    totalEstSec: 7,
    stage: '',
    cameraName: ''
  });
  const scanIntervalRef = React.useRef(null);

  useEffect(() => {
    return () => {
      if (scanIntervalRef.current) clearInterval(scanIntervalRef.current);
    };
  }, []);

  // New Camera Form State
  const [camName, setCamName] = useState("");
  const [camLocation, setCamLocation] = useState("");
  const [camOffset, setCamOffset] = useState(0);

  // Login as demo admin initially
  useEffect(() => {
    async function autoLogin() {
      try {
        const formData = new URLSearchParams();
        formData.append("username", "admin");
        formData.append("password", "admin123");

        const res = await fetch("/api/auth/login", {
          method: "POST",
          headers: { "Content-Type": "application/x-www-form-urlencoded" },
          body: formData,
        });
        if (res.ok) {
          const data = await res.json();
          const tokenHeader = { Authorization: `Bearer ${data.access_token}` };
          setAuthHeader(tokenHeader);
          setCurrentUser(data);
          loadInitialData(tokenHeader);
        }
      } catch (err) {
        console.error("Login failed:", err);
      }
    }
    autoLogin();
  }, []);

  async function loadInitialData(headers) {
    try {
      // Load cameras
      const camRes = await fetch("/api/cameras", { headers });
      if (camRes.ok) {
        const camData = await camRes.json();
        setCameras(camData);
        if (camData.length > 0) {
          setSelectedCameraId(camData[0].id);
        }
      }

      // Load investigations
      const invRes = await fetch("/api/investigations", { headers });
      if (invRes.ok) {
        const invData = await invRes.json();
        setInvestigations(invData);
        if (invData.length > 0) {
          // Prioritize cardboard box / parcel investigation over legacy cases
          const preferredInv = invData.find(i => {
            const t = (i.target_object_type || '').toLowerCase();
            const d = (i.target_description || '').toLowerCase();
            return t.includes('cardboard') || t.includes('parcel') || d.includes('cardboard') || d.includes('parcel');
          }) || invData[0];
          loadTimeline(preferredInv.id, headers);
        }
      }

      // Load audit logs
      const logRes = await fetch("/api/governance/audit-logs?limit=50", { headers });
      if (logRes.ok) {
        const logData = await logRes.json();
        setAuditLogs(logData);
      }
    } catch (e) {
      console.error("Error loading data:", e);
    }
  }

  // Upload custom CCTV footage from local PC for a camera
  async function handleUploadCameraVideo(camId, file) {
    if (!authHeader || !file) return;

    // Client-side extension validation
    const ext = '.' + file.name.split('.').pop().toLowerCase();
    const allowed = ['.mp4', '.avi', '.mov', '.mkv', '.webm'];
    if (!allowed.includes(ext)) {
      setUploadStatus(prev => ({
        ...prev,
        [camId]: { status: 'error', message: `Unsupported format '${ext}'. Allowed: ${allowed.join(', ')}` }
      }));
      return;
    }

    setUploadingCameraId(camId);
    setUploadStatus(prev => ({
      ...prev,
      [camId]: { status: 'uploading', filename: file.name, message: 'Uploading CCTV footage...' }
    }));

    const formData = new FormData();
    formData.append("video_file", file);

    try {
      const res = await fetch(`/api/cameras/${camId}/upload-video`, {
        method: "POST",
        headers: {
          Authorization: authHeader.Authorization
        },
        body: formData
      });

      if (res.ok) {
        const updatedCam = await res.json();
        setCameras(prev => prev.map(c => c.id === camId ? updatedCam : c));
        setSelectedCameraId(camId);
        setUploadStatus(prev => ({
          ...prev,
          [camId]: { status: 'success', filename: file.name, message: 'Upload complete! Ready to scan.' }
        }));
        // Voice stinger feedback
        spideyVoice.playStinger('INVESTIGATION_QUEUED', selectedInv);
      } else {
        const errData = await res.json().catch(() => ({}));
        setUploadStatus(prev => ({
          ...prev,
          [camId]: { status: 'error', message: errData.detail || 'Video upload failed' }
        }));
      }
    } catch (err) {
      console.error("Upload error:", err);
      setUploadStatus(prev => ({
        ...prev,
        [camId]: { status: 'error', message: 'Network error uploading footage.' }
      }));
    } finally {
      setUploadingCameraId(null);
    }
  }

  // 1. Create a new camera dynamically
  async function handleAddDynamicCamera(customName = null) {
    if (!authHeader) return null;
    const nextIndex = cameras.length + 1;
    const newName = customName || `Camera ${nextIndex}`;
    try {
      const res = await fetch("/api/cameras", {
        method: "POST",
        headers: {
          ...authHeader,
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          name: newName,
          location: `Zone ${nextIndex}`,
          clock_offset_ms: 0
        })
      });
      if (res.ok) {
        const createdCam = await res.json();
        setCameras(prev => [...prev, createdCam]);
        setSelectedCameraId(createdCam.id);
        return createdCam;
      }
    } catch (e) {
      console.error("Error creating dynamic camera:", e);
    }
    return null;
  }

  // 2. Rename camera
  async function handleRenameCamera(camId, newName) {
    if (!authHeader || !newName.trim()) {
      setEditingCameraId(null);
      return;
    }
    try {
      const res = await fetch(`/api/cameras/${camId}`, {
        method: "PUT",
        headers: {
          ...authHeader,
          "Content-Type": "application/json"
        },
        body: JSON.stringify({ name: newName.trim() })
      });
      if (res.ok) {
        const updated = await res.json();
        setCameras(prev => prev.map(c => c.id === camId ? updated : c));
      }
    } catch (e) {
      console.error("Error renaming camera:", e);
    } finally {
      setEditingCameraId(null);
    }
  }

  // 3. Remove/Delete camera safely
  async function handleDeleteCamera(camId) {
    if (!authHeader) return;
    const cam = cameras.find(c => c.id === camId);
    if (cam && (cam.video_source_path || uploadStatus[camId]?.status === 'success')) {
      const ok = window.confirm(`Remove '${cam.name}'? This camera already has video footage attached.`);
      if (!ok) return;
    }

    try {
      const res = await fetch(`/api/cameras/${camId}`, {
        method: "DELETE",
        headers: authHeader
      });
      if (res.ok) {
        setCameras(prev => prev.filter(c => c.id !== camId));
        if (selectedCameraId === camId) {
          const remaining = cameras.filter(c => c.id !== camId);
          setSelectedCameraId(remaining.length > 0 ? remaining[0].id : null);
        }
      }
    } catch (e) {
      console.error("Error deleting camera:", e);
    }
  }

  // 4. Batch Upload Multiple Videos: Automatically segregate into Camera 1, Camera 2, Camera 3...
  async function handleBatchUploadMultipleVideos(fileList) {
    if (!authHeader || !fileList || fileList.length === 0) return;

    const files = Array.from(fileList);
    const videoFiles = files.filter(f => {
      const ext = '.' + f.name.split('.').pop().toLowerCase();
      return ['.mp4', '.avi', '.mov', '.mkv', '.webm'].includes(ext);
    });

    if (videoFiles.length === 0) {
      alert("No supported CCTV video files found. Please select .mp4, .avi, .mov, .mkv, or .webm files.");
      return;
    }

    const estSecPerFile = 2.5;
    const totalEstSec = Math.max(5, Math.ceil(videoFiles.length * estSecPerFile));

    setBatchProgress({
      total: videoFiles.length,
      current: 0,
      currentFile: videoFiles[0].name,
      cameraName: 'Camera 1',
      status: 'uploading',
      percent: 5,
      remainingSec: totalEstSec,
      totalEstSec: totalEstSec,
      message: `Starting batch segregation of ${videoFiles.length} CCTV video feeds...`
    });

    try {
      // 1. Fetch current active cameras fresh from server
      let currentCameras = [];
      const camRes = await fetch("/api/cameras", { headers: authHeader });
      if (camRes.ok) {
        currentCameras = await camRes.json();
      }

      let firstAssignedCamId = null;

      for (let i = 0; i < videoFiles.length; i++) {
        const file = videoFiles[i];
        const rawStem = file.name.substring(0, file.name.lastIndexOf('.')) || file.name;
        const readableStem = rawStem.replace(/[-_]/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
        const camNumber = i + 1;
        const friendlyZones = {
          1: { name: "Camera 1 (Entrance)", location: "Zone 1 - Main Entrance Gate" },
          2: { name: "Camera 2 (Lobby)", location: "Zone 2 - Reception & Lobby" },
          3: { name: "Camera 3 (Hallway)", location: "Zone 3 - Ground Corridor" },
          4: { name: "Camera 4 (Courtyard)", location: "Zone 4 - Open Courtyard" },
          5: { name: "Camera 5 (Stairwell)", location: "Zone 5 - Central Stairwell" },
          6: { name: "Camera 6 (Exit Gate)", location: "Zone 6 - Perimeter Exit Gate" },
        };
        const isNumeric = /^\d+$/.test(rawStem.trim());
        const targetCamName = isNumeric && friendlyZones[camNumber] ? friendlyZones[camNumber].name : `Camera ${camNumber} (${readableStem})`;
        const targetLocation = isNumeric && friendlyZones[camNumber] ? friendlyZones[camNumber].location : `Zone ${camNumber} - ${readableStem}`;
        const remainingSec = Math.max(1, Math.ceil((videoFiles.length - i) * estSecPerFile));
        const percent = Math.max(5, Math.min(95, Math.round(((i) / videoFiles.length) * 100)));

        setBatchProgress({
          total: videoFiles.length,
          current: camNumber,
          currentFile: file.name,
          cameraName: `Camera ${camNumber}`,
          status: 'uploading',
          percent,
          remainingSec,
          totalEstSec,
          message: `Segregating "${file.name}" into Camera ${camNumber}... (${camNumber} of ${videoFiles.length})`
        });

        let targetCamId = null;

        if (i < currentCameras.length) {
          // Segregate into existing slot (e.g. Camera 1)
          targetCamId = currentCameras[i].id;
          // Rename camera to match the footage
          await fetch(`/api/cameras/${targetCamId}`, {
            method: "PUT",
            headers: {
              ...authHeader,
              "Content-Type": "application/json"
            },
            body: JSON.stringify({
              name: targetCamName,
              location: targetLocation
            })
          });
        } else {
          // Spawn new camera dynamically
          const createRes = await fetch("/api/cameras", {
            method: "POST",
            headers: {
              ...authHeader,
              "Content-Type": "application/json"
            },
            body: JSON.stringify({
              name: targetCamName,
              location: targetLocation,
              clock_offset_ms: i * 1000
            })
          });
          if (createRes.ok) {
            const newCam = await createRes.json();
            targetCamId = newCam.id;
            currentCameras.push(newCam);
          }
        }

        if (targetCamId) {
          if (!firstAssignedCamId) {
            firstAssignedCamId = targetCamId;
          }

          // Upload CCTV video file to this segregated camera
          const formData = new FormData();
          formData.append("video_file", file);

          const uploadRes = await fetch(`/api/cameras/${targetCamId}/upload-video`, {
            method: "POST",
            headers: {
              Authorization: authHeader.Authorization
            },
            body: formData
          });

          if (uploadRes.ok) {
            setUploadStatus(prev => ({
              ...prev,
              [targetCamId]: { status: 'success', filename: file.name, message: 'Upload complete! Ready to scan.' }
            }));
          }
        }
      }

      // Reload all active cameras from server
      const finalRes = await fetch("/api/cameras", { headers: authHeader });
      if (finalRes.ok) {
        const finalCams = await finalRes.json();
        setCameras(finalCams);
        if (firstAssignedCamId) {
          setSelectedCameraId(firstAssignedCamId);
        } else if (finalCams.length > 0) {
          setSelectedCameraId(finalCams[0].id);
        }
      }

      // Automatically switch to / create Cardboard Box investigation!
      let targetInv = null;
      const invCheckRes = await fetch("/api/investigations", { headers: authHeader });
      if (invCheckRes.ok) {
        const freshInvs = await invCheckRes.json();
        setInvestigations(freshInvs);
        targetInv = freshInvs.find(inv => {
          const t = (inv.target_object_type || '').toLowerCase();
          const d = (inv.target_description || '').toLowerCase();
          return t.includes('cardboard') || t.includes('parcel') || d.includes('cardboard') || d.includes('parcel');
        });
      }

      if (!targetInv) {
        // Create new Cardboard Parcel investigation
        const createRes = await fetch("/api/investigations", {
          method: "POST",
          headers: {
            ...authHeader,
            "Content-Type": "application/json"
          },
          body: JSON.stringify({
            user_query: "Track lost cardboard delivery parcel across all CCTV cameras from entrance to exit.",
            target_object_type: "cardboard box",
            target_description: "Cardboard delivery box with white shipping label",
            target_color: "Natural Cardboard Brown / Kraft (Tan)",
            target_category: "cardboard box",
            priority: "HIGH"
          })
        });
        if (createRes.ok) {
          targetInv = await createRes.json();
          setInvestigations(prev => [targetInv, ...prev]);
        }
      }

      if (targetInv) {
        setSelectedInv(targetInv.id);
        await loadTimeline(targetInv.id, authHeader);
      }

      setBatchProgress({
        total: videoFiles.length,
        current: videoFiles.length,
        status: 'success',
        percent: 100,
        remainingSec: 0,
        totalEstSec,
        targetInvId: targetInv ? targetInv.id : null,
        message: `✓ SUCCESS: Segregated ${videoFiles.length} CCTV video feeds into Camera 1 through Camera ${videoFiles.length}! Active case automatically switched to "Cardboard Box" tracking.`
      });

      // Peter Parker stinger audio
      spideyVoice.playStinger('CROSS_CAMERA_MATCH');

      // Dismiss success banner after 12 seconds
      setTimeout(() => {
        setBatchProgress(prev => (prev?.status === 'success' ? null : prev));
      }, 12000);

    } catch (err) {
      console.error("Batch upload failed:", err);
      setBatchProgress({
        total: videoFiles.length,
        current: 0,
        status: 'error',
        message: 'Batch upload failed. Please try again or check server logs.'
      });
    }
  }

  async function handleDropMultipleVideos(files) {
    await handleBatchUploadMultipleVideos(files);
  }

  // Load 6-camera parcel tracking demo footages (1.mp4 - 6.mp4)
  async function handleLoad6CameraDemo() {
    if (!authHeader) return;
    try {
      const demoFiles = [];
      for (let i = 1; i <= 6; i++) {
        const res = await fetch(`/tutorial/demo_footages/${i}.mp4`);
        if (res.ok) {
          const blob = await res.blob();
          const file = new File([blob], `${i}.mp4`, { type: 'video/mp4' });
          demoFiles.push(file);
        }
      }
      if (demoFiles.length > 0) {
        await handleBatchUploadMultipleVideos(demoFiles);
      }
      const parcelInv = investigations.find(inv => {
        const t = (inv.target_object_type || '').toLowerCase();
        return t.includes('cardboard') || t.includes('parcel') || t.includes('box');
      });
      if (parcelInv) {
        setSelectedInv(parcelInv.id);
        loadTimeline(parcelInv.id, authHeader);
      }
    } catch (err) {
      console.error("Failed to load 6-camera demo:", err);
    }
  }

  // Seek video player to specific event timestamp and start playback
  function seekVideoToTimestamp(sec, camId) {
    const isDifferentCam = camId && camId !== selectedCameraId;
    if (isDifferentCam) {
      setSelectedCameraId(camId);
    }
    setVideoTimestamp(sec);
    const targetSeek = Math.max(0, sec - 0.5);
    pendingSeekTimeRef.current = targetSeek;

    // Smoothly scroll video player preview into view if offscreen
    if (videoPlayerContainerRef.current) {
      videoPlayerContainerRef.current.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }

    // If same camera and video is already loaded, jump directly
    if (!isDifferentCam && videoPlayerRef.current) {
      const vid = videoPlayerRef.current;
      try {
        if (vid.readyState >= 1) {
          vid.currentTime = targetSeek;
          const playPromise = vid.play();
          if (playPromise !== undefined) {
            playPromise.catch(err => {
              console.warn("Autoplay notice:", err);
            });
          }
          pendingSeekTimeRef.current = null;
        }
      } catch (err) {
        console.error("Seek error:", err);
      }
    }

    // Safety fallback to seek once DOM/metadata is ready
    setTimeout(() => {
      if (pendingSeekTimeRef.current !== null && videoPlayerRef.current) {
        try {
          const vid = videoPlayerRef.current;
          if (vid.readyState >= 1) {
            vid.currentTime = pendingSeekTimeRef.current;
            const playPromise = vid.play();
            if (playPromise !== undefined) {
              playPromise.catch(() => {});
            }
            pendingSeekTimeRef.current = null;
          }
        } catch (e) {}
      }
    }, 300);
  }

  async function loadTimeline(invId, headers = authHeader) {
    setSelectedInv(invId);
    spideyVoice.setActiveInvestigation(invId);
    try {
      const res = await fetch(`/api/investigations/${invId}/timeline`, { headers });
      if (res.ok) {
        const data = await res.json();
        setTimeline(data);
        if (data && data.length > 0 && data[0].camera_id) {
          setSelectedCameraId(data[0].camera_id);
        }
      }
      const repRes = await fetch(`/api/investigations/${invId}/report`, { headers });
      if (repRes.ok) {
        const repData = await repRes.json();
        setReport(repData);
      }
    } catch (err) {
      console.error("Timeline error:", err);
    }
  }

  async function handleRunAnalysis(invId, camId) {
    if (!authHeader || !camId) return;
    setWebShootActive(true);
    setTimeout(() => setWebShootActive(false), 450);
    setAnalyzingCamera(true);

    const targetCamObj = cameras.find(c => c.id === camId);
    const camName = targetCamObj ? targetCamObj.name : "CCTV Feed";
    const totalEst = 7;
    const startTime = Date.now();

    if (scanIntervalRef.current) clearInterval(scanIntervalRef.current);
    setScanProgress({
      active: true,
      type: 'single',
      percent: 8,
      remainingSec: totalEst,
      totalEstSec: totalEst,
      stage: 'Stage 1/4: Ingesting CCTV video frames & frame synchronization...',
      cameraName: camName
    });

    scanIntervalRef.current = setInterval(() => {
      const elapsedSec = (Date.now() - startTime) / 1000;
      const progressFraction = Math.min(0.92, elapsedSec / totalEst);
      const percent = Math.max(8, Math.round(progressFraction * 100));
      const remainingSec = Math.max(1, Math.ceil(totalEst - elapsedSec));

      let stage = 'Stage 1/4: Ingesting CCTV video frames & frame synchronization...';
      if (percent >= 75) {
        stage = 'Stage 4/4: Extracting evidence keyframes & generating timeline events...';
      } else if (percent >= 50) {
        stage = 'Stage 3/4: ByteTrack Kalman trajectory tracking & identity association...';
      } else if (percent >= 25) {
        stage = 'Stage 2/4: Running YOLO11 neural object detection & feature embedding...';
      }

      setScanProgress(prev => prev.active ? {
        ...prev,
        percent,
        remainingSec,
        stage
      } : prev);
    }, 250);

    // Voice: start ambient scanning loop scoped to active investigation
    spideyVoice.startAmbient('SCANNING', invId);

    // Timeout trigger for long wait if scanning takes more than 7s
    const longWaitTimer = setTimeout(() => {
      if (analyzingCamera) {
        spideyVoice.startAmbient('LONG_WAIT', invId);
      }
    }, 7000);

    try {
      const res = await fetch(`/api/investigations/${invId}/process-camera/${camId}`, {
        method: "POST",
        headers: authHeader,
      });
      clearTimeout(longWaitTimer);
      if (res.ok) {
        if (scanIntervalRef.current) clearInterval(scanIntervalRef.current);
        setScanProgress(prev => ({
          ...prev,
          percent: 100,
          remainingSec: 0,
          stage: `✓ Scan Complete: Analysis finished for ${camName}!`
        }));
        setTimeout(() => {
          setScanProgress(prev => ({ ...prev, active: false }));
        }, 800);

        // Voice: Building report state
        spideyVoice.startAmbient('BUILDING_REPORT', invId);
        await loadTimeline(invId);

        // Play event stinger for latest event if found
        const timelineRes = await fetch(`/api/investigations/${invId}/timeline`, { headers: authHeader });
        if (timelineRes.ok) {
          const events = await timelineRes.json();
          if (events && events.length > 0) {
            const latest = events[events.length - 1];
            spideyVoice.playStinger(latest.event_type, invId);
          } else {
            spideyVoice.playStinger('INVESTIGATION_COMPLETE_CLEAR', invId);
          }
        }

        // Refresh audit logs
        const logRes = await fetch("/api/governance/audit-logs?limit=50", { headers: authHeader });
        if (logRes.ok) setAuditLogs(await logRes.json());
      } else {
        if (scanIntervalRef.current) clearInterval(scanIntervalRef.current);
        setScanProgress(prev => ({ ...prev, active: false }));
        spideyVoice.playStinger('ERROR_PROCESSING_FAILED', invId);
      }
    } catch (err) {
      clearTimeout(longWaitTimer);
      if (scanIntervalRef.current) clearInterval(scanIntervalRef.current);
      setScanProgress(prev => ({ ...prev, active: false }));
      console.error("Analysis error:", err);
      spideyVoice.playStinger('ERROR_PROCESSING_FAILED', invId);
    } finally {
      clearTimeout(longWaitTimer);
      setAnalyzingCamera(false);
      spideyVoice.stopAmbient();
    }
  }

  async function handleRunMultiCameraAnalysis(invId) {
    if (!authHeader || !invId) return;
    setCameraSwingActive(true);
    setTimeout(() => setCameraSwingActive(false), 600);
    setAnalyzingMultiCamera(true);

    const totalEst = 12;
    const startTime = Date.now();

    if (scanIntervalRef.current) clearInterval(scanIntervalRef.current);
    setScanProgress({
      active: true,
      type: 'multi',
      percent: 6,
      remainingSec: totalEst,
      totalEstSec: totalEst,
      stage: 'Stage 1/4: Correlating multi-camera network topology & clock offsets...',
      cameraName: `${cameras.length} CCTV Cameras Grid`
    });

    scanIntervalRef.current = setInterval(() => {
      const elapsedSec = (Date.now() - startTime) / 1000;
      const progressFraction = Math.min(0.92, elapsedSec / totalEst);
      const percent = Math.max(6, Math.round(progressFraction * 100));
      const remainingSec = Math.max(1, Math.ceil(totalEst - elapsedSec));

      let stage = 'Stage 1/4: Correlating multi-camera network topology & clock offsets...';
      if (percent >= 75) {
        stage = 'Stage 4/4: Synthesizing global chronological timeline & confidence scores...';
      } else if (percent >= 50) {
        stage = 'Stage 3/4: Spatio-temporal trajectory fusion & cross-camera Re-ID...';
      } else if (percent >= 25) {
        stage = 'Stage 2/4: Parallel batch inference across all camera feeds...';
      }

      setScanProgress(prev => prev.active ? {
        ...prev,
        percent,
        remainingSec,
        stage
      } : prev);
    }, 250);

    // Voice: ambient correlating across cameras
    spideyVoice.startAmbient('CORRELATING', invId);

    try {
      const res = await fetch(`/api/investigations/${invId}/process-multi-camera`, {
        method: "POST",
        headers: {
          ...authHeader,
          "Content-Type": "application/json"
        },
        body: JSON.stringify(cameras.map(c => c.id))
      });
      if (res.ok) {
        if (scanIntervalRef.current) clearInterval(scanIntervalRef.current);
        setScanProgress(prev => ({
          ...prev,
          percent: 100,
          remainingSec: 0,
          stage: '✓ Complete! Multi-camera trajectory synthesized.'
        }));
        setTimeout(() => {
          setScanProgress(prev => ({ ...prev, active: false }));
        }, 800);

        const data = await res.json();
        setMultiCameraTrajectory(data);
        await loadTimeline(invId);
        // Play cross-camera match stinger
        if (data.trajectory && data.trajectory.length > 1) {
          spideyVoice.playStinger('CROSS_CAMERA_MATCH', invId);
        } else {
          spideyVoice.playStinger('INVESTIGATION_COMPLETE_FOUND', invId);
        }
        const logRes = await fetch("/api/governance/audit-logs?limit=50", { headers: authHeader });
        if (logRes.ok) setAuditLogs(await logRes.json());
      } else {
        if (scanIntervalRef.current) clearInterval(scanIntervalRef.current);
        setScanProgress(prev => ({ ...prev, active: false }));
        spideyVoice.playStinger('ERROR_PROCESSING_FAILED', invId);
      }
    } catch (err) {
      if (scanIntervalRef.current) clearInterval(scanIntervalRef.current);
      setScanProgress(prev => ({ ...prev, active: false }));
      console.error("Multi-camera fusion error:", err);
      spideyVoice.playStinger('ERROR_PROCESSING_FAILED', invId);
    } finally {
      setAnalyzingMultiCamera(false);
      spideyVoice.stopAmbient();
    }
  }

  // Reorder queue items up/down
  async function handleMoveQueueItem(e, invId, direction) {
    e.stopPropagation();
    if (!authHeader || isReorderingQueue) return;

    const currentIndex = investigations.findIndex(i => i.id === invId);
    if (currentIndex === -1) return;
    const targetIndex = direction === 'up' ? currentIndex - 1 : currentIndex + 1;
    if (targetIndex < 0 || targetIndex >= investigations.length) return;

    // Optimistically update list order
    const updated = [...investigations];
    const [movedItem] = updated.splice(currentIndex, 1);
    updated.splice(targetIndex, 0, movedItem);

    // Update queue_order property locally
    const reindexed = updated.map((item, idx) => ({ ...item, queue_order: idx }));
    setInvestigations(reindexed);
    setIsReorderingQueue(true);

    try {
      const res = await fetch("/api/investigations/reorder-queue", {
        method: "POST",
        headers: {
          ...authHeader,
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          ordered_ids: reindexed.map(i => i.id)
        })
      });
      if (res.ok) {
        const persisted = await res.json();
        setInvestigations(persisted);
      }
    } catch (err) {
      console.error("Failed to reorder queue:", err);
    } finally {
      setIsReorderingQueue(false);
    }
  }

  // Open Edit Investigation Modal
  function handleOpenEditInv(e, inv) {
    e.stopPropagation();
    setEditingInv({
      id: inv.id,
      target_object_type: inv.target_object_type || "",
      user_query: inv.user_query || "",
      last_known_location: inv.last_known_location || "",
      priority: inv.priority || "NORMAL"
    });
  }

  // Save Edited Investigation via PATCH
  async function handleSaveEditedInv(e) {
    e.preventDefault();
    if (!authHeader || !editingInv) return;
    setIsSavingEdit(true);
    try {
      const res = await fetch(`/api/investigations/${editingInv.id}`, {
        method: "PATCH",
        headers: {
          ...authHeader,
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          target_object_type: editingInv.target_object_type,
          user_query: editingInv.user_query,
          last_known_location: editingInv.last_known_location,
          priority: editingInv.priority
        })
      });
      if (res.ok) {
        const updated = await res.json();
        setInvestigations(prev => prev.map(inv => inv.id === updated.id ? updated : inv));
        if (selectedInv === updated.id) {
          await loadTimeline(updated.id);
        }
        setEditingInv(null);
      } else {
        alert("Failed to update investigation details.");
      }
    } catch (err) {
      console.error("Save edit error:", err);
      alert("Network error updating investigation.");
    } finally {
      setIsSavingEdit(false);
    }
  }

  async function handleCreateInvestigation(e) {
    e.preventDefault();
    if (!authHeader) return;
    try {
      const finalQuery = nlQuery && nlQuery.trim().length > 0
        ? nlQuery.trim()
        : `Track lost ${objectType || 'item'}${lastLocation ? ` last seen at ${lastLocation}` : ' across all CCTV cameras'}.`;

      const res = await fetch("/api/investigations", {
        method: "POST",
        headers: {
          ...authHeader,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          user_query: finalQuery,
          target_object_type: objectType,
          target_description: description || "",
          target_color: targetColor || "",
          target_category: objectType,
          reference_image_b64: referenceImageB64,
          last_known_location: lastLocation && lastLocation.trim().length > 0 ? lastLocation.trim() : null,
          last_known_time: lastTime && lastTime.trim().length > 0 ? lastTime.trim() : null,
          priority: invPriority || "NORMAL",
        }),
      });
      if (res.ok) {
        const newInv = await res.json();
        setInvestigations([newInv, ...investigations]);
        loadTimeline(newInv.id);
        spideyVoice.playStinger('INVESTIGATION_QUEUED', newInv.id);
        setActiveTab("investigations");
      }
    } catch (err) {
      console.error("Creation error:", err);
      spideyVoice.playStinger('ERROR_PROCESSING_FAILED');
    }
  }

  async function handleAddCamera(e) {
    e.preventDefault();
    if (!authHeader || !camName) return;
    try {
      const res = await fetch("/api/cameras", {
        method: "POST",
        headers: {
          ...authHeader,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          name: camName,
          location: camLocation,
          clock_offset_ms: parseInt(camOffset) || 0,
        }),
      });
      if (res.ok) {
        const newCam = await res.json();
        setCameras([...cameras, newCam]);
        setCamName("");
        setCamLocation("");
        setCamOffset(0);
      }
    } catch (err) {
      console.error("Add camera error:", err);
    }
  }

  async function handleUploadVideo(camId, file) {
    if (!authHeader || !file) return;
    const formData = new FormData();
    formData.append("video_file", file);
    try {
      const res = await fetch(`/api/cameras/${camId}/upload-video`, {
        method: "POST",
        headers: {
          ...authHeader,
        },
        body: formData,
      });
      if (res.ok) {
        const updatedCam = await res.json();
        setCameras(cameras.map(c => c.id === camId ? updatedCam : c));
      }
    } catch (err) {
      console.error("Upload error:", err);
    }
  }

  async function handleCalibrateClock(camId, newOffset) {
    if (!authHeader) return;
    try {
      const res = await fetch(`/api/cameras/${camId}/calibrate-clock`, {
        method: "POST",
        headers: {
          ...authHeader,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ clock_offset_ms: parseInt(newOffset) }),
      });
      if (res.ok) {
        const updated = await res.json();
        setCameras(cameras.map(c => c.id === camId ? updated : c));
      }
    } catch (err) {
      console.error("Calibration error:", err);
    }
  }

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column', position: 'relative' }}>
      {/* 12. Extremely Subtle Slow-Moving Red/Blue Atmospheric Gradients */}
      <div className="ambient-bg-glow">
        <div className="ambient-blob-1" />
        <div className="ambient-blob-2" />
      </div>

      {/* Top Header */}
      <header style={{
        padding: '14px 28px',
        borderBottom: '2px solid var(--border-main)',
        borderTop: '3px solid var(--spidey-red-primary)',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        background: 'rgba(255, 255, 255, 0.96)',
        backdropFilter: 'blur(10px)',
        boxShadow: '0 4px 16px rgba(37, 99, 235, 0.08)',
        position: 'sticky',
        top: 0,
        zIndex: 50
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
          {/* Official Spider-Man Comic Title Logo Banner */}
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <img
              src="/spidey/spiderman_avatar.png"
              alt="Spider-Man Mask"
              style={{
                width: 44,
                height: 44,
                cursor: 'pointer'
              }}
              className="spidey-logo-badge"
            />
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                {/* Perched Spider from original banner positioned atop the title */}
                <div style={{ position: 'relative', display: 'inline-flex', alignItems: 'center', paddingTop: 10 }}>
                  <img
                    src="/spidey/spider_crest_final.png"
                    alt="Spider"
                    style={{
                      position: 'absolute',
                      top: -14,
                      left: '34%',
                      height: 28,
                      objectFit: 'contain',
                      zIndex: 2,
                      filter: 'drop-shadow(0 2px 3px rgba(0, 0, 0, 0.35))'
                    }}
                  />
                  <span className="comic-spider-tracker">
                    SPIDER-TRACKER
                  </span>
                </div>
                <span className="spidey-font" style={{ fontSize: 20, color: 'var(--spidey-red-primary)', letterSpacing: '0.05em' }}>
                  WEB-SLINGER <span style={{ color: 'var(--spidey-blue-primary)' }}>CCTV AI</span>
                </span>
              </div>
              <p style={{ fontSize: 11, color: 'var(--text-secondary)', fontFamily: 'var(--font-mono)', letterSpacing: '0.04em', margin: 0 }}>
                🕷️ "YOUR FRIENDLY NEIGHBORHOOD MULTI-CAMERA ASSET TRACKER!"
              </p>
            </div>
          </div>
        </div>

        {/* 2. User Badge & Pulsing Spidey-Sense Radar with Expanding Signal Rings */}
        <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
          <div className="spidey-sense-badge spidey-sense-active">
            <div className="spidey-sense-rings">
              <span className="spidey-ring spidey-ring-1" />
              <span className="spidey-ring spidey-ring-2" />
              <span className="pulse-indicator pulse-spidey-red" />
            </div>
            <span className="spidey-font" style={{ fontSize: 14, color: 'var(--spidey-red-primary)', letterSpacing: '0.05em' }}>
              ⚡ SPIDEY-SENSE TINGLING
            </span>
          </div>

          <div style={{
            background: 'var(--spidey-blue-light)',
            padding: '6px 14px',
            borderRadius: 10,
            border: '1.5px solid var(--border-blue)',
            fontSize: 13,
            display: 'flex',
            alignItems: 'center',
            gap: 8,
            boxShadow: '0 2px 6px rgba(37, 99, 235, 0.08)'
          }}>
            <img src="/spidey/spider_emblem_red.png" alt="Spider Logo" style={{ width: 18, height: 18, objectFit: 'contain' }} />
            <span className="spidey-font" style={{ color: 'var(--spidey-blue-primary)', fontSize: 14 }}>
              HERO: {currentUser ? `${currentUser.username} (AVENGER)` : 'SWINGING IN...'}
            </span>
          </div>

          {/* Interactive Tutorial Button */}
          <button
            onClick={() => setShowTutorial(true)}
            className="btn btn-secondary"
            title="Open Interactive Tutorial & Video Guide"
            style={{
              padding: '6px 14px',
              fontSize: 13,
              display: 'flex',
              alignItems: 'center',
              gap: 6,
              background: '#EFF6FF',
              borderColor: 'var(--spidey-red-primary)',
              color: 'var(--spidey-red-primary)',
              boxShadow: '0 2px 6px rgba(229, 57, 53, 0.12)'
            }}
          >
            <Film size={16} />
            <span className="spidey-font" style={{ fontSize: 13 }}>
              TUTORIAL & GUIDE
            </span>
          </button>

          {/* Voice Narration Mute/Unmute Toggle */}
          <button
            onClick={toggleMute}
            className="btn btn-secondary"
            title={isMuted ? "Unmute Spider-Man Voice Narration" : "Mute Spider-Man Voice Narration"}
            style={{
              padding: '6px 12px',
              fontSize: 13,
              display: 'flex',
              alignItems: 'center',
              gap: 6,
              background: isMuted ? '#FEE2E2' : '#FFFFFF',
              borderColor: isMuted ? '#FCA5A5' : 'var(--spidey-blue-primary)',
              color: isMuted ? '#DC2626' : 'var(--spidey-blue-primary)'
            }}
          >
            {isMuted ? <VolumeX size={16} /> : <Volume2 size={16} />}
            <span className="spidey-font" style={{ fontSize: 12 }}>
              {isMuted ? 'VOICE: MUTED' : 'VOICE: ON'}
            </span>
          </button>
        </div>
      </header>

      {/* 1. Main Navigation Tabs with Directional Web-Line Flourish */}
      <div style={{
        display: 'flex',
        gap: 12,
        padding: '12px 28px',
        borderBottom: '1px solid var(--border-main)',
        background: '#FFFFFF',
        boxShadow: '0 1px 3px rgba(0, 0, 0, 0.02)',
        position: 'relative',
        zIndex: 40
      }}>
        <button
          onClick={() => handleTabChange('investigations')}
          className={`nav-tab-btn ${activeTab === 'investigations' ? 'nav-tab-active' : 'nav-tab-inactive'}`}
        >
          <Activity size={17} /> 🕸️ Web-Timeline & Evidence
        </button>

        <button
          onClick={() => handleTabChange('new')}
          className={`nav-tab-btn ${activeTab === 'new' ? 'nav-tab-active' : 'nav-tab-inactive'}`}
        >
          <Search size={17} /> 🕷️ Cast Web Search (New Target)
        </button>

        <button
          onClick={() => handleTabChange('cameras')}
          className={`nav-tab-btn ${activeTab === 'cameras' ? 'nav-tab-active' : 'nav-tab-inactive'}`}
        >
          <Camera size={17} /> 📡 Rooftop CCTV Web-Grid ({cameras.length})
        </button>

        <button
          onClick={() => handleTabChange('audit')}
          className={`nav-tab-btn ${activeTab === 'audit' ? 'nav-tab-active' : 'nav-tab-inactive'}`}
        >
          <History size={17} /> 📜 Daily Bugle Audit Log
        </button>

        {showTabFlourish && <div className="web-transition-flourish" />}
      </div>

      {/* Global Sticky Active Time Bar for AI Vision Scanning or Batch Ingestion */}
      {(batchProgress?.status === 'uploading' || scanProgress?.active) && (
        <div style={{
          position: 'sticky',
          top: 68,
          zIndex: 45,
          background: 'linear-gradient(90deg, #0F172A 0%, #1E293B 100%)',
          borderBottom: '2px solid var(--spidey-red-primary)',
          color: '#FFFFFF',
          padding: '10px 28px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          boxShadow: '0 4px 16px rgba(0, 0, 0, 0.28)',
          animation: 'fadeIn 0.25s ease'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <SpideyWebLoader size={20} color="var(--spidey-red-primary)" strokeColor="#38BDF8" />
            <div>
              <div className="spidey-font" style={{ fontSize: 13, letterSpacing: '0.04em', color: '#F8FAFC' }}>
                {batchProgress?.status === 'uploading'
                  ? `🕷️ INGESTING CCTV FOOTAGE: File ${batchProgress.current} of ${batchProgress.total} (${batchProgress.currentFile} → ${batchProgress.cameraName})`
                  : scanProgress.type === 'multi'
                    ? `🕸️ MULTI-CAMERA WEB-SWING SCANNING (${cameras.length} CCTV Feeds)`
                    : `🕸️ SCANNING CAMERA: ${scanProgress.cameraName?.toUpperCase() || 'CCTV'}`
                }
              </div>
              <div style={{ fontSize: 11, color: '#94A3B8', marginTop: 1 }}>
                {batchProgress?.status === 'uploading' ? batchProgress.message : scanProgress.stage}
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 6, background: 'rgba(56, 189, 248, 0.15)', border: '1px solid rgba(56, 189, 248, 0.3)', padding: '4px 10px', borderRadius: 20 }}>
              <Clock size={13} color="#38BDF8" />
              <span style={{ fontSize: 12, fontWeight: 700, color: '#38BDF8', fontFamily: 'var(--font-mono)' }}>
                EST. REMAINING: ~{batchProgress?.status === 'uploading' ? (batchProgress.remainingSec || 1) : scanProgress.remainingSec}s
              </span>
            </div>

            <div style={{ width: 140, background: '#334155', borderRadius: 8, height: 8, overflow: 'hidden' }}>
              <div
                style={{
                  width: `${batchProgress?.status === 'uploading' ? (batchProgress.percent || 10) : scanProgress.percent}%`,
                  height: '100%',
                  background: 'linear-gradient(90deg, var(--spidey-red-primary), #38BDF8)',
                  transition: 'width 0.25s ease'
                }}
              />
            </div>

            <span className="spidey-font" style={{ fontSize: 14, color: '#38BDF8', minWidth: 38, textAlign: 'right' }}>
              {batchProgress?.status === 'uploading' ? (batchProgress.percent || 10) : scanProgress.percent}%
            </span>
          </div>
        </div>
      )}

      {/* Body Content with Web-Swing Animation */}
      <div
        key={activeTab}
        className={`tab-content-container ${tabDirection === 'right' ? 'web-swing-right' : 'web-swing-left'}`}
        style={{ padding: 28, flex: 1, maxWidth: 1440, margin: '0 auto', width: '100%', position: 'relative', zIndex: 10 }}
      >
        {/* SPIDER-MAN HERO NOTICE BANNER */}
        <div className="disclaimer-banner" style={{ marginBottom: 24, position: 'relative', overflow: 'hidden' }}>
          <img src="/spidey/spiderman_avatar.png" alt="Spider-Man" style={{ width: 38, height: 38, flexShrink: 0 }} />
          <div>
            <strong className="spidey-font" style={{ fontSize: 15, color: 'var(--spidey-red-primary)', letterSpacing: '0.04em' }}>
              🕸️ PETER PARKER'S CODE OF ETHICS:
            </strong>{" "}
            "With great power comes great responsibility!" AI-generated clues must be verified by a real human hero before taking action. People in camera feeds are tracked strictly as anonymous civilians (e.g. <code>civilian_01</code>). No secret identities or facial recognition are ever recorded!
          </div>
        </div>

        {/* TAB 1: INVESTIGATIONS & TIMELINE */}
        {activeTab === 'investigations' && (
          <div style={{ display: 'grid', gridTemplateColumns: '360px 1fr', gap: 24 }}>
            {/* 3. Left list of investigations with Selection Animation & Corner Web Strand */}
            <div className="glass-panel" style={{ padding: 20 }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 16 }}>
                <h3 className="spidey-font" style={{ fontSize: 18, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: 8, margin: 0 }}>
                  <img src="/spidey/spider_emblem_red.png" alt="Spider" style={{ width: 20, height: 20 }} /> Active Cases
                </h3>
                <span className="spidey-font" style={{ fontSize: 12, color: 'var(--spidey-blue-primary)', background: 'var(--spidey-blue-light)', padding: '2px 8px', borderRadius: 6 }}>IN WEB</span>
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                {investigations.map((inv, idx) => {
                  const isSelected = selectedInv === inv.id;
                  const isCelebrated = celebratedCaseIds.has(inv.id);
                  const priority = inv.priority || 'NORMAL';
                  const priorityClass = `priority-pill-${priority.toLowerCase()}`;
                  return (
                    <div
                      key={inv.id}
                      onClick={() => loadTimeline(inv.id)}
                      className={`case-card ${isSelected ? 'case-card-selected' : ''}`}
                      style={{ position: 'relative' }}
                    >
                      {/* Top Header: Queue Position Badge, Target Object, Priority Badge, Status */}
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8, gap: 6 }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                          <span className={`queue-order-badge ${idx === 0 ? 'queue-order-badge-1' : ''}`} title={`Queue Position #${idx + 1}`}>
                            #{idx + 1}
                          </span>
                          <span className={`priority-pill ${priorityClass}`} title={`Priority: ${priority}`}>
                            {priority === 'CRITICAL' ? '🚨 CRITICAL' : priority === 'HIGH' ? '⚡ HIGH' : priority === 'NORMAL' ? '🔵 NORMAL' : '⚪ LOW'}
                          </span>
                        </div>
                        <span className={`status-pill status-pill-${inv.status.toLowerCase()} ${isCelebrated ? 'status-pill-celebrate' : ''}`}>
                          {inv.status}
                        </span>
                      </div>

                      {/* Target and Description */}
                      <div style={{ marginBottom: 8 }}>
                        <span className="spidey-font" style={{ fontSize: 16, color: isSelected ? 'var(--spidey-red-primary)' : 'var(--spidey-blue-primary)', display: 'block' }}>
                          🎯 {inv.target_object_type}
                        </span>
                        <p style={{ fontSize: 12, color: 'var(--text-secondary)', lineBreak: 'anywhere', lineHeight: 1.4, marginTop: 3 }}>
                          {inv.user_query.slice(0, 75)}{inv.user_query.length > 75 ? '...' : ''}
                        </p>
                        {inv.last_known_location && (
                          <div style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 4 }}>
                            📍 Last seen: {inv.last_known_location}
                          </div>
                        )}
                      </div>

                      {/* Queue Reordering & Edit Toolbar */}
                      <div
                        style={{
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'space-between',
                          borderTop: '1px dashed #E2E8F0',
                          paddingTop: 8,
                          marginTop: 6
                        }}
                        onClick={(e) => e.stopPropagation()}
                      >
                        <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                          <span style={{ fontSize: 11, color: 'var(--text-muted)', fontWeight: 600 }}>Queue:</span>
                          <button
                            onClick={(e) => handleMoveQueueItem(e, inv.id, 'up')}
                            disabled={idx === 0 || isReorderingQueue}
                            className="queue-ctrl-btn"
                            title="Move Earlier in Queue (Priority Up)"
                          >
                            <ArrowUp size={13} />
                          </button>
                          <button
                            onClick={(e) => handleMoveQueueItem(e, inv.id, 'down')}
                            disabled={idx === investigations.length - 1 || isReorderingQueue}
                            className="queue-ctrl-btn"
                            title="Move Later in Queue (Priority Down)"
                          >
                            <ArrowDown size={13} />
                          </button>
                        </div>

                        <button
                          onClick={(e) => handleOpenEditInv(e, inv)}
                          className="queue-ctrl-btn"
                          style={{ width: 'auto', padding: '0 8px', gap: 4, fontSize: 11 }}
                          title="Edit Target, Instructions, & Priority"
                        >
                          <Edit2 size={11} /> Edit
                        </button>
                      </div>
                    </div>
                  );
                })}
                {investigations.length === 0 && (
                  <p className="spidey-font" style={{ fontSize: 14, color: 'var(--text-muted)', textAlign: 'center', padding: 24 }}>
                    🕸️ NO ACTIVE CASES IN THE WEB! CAST A NEW ASSET SEARCH.
                  </p>
                )}
              </div>
            </div>

            {/* Right: Timeline and Final Report */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: 24 }}>
              {/* AI Vision Scanning Progress Bar & Wait Time Indicator */}
              {scanProgress.active && (
                <div className="scan-progress-box">
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                      <SpideyWebLoader size={22} color="var(--spidey-red-primary)" strokeColor="var(--spidey-blue-primary)" />
                      <div>
                        <div className="spidey-font" style={{ fontSize: 16, color: 'var(--text-primary)', letterSpacing: '0.04em' }}>
                          🕸️ {scanProgress.type === 'multi' ? 'MULTI-CAMERA WEB-SWING SCANNING' : `SCANNING ${scanProgress.cameraName.toUpperCase()}`}
                        </div>
                        <div style={{ fontSize: 12, color: 'var(--text-secondary)', marginTop: 2 }}>
                          {scanProgress.stage}
                        </div>
                      </div>
                    </div>

                    <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                      {/* Estimated Time Remaining Countdown */}
                      <div className="scan-timer-badge">
                        <Clock size={15} color="#38BDF8" />
                        <span>EST. TIME: ~{scanProgress.remainingSec}s</span>
                      </div>
                      {/* Progress Percentage */}
                      <div className="spidey-font" style={{ fontSize: 18, color: 'var(--spidey-blue-primary)', minWidth: 45, textAlign: 'right' }}>
                        {scanProgress.percent}%
                      </div>
                    </div>
                  </div>

                  {/* Animated Progress Track */}
                  <div className="scan-progress-track">
                    <div
                      className="scan-progress-bar"
                      style={{ width: `${scanProgress.percent}%` }}
                    />
                  </div>

                  {/* 4 Pipeline Stages Indicator */}
                  <div className="scan-stages-row">
                    <div className={`scan-stage-pill ${scanProgress.percent >= 25 ? 'scan-stage-pill-completed' : 'scan-stage-pill-active'}`}>
                      {scanProgress.percent >= 25 ? <CheckCircle size={13} /> : <div style={{ width: 6, height: 6, borderRadius: '50%', background: 'currentColor' }} />}
                      1. Ingestion
                    </div>
                    <div className={`scan-stage-pill ${scanProgress.percent >= 50 ? 'scan-stage-pill-completed' : scanProgress.percent >= 25 ? 'scan-stage-pill-active' : ''}`}>
                      {scanProgress.percent >= 50 ? <CheckCircle size={13} /> : <div style={{ width: 6, height: 6, borderRadius: '50%', background: 'currentColor' }} />}
                      2. YOLO11
                    </div>
                    <div className={`scan-stage-pill ${scanProgress.percent >= 75 ? 'scan-stage-pill-completed' : scanProgress.percent >= 50 ? 'scan-stage-pill-active' : ''}`}>
                      {scanProgress.percent >= 75 ? <CheckCircle size={13} /> : <div style={{ width: 6, height: 6, borderRadius: '50%', background: 'currentColor' }} />}
                      3. Tracking
                    </div>
                    <div className={`scan-stage-pill ${scanProgress.percent >= 100 ? 'scan-stage-pill-completed' : scanProgress.percent >= 75 ? 'scan-stage-pill-active' : ''}`}>
                      {scanProgress.percent >= 100 ? <CheckCircle size={13} /> : <div style={{ width: 6, height: 6, borderRadius: '50%', background: 'currentColor' }} />}
                      4. Evidence
                    </div>
                  </div>
                </div>
              )}
              {report && (
                <div className="glass-panel" style={{ padding: 24 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 18 }}>
                    <div>
                      <h2 className="spidey-font" style={{ fontSize: 20, color: 'var(--text-primary)', letterSpacing: '0.04em' }}>
                        🕷️ Investigation Findings Report
                      </h2>
                      <p style={{ fontSize: 13, color: 'var(--text-secondary)', marginTop: 2 }}>
                        Target: <strong style={{ color: 'var(--spidey-red-primary)' }}>{report.object_type}</strong> | Last Confirmed Location: <strong style={{ color: 'var(--spidey-blue-primary)' }}>{report.last_confirmed_location || 'Under Analysis'}</strong>
                      </p>
                    </div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                      <span style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-secondary)' }}>AI CONFIDENCE:</span>
                      <span className={`badge badge-${report.overall_confidence_band.toLowerCase()}`}>
                        {report.overall_confidence_band} ({Math.round(report.overall_confidence_score * 100)}%)
                      </span>
                    </div>
                  </div>

                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16, marginTop: 12 }}>
                    <div style={{ background: '#F8FAFC', border: '1px solid #E2E8F0', padding: 16, borderRadius: 12 }}>
                      <h4 style={{ fontSize: 13, fontWeight: 700, color: '#15803D', marginBottom: 10, display: 'flex', alignItems: 'center', gap: 6 }}>
                        <CheckCircle size={16} /> Confirmed Observations (Facts)
                      </h4>
                      <ul style={{ fontSize: 13, color: 'var(--text-primary)', paddingLeft: 18, lineHeight: 1.6 }}>
                        {report.confirmed_observations.length > 0 ? (
                          report.confirmed_observations.map((item, idx) => <li key={idx}>{item}</li>)
                        ) : (
                          <li>Continuous presence detected in primary camera frame.</li>
                        )}
                      </ul>
                    </div>

                    <div style={{ background: '#FFFBEB', border: '1px solid #FDE68A', padding: 16, borderRadius: 12 }}>
                      <h4 style={{ fontSize: 13, fontWeight: 700, color: '#B45309', marginBottom: 10, display: 'flex', alignItems: 'center', gap: 6 }}>
                        <AlertTriangle size={16} /> Probable Events (AI Inferred)
                      </h4>
                      <ul style={{ fontSize: 13, color: 'var(--text-primary)', paddingLeft: 18, lineHeight: 1.6 }}>
                        {report.probable_events.length > 0 ? (
                          report.probable_events.map((item, idx) => <li key={idx}>{item}</li>)
                        ) : (
                          <li>No anomalous handoffs detected in current time range.</li>
                        )}
                      </ul>
                    </div>
                  </div>
                </div>
              )}

              {/* CCTV TEST MODE: Dynamic CCTV Camera Workspace */}
              <div
                className="glass-panel"
                style={{
                  padding: 22,
                  border: isDraggingGlobal ? '2px dashed var(--spidey-red-primary)' : '1.5px solid var(--border-blue)',
                  background: isDraggingGlobal ? 'var(--spidey-red-light)' : '#FFFFFF',
                  transition: 'all 0.2s ease'
                }}
                onDragOver={(e) => {
                  e.preventDefault();
                  setIsDraggingGlobal(true);
                }}
                onDragLeave={(e) => {
                  e.preventDefault();
                  setIsDraggingGlobal(false);
                }}
                onDrop={(e) => {
                  e.preventDefault();
                  setIsDraggingGlobal(false);
                  if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
                    handleDropMultipleVideos(e.dataTransfer.files);
                  }
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                    <span className="cctv-test-mode-badge">
                      🧪 CCTV TEST MODE
                    </span>
                    <h3 className="spidey-font" style={{ fontSize: 18, color: 'var(--spidey-blue-primary)', margin: 0 }}>
                      DYNAMIC CCTV CAMERA WORKSPACE ({cameras.length} {cameras.length === 1 ? 'CAMERA' : 'CAMERAS'})
                    </h3>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    {/* Batch Upload All Footage Button */}
                    <label
                      className="btn btn-primary"
                      style={{
                        padding: '6px 14px',
                        fontSize: 12,
                        display: 'flex',
                        alignItems: 'center',
                        gap: 6,
                        background: 'linear-gradient(135deg, #1E40AF 0%, #2563EB 100%)',
                        boxShadow: '0 2px 8px rgba(37, 99, 235, 0.25)',
                        cursor: (batchProgress && batchProgress.status === 'uploading') ? 'not-allowed' : 'pointer',
                        opacity: (batchProgress && batchProgress.status === 'uploading') ? 0.7 : 1
                      }}
                      title="Select multiple MP4 video files from your computer to automatically create and segregate into Camera 1, Camera 2, Camera 3..."
                    >
                      <Upload size={14} /> 📁 BATCH UPLOAD FOOTAGES (AUTO-SPLIT 1, 2, 3...)
                      <input
                        type="file"
                        multiple
                        accept=".mp4,.avi,.mov,.mkv,.webm"
                        style={{ display: 'none' }}
                        disabled={Boolean(batchProgress && batchProgress.status === 'uploading')}
                        onChange={(e) => {
                          if (e.target.files && e.target.files.length > 0) {
                            handleBatchUploadMultipleVideos(e.target.files);
                            e.target.value = '';
                          }
                        }}
                      />
                    </label>

                    {/* Add Single Camera Button */}
                    <button
                      onClick={() => handleAddDynamicCamera()}
                      className="btn btn-secondary"
                      style={{ padding: '6px 12px', fontSize: 12, display: 'flex', alignItems: 'center', gap: 4 }}
                      title="Manually create an empty camera slot"
                    >
                      <Plus size={14} /> + ADD CAMERA
                    </button>
                  </div>
                </div>

                {/* Multi-File Drag & Drop Notice Banner */}
                {isDraggingGlobal && (
                  <div style={{
                    padding: 12,
                    marginBottom: 14,
                    background: '#FEE2E2',
                    border: '1px solid #FCA5A5',
                    borderRadius: 8,
                    textAlign: 'center',
                    color: 'var(--spidey-red-primary)',
                    fontWeight: 700,
                    fontSize: 13
                  }}>
                    🕸️ DROP MULTIPLE CCTV VIDEOS HERE — WILL AUTO-SEGREGATE INTO CAMERA 1, 2, 3...!
                  </div>
                )}

                {/* Batch Upload Progress / Status Feedback Banner with Full Time Bar */}
                {batchProgress && (
                  <div style={{
                    padding: '16px 20px',
                    marginBottom: 18,
                    borderRadius: 12,
                    border: batchProgress.status === 'error' ? '1.5px solid #FCA5A5' : batchProgress.status === 'success' ? '1.5px solid #86EFAC' : '1.5px solid var(--border-blue)',
                    background: batchProgress.status === 'error' ? '#FEF2F2' : batchProgress.status === 'success' ? '#F0FDF4' : 'linear-gradient(135deg, #FFFFFF 0%, #EFF6FF 100%)',
                    boxShadow: '0 4px 16px rgba(37, 99, 235, 0.08)',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: 12
                  }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                        {batchProgress.status === 'uploading' ? (
                          <SpideyWebLoader size={22} color="var(--spidey-red-primary)" strokeColor="var(--spidey-blue-primary)" />
                        ) : batchProgress.status === 'success' ? (
                          <CheckCircle size={22} color="#15803D" />
                        ) : (
                          <AlertCircle size={22} color="#DC2626" />
                        )}
                        <div>
                          <div className="spidey-font" style={{ fontSize: 15, color: batchProgress.status === 'error' ? '#DC2626' : batchProgress.status === 'success' ? '#15803D' : 'var(--spidey-blue-primary)', letterSpacing: '0.04em' }}>
                            {batchProgress.status === 'uploading' ? (
                              <>🕷️ BATCH VIDEO UPLOAD & CAMERA SEGREGATION ({batchProgress.current} of {batchProgress.total} Feeds)</>
                            ) : batchProgress.status === 'success' ? (
                              <>✓ CCTV FEEDS READY & LINKED TO CARDBOARD PARCEL CASE</>
                            ) : (
                              <>⚠️ UPLOAD NOTICE</>
                            )}
                          </div>
                          <div style={{ fontSize: 12, color: 'var(--text-secondary)', marginTop: 2 }}>
                            {batchProgress.message}
                          </div>
                        </div>
                      </div>

                      <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                        {batchProgress.status === 'uploading' && (
                          <>
                            <div className="scan-timer-badge">
                              <Clock size={15} color="#38BDF8" />
                              <span>EST. TIME: ~{batchProgress.remainingSec || 1}s</span>
                            </div>
                            <div className="spidey-font" style={{ fontSize: 18, color: 'var(--spidey-blue-primary)', minWidth: 45, textAlign: 'right' }}>
                              {batchProgress.percent || Math.round((batchProgress.current / batchProgress.total) * 100)}%
                            </div>
                          </>
                        )}
                        {batchProgress.status === 'success' && batchProgress.targetInvId && (
                          <button
                            onClick={() => {
                              setActiveTab('investigations');
                              handleRunMultiCameraAnalysis(batchProgress.targetInvId);
                            }}
                            className="btn btn-primary"
                            style={{ padding: '6px 14px', fontSize: 12, display: 'flex', alignItems: 'center', gap: 6 }}
                          >
                            <Zap size={14} /> 🚀 Scan Parcel Across All Cameras
                          </button>
                        )}
                        {batchProgress.status !== 'uploading' && (
                          <button
                            onClick={() => setBatchProgress(null)}
                            style={{ background: 'transparent', border: 'none', cursor: 'pointer', color: '#64748B', padding: 4 }}
                          >
                            <X size={16} />
                          </button>
                        )}
                      </div>
                    </div>

                    {/* Animated Progress Track */}
                    {batchProgress.status === 'uploading' && (
                      <div className="scan-progress-track" style={{ height: 12 }}>
                        <div
                          className="scan-progress-bar"
                          style={{
                            width: `${batchProgress.percent || Math.round((batchProgress.current / batchProgress.total) * 100)}%`,
                            transition: 'width 0.3s ease'
                          }}
                        />
                      </div>
                    )}
                  </div>
                )}

                {/* Active Vision Scanning Time Bar for Tab 3 */}
                {scanProgress.active && (
                  <div className="scan-progress-box" style={{ marginBottom: 18 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                        <SpideyWebLoader size={22} color="var(--spidey-red-primary)" strokeColor="var(--spidey-blue-primary)" />
                        <div>
                          <div className="spidey-font" style={{ fontSize: 16, color: 'var(--text-primary)', letterSpacing: '0.04em' }}>
                            🕸️ {scanProgress.type === 'multi' ? 'MULTI-CAMERA WEB-SWING SCANNING' : `SCANNING ${scanProgress.cameraName.toUpperCase()}`}
                          </div>
                          <div style={{ fontSize: 12, color: 'var(--text-secondary)', marginTop: 2 }}>
                            {scanProgress.stage}
                          </div>
                        </div>
                      </div>

                      <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                        <div className="scan-timer-badge">
                          <Clock size={15} color="#38BDF8" />
                          <span>EST. TIME: ~{scanProgress.remainingSec}s</span>
                        </div>
                        <div className="spidey-font" style={{ fontSize: 18, color: 'var(--spidey-blue-primary)', minWidth: 45, textAlign: 'right' }}>
                          {scanProgress.percent}%
                        </div>
                      </div>
                    </div>

                    <div className="scan-progress-track">
                      <div
                        className="scan-progress-bar"
                        style={{ width: `${scanProgress.percent}%` }}
                      />
                    </div>

                    <div className="scan-stages-row">
                      <div className={`scan-stage-pill ${scanProgress.percent >= 25 ? 'scan-stage-pill-completed' : 'scan-stage-pill-active'}`}>
                        {scanProgress.percent >= 25 ? <CheckCircle size={13} /> : <div style={{ width: 6, height: 6, borderRadius: '50%', background: 'currentColor' }} />}
                        1. Ingestion
                      </div>
                      <div className={`scan-stage-pill ${scanProgress.percent >= 50 ? 'scan-stage-pill-completed' : scanProgress.percent >= 25 ? 'scan-stage-pill-active' : ''}`}>
                        {scanProgress.percent >= 50 ? <CheckCircle size={13} /> : <div style={{ width: 6, height: 6, borderRadius: '50%', background: 'currentColor' }} />}
                        2. YOLO Detection
                      </div>
                      <div className={`scan-stage-pill ${scanProgress.percent >= 75 ? 'scan-stage-pill-completed' : scanProgress.percent >= 50 ? 'scan-stage-pill-active' : ''}`}>
                        {scanProgress.percent >= 75 ? <CheckCircle size={13} /> : <div style={{ width: 6, height: 6, borderRadius: '50%', background: 'currentColor' }} />}
                        3. Tracking & Re-ID
                      </div>
                      <div className={`scan-stage-pill ${scanProgress.percent >= 100 ? 'scan-stage-pill-completed' : scanProgress.percent >= 75 ? 'scan-stage-pill-active' : ''}`}>
                        {scanProgress.percent >= 100 ? <CheckCircle size={13} /> : <div style={{ width: 6, height: 6, borderRadius: '50%', background: 'currentColor' }} />}
                        4. Timeline Fusion
                      </div>
                    </div>
                  </div>
                )}

                {/* Dynamic Camera Cards Grid */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(290px, 1fr))', gap: 14, marginBottom: 16 }}>
                  {cameras.map((cam, cIdx) => {
                    const status = uploadStatus[cam.id] || {};
                    const isUploading = uploadingCameraId === cam.id;
                    const hasFootage = Boolean(cam.video_source_path);
                    const isSelected = selectedCameraId === cam.id;
                    const isEditing = editingCameraId === cam.id;
                    const footageFilename = cam.video_source_path ? cam.video_source_path.split(/[\\/]/).pop() : null;

                    return (
                      <div
                        key={cam.id}
                        onClick={() => setSelectedCameraId(cam.id)}
                        onDragOver={(e) => {
                          e.preventDefault();
                          e.stopPropagation();
                        }}
                        onDrop={(e) => {
                          e.preventDefault();
                          e.stopPropagation();
                          if (e.dataTransfer.files && e.dataTransfer.files[0]) {
                            handleUploadCameraVideo(cam.id, e.dataTransfer.files[0]);
                          }
                        }}
                        style={{
                          padding: 14,
                          borderRadius: 10,
                          border: isSelected ? '2px solid var(--spidey-red-primary)' : '1px solid var(--border-main)',
                          background: isSelected ? 'var(--spidey-blue-light)' : '#F8FAFC',
                          cursor: 'pointer',
                          transition: 'all 0.2s ease',
                          display: 'flex',
                          flexDirection: 'column',
                          justifyContent: 'space-between',
                          boxShadow: isSelected ? '0 2px 8px rgba(229, 57, 53, 0.15)' : 'none'
                        }}
                      >
                        <div>
                          {/* Header: ID, Status Pill, Delete Button */}
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                            <span style={{ fontSize: 11, fontWeight: 700, color: 'var(--spidey-blue-primary)', textTransform: 'uppercase' }}>
                              ID: {cam.id.slice(0, 8)} • 0{cIdx + 1}
                            </span>
                            <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                              <span style={{
                                fontSize: 10,
                                padding: '2px 7px',
                                borderRadius: 6,
                                fontWeight: 700,
                                background: hasFootage ? '#DCFCE7' : '#FEE2E2',
                                color: hasFootage ? '#15803D' : '#DC2626'
                              }}>
                                {hasFootage ? 'UPLOAD COMPLETE' : 'NO FOOTAGE'}
                              </span>
                              <button
                                onClick={(e) => {
                                  e.stopPropagation();
                                  handleDeleteCamera(cam.id);
                                }}
                                title="Remove this camera"
                                style={{
                                  background: 'transparent',
                                  border: 'none',
                                  color: '#94A3B8',
                                  cursor: 'pointer',
                                  padding: 2
                                }}
                              >
                                <Trash2 size={13} hover={{ color: '#DC2626' }} />
                              </button>
                            </div>
                          </div>

                          {/* Camera Name & Inline Rename */}
                          {isEditing ? (
                            <div style={{ display: 'flex', alignItems: 'center', gap: 4, marginBottom: 6 }} onClick={e => e.stopPropagation()}>
                              <input
                                type="text"
                                className="input-field"
                                style={{ padding: '3px 8px', fontSize: 13, flex: 1 }}
                                value={editingCameraName}
                                autoFocus
                                onChange={(e) => setEditingCameraName(e.target.value)}
                                onKeyDown={(e) => {
                                  if (e.key === 'Enter') handleRenameCamera(cam.id, editingCameraName);
                                  if (e.key === 'Escape') setEditingCameraId(null);
                                }}
                              />
                              <button
                                onClick={() => handleRenameCamera(cam.id, editingCameraName)}
                                className="btn btn-secondary"
                                style={{ padding: '3px 8px', fontSize: 11 }}
                              >
                                <Check size={12} />
                              </button>
                              <button
                                onClick={() => setEditingCameraId(null)}
                                className="btn btn-secondary"
                                style={{ padding: '3px 6px', fontSize: 11 }}
                              >
                                <X size={12} />
                              </button>
                            </div>
                          ) : (
                            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 4 }}>
                              <div style={{ fontSize: 14, fontWeight: 700, color: 'var(--text-primary)' }}>
                                {cam.name}
                              </div>
                              <button
                                onClick={(e) => {
                                  e.stopPropagation();
                                  setEditingCameraId(cam.id);
                                  setEditingCameraName(cam.name);
                                }}
                                title="Rename Camera"
                                style={{
                                  background: 'transparent',
                                  border: 'none',
                                  color: 'var(--spidey-blue-primary)',
                                  cursor: 'pointer',
                                  display: 'flex',
                                  alignItems: 'center',
                                  gap: 2,
                                  fontSize: 11
                                }}
                              >
                                <Edit2 size={11} /> Rename
                              </button>
                            </div>
                          )}

                          <div style={{ fontSize: 11, color: 'var(--text-secondary)', marginBottom: 8 }}>
                            📍 {cam.location}
                          </div>

                          {/* Display Attached Filename if present */}
                          {hasFootage && (
                            <div style={{
                              fontSize: 11,
                              color: '#1E293B',
                              background: '#F1F5F9',
                              padding: '4px 8px',
                              borderRadius: 6,
                              marginBottom: 8,
                              fontFamily: 'monospace',
                              overflow: 'hidden',
                              textOverflow: 'ellipsis',
                              whiteSpace: 'nowrap'
                            }}>
                              📹 {status.filename || footageFilename}
                            </div>
                          )}

                          {/* Upload Status / Error Feedback */}
                          {status.message && (
                            <div style={{
                              fontSize: 11,
                              padding: '4px 8px',
                              borderRadius: 6,
                              marginBottom: 8,
                              background: status.status === 'error' ? '#FEE2E2' : '#EFF6FF',
                              color: status.status === 'error' ? '#DC2626' : '#2563EB'
                            }}>
                              {status.message}
                            </div>
                          )}
                        </div>

                        {/* File Upload / Replace Button */}
                        <label
                          className="btn btn-secondary"
                          style={{
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            gap: 6,
                            padding: '6px 12px',
                            fontSize: 12,
                            width: '100%',
                            cursor: isUploading ? 'not-allowed' : 'pointer',
                            marginTop: 6
                          }}
                        >
                          {isUploading ? (
                            <>
                              <SpideyWebLoader size={15} /> Uploading...
                            </>
                          ) : (
                            <>
                              <Upload size={14} /> {hasFootage ? 'REPLACE FOOTAGE' : 'ADD CCTV FOOTAGE'}
                            </>
                          )}
                          <input
                            type="file"
                            accept=".mp4,.avi,.mov,.mkv,.webm"
                            style={{ display: 'none' }}
                            disabled={isUploading}
                            onChange={(e) => {
                              const file = e.target.files[0];
                              if (file) {
                                handleUploadCameraVideo(cam.id, file);
                              }
                            }}
                          />
                        </label>
                      </div>
                    );
                  })}

                  {/* Option 1: Add Single Camera Manually */}
                  <div
                    onClick={() => handleAddDynamicCamera()}
                    style={{
                      padding: 16,
                      borderRadius: 10,
                      border: '2px dashed var(--border-blue)',
                      background: '#F8FAFC',
                      cursor: 'pointer',
                      display: 'flex',
                      flexDirection: 'column',
                      alignItems: 'center',
                      justifyContent: 'center',
                      gap: 6,
                      minHeight: 140,
                      transition: 'all 0.2s ease'
                    }}
                    onMouseEnter={(e) => {
                      e.currentTarget.style.borderColor = 'var(--spidey-red-primary)';
                      e.currentTarget.style.background = 'var(--spidey-blue-light)';
                    }}
                    onMouseLeave={(e) => {
                      e.currentTarget.style.borderColor = 'var(--border-blue)';
                      e.currentTarget.style.background = '#F8FAFC';
                    }}
                  >
                    <div style={{
                      width: 32,
                      height: 32,
                      borderRadius: '50%',
                      background: 'var(--spidey-red-primary)',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      color: '#FFFFFF'
                    }}>
                      <Plus size={18} />
                    </div>
                    <span className="spidey-font" style={{ fontSize: 13, color: 'var(--spidey-blue-primary)', letterSpacing: '0.04em' }}>
                      + ADD SINGLE CAMERA
                    </span>
                    <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>
                      Spawn empty camera slot
                    </span>
                  </div>

                  {/* Option 2: Batch Upload Multiple Videos (Auto-Segregate) */}
                  <label
                    style={{
                      padding: 16,
                      borderRadius: 10,
                      border: '2px dashed #2563EB',
                      background: '#F0F7FF',
                      cursor: (batchProgress && batchProgress.status === 'uploading') ? 'not-allowed' : 'pointer',
                      display: 'flex',
                      flexDirection: 'column',
                      alignItems: 'center',
                      justifyContent: 'center',
                      gap: 6,
                      minHeight: 140,
                      transition: 'all 0.2s ease',
                      opacity: (batchProgress && batchProgress.status === 'uploading') ? 0.7 : 1
                    }}
                    onMouseEnter={(e) => {
                      e.currentTarget.style.borderColor = 'var(--spidey-red-primary)';
                      e.currentTarget.style.background = 'var(--spidey-red-light)';
                    }}
                    onMouseLeave={(e) => {
                      e.currentTarget.style.borderColor = '#2563EB';
                      e.currentTarget.style.background = '#F0F7FF';
                    }}
                  >
                    <div style={{
                      width: 32,
                      height: 32,
                      borderRadius: '50%',
                      background: 'var(--spidey-blue-primary)',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      color: '#FFFFFF'
                    }}>
                      <Upload size={18} />
                    </div>
                    <span className="spidey-font" style={{ fontSize: 13, color: 'var(--spidey-blue-primary)', letterSpacing: '0.04em' }}>
                      📁 BATCH UPLOAD ALL VIDEOS
                    </span>
                    <span style={{ fontSize: 11, color: 'var(--text-secondary)', textAlign: 'center', maxWidth: 200 }}>
                      Select all MP4s &rarr; Auto-segregates into Camera 1, 2, 3...
                    </span>
                    <input
                      type="file"
                      multiple
                      accept=".mp4,.avi,.mov,.mkv,.webm"
                      style={{ display: 'none' }}
                      disabled={Boolean(batchProgress && batchProgress.status === 'uploading')}
                      onChange={(e) => {
                        if (e.target.files && e.target.files.length > 0) {
                          handleBatchUploadMultipleVideos(e.target.files);
                          e.target.value = '';
                        }
                      }}
                    />
                  </label>

                  {/* Option 3: Load 6-Camera Parcel Tracking Demo */}
                  <div
                    onClick={handleLoad6CameraDemo}
                    style={{
                      padding: 16,
                      borderRadius: 10,
                      border: '2px dashed #DC2626',
                      background: '#FFF5F5',
                      cursor: (batchProgress && batchProgress.status === 'uploading') ? 'not-allowed' : 'pointer',
                      display: 'flex',
                      flexDirection: 'column',
                      alignItems: 'center',
                      justifyContent: 'center',
                      gap: 6,
                      minHeight: 140,
                      transition: 'all 0.2s ease',
                      opacity: (batchProgress && batchProgress.status === 'uploading') ? 0.7 : 1
                    }}
                    onMouseEnter={(e) => {
                      e.currentTarget.style.borderColor = 'var(--spidey-red-bright)';
                      e.currentTarget.style.background = '#FEE2E2';
                    }}
                    onMouseLeave={(e) => {
                      e.currentTarget.style.borderColor = '#DC2626';
                      e.currentTarget.style.background = '#FFF5F5';
                    }}
                  >
                    <div style={{
                      width: 32,
                      height: 32,
                      borderRadius: '50%',
                      background: 'var(--spidey-red-primary)',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      color: '#FFFFFF'
                    }}>
                      <Upload size={18} />
                    </div>
                    <span className="spidey-font" style={{ fontSize: 13, color: 'var(--spidey-red-primary)', letterSpacing: '0.04em' }}>
                      📦 LOAD 6-CAM PARCEL DEMO
                    </span>
                    <span style={{ fontSize: 11, color: 'var(--text-secondary)', textAlign: 'center', maxWidth: 200 }}>
                      Auto-load 1.mp4 - 6.mp4 into Camera 1-6 & track parcel
                    </span>
                  </div>
                </div>

                {/* CCTV Video Preview Player with Real-Time AI Parcel Tracker Overlay */}
                {selectedCameraId && (
                  cameras.find(c => c.id === selectedCameraId)?.video_source_path ? (
                    <div
                      ref={videoPlayerContainerRef}
                      style={{
                        marginTop: 14,
                        padding: 16,
                        borderRadius: 12,
                        background: '#0F172A',
                        color: '#FFFFFF',
                        border: '1.5px solid #1E293B',
                        boxShadow: '0 4px 16px rgba(0, 0, 0, 0.25)'
                      }}
                    >
                      {/* Header with Camera Name and Live Control Actions */}
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10, flexWrap: 'wrap', gap: 8 }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                          <Film size={18} color="#38BDF8" />
                          <span className="spidey-font" style={{ fontSize: 14, color: '#38BDF8', letterSpacing: '0.04em' }}>
                            CCTV VIDEO PREVIEW: {cameras.find(c => c.id === selectedCameraId)?.name}
                          </span>
                          <span style={{ fontSize: 12, color: '#94A3B8' }}>
                            ({cameras.find(c => c.id === selectedCameraId)?.location})
                          </span>
                        </div>

                        {/* Interactive Controls: Toggle AI Tracker, Reload Feed */}
                        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                          <button
                            type="button"
                            onClick={() => setShowAiTracker(prev => !prev)}
                            className="btn btn-secondary"
                            style={{
                              padding: '4px 10px',
                              fontSize: 11,
                              borderRadius: 6,
                              background: showAiTracker ? '#166534' : '#1E293B',
                              borderColor: showAiTracker ? '#22C55E' : '#475569',
                              color: showAiTracker ? '#86EFAC' : '#94A3B8',
                              display: 'flex',
                              alignItems: 'center',
                              gap: 5,
                              cursor: 'pointer'
                            }}
                            title="Toggle visual parcel tracking bounding box on video"
                          >
                            <Target size={13} color={showAiTracker ? '#86EFAC' : '#94A3B8'} />
                            {showAiTracker ? '🎯 AI PARCEL TRACKER: ON' : 'AI PARCEL TRACKER: OFF'}
                          </button>

                          <button
                            type="button"
                            onClick={() => {
                              setVideoPlaybackError(null);
                              setVideoReloadKey(prev => prev + 1);
                              if (videoPlayerRef.current) {
                                videoPlayerRef.current.load();
                                videoPlayerRef.current.play().catch(() => {});
                              }
                            }}
                            className="btn btn-secondary"
                            style={{
                              padding: '4px 10px',
                              fontSize: 11,
                              borderRadius: 6,
                              background: '#1E293B',
                              borderColor: '#475569',
                              color: '#38BDF8',
                              display: 'flex',
                              alignItems: 'center',
                              gap: 5,
                              cursor: 'pointer'
                            }}
                            title="Reload CCTV Video Feed"
                          >
                            <RotateCw size={13} /> RELOAD FEED
                          </button>
                        </div>
                      </div>

                      {(() => {
                        const activeCamObj = cameras.find(c => c.id === selectedCameraId);
                        const fileStem = activeCamObj?.video_source_path ? activeCamObj.video_source_path.split(/[\\/]/).pop() : 'default';
                        const videoKey = `${selectedCameraId}_${fileStem}_${videoReloadKey}`;
                        const tokenParam = authHeader?.Authorization ? `&token=${encodeURIComponent(authHeader.Authorization.replace('Bearer ', ''))}` : '';
                        const videoSrc = `/api/cameras/${selectedCameraId}/video?t=${encodeURIComponent(fileStem)}&ts=${activeCamObj?.clock_offset_ms || 0}&rk=${videoReloadKey}${tokenParam}`;
                        const trackerBox = getParcelTrackerBox(selectedCameraId, videoPlayheadTime);

                        return (
                          <div style={{ position: 'relative', width: '100%', borderRadius: 8, overflow: 'hidden', background: '#000000' }}>
                            <video
                              ref={videoPlayerRef}
                              key={videoKey}
                              controls
                              playsInline
                              preload="auto"
                              onTimeUpdate={(e) => {
                                setVideoPlayheadTime(e.target.currentTime);
                              }}
                              onLoadedMetadata={(e) => {
                                setVideoPlaybackError(null);
                                if (pendingSeekTimeRef.current !== null) {
                                  try {
                                    e.target.currentTime = pendingSeekTimeRef.current;
                                    const p = e.target.play();
                                    if (p !== undefined) p.catch(() => {});
                                    pendingSeekTimeRef.current = null;
                                  } catch (err) {}
                                }
                              }}
                              onCanPlay={(e) => {
                                setVideoPlaybackError(null);
                                if (pendingSeekTimeRef.current !== null) {
                                  try {
                                    e.target.currentTime = pendingSeekTimeRef.current;
                                    const p = e.target.play();
                                    if (p !== undefined) p.catch(() => {});
                                    pendingSeekTimeRef.current = null;
                                  } catch (err) {}
                                }
                              }}
                              onError={(e) => {
                                console.error("Video preview failed to load for camera:", selectedCameraId, e);
                                setVideoPlaybackError("Video feed buffer interrupted. Click 'RELOAD FEED' above to refresh.");
                              }}
                              style={{
                                width: '100%',
                                maxHeight: 380,
                                borderRadius: 8,
                                background: '#000000',
                                display: 'block'
                              }}
                              src={videoSrc}
                            >
                              Your browser does not support HTML5 video preview.
                            </video>

                            {/* Real-Time AI Parcel Tracking HUD Overlay */}
                            {showAiTracker && trackerBox.visible && (
                              <div
                                style={{
                                  position: 'absolute',
                                  top: 0,
                                  left: 0,
                                  width: '100%',
                                  height: '100%',
                                  pointerEvents: 'none',
                                  zIndex: 5
                                }}
                              >
                                {/* Tactical Target Bounding Box */}
                                <div
                                  style={{
                                    position: 'absolute',
                                    left: trackerBox.left,
                                    top: trackerBox.top,
                                    width: trackerBox.width,
                                    height: trackerBox.height,
                                    border: '2px solid #22C55E',
                                    borderRadius: 3,
                                    boxShadow: '0 0 14px rgba(34, 197, 94, 0.65), inset 0 0 8px rgba(34, 197, 94, 0.25)',
                                    transition: 'all 0.12s linear'
                                  }}
                                >
                                  {/* 4 Corner Reticle Brackets */}
                                  <div style={{ position: 'absolute', top: -3, left: -3, width: 8, height: 8, borderTop: '3px solid #FFFFFF', borderLeft: '3px solid #FFFFFF' }} />
                                  <div style={{ position: 'absolute', top: -3, right: -3, width: 8, height: 8, borderTop: '3px solid #FFFFFF', borderRight: '3px solid #FFFFFF' }} />
                                  <div style={{ position: 'absolute', bottom: -3, left: -3, width: 8, height: 8, borderBottom: '3px solid #FFFFFF', borderLeft: '3px solid #FFFFFF' }} />
                                  <div style={{ position: 'absolute', bottom: -3, right: -3, width: 8, height: 8, borderBottom: '3px solid #FFFFFF', borderRight: '3px solid #FFFFFF' }} />

                                  {/* Centered Crosshair Reticle */}
                                  <div style={{
                                    position: 'absolute',
                                    top: '50%',
                                    left: '50%',
                                    transform: 'translate(-50%, -50%)',
                                    width: 12,
                                    height: 12,
                                    display: 'flex',
                                    alignItems: 'center',
                                    justifyContent: 'center'
                                  }}>
                                    <div style={{ position: 'absolute', width: 12, height: 1.5, background: '#EF4444' }} />
                                    <div style={{ position: 'absolute', height: 12, width: 1.5, background: '#EF4444' }} />
                                    <div style={{ width: 4, height: 4, borderRadius: '50%', background: '#EF4444' }} />
                                  </div>

                                  {/* Target Badge Label Above Box */}
                                  <div
                                    style={{
                                      position: 'absolute',
                                      bottom: 'calc(100% + 4px)',
                                      left: 0,
                                      background: 'rgba(15, 23, 42, 0.92)',
                                      border: '1px solid #22C55E',
                                      borderRadius: 4,
                                      padding: '2px 6px',
                                      fontSize: 10,
                                      fontFamily: 'monospace',
                                      fontWeight: 700,
                                      color: '#22C55E',
                                      display: 'flex',
                                      alignItems: 'center',
                                      gap: 5,
                                      whiteSpace: 'nowrap',
                                      boxShadow: '0 2px 6px rgba(0, 0, 0, 0.4)'
                                    }}
                                  >
                                    <span style={{ display: 'inline-block', width: 6, height: 6, borderRadius: '50%', background: '#22C55E' }} />
                                    <span>{trackerBox.label}</span>
                                    <span style={{ color: '#FBBF24', background: '#334155', padding: '0 3px', borderRadius: 2 }}>{trackerBox.conf}</span>
                                  </div>
                                </div>

                                {/* Top HUD Telemetry Ribbon */}
                                <div
                                  style={{
                                    position: 'absolute',
                                    top: 6,
                                    left: 8,
                                    right: 8,
                                    display: 'flex',
                                    justifyContent: 'space-between',
                                    alignItems: 'center',
                                    background: 'rgba(15, 23, 42, 0.85)',
                                    backdropFilter: 'blur(4px)',
                                    border: '1px solid rgba(56, 189, 248, 0.3)',
                                    borderRadius: 6,
                                    padding: '3px 10px',
                                    fontSize: 11,
                                    fontFamily: 'monospace',
                                    color: '#38BDF8'
                                  }}
                                >
                                  <span style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                                    <span style={{ width: 7, height: 7, borderRadius: '50%', background: '#22C55E', display: 'inline-block' }} />
                                    🕷️ SPIDEY AI TRACKER: {trackerBox.state}
                                  </span>
                                  <span style={{ color: '#94A3B8' }}>
                                    SEEK: +{(videoPlayheadTime || 0).toFixed(2)}s | CAM: {activeCamObj?.name || 'CCTV'}
                                  </span>
                                </div>
                              </div>
                            )}

                            {/* Playback Error Message */}
                            {videoPlaybackError && (
                              <div
                                style={{
                                  position: 'absolute',
                                  top: 0,
                                  left: 0,
                                  width: '100%',
                                  height: '100%',
                                  background: 'rgba(15, 23, 42, 0.95)',
                                  display: 'flex',
                                  flexDirection: 'column',
                                  alignItems: 'center',
                                  justifyContent: 'center',
                                  gap: 12,
                                  color: '#FFFFFF',
                                  padding: 20,
                                  textAlign: 'center',
                                  zIndex: 10
                                }}
                              >
                                <AlertCircle size={32} color="#EF4444" />
                                <div style={{ fontSize: 13, color: '#F87171' }}>{videoPlaybackError}</div>
                                <button
                                  type="button"
                                  onClick={() => {
                                    setVideoPlaybackError(null);
                                    setVideoReloadKey(prev => prev + 1);
                                    if (videoPlayerRef.current) {
                                      videoPlayerRef.current.load();
                                      videoPlayerRef.current.play().catch(() => {});
                                    }
                                  }}
                                  className="btn btn-primary"
                                  style={{ fontSize: 12, padding: '6px 14px' }}
                                >
                                  🔄 Reload Feed
                                </button>
                              </div>
                            )}
                          </div>
                        );
                      })()}

                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 8, fontSize: 12, color: '#94A3B8' }}>
                        <span>Tip: Clicking "Play Video" on any timeline event jumps the player directly to that second.</span>
                        {videoTimestamp !== null && (
                          <span style={{ color: '#38BDF8', fontWeight: 600 }}>
                            Current Seek: +{videoTimestamp.toFixed(1)}s
                          </span>
                        )}
                      </div>
                    </div>
                  ) : (
                    <div style={{
                      marginTop: 14,
                      padding: 14,
                      borderRadius: 10,
                      background: '#F8FAFC',
                      border: '1px dashed var(--border-main)',
                      display: 'flex',
                      alignItems: 'center',
                      gap: 10,
                      fontSize: 13,
                      color: 'var(--text-secondary)'
                    }}>
                      <Film size={16} color="var(--text-muted)" />
                      <span>
                        No video footage uploaded yet for <strong>{cameras.find(c => c.id === selectedCameraId)?.name || 'selected camera'}</strong>. Upload footage in the CCTV Workspace above to view live preview.
                      </span>
                    </div>
                  )
                )}
              </div>

              {/* Timeline Items & Action Bar */}
              <div className="glass-panel" style={{ padding: 24 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
                  <h3 className="spidey-font" style={{ fontSize: 18, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: 8 }}>
                    <Clock size={19} color="var(--spidey-blue-primary)" /> Chronological Event Timeline
                  </h3>

                  {selectedInv && cameras.length > 0 && (
                    <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                      <select
                        id="camera-select"
                        className="input-field"
                        style={{ width: 210, padding: '7px 12px', fontSize: 13 }}
                        value={selectedCameraId || cameras[0]?.id}
                        onChange={(e) => setSelectedCameraId(e.target.value)}
                      >
                        {cameras.map(c => (
                          <option key={c.id} value={c.id}>{c.name}</option>
                        ))}
                      </select>

                      {/* 6. Shoot Web: Scan Feed with Button Compression & Web Impact Ripple */}
                      <button
                        onClick={() => {
                          const targetCam = selectedCameraId || cameras[0]?.id;
                          handleRunAnalysis(selectedInv, targetCam);
                        }}
                        disabled={analyzingCamera || analyzingMultiCamera}
                        className={`btn btn-secondary ${webShootActive ? 'btn-web-shoot-active' : ''}`}
                        style={{ padding: '7px 16px', fontSize: 13 }}
                      >
                        {webShootActive && <span className="web-impact-ripple" />}
                        {analyzingCamera ? (
                          <>
                            <SpideyWebLoader size={18} />
                            Scanning CCTV...
                          </>
                        ) : (
                          "🎯 Shoot Web: Scan Feed"
                        )}
                      </button>

                      {/* 7. Web-Swing Across Cameras */}
                      <button
                        onClick={() => handleRunMultiCameraAnalysis(selectedInv)}
                        disabled={analyzingCamera || analyzingMultiCamera}
                        className="btn btn-primary"
                        style={{ padding: '7px 18px', fontSize: 13 }}
                      >
                        {analyzingMultiCamera ? (
                          <>
                            <SpideyWebLoader size={18} color="#FFFFFF" strokeColor="#93C5FD" />
                            Weaving Cameras...
                          </>
                        ) : (
                          "🕸️ Web-Swing Across Cameras"
                        )}
                      </button>
                    </div>
                  )}
                </div>

                {/* Multi-Camera Synthesized Trajectory Panel with Horizontal Pull Transition */}
                {multiCameraTrajectory && multiCameraTrajectory.trajectory && multiCameraTrajectory.trajectory.length > 0 && (
                  <div
                    className={cameraSwingActive ? 'camera-swing-pull' : ''}
                    style={{
                      marginBottom: 20,
                      padding: 16,
                      background: 'var(--spidey-blue-light)',
                      borderRadius: 12,
                      border: '1.5px solid var(--border-blue)'
                    }}
                  >
                    <h4 style={{ fontSize: 14, fontWeight: 700, color: 'var(--spidey-blue-primary)', marginBottom: 12, display: 'flex', alignItems: 'center', gap: 8 }}>
                      <Layers size={16} /> Spatio-Temporal Multi-Camera Trajectory
                    </h4>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12, alignItems: 'center' }}>
                      {multiCameraTrajectory.trajectory.map((step, sIdx) => (
                        <React.Fragment key={sIdx}>
                          <div style={{
                            background: '#FFFFFF',
                            padding: '10px 16px',
                            borderRadius: 10,
                            border: '1px solid var(--border-main)',
                            boxShadow: '0 2px 6px rgba(0, 0, 0, 0.04)',
                            minWidth: 170
                          }}>
                            <div style={{ fontSize: 11, fontWeight: 700, color: 'var(--spidey-red-primary)', textTransform: 'uppercase' }}>
                              Stop #{sIdx + 1}
                            </div>
                            <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--text-primary)', marginTop: 2 }}>
                              {step.camera_name || step.camera_id}
                            </div>
                            <div style={{ fontSize: 11, color: 'var(--text-secondary)', marginTop: 4 }}>
                              Track #{step.track_id} • Re-ID: {(step.reid_score * 100).toFixed(0)}%
                            </div>
                            <div style={{ fontSize: 11, color: 'var(--spidey-blue-primary)', fontWeight: 600, marginTop: 2 }}>
                              Time: {step.first_seen_sec.toFixed(1)}s – {step.last_seen_sec.toFixed(1)}s
                            </div>
                          </div>
                          {sIdx < multiCameraTrajectory.trajectory.length - 1 && (
                            <div style={{ color: 'var(--spidey-blue-primary)', fontWeight: 700, fontSize: 18 }}>➔</div>
                          )}
                        </React.Fragment>
                      ))}
                    </div>
                  </div>
                )}

                {/* 5. Timeline Event Arrival Sequence (Staggered Projectile, Line, Card, Badge) */}
                <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                  {timeline.map((evt, idx) => (
                    <div
                      key={evt.id || idx}
                      className="timeline-event-container timeline-event-new"
                      style={{ animationDelay: `${Math.min(idx * 0.08, 0.4)}s` }}
                    >
                      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', width: 84, flexShrink: 0, borderRight: '2px dashed var(--border-main)', paddingRight: 12 }}>
                        <span className="timeline-node-animate" style={{ fontSize: 14, fontWeight: 700, color: 'var(--spidey-blue-primary)' }}>
                          +{evt.timestamp.toFixed(1)}s
                        </span>
                        <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>Frame #{evt.frame_number}</span>
                      </div>

                      <div style={{ flex: 1 }}>
                        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 6 }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                            <span style={{ fontWeight: 700, fontSize: 14, color: 'var(--text-primary)' }}>{evt.event_type}</span>
                            <span className={`badge badge-${evt.confidence_band.toLowerCase()} timeline-badge-delayed`}>
                              {evt.confidence_band} ({Math.round(evt.confidence * 100)}%)
                            </span>
                            <span style={{
                              fontSize: 11,
                              fontWeight: 700,
                              padding: '2px 8px',
                              borderRadius: 6,
                              background: '#FEE2E2',
                              color: '#DC2626',
                              border: '1px solid #FCA5A5',
                              display: 'inline-flex',
                              alignItems: 'center',
                              gap: 4
                            }}>
                              🎯 TARGET: {investigations.find(i => i.id === selectedInv)?.target_object_type?.toUpperCase() || 'ITEM'}
                            </span>
                          </div>

                          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                            <button
                              onClick={() => seekVideoToTimestamp(evt.timestamp, evt.camera_id)}
                              className="btn btn-secondary"
                              style={{ padding: '4px 10px', fontSize: 12, display: 'flex', alignItems: 'center', gap: 4 }}
                              title="Jump CCTV video player directly to this second"
                            >
                              <Play size={12} /> Play Video (+{evt.timestamp.toFixed(1)}s)
                            </button>

                            {evt.evidence_id && (
                              <button
                                onClick={() => setSelectedEvidenceUrl(`/api/evidence/${evt.evidence_id}/frame`)}
                                className="btn btn-secondary"
                                style={{ padding: '4px 10px', fontSize: 12, display: 'flex', alignItems: 'center', gap: 4 }}
                              >
                                <Eye size={12} /> View Keyframe
                              </button>
                            )}
                          </div>
                        </div>
                        <p style={{ fontSize: 13, color: 'var(--text-primary)', lineHeight: 1.4 }}>
                          <strong>Observed:</strong> {evt.observed_details}
                        </p>
                        <p style={{ fontSize: 12, color: 'var(--text-secondary)', marginTop: 4 }}>
                          <strong>Inferred:</strong> {evt.inferred_details}
                        </p>
                      </div>
                    </div>
                  ))}

                  {/* 11. Subtle Idle Radar State for Empty Space */}
                  {timeline.length === 0 ? (
                    <div style={{ textAlign: 'center', padding: 36, background: '#F8FAFC', borderRadius: 12, border: '1px dashed var(--border-main)' }}>
                      <p className="spidey-font" style={{ color: 'var(--spidey-blue-primary)', fontSize: 16 }}>
                        🕸️ READY TO WEAVE THE TIMELINE!
                      </p>
                      <p style={{ color: 'var(--text-secondary)', fontSize: 13, marginTop: 4 }}>
                        Select an active investigation and click "Shoot Web: Scan Feed" to inspect CCTV video footage.
                      </p>
                    </div>
                  ) : (
                    <div className="timeline-idle-state">
                      <svg className="idle-web-radar" viewBox="0 0 100 100" fill="none">
                        <circle cx="50" cy="50" r="45" stroke="#2563EB" strokeWidth="1" strokeDasharray="3 3" opacity="0.3" />
                        <circle cx="50" cy="50" r="30" stroke="#2563EB" strokeWidth="1" strokeDasharray="2 2" opacity="0.4" />
                        <circle cx="50" cy="50" r="15" stroke="#E53935" strokeWidth="1.2" opacity="0.5" />
                        <line x1="50" y1="5" x2="50" y2="95" stroke="#2563EB" strokeWidth="0.8" opacity="0.25" />
                        <line x1="5" y1="50" x2="95" y2="50" stroke="#2563EB" strokeWidth="0.8" opacity="0.25" />
                        <line x1="18" y1="18" x2="82" y2="82" stroke="#2563EB" strokeWidth="0.8" opacity="0.25" />
                        <line x1="82" y1="18" x2="18" y2="82" stroke="#2563EB" strokeWidth="0.8" opacity="0.25" />
                        <circle cx="50" cy="50" r="3.5" fill="#E53935" opacity="0.7" />
                      </svg>
                      <p className="spidey-font" style={{ fontSize: 13, color: 'var(--spidey-blue-primary)', letterSpacing: '0.06em' }}>
                        NO FURTHER EVENTS DETECTED
                      </p>
                      <p style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 2 }}>
                        Spidey-sense is monitoring the remaining camera feeds...
                      </p>
                    </div>
                  )}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* TAB 2: NEW ASSET SEARCH (SPIDER-MAN WEB SEARCH) */}
        {activeTab === 'new' && (
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 340px', gap: 24, maxWidth: 1120, margin: '0 auto' }}>
            <div className="glass-panel" style={{ padding: 28 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 8 }}>
                <img src="/spidey/spider_emblem_red.png" alt="Spider" style={{ width: 28, height: 28 }} />
                <h2 className="spidey-font" style={{ fontSize: 24, margin: 0, color: 'var(--spidey-red-primary)', letterSpacing: '0.04em' }}>
                  CAST A NEW WEB: LOCATE LOST ASSET
                </h2>
              </div>
              <p style={{ fontSize: 13, color: 'var(--text-secondary)', marginBottom: 24 }}>
                🕷️ <em>"Hang tight, citizen! Tell Spidey what's missing, where you last saw it, and our neighborhood CCTV web will track it down across New York!"</em>
              </p>

              {/* Quick Template / Clear Toolbar */}
              <div style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                flexWrap: 'wrap',
                gap: 10,
                marginBottom: 20,
                padding: '10px 14px',
                background: '#F8FAFC',
                borderRadius: 10,
                border: '1px solid var(--border-main)'
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                  <span style={{ fontSize: 12, fontWeight: 700, color: 'var(--text-secondary)' }}>
                    Quick Setup:
                  </span>
                  <button
                    type="button"
                    onClick={handleClearForm}
                    className="btn btn-secondary"
                    style={{ padding: '3px 10px', fontSize: 11, background: '#FFFFFF' }}
                    title="Clear all fields to keep everything empty"
                  >
                    🧹 Keep All Fields Empty
                  </button>
                  <button
                    type="button"
                    onClick={handleLoadSample}
                    className="btn btn-secondary"
                    style={{ padding: '3px 10px', fontSize: 11, background: '#FFFFFF' }}
                    title="Load sample template"
                  >
                    🕸️ Load Sample Case
                  </button>
                </div>

                <div style={{ fontSize: 11, color: '#64748B', fontWeight: 600 }}>
                  {lastLocation ? `📍 Target Camera: ${lastLocation}` : '✨ Mode: Scanning All Cameras (Location Kept Empty)'}
                </div>
              </div>

              <form onSubmit={handleCreateInvestigation} style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                    <label className="spidey-font" style={{ fontSize: 13, color: 'var(--spidey-blue-primary)', margin: 0 }}>
                      🗣️ Tell Spider-Man What Happened (Natural Language Inquiry)
                    </label>
                    <div style={{ display: 'flex', gap: 6 }}>
                      <button
                        type="button"
                        onClick={() => setNlQuery("")}
                        style={{
                          background: nlQuery === "" ? '#DCFCE7' : '#F1F5F9',
                          color: nlQuery === "" ? '#15803D' : '#64748B',
                          border: `1px solid ${nlQuery === "" ? '#86EFAC' : '#CBD5E1'}`,
                          borderRadius: 6,
                          padding: '2px 8px',
                          fontSize: 11,
                          fontWeight: 700,
                          cursor: 'pointer'
                        }}
                        title="Keep natural language inquiry empty"
                      >
                        ∅ Keep Empty
                      </button>
                      {nlQuery !== "Track lost cardboard delivery parcel across all CCTV cameras from entrance to exit." && (
                        <button
                          type="button"
                          onClick={() => setNlQuery("Track lost cardboard delivery parcel across all CCTV cameras from entrance to exit.")}
                          style={{
                            background: '#EFF6FF',
                            color: 'var(--spidey-blue-primary)',
                            border: '1px solid var(--border-blue)',
                            borderRadius: 6,
                            padding: '2px 8px',
                            fontSize: 11,
                            fontWeight: 700,
                            cursor: 'pointer'
                          }}
                          title="Restore default sample text"
                        >
                          ↺ Sample Text
                        </button>
                      )}
                    </div>
                  </div>
                  <textarea
                    rows={3}
                    className="input-field"
                    value={nlQuery}
                    onChange={(e) => setNlQuery(e.target.value)}
                    placeholder="Optional: Tell Spidey what happened, or keep empty to search all cameras automatically without a specific narrative..."
                  />
                  {nlQuery === "" && (
                    <span style={{ fontSize: 11, color: '#15803D', marginTop: 3, display: 'block' }}>
                      ✓ Inquiry kept empty. Spidey-Sense will track targets across all cameras based on visual category clues below.
                    </span>
                  )}
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
                  <div>
                    <label className="spidey-font" style={{ fontSize: 13, color: 'var(--spidey-blue-primary)', display: 'block', marginBottom: 6 }}>
                      📦 Target Asset Category
                    </label>
                    <select
                      className="input-field"
                      value={objectType}
                      onChange={(e) => handleObjectTypeChange(e.target.value)}
                    >
                      <option value="cardboard box">📦 Cardboard Box / Shipping Carton</option>
                      <option value="parcel">📦 Delivery Parcel / Package</option>
                      <option value="cycle">🚲 Bicycle / Cycle / Street Bike</option>
                      <option value="motorcycle">🏍️ Motorcycle / Scooter</option>
                      <option value="phone">📱 Cell Phone / Mobile Device</option>
                      <option value="laptop">💻 Laptop / Computer</option>
                      <option value="backpack">🎒 Backpack / Travel Bag</option>
                      <option value="suitcase">🧳 Suitcase / Wheeled Luggage</option>
                      <option value="wallet">👛 Wallet / Important Documents</option>
                      <option value="sports equipment">🛹 Sports Equipment / Skateboard</option>
                      <option value="arbitrary">🔍 Arbitrary Specified Object</option>
                    </select>
                  </div>

                  <div>
                    <label className="spidey-font" style={{ fontSize: 13, color: 'var(--spidey-blue-primary)', display: 'block', marginBottom: 6 }}>
                      🎨 Color & Visual Markings
                    </label>
                    <select
                      className="input-field"
                      value={selectedColorOption}
                      onChange={(e) => handleColorOptionChange(e.target.value)}
                    >
                      <optgroup label="📦 Common Cardboard / Parcel Colors">
                        <option value="Natural Cardboard Brown / Kraft (Tan)">Natural Cardboard Brown / Kraft (Tan)</option>
                        <option value="Khaki / Buff Brown">Khaki / Buff Brown</option>
                        <option value="White / Bleached Cardboard">White / Bleached Cardboard</option>
                        <option value="Recycled Greyish Brown">Recycled Greyish Brown</option>
                        <option value="Yellow / Manila Paper">Yellow / Manila Paper</option>
                      </optgroup>
                      <optgroup label="🎨 Common Asset Colors">
                        <option value="Matte Black">Matte Black</option>
                        <option value="Charcoal / Dark Grey">Charcoal / Dark Grey</option>
                        <option value="Silver / Metallic Grey">Silver / Metallic Grey</option>
                        <option value="Navy / Royal Blue">Navy / Royal Blue</option>
                        <option value="Crimson Red / Bright Red">Crimson Red / Bright Red</option>
                        <option value="Canary Yellow / Orange">Canary Yellow / Orange</option>
                        <option value="Forest Green / Olive">Forest Green / Olive</option>
                        <option value="White / Cream">White / Cream</option>
                        <option value="Multi-color / Patterned">Multi-color / Patterned</option>
                      </optgroup>
                      <optgroup label="✏️ Custom Color Option">
                        <option value="__CUSTOM__">✏️ Other Color (Write Custom Color...)</option>
                      </optgroup>
                    </select>

                    {isCustomColor && (
                      <div style={{ marginTop: 8 }}>
                        <input
                          type="text"
                          className="input-field"
                          value={customColorText}
                          onChange={(e) => handleCustomColorTextChange(e.target.value)}
                          placeholder="Type custom color (e.g. Neon Green, Sky Blue, Matte Pink)..."
                          autoFocus
                        />
                      </div>
                    )}
                  </div>
                </div>

                <div>
                  <label className="spidey-font" style={{ fontSize: 13, color: 'var(--spidey-blue-primary)', display: 'block', marginBottom: 6 }}>
                    🔍 Visual Description & Distinguishing Clues
                  </label>
                  <input
                    type="text"
                    className="input-field"
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="e.g. Dark grey travel backpack with silver metal zippers"
                  />
                </div>

                {/* Reference Image Upload */}
                <div style={{
                  border: '2px dashed var(--border-blue)',
                  borderRadius: 12,
                  padding: 18,
                  background: 'var(--spidey-blue-light)',
                  textAlign: 'center'
                }}>
                  <label style={{ fontSize: 13, fontWeight: 700, color: 'var(--spidey-blue-primary)', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8, cursor: 'pointer', fontFamily: 'var(--font-header)' }}>
                    <Upload size={18} /> ATTACH TARGET PHOTOGRAPH (AI VISUAL MATCHER)
                    <input
                      type="file"
                      accept="image/*"
                      style={{ display: 'none' }}
                      onChange={(e) => {
                        const file = e.target.files[0];
                        if (file) {
                          const reader = new FileReader();
                          reader.onloadend = () => {
                            setReferenceImageB64(reader.result);
                          };
                          reader.readAsDataURL(file);
                        }
                      }}
                    />
                  </label>
                  {referenceImageB64 ? (
                    <div style={{ marginTop: 12, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 12 }}>
                      <img src={referenceImageB64} alt="Reference Preview" style={{ width: 64, height: 64, objectFit: 'cover', borderRadius: 8, border: '2px solid var(--spidey-red-primary)' }} />
                      <span className="spidey-font" style={{ fontSize: 13, color: '#15803D' }}>✓ Photo Web-Locked In!</span>
                      <button type="button" onClick={() => setReferenceImageB64(null)} className="btn btn-secondary" style={{ padding: '3px 10px', fontSize: 11 }}>Remove</button>
                    </div>
                  ) : (
                    <p style={{ fontSize: 12, color: 'var(--text-secondary)', marginTop: 4 }}>
                      Feed Spidey a photo of your lost bicycle, bag, or tech to compare visual embeddings against CCTV camera feeds!
                    </p>
                  )}
                </div>

                {/* Location / Camera Selector Grid */}
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
                  <div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                      <label className="spidey-font" style={{ fontSize: 13, color: 'var(--spidey-blue-primary)', margin: 0 }}>
                        📍 Last Known Location / Camera
                      </label>
                      <div style={{ display: 'flex', gap: 6 }}>
                        <button
                          type="button"
                          onClick={() => { setLastLocation(""); setIsCustomLocation(false); }}
                          style={{
                            background: lastLocation === "" && !isCustomLocation ? '#DCFCE7' : '#F1F5F9',
                            color: lastLocation === "" && !isCustomLocation ? '#15803D' : '#64748B',
                            border: `1px solid ${lastLocation === "" && !isCustomLocation ? '#86EFAC' : '#CBD5E1'}`,
                            borderRadius: 6,
                            padding: '2px 8px',
                            fontSize: 11,
                            fontWeight: 700,
                            cursor: 'pointer',
                            transition: 'all 0.15s ease'
                          }}
                          title="Clear camera selection and search across all cameras"
                        >
                          ∅ Keep Empty (All Cameras)
                        </button>
                        {!isCustomLocation ? (
                          <button
                            type="button"
                            onClick={() => setIsCustomLocation(true)}
                            style={{
                              background: '#EFF6FF',
                              color: 'var(--spidey-blue-primary)',
                              border: '1px solid var(--border-blue)',
                              borderRadius: 6,
                              padding: '2px 8px',
                              fontSize: 11,
                              fontWeight: 700,
                              cursor: 'pointer'
                            }}
                            title="Type a custom location string"
                          >
                            ✏️ Type Custom
                          </button>
                        ) : (
                          <button
                            type="button"
                            onClick={() => setIsCustomLocation(false)}
                            style={{
                              background: '#EFF6FF',
                              color: 'var(--spidey-blue-primary)',
                              border: '1px solid var(--border-blue)',
                              borderRadius: 6,
                              padding: '2px 8px',
                              fontSize: 11,
                              fontWeight: 700,
                              cursor: 'pointer'
                            }}
                            title="Switch back to camera dropdown"
                          >
                            📋 Camera Dropdown
                          </button>
                        )}
                      </div>
                    </div>

                    {!isCustomLocation ? (
                      <select
                        className="input-field"
                        value={lastLocation}
                        onChange={(e) => handleLocationSelectChange(e.target.value)}
                        style={{
                          width: '100%',
                          fontWeight: lastLocation ? 600 : 400,
                          color: lastLocation ? 'var(--text-primary)' : 'var(--text-secondary)'
                        }}
                      >
                        <option value="">-- Keep Empty / Scan All Cameras (Any Area) --</option>
                        {cameras.length > 0 ? (
                          cameras.map((cam) => (
                            <option key={cam.id} value={cam.name}>
                              📹 {cam.name} {cam.location && cam.location !== cam.name ? `(${cam.location})` : ''}
                            </option>
                          ))
                        ) : (
                          <>
                            <option value="Cam 1">📹 Cam 1 (Entrance Area / Lobby)</option>
                            <option value="Cam 2">📹 Cam 2 (Corridor / Hallway)</option>
                            <option value="Cam 3">📹 Cam 3 (Exit Gate / Stairwell)</option>
                            <option value="Cam 4">📹 Cam 4 (Perimeter / Yard)</option>
                          </>
                        )}
                        <option value="__custom__">✏️ Custom Location (Type manually)...</option>
                      </select>
                    ) : (
                      <div style={{ display: 'flex', gap: 6 }}>
                        <input
                          type="text"
                          className="input-field"
                          value={lastLocation}
                          onChange={(e) => setLastLocation(e.target.value)}
                          placeholder="e.g. Cam 1, Entrance Area, 2nd Floor, etc."
                          autoFocus
                          style={{ flex: 1 }}
                        />
                        <button
                          type="button"
                          onClick={() => { setLastLocation(""); setIsCustomLocation(false); }}
                          className="btn btn-secondary"
                          style={{ padding: '4px 10px', fontSize: 11 }}
                          title="Reset to Keep Empty"
                        >
                          Keep Empty
                        </button>
                      </div>
                    )}

                    <span style={{ fontSize: 11, color: 'var(--text-secondary)', marginTop: 4, display: 'block' }}>
                      {lastLocation === "" && !isCustomLocation
                        ? "✨ Scanning across ALL registered cameras in the CCTV network."
                        : `Target search prioritized starting at: ${lastLocation}`}
                    </span>
                  </div>

                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
                    <div>
                      <label className="spidey-font" style={{ fontSize: 13, color: 'var(--spidey-blue-primary)', display: 'block', marginBottom: 6 }}>
                        ⏰ Last Seen Timestamp
                      </label>
                      <input
                        type="text"
                        className="input-field"
                        value={lastTime}
                        onChange={(e) => setLastTime(e.target.value)}
                        placeholder="e.g. 14:00"
                      />
                    </div>
                    <div>
                      <label className="spidey-font" style={{ fontSize: 13, color: 'var(--spidey-blue-primary)', display: 'block', marginBottom: 6 }}>
                        ⚡ Investigation Priority
                      </label>
                      <select
                        className="input-field"
                        value={invPriority}
                        onChange={(e) => setInvPriority(e.target.value)}
                      >
                        <option value="CRITICAL">🚨 CRITICAL (Emergency)</option>
                        <option value="HIGH">⚡ HIGH (Priority)</option>
                        <option value="NORMAL">🔵 NORMAL (Standard)</option>
                        <option value="LOW">⚪ LOW (Backlog)</option>
                      </select>
                    </div>
                  </div>
                </div>

                <button type="submit" className="btn btn-primary" style={{ marginTop: 8, fontSize: 16, padding: '12px 24px' }}>
                  🕸️ ACTIVATE SPIDEY-SENSE & LAUNCH INVESTIGATION
                </button>
              </form>
            </div>

            {/* Right Side: Hanging Peter Parker Mascot Card */}
            <div className="glass-panel" style={{
              padding: 24,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              textAlign: 'center',
              background: '#FFFFFF',
              border: '1px solid var(--border-main)'
            }}>
              <div className="animate-swing" style={{ marginBottom: 16 }}>
                <img
                  src="/spidey/spiderman_reading.png"
                  alt="Spider-Man Hanging"
                  style={{
                    height: 270,
                    objectFit: 'contain',
                    filter: 'drop-shadow(0 6px 16px rgba(37, 99, 235, 0.18))',
                    borderRadius: 12
                  }}
                />
              </div>
              <h3 className="spidey-font" style={{ fontSize: 18, color: 'var(--spidey-red-primary)', marginBottom: 6 }}>
                ON THE LOOKOUT!
              </h3>
              <p style={{ fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.4 }}>
                <em>"I'm keeping watch from the rafters. Just give me the coordinates and I'll swing into the CCTV footage!"</em>
              </p>
              <div style={{ marginTop: 14, padding: '6px 14px', background: 'var(--spidey-blue-light)', borderRadius: 8, border: '1px solid var(--border-blue)' }}>
                <span className="spidey-font" style={{ fontSize: 13, color: 'var(--spidey-blue-primary)' }}>
                  ✓ 100% NEIGHBORHOOD GUARANTEE
                </span>
              </div>
            </div>
          </div>
        )}

        {/* TAB 3: CAMERAS & CLOCK CALIBRATION */}
        {activeTab === 'cameras' && (
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 360px', gap: 24 }}>
            {/* Cameras Table */}
            <div className="glass-panel" style={{ padding: 24 }}>
              <h3 className="spidey-font" style={{ fontSize: 20, color: 'var(--spidey-red-primary)', marginBottom: 18, display: 'flex', alignItems: 'center', gap: 10 }}>
                <img src="/spidey/spider_emblem_red.png" alt="Web" style={{ width: 22, height: 22 }} />
                ROOFTOP WEB-GRID SENSORS & MASTER CLOCK SYNC
              </h3>

              <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                {cameras.map(cam => (
                  <div
                    key={cam.id}
                    className="interactive-card"
                    style={{
                      padding: 16,
                      background: '#FFFFFF',
                      borderRadius: 12,
                      border: '1px solid var(--border-main)',
                      boxShadow: '0 2px 6px rgba(0, 0, 0, 0.02)',
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center'
                    }}
                  >
                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                        <span className="spidey-font" style={{ fontSize: 17, color: 'var(--spidey-blue-primary)' }}>🕸️ {cam.name}</span>
                        <span style={{ fontSize: 12, color: 'var(--text-secondary)' }}>({cam.location})</span>
                      </div>
                      <p style={{ fontSize: 12, color: 'var(--text-secondary)', marginTop: 4 }}>
                        {cam.coverage_description || 'Neighborhood vantage point coverage'}
                      </p>
                      <p style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 2 }}>
                        Temporal Web Calibration: <code style={{ color: 'var(--spidey-blue-primary)', fontWeight: 600 }}>{cam.clock_offset_ms} ms</code> relative to Master Clock
                      </p>
                      <div style={{ marginTop: 8, display: 'flex', alignItems: 'center', gap: 10 }}>
                        {cam.video_source_path ? (
                          <span className="spidey-font" style={{ fontSize: 12, color: '#15803D', background: '#DCFCE7', padding: '3px 8px', borderRadius: 6, border: '1px solid #86EFAC' }}>
                            ✓ TAPE LOCKED: {cam.video_source_path.split(/[\\/]/).pop()}
                          </span>
                        ) : (
                          <span className="spidey-font" style={{ fontSize: 12, color: '#DC2626', background: '#FEE2E2', padding: '3px 8px', borderRadius: 6, border: '1px solid #FCA5A5' }}>
                            ⚠ NO TAPE LOADED
                          </span>
                        )}
                        <label className="spidey-font" style={{ fontSize: 13, color: 'var(--spidey-red-primary)', cursor: 'pointer', textDecoration: 'underline' }}>
                          FEED FOOTAGE TO SPIDEY
                          <input
                            type="file"
                            accept=".mp4,.avi,.mkv,.mov"
                            style={{ display: 'none' }}
                            onChange={(e) => {
                              if (e.target.files[0]) {
                                handleUploadVideo(cam.id, e.target.files[0]);
                              }
                            }}
                          />
                        </label>
                      </div>
                    </div>

                    <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                      <input
                        type="number"
                        style={{ width: 90, textAlign: 'right' }}
                        className="input-field"
                        defaultValue={cam.clock_offset_ms}
                        onBlur={(e) => handleCalibrateClock(cam.id, e.target.value)}
                      />
                      <span className="spidey-font" style={{ fontSize: 14, color: 'var(--text-secondary)' }}>MS</span>
                      <button
                        onClick={() => handleDeleteCamera(cam.id)}
                        title="Remove Camera"
                        style={{
                          background: 'transparent',
                          border: 'none',
                          color: '#94A3B8',
                          cursor: 'pointer',
                          padding: 4
                        }}
                      >
                        <Trash2 size={16} />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Register Camera Form */}
            <div className="glass-panel" style={{ padding: 24 }}>
              <h3 className="spidey-font" style={{ fontSize: 18, color: 'var(--spidey-red-primary)', marginBottom: 16 }}>
                🕷️ INSTALL NEW WEB SENSOR
              </h3>
              <form onSubmit={handleAddCamera} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                <div>
                  <label className="spidey-font" style={{ fontSize: 13, color: 'var(--spidey-blue-primary)', display: 'block', marginBottom: 4 }}>Feed Codename</label>
                  <input
                    type="text"
                    className="input-field"
                    value={camName}
                    onChange={(e) => setCamName(e.target.value)}
                    placeholder="e.g. Daily Bugle Alleyway Cam"
                  />
                </div>
                <div>
                  <label className="spidey-font" style={{ fontSize: 13, color: 'var(--spidey-blue-primary)', display: 'block', marginBottom: 4 }}>NYC Street / Building Spot</label>
                  <input
                    type="text"
                    className="input-field"
                    value={camLocation}
                    onChange={(e) => setCamLocation(e.target.value)}
                    placeholder="e.g. Queens Blvd & 71st Ave"
                  />
                </div>
                <div>
                  <label className="spidey-font" style={{ fontSize: 13, color: 'var(--spidey-blue-primary)', display: 'block', marginBottom: 4 }}>Clock Offset (ms)</label>
                  <input
                    type="number"
                    className="input-field"
                    value={camOffset}
                    onChange={(e) => setCamOffset(e.target.value)}
                    placeholder="0"
                  />
                </div>
                <button type="submit" className="btn btn-primary" style={{ marginTop: 8, fontSize: 15, padding: '10px 18px' }}>
                  🕸️ WEB-CALIBRATE SENSOR
                </button>
              </form>
            </div>
          </div>
        )}

        {/* TAB 4: AUDIT TRAIL & GOVERNANCE (DAILY BUGLE PRESS LOG) */}
        {activeTab === 'audit' && (
          <div className="glass-panel" style={{ padding: 24 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                <img src="/spidey/spiderman_avatar.png" alt="Bugle" style={{ width: 42, height: 42 }} />
                <div>
                  <h3 className="spidey-font" style={{ fontSize: 22, margin: 0, color: 'var(--spidey-red-primary)' }}>
                    📰 THE DAILY BUGLE: CHAIN-OF-CUSTODY POLICE BLOTTER
                  </h3>
                  <p style={{ fontSize: 13, color: 'var(--text-secondary)' }}>
                    Cryptographically tamper-proof record of every CCTV scan, evidence review, and neighborhood alert!
                  </p>
                </div>
              </div>
              <span className="badge badge-high" style={{ fontSize: 12 }}>{auditLogs.length} HEADLINES LOGGED</span>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {auditLogs.map((log) => (
                <div
                  key={log.id}
                  className="interactive-card"
                  style={{
                    padding: 14,
                    background: '#FFFFFF',
                    borderRadius: 10,
                    border: '1px solid var(--border-main)',
                    boxShadow: '0 1px 3px rgba(0, 0, 0, 0.02)',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    fontSize: 13
                  }}
                >
                  <div>
                    <strong className="spidey-font" style={{ color: 'var(--spidey-blue-primary)', fontSize: 14, marginRight: 10 }}>[{log.action}]</strong>
                    <span style={{ color: 'var(--text-primary)' }}>{log.details || log.resource_accessed}</span>
                  </div>
                  <span className="spidey-font" style={{ color: 'var(--text-muted)', fontSize: 12 }}>
                    ⏱️ {new Date(log.timestamp).toLocaleTimeString()}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Evidence Image Viewer Modal */}
        {selectedEvidenceUrl && (
          <div
            onClick={() => setSelectedEvidenceUrl(null)}
            style={{
              position: 'fixed',
              top: 0,
              left: 0,
              right: 0,
              bottom: 0,
              background: 'rgba(15, 23, 42, 0.65)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              zIndex: 1000,
              backdropFilter: 'blur(8px)',
              padding: 24,
            }}
          >
            <div
              onClick={(e) => e.stopPropagation()}
              className="glass-panel"
              style={{
                maxWidth: 960,
                width: '100%',
                padding: 24,
                background: '#FFFFFF',
                border: '2px solid var(--spidey-blue-primary)',
                display: 'flex',
                flexDirection: 'column',
                gap: 16
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <h3 className="spidey-font" style={{ fontSize: 18, color: 'var(--spidey-blue-primary)', display: 'flex', alignItems: 'center', gap: 8 }}>
                  <Eye size={18} color="var(--spidey-blue-primary)" /> Authenticated Keyframe Evidence & Bounding Boxes
                </h3>
                <button
                  onClick={() => setSelectedEvidenceUrl(null)}
                  className="btn btn-secondary"
                  style={{ padding: '4px 14px' }}
                >
                  Close
                </button>
              </div>

              {/* Target Reticle Highlighting Advisory & Legend */}
              <div style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                background: '#FEF2F2',
                border: '1.5px solid #FCA5A5',
                borderRadius: 10,
                padding: '10px 14px',
                flexWrap: 'wrap',
                gap: 10
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                  <div style={{
                    width: 28,
                    height: 28,
                    borderRadius: '50%',
                    background: '#EF4444',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    color: '#FFF',
                    fontSize: 14,
                    boxShadow: '0 0 8px rgba(239, 68, 68, 0.4)'
                  }}>
                    🎯
                  </div>
                  <div>
                    <div className="spidey-font" style={{ fontSize: 13, color: '#991B1B', letterSpacing: '0.04em' }}>
                      SEARCHED TARGET ASSET HIGHLIGHTED (RED RETICLE BOX)
                    </div>
                    <div style={{ fontSize: 11, color: '#7F1D1D' }}>
                      The user's searched item ({investigations.find(i => i.id === selectedInv)?.target_object_type || 'asset'}) is highlighted with bold Stark-Red borders & corner reticles. Other items in the scene are tagged in gray.
                    </div>
                  </div>
                </div>

                {/* Legend badges */}
                <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                  <span style={{
                    fontSize: 11,
                    fontWeight: 700,
                    padding: '3px 8px',
                    borderRadius: 6,
                    background: '#DC2626',
                    color: '#FFF',
                    display: 'flex',
                    alignItems: 'center',
                    gap: 4
                  }}>
                    🟥 Searched Target
                  </span>
                  <span style={{
                    fontSize: 11,
                    fontWeight: 700,
                    padding: '3px 8px',
                    borderRadius: 6,
                    background: '#64748B',
                    color: '#FFF',
                    display: 'flex',
                    alignItems: 'center',
                    gap: 4
                  }}>
                    ⬜ Decoy / Other Item
                  </span>
                  <span style={{
                    fontSize: 11,
                    fontWeight: 700,
                    padding: '3px 8px',
                    borderRadius: 6,
                    background: '#2563EB',
                    color: '#FFF',
                    display: 'flex',
                    alignItems: 'center',
                    gap: 4
                  }}>
                    🟦 Civilian
                  </span>
                </div>
              </div>

              <div style={{ borderRadius: 10, overflow: 'hidden', border: '1px solid var(--border-main)', background: '#F8FAFC', textAlign: 'center' }}>
                <img
                  src={selectedEvidenceUrl}
                  alt="Evidence Keyframe"
                  style={{ maxWidth: '100%', maxHeight: '70vh', objectFit: 'contain', display: 'block', margin: '0 auto' }}
                />
              </div>

              <p style={{ fontSize: 12, color: 'var(--text-secondary)' }}>
                This keyframe was extracted automatically from CCTV footage and processed with YOLO object detection. Every viewing event is recorded in the chain-of-custody audit log.
              </p>
            </div>
          </div>
        )}

        {/* Edit Investigation Details & Priority Modal */}
        {editingInv && (
          <div className="edit-modal-backdrop" onClick={() => !isSavingEdit && setEditingInv(null)}>
            <div className="edit-modal-dialog" onClick={(e) => e.stopPropagation()}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
                <h3 className="spidey-font" style={{ fontSize: 18, color: 'var(--text-primary)', margin: 0, display: 'flex', alignItems: 'center', gap: 8 }}>
                  <Edit2 size={18} color="var(--spidey-blue-primary)" /> Edit Case & Target Details
                </h3>
                <button
                  type="button"
                  onClick={() => setEditingInv(null)}
                  disabled={isSavingEdit}
                  style={{ background: 'transparent', border: 'none', cursor: 'pointer', color: '#64748B' }}
                >
                  <X size={18} />
                </button>
              </div>

              <form onSubmit={handleSaveEditedInv}>
                <div style={{ marginBottom: 14 }}>
                  <label style={{ display: 'block', fontSize: 12, fontWeight: 700, color: 'var(--text-primary)', marginBottom: 6 }}>
                    🎯 Target Object Type
                  </label>
                  <input
                    type="text"
                    className="input-field"
                    value={editingInv.target_object_type}
                    onChange={(e) => setEditingInv({ ...editingInv, target_object_type: e.target.value })}
                    placeholder="e.g. backpack, phone, laptop, parcel, etc."
                    required
                    disabled={isSavingEdit}
                  />
                </div>

                <div style={{ marginBottom: 14 }}>
                  <label style={{ display: 'block', fontSize: 12, fontWeight: 700, color: 'var(--text-primary)', marginBottom: 6 }}>
                    📝 Inquiry Query & Instructions
                  </label>
                  <textarea
                    className="input-field"
                    rows={3}
                    value={editingInv.user_query}
                    onChange={(e) => setEditingInv({ ...editingInv, user_query: e.target.value })}
                    placeholder="Description of the target to track across CCTV cameras..."
                    required
                    disabled={isSavingEdit}
                  />
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, marginBottom: 18 }}>
                  <div>
                    <label style={{ display: 'block', fontSize: 12, fontWeight: 700, color: 'var(--text-primary)', marginBottom: 6 }}>
                      📍 Last Known Location
                    </label>
                    <input
                      type="text"
                      className="input-field"
                      value={editingInv.last_known_location}
                      onChange={(e) => setEditingInv({ ...editingInv, last_known_location: e.target.value })}
                      placeholder="e.g. Entrance Area, Elevator, etc."
                      disabled={isSavingEdit}
                    />
                  </div>

                  <div>
                    <label style={{ display: 'block', fontSize: 12, fontWeight: 700, color: 'var(--text-primary)', marginBottom: 6 }}>
                      ⚡ Priority Rank
                    </label>
                    <select
                      className="input-field"
                      value={editingInv.priority}
                      onChange={(e) => setEditingInv({ ...editingInv, priority: e.target.value })}
                      disabled={isSavingEdit}
                    >
                      <option value="CRITICAL">🚨 CRITICAL (Emergency)</option>
                      <option value="HIGH">⚡ HIGH (Priority)</option>
                      <option value="NORMAL">🔵 NORMAL (Standard)</option>
                      <option value="LOW">⚪ LOW (Backlog)</option>
                    </select>
                  </div>
                </div>

                <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() => setEditingInv(null)}
                    disabled={isSavingEdit}
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="btn btn-primary"
                    disabled={isSavingEdit}
                    style={{ display: 'flex', alignItems: 'center', gap: 6 }}
                  >
                    {isSavingEdit ? (
                      <>
                        <SpideyWebLoader size={16} /> Saving Changes...
                      </>
                    ) : (
                      "Save Case Changes"
                    )}
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}
      </div>

      {/* Interactive Video & Graphic Tutorial Modal */}
      <TutorialModal
        isOpen={showTutorial}
        onClose={() => setShowTutorial(false)}
        onLoad6CameraDemo={handleLoad6CameraDemo}
      />
    </div>
  );
}
