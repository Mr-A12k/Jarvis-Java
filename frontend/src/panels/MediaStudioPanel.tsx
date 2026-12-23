import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  Image,
  Video,
  Mic,
  Layers,
  Download,
  Upload,
  Sparkles,
  Loader2,
  ChevronDown,
  ChevronUp,
  X,
  RefreshCw,
  Volume2,
  Film,
  Cpu,
  Copy,
  Check,
  AlertCircle,
  Sliders,
  Play,
  Zap,
} from "lucide-react";
import { apiHeaders } from "@/api";

/* ───────────────────────── Types ───────────────────────── */

type TabId = "photo" | "video" | "voice" | "compose";

interface MediaFile {
  filename: string;
  size: number;
  created?: string;
  createdAt?: string;
  lastModified?: string;
}

interface GpuInfo {
  cuda_available?: boolean;
  gpu_name?: string;
  allocated_mb?: number;
  reserved_mb?: number;
  total_mb?: number;
}

interface EngineStatus {
  online: boolean;
  status: string;
  loaded_model?: string | null;
  gpu?: GpuInfo;
  setupCommand?: string;
}

interface MediaStudioPanelProps {
  token: string;
}

/* ───────────────────── Helpers ───────────────────── */

const API = () => "/api/v1/media";

function mediaUrl(type: string, filename: string): string {
  return `${API()}/stream/${type}/${encodeURIComponent(filename)}`;
}

function parseFilesList(data: any): MediaFile[] {
  if (Array.isArray(data)) return data;
  if (data && Array.isArray(data.files)) return data.files;
  return [];
}

function extractFilename(res: { filename?: string; path?: string }): string {
  if (res.filename) return res.filename;
  if (res.path) {
    const clean = res.path.replace(/\\/g, "/");
    return clean.split("/").pop() || "";
  }
  return "";
}

async function fetchJson<T>(
  url: string,
  token: string,
  init?: RequestInit,
): Promise<T> {
  const res = await fetch(url, {
    ...init,
    headers: {
      ...apiHeaders(token),
      ...(init?.headers ?? {}),
    },
  });
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const b = await res.json();
      if (b.message) msg = b.message;
      else if (b.detail) msg = b.detail;
    } catch {}
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

async function uploadSampleFile(
  file: File,
  token: string,
): Promise<{ success: boolean; fileName: string; path: string }> {
  const formData = new FormData();
  formData.append("file", file);
  const res = await fetch(`${API()}/upload-sample`, {
    method: "POST",
    headers: {
      "X-Jarvis-Local": "1",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: formData,
  });
  if (!res.ok) {
    let msg = `Upload failed (${res.status})`;
    try {
      const b = await res.json();
      if (b.message) msg = b.message;
      else if (b.detail) msg = b.detail;
    } catch {}
    throw new Error(msg);
  }
  return res.json();
}

async function fetchBlob(url: string, token: string): Promise<Blob> {
  const res = await fetch(url, { headers: apiHeaders(token) });
  if (!res.ok) throw new Error(`Download failed (${res.status})`);
  return res.blob();
}

function downloadBlob(blob: Blob, filename: string) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  setTimeout(() => {
    URL.revokeObjectURL(a.href);
    a.remove();
  }, 100);
}

function formatBytes(bytes?: number): string {
  if (bytes == null || isNaN(bytes)) return "";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

/* ───────────────────── Shared Styled Components ───────────────────── */

function TabButton({
  active,
  onClick,
  icon,
  label,
}: {
  active: boolean;
  onClick: () => void;
  icon: React.ReactNode;
  label: string;
}) {
  return (
    <button
      onClick={onClick}
      className="media-tab-btn"
      style={{
        display: "flex",
        alignItems: "center",
        gap: 8,
        padding: "9px 18px",
        borderRadius: 8,
        border: active ? "1px solid rgba(6,182,212,0.6)" : "1px solid rgba(255,255,255,0.08)",
        background: active
          ? "linear-gradient(135deg, rgba(6,182,212,0.18) 0%, rgba(6,182,212,0.06) 100%)"
          : "rgba(255,255,255,0.03)",
        color: active ? "#22d3ee" : "#9ca3af",
        fontWeight: active ? 600 : 400,
        fontSize: 13,
        cursor: "pointer",
        transition: "all 0.2s ease",
        boxShadow: active ? "0 0 16px rgba(6,182,212,0.2)" : "none",
      }}
    >
      {icon}
      {label}
    </button>
  );
}

function Card({
  children,
  style,
}: {
  children: React.ReactNode;
  style?: React.CSSProperties;
}) {
  return (
    <div
      style={{
        background: "#111118",
        border: "1px solid rgba(6,182,212,0.14)",
        borderRadius: 12,
        padding: 18,
        boxShadow: "0 4px 20px rgba(0,0,0,0.35)",
        ...style,
      }}
    >
      {children}
    </div>
  );
}

function SectionTitle({
  children,
  badge,
}: {
  children: React.ReactNode;
  badge?: React.ReactNode;
}) {
  return (
    <div
      style={{
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        marginBottom: 12,
      }}
    >
      <h3
        style={{
          color: "#22d3ee",
          fontSize: 13,
          fontWeight: 600,
          margin: 0,
          textTransform: "uppercase",
          letterSpacing: "0.06em",
          display: "flex",
          alignItems: "center",
          gap: 8,
        }}
      >
        {children}
      </h3>
      {badge && <div>{badge}</div>}
    </div>
  );
}

function PrimaryButton({
  onClick,
  disabled,
  loading,
  icon,
  label,
  style,
}: {
  onClick: () => void;
  disabled?: boolean;
  loading?: boolean;
  icon?: React.ReactNode;
  label: string;
  style?: React.CSSProperties;
}) {
  return (
    <button
      onClick={onClick}
      disabled={disabled || loading}
      style={{
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        gap: 8,
        padding: "12px 24px",
        borderRadius: 10,
        border: "none",
        background: disabled
          ? "rgba(6,182,212,0.12)"
          : "linear-gradient(135deg, #0891b2 0%, #06b6d4 50%, #22d3ee 100%)",
        color: disabled ? "#4b5563" : "#09090b",
        fontWeight: 700,
        fontSize: 14,
        cursor: disabled ? "not-allowed" : "pointer",
        transition: "all 0.25s ease",
        boxShadow: disabled ? "none" : "0 0 20px rgba(6,182,212,0.3)",
        width: "100%",
        ...style,
      }}
    >
      {loading ? (
        <Loader2 size={18} style={{ animation: "spin 1s linear infinite" }} />
      ) : (
        icon
      )}
      {label}
    </button>
  );
}

function DownloadButton({
  onClick,
  loading,
  label = "Download",
  filename,
  format,
}: {
  onClick: () => void;
  loading?: boolean;
  label?: string;
  filename?: string;
  format?: string;
}) {
  return (
    <button
      onClick={onClick}
      disabled={loading}
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: 7,
        padding: "8px 16px",
        borderRadius: 8,
        border: "1px solid rgba(6,182,212,0.35)",
        background: "linear-gradient(135deg, rgba(6,182,212,0.15) 0%, rgba(6,182,212,0.05) 100%)",
        color: "#22d3ee",
        fontSize: 13,
        cursor: "pointer",
        fontWeight: 600,
        transition: "all 0.2s ease",
        boxShadow: "0 2px 8px rgba(6,182,212,0.15)",
      }}
    >
      {loading ? (
        <Loader2 size={14} style={{ animation: "spin 1s linear infinite" }} />
      ) : (
        <Download size={14} />
      )}
      <span>{label}</span>
      {format && (
        <span
          style={{
            fontSize: 10,
            textTransform: "uppercase",
            background: "rgba(6,182,212,0.25)",
            padding: "2px 5px",
            borderRadius: 4,
            marginLeft: 4,
          }}
        >
          {format}
        </span>
      )}
    </button>
  );
}

function StepCounterBadge({
  current,
  max,
  label = "Steps",
  tuningNote,
}: {
  current: number;
  max: number;
  label?: string;
  tuningNote?: string;
}) {
  return (
    <div
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: 6,
        background: "rgba(6,182,212,0.1)",
        border: "1px solid rgba(6,182,212,0.25)",
        padding: "3px 8px",
        borderRadius: 6,
        fontSize: 11,
      }}
    >
      <Sliders size={12} style={{ color: "#22d3ee" }} />
      <span style={{ color: "#9ca3af" }}>{label}:</span>
      <span style={{ color: "#22d3ee", fontWeight: 700 }}>
        {current} / {max}
      </span>
      {tuningNote && (
        <span style={{ color: "#06b6d4", opacity: 0.85, marginLeft: 2 }}>
          ({tuningNote})
        </span>
      )}
    </div>
  );
}

function SliderControl({
  label,
  value,
  min,
  max,
  onChange,
  presets,
  tuningHint,
}: {
  label: string;
  value: number;
  min: number;
  max: number;
  onChange: (v: number) => void;
  presets?: { label: string; value: number }[];
  tuningHint?: string;
}) {
  return (
    <div style={{ marginBottom: 14 }}>
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginBottom: 6,
          fontSize: 13,
        }}
      >
        <span style={{ color: "#9ca3af" }}>{label}</span>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          {tuningHint && (
            <span style={{ fontSize: 11, color: "#6b7280" }}>{tuningHint}</span>
          )}
          <span
            style={{
              color: "#22d3ee",
              fontWeight: 700,
              fontFamily: "monospace",
              background: "rgba(6,182,212,0.12)",
              padding: "2px 8px",
              borderRadius: 4,
              border: "1px solid rgba(6,182,212,0.25)",
            }}
          >
            {value}
          </span>
        </div>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
        style={{
          width: "100%",
          accentColor: "#06b6d4",
          background: "rgba(6,182,212,0.1)",
          height: 5,
          borderRadius: 3,
          cursor: "pointer",
        }}
      />
      {presets && presets.length > 0 && (
        <div style={{ display: "flex", gap: 6, marginTop: 6 }}>
          {presets.map((p) => (
            <button
              key={p.label}
              type="button"
              onClick={() => onChange(p.value)}
              style={{
                background:
                  value === p.value
                    ? "rgba(6,182,212,0.2)"
                    : "rgba(255,255,255,0.03)",
                border:
                  value === p.value
                    ? "1px solid #06b6d4"
                    : "1px solid rgba(255,255,255,0.06)",
                color: value === p.value ? "#22d3ee" : "#6b7280",
                fontSize: 11,
                padding: "3px 8px",
                borderRadius: 4,
                cursor: "pointer",
                fontWeight: value === p.value ? 600 : 400,
              }}
            >
              {p.label} ({p.value})
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

function DropZone({
  accept,
  label,
  onFile,
  preview,
  previewType = "image",
  audioSrc,
  onClear,
  uploading,
}: {
  accept: string;
  label: string;
  onFile: (file: File) => void;
  preview?: string | null;
  previewType?: "image" | "audio";
  audioSrc?: string | null;
  onClear?: () => void;
  uploading?: boolean;
}) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragOver, setDragOver] = useState(false);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragOver(false);
      const file = e.dataTransfer.files?.[0];
      if (file) onFile(file);
    },
    [onFile],
  );

  return (
    <div
      onDragOver={(e) => {
        e.preventDefault();
        setDragOver(true);
      }}
      onDragLeave={() => setDragOver(false)}
      onDrop={handleDrop}
      onClick={() => inputRef.current?.click()}
      style={{
        border: dragOver
          ? "2px dashed #06b6d4"
          : "2px dashed rgba(6,182,212,0.2)",
        borderRadius: 12,
        padding: preview ? 12 : 28,
        textAlign: "center",
        cursor: "pointer",
        background: dragOver
          ? "rgba(6,182,212,0.08)"
          : "rgba(255,255,255,0.02)",
        transition: "all 0.25s ease",
        position: "relative",
      }}
    >
      <input
        ref={inputRef}
        type="file"
        accept={accept}
        style={{ display: "none" }}
        onChange={(e) => {
          const file = e.target.files?.[0];
          if (file) onFile(file);
        }}
      />
      {uploading ? (
        <div style={{ padding: 20 }}>
          <Loader2
            size={24}
            style={{
              animation: "spin 1s linear infinite",
              color: "#22d3ee",
              margin: "0 auto 8px",
            }}
          />
          <div style={{ color: "#22d3ee", fontSize: 13, fontWeight: 500 }}>
            Uploading to RTX 2050 media cache...
          </div>
        </div>
      ) : preview ? (
        <div style={{ position: "relative" }}>
          {previewType === "image" ? (
            <img
              src={preview}
              alt="Source preview"
              style={{
                maxWidth: "100%",
                maxHeight: 220,
                borderRadius: 8,
                display: "block",
                margin: "0 auto",
                border: "1px solid rgba(255,255,255,0.1)",
              }}
            />
          ) : (
            <div
              style={{
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                gap: 8,
                padding: "8px 0",
              }}
            >
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: 8,
                  color: "#22d3ee",
                }}
              >
                <Volume2 size={20} />
                <span style={{ fontSize: 13, fontWeight: 600 }}>
                  {preview}
                </span>
              </div>
              {audioSrc && (
                <audio
                  src={audioSrc}
                  controls
                  onClick={(e) => e.stopPropagation()}
                  style={{ width: "100%", maxWidth: 380, height: 36, marginTop: 4 }}
                />
              )}
            </div>
          )}
          {onClear && (
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                onClear();
              }}
              style={{
                position: "absolute",
                top: 6,
                right: 6,
                background: "rgba(0,0,0,0.8)",
                border: "1px solid rgba(239,68,68,0.4)",
                borderRadius: "50%",
                width: 26,
                height: 26,
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                color: "#ef4444",
                cursor: "pointer",
              }}
              title="Remove file"
            >
              <X size={14} />
            </button>
          )}
        </div>
      ) : (
        <>
          <Upload
            size={28}
            style={{ color: "#06b6d4", marginBottom: 8, opacity: 0.8 }}
          />
          <div style={{ color: "#e5e7eb", fontSize: 13, fontWeight: 500 }}>
            {label}
          </div>
          <div style={{ color: "#6b7280", fontSize: 11, marginTop: 4 }}>
            Drag & drop or click to browse files
          </div>
        </>
      )}
    </div>
  );
}

function ErrorBanner({
  message,
  onDismiss,
}: {
  message: string;
  onDismiss: () => void;
}) {
  return (
    <div
      style={{
        background: "rgba(239,68,68,0.12)",
        border: "1px solid rgba(239,68,68,0.35)",
        borderRadius: 8,
        padding: "10px 14px",
        color: "#fca5a5",
        fontSize: 13,
        display: "flex",
        justifyContent: "space-between",
        alignItems: "center",
        marginBottom: 16,
      }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
        <AlertCircle size={16} style={{ color: "#ef4444", flexShrink: 0 }} />
        <span>{message}</span>
      </div>
      <button
        onClick={onDismiss}
        style={{
          background: "none",
          border: "none",
          color: "#fca5a5",
          cursor: "pointer",
          padding: 2,
        }}
      >
        <X size={14} />
      </button>
    </div>
  );
}

function GalleryGrid({
  files,
  type,
  token,
  onSelect,
  selectedFilename,
}: {
  files: MediaFile[];
  type: "photos" | "videos" | "voices";
  token: string;
  onSelect?: (f: MediaFile) => void;
  selectedFilename?: string;
}) {
  const [downloadingFile, setDownloadingFile] = useState<string | null>(null);

  const handleDownload = async (f: MediaFile, e: React.MouseEvent) => {
    e.stopPropagation();
    try {
      setDownloadingFile(f.filename);
      const blob = await fetchBlob(mediaUrl(type, f.filename), token);
      downloadBlob(blob, f.filename);
    } catch {
    } finally {
      setDownloadingFile(null);
    }
  };

  if (!files.length) {
    return (
      <div
        style={{
          textAlign: "center",
          padding: 28,
          color: "#4b5563",
          fontSize: 13,
          border: "1px dashed rgba(255,255,255,0.06)",
          borderRadius: 8,
        }}
      >
        No files in gallery yet. Generate new content to see it here.
      </div>
    );
  }

  return (
    <div
      style={{
        display: "grid",
        gridTemplateColumns: "repeat(auto-fill, minmax(140px, 1fr))",
        gap: 12,
      }}
    >
      {files.map((f) => (
        <div
          key={f.filename}
          onClick={() => onSelect?.(f)}
          style={{
            position: "relative",
            borderRadius: 8,
            overflow: "hidden",
            border:
              selectedFilename === f.filename
                ? "2px solid #06b6d4"
                : "1px solid rgba(255,255,255,0.08)",
            cursor: onSelect ? "pointer" : "default",
            background: "#0a0a12",
            transition: "all 0.2s ease",
          }}
        >
          {type === "photos" ? (
            <img
              src={mediaUrl("photos", f.filename)}
              alt={f.filename}
              style={{
                width: "100%",
                height: 110,
                objectFit: "cover",
                display: "block",
              }}
              crossOrigin="anonymous"
              loading="lazy"
            />
          ) : type === "videos" ? (
            <div
              style={{
                width: "100%",
                height: 110,
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                background: "rgba(6,182,212,0.06)",
              }}
            >
              <Film size={28} style={{ color: "#22d3ee", opacity: 0.7 }} />
            </div>
          ) : (
            <div
              style={{
                width: "100%",
                height: 110,
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                background: "rgba(6,182,212,0.06)",
              }}
            >
              <Volume2 size={28} style={{ color: "#22d3ee", opacity: 0.7 }} />
            </div>
          )}

          {/* Quick download button */}
          <button
            onClick={(e) => handleDownload(f, e)}
            disabled={downloadingFile === f.filename}
            style={{
              position: "absolute",
              top: 6,
              right: 6,
              background: "rgba(0,0,0,0.75)",
              border: "1px solid rgba(6,182,212,0.3)",
              borderRadius: 6,
              width: 24,
              height: 24,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              color: "#22d3ee",
              cursor: "pointer",
            }}
            title="Download this file"
          >
            {downloadingFile === f.filename ? (
              <Loader2 size={12} style={{ animation: "spin 1s linear infinite" }} />
            ) : (
              <Download size={12} />
            )}
          </button>

          <div
            style={{
              padding: "6px 8px",
              fontSize: 11,
              color: "#9ca3af",
              whiteSpace: "nowrap",
              overflow: "hidden",
              textOverflow: "ellipsis",
              background: "#0c0c14",
              display: "flex",
              justifyContent: "space-between",
            }}
          >
            <span title={f.filename}>{f.filename}</span>
            {f.size > 0 && (
              <span style={{ color: "#4b5563", fontSize: 10 }}>
                {formatBytes(f.size)}
              </span>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}

/* ═══════════════════════════════════════════════════════════
   PHOTO TAB
   ═══════════════════════════════════════════════════════════ */

function PhotoTab({ token }: { token: string }) {
  const [prompt, setPrompt] = useState("");
  const [negPrompt, setNegPrompt] = useState("");
  const [showNeg, setShowNeg] = useState(false);
  const [width, setWidth] = useState(512);
  const [height, setHeight] = useState(512);
  const [steps, setSteps] = useState(25);
  const [cfgScale, setCfgScale] = useState(7.0);
  const [loading, setLoading] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [previewFilename, setPreviewFilename] = useState<string | null>(null);
  const [gallery, setGallery] = useState<MediaFile[]>([]);
  const [error, setError] = useState("");

  const refreshGallery = useCallback(async () => {
    try {
      const res = await fetchJson<any>(`${API()}/files/photos`, token);
      setGallery(parseFilesList(res));
    } catch {}
  }, [token]);

  useEffect(() => {
    refreshGallery();
  }, [refreshGallery]);

  const generate = async () => {
    if (!prompt.trim()) return;
    setLoading(true);
    setError("");
    try {
      const result = await fetchJson<{ filename?: string; path?: string }>(
        `${API()}/photo`,
        token,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            prompt: prompt.trim(),
            negativePrompt: negPrompt.trim() || undefined,
            negative_prompt: negPrompt.trim() || undefined,
            width,
            height,
            steps,
            cfgScale,
            cfg_scale: cfgScale,
          }),
        },
      );
      const fn = extractFilename(result);
      if (fn) {
        setPreviewUrl(mediaUrl("photos", fn));
        setPreviewFilename(fn);
      }
      await refreshGallery();
    } catch (e: any) {
      setError(e.message || "Photo generation failed");
    } finally {
      setLoading(false);
    }
  };

  const handleDownload = async () => {
    if (!previewFilename) return;
    try {
      setDownloading(true);
      const blob = await fetchBlob(
        mediaUrl("photos", previewFilename),
        token,
      );
      downloadBlob(blob, previewFilename);
    } catch (e: any) {
      setError(e.message || "Download failed");
    } finally {
      setDownloading(false);
    }
  };

  const sizes = [256, 512, 768];

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      {error && <ErrorBanner message={error} onDismiss={() => setError("")} />}

      <Card>
        <SectionTitle badge={<span style={{ fontSize: 11, color: "#6b7280" }}>epiCRealism / SD 1.5</span>}>
          <Sparkles size={16} /> Text-to-Image Prompt
        </SectionTitle>
        <textarea
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder="A photorealistic cyberpunk laboratory with glowing blue holographic displays..."
          rows={3}
          style={{
            width: "100%",
            background: "rgba(255,255,255,0.04)",
            border: "1px solid rgba(255,255,255,0.08)",
            borderRadius: 8,
            padding: 12,
            color: "#e5e7eb",
            fontSize: 14,
            resize: "vertical",
            outline: "none",
            fontFamily: "inherit",
          }}
        />

        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginTop: 8 }}>
          <button
            type="button"
            onClick={() => setShowNeg(!showNeg)}
            style={{
              background: "none",
              border: "none",
              color: "#06b6d4",
              fontSize: 12,
              cursor: "pointer",
              display: "flex",
              alignItems: "center",
              gap: 4,
              padding: 0,
            }}
          >
            {showNeg ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
            {showNeg ? "Hide Negative Prompt" : "+ Add Negative Prompt"}
          </button>
          <span style={{ fontSize: 11, color: "#6b7280" }}>
            Offloaded to RTX 2050 (FP16)
          </span>
        </div>

        {showNeg && (
          <input
            value={negPrompt}
            onChange={(e) => setNegPrompt(e.target.value)}
            placeholder="blurry, distorted, oversaturated, low quality, cartoon..."
            style={{
              width: "100%",
              background: "rgba(255,255,255,0.04)",
              border: "1px solid rgba(255,255,255,0.08)",
              borderRadius: 8,
              padding: 10,
              color: "#e5e7eb",
              fontSize: 13,
              outline: "none",
              marginTop: 8,
              fontFamily: "inherit",
            }}
          />
        )}
      </Card>

      <Card>
        <SectionTitle badge={<StepCounterBadge current={steps} max={50} label="Inference" tuningNote="RTX 2050" />}>
          <Layers size={16} /> Generation Tuning
        </SectionTitle>

        {/* Resolution selector */}
        <div style={{ marginBottom: 16 }}>
          <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6, fontSize: 13 }}>
            <span style={{ color: "#9ca3af" }}>Resolution</span>
            <span style={{ color: "#22d3ee", fontWeight: 600 }}>
              {width} x {height} px
            </span>
          </div>
          <div style={{ display: "flex", gap: 8 }}>
            {sizes.map((s) => (
              <button
                key={s}
                type="button"
                onClick={() => {
                  setWidth(s);
                  setHeight(s);
                }}
                style={{
                  flex: 1,
                  padding: "8px 0",
                  borderRadius: 6,
                  border:
                    width === s
                      ? "1px solid #06b6d4"
                      : "1px solid rgba(255,255,255,0.08)",
                  background:
                    width === s
                      ? "rgba(6,182,212,0.18)"
                      : "rgba(255,255,255,0.03)",
                  color: width === s ? "#22d3ee" : "#6b7280",
                  fontSize: 12,
                  cursor: "pointer",
                  fontWeight: width === s ? 600 : 400,
                  transition: "all 0.2s",
                }}
              >
                {s} x {s} {s === 512 && <span style={{ fontSize: 10, opacity: 0.8 }}>(Opt)</span>}
              </button>
            ))}
          </div>
        </div>

        {/* Step Slider with counter & presets */}
        <SliderControl
          label="Inference Steps"
          value={steps}
          min={10}
          max={50}
          onChange={setSteps}
          tuningHint="Balanced for 4GB VRAM"
          presets={[
            { label: "Fast", value: 15 },
            { label: "Balanced", value: 25 },
            { label: "Quality", value: 40 },
          ]}
        />

        {/* Guidance Scale */}
        <SliderControl
          label="Guidance Scale (CFG)"
          value={cfgScale}
          min={1}
          max={15}
          onChange={setCfgScale}
          presets={[
            { label: "Subtle", value: 5.0 },
            { label: "Standard", value: 7.0 },
            { label: "Strict", value: 10.0 },
          ]}
        />
      </Card>

      <PrimaryButton
        onClick={generate}
        disabled={!prompt.trim()}
        loading={loading}
        icon={<Sparkles size={18} />}
        label={loading ? `Generating on RTX 2050 (${steps} steps)...` : "Generate Photo"}
      />

      {previewUrl && (
        <Card>
          <SectionTitle
            badge={
              <DownloadButton
                onClick={handleDownload}
                loading={downloading}
                label="Download Image"
                filename={previewFilename || "photo.png"}
                format="PNG"
              />
            }
          >
            <Image size={16} /> Generated Photo
          </SectionTitle>

          <div style={{ position: "relative", borderRadius: 8, overflow: "hidden" }}>
            <img
              src={previewUrl}
              alt="Generated output"
              style={{
                width: "100%",
                borderRadius: 8,
                display: "block",
                border: "1px solid rgba(255,255,255,0.1)",
              }}
              crossOrigin="anonymous"
            />
          </div>

          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              marginTop: 12,
              padding: "8px 12px",
              background: "rgba(255,255,255,0.02)",
              borderRadius: 6,
              fontSize: 12,
              color: "#9ca3af",
            }}
          >
            <span>{previewFilename}</span>
            <span>{width}x{height} • {steps} steps • CFG {cfgScale}</span>
          </div>
        </Card>
      )}

      <Card>
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            marginBottom: 12,
          }}
        >
          <SectionTitle>
            <Image size={16} /> Photo Gallery
          </SectionTitle>
          <button
            onClick={refreshGallery}
            style={{
              background: "none",
              border: "none",
              color: "#6b7280",
              cursor: "pointer",
              padding: 4,
            }}
            title="Refresh gallery"
          >
            <RefreshCw size={14} />
          </button>
        </div>
        <GalleryGrid
          files={gallery}
          type="photos"
          token={token}
          onSelect={(f) => {
            setPreviewUrl(mediaUrl("photos", f.filename));
            setPreviewFilename(f.filename);
          }}
          selectedFilename={previewFilename ?? undefined}
        />
      </Card>
    </div>
  );
}

/* ═══════════════════════════════════════════════════════════
   VIDEO TAB
   ═══════════════════════════════════════════════════════════ */

function VideoTab({ token }: { token: string }) {
  const [sourceImage, setSourceImage] = useState<File | null>(null);
  const [sourcePreview, setSourcePreview] = useState<string | null>(null);
  const [uploadedSourcePath, setUploadedSourcePath] = useState<string | null>(null);
  const [uploadingImage, setUploadingImage] = useState(false);
  const [motionPrompt, setMotionPrompt] = useState("");
  const [frames, setFrames] = useState(16);
  const [steps, setSteps] = useState(20);
  const [fps, setFps] = useState(8);
  const [loading, setLoading] = useState(false);
  const [progressMsg, setProgressMsg] = useState("");
  const [downloading, setDownloading] = useState(false);
  const [videoUrl, setVideoUrl] = useState<string | null>(null);
  const [videoFilename, setVideoFilename] = useState<string | null>(null);
  const [photoGallery, setPhotoGallery] = useState<MediaFile[]>([]);
  const [error, setError] = useState("");

  const loadPhotos = useCallback(async () => {
    try {
      const res = await fetchJson<any>(`${API()}/files/photos`, token);
      setPhotoGallery(parseFilesList(res));
    } catch {}
  }, [token]);

  useEffect(() => {
    loadPhotos();
  }, [loadPhotos]);

  const handleImageFile = async (file: File) => {
    setSourceImage(file);
    const reader = new FileReader();
    reader.onload = () => setSourcePreview(reader.result as string);
    reader.readAsDataURL(file);

    // Auto-upload sample image to backend cache
    try {
      setUploadingImage(true);
      const res = await uploadSampleFile(file, token);
      setUploadedSourcePath(res.path);
    } catch (e: any) {
      setError(e.message || "Failed to upload sample image");
    } finally {
      setUploadingImage(false);
    }
  };

  const pickFromGallery = (f: MediaFile) => {
    const url = mediaUrl("photos", f.filename);
    setSourcePreview(url);
    setSourceImage(null);
    setUploadedSourcePath(f.filename); // Will be resolved by backend
  };

  const generate = async () => {
    if (!motionPrompt.trim()) return;
    setLoading(true);
    setError("");
    setProgressMsg("Step 1/3: Staging source image and AnimateDiff model...");
    try {
      let resolvedImagePath = uploadedSourcePath;

      // If user provided a file but it hasn't uploaded yet, upload now
      if (sourceImage && !resolvedImagePath) {
        setProgressMsg("Step 1/3: Uploading source image to RTX 2050 cache...");
        const uploadRes = await uploadSampleFile(sourceImage, token);
        resolvedImagePath = uploadRes.path;
        setUploadedSourcePath(uploadRes.path);
      }

      setProgressMsg(
        `Step 2/3: Generating ${frames} frames @ ${fps} fps via AnimateDiff + LCM (${steps} steps)...`,
      );

      const result = await fetchJson<{ filename?: string; path?: string }>(
        `${API()}/video`,
        token,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            prompt: motionPrompt.trim(),
            motionPrompt: motionPrompt.trim(),
            imagePath: resolvedImagePath || undefined,
            frames,
            steps,
            fps,
          }),
        },
      );

      setProgressMsg("Step 3/3: Finalizing video stream...");
      const fn = extractFilename(result);
      if (fn) {
        setVideoUrl(mediaUrl("videos", fn));
        setVideoFilename(fn);
      }
      setProgressMsg("");
    } catch (e: any) {
      setError(e.message || "Video generation failed");
      setProgressMsg("");
    } finally {
      setLoading(false);
    }
  };

  const handleDownload = async () => {
    if (!videoFilename) return;
    try {
      setDownloading(true);
      const blob = await fetchBlob(mediaUrl("videos", videoFilename), token);
      downloadBlob(blob, videoFilename);
    } catch (e: any) {
      setError(e.message || "Download failed");
    } finally {
      setDownloading(false);
    }
  };

  const fpsOptions = [4, 8, 12];
  const durationSec = (frames / fps).toFixed(1);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      {error && <ErrorBanner message={error} onDismiss={() => setError("")} />}

      <Card>
        <SectionTitle
          badge={
            sourcePreview ? (
              <span style={{ fontSize: 11, color: "#10b981", fontWeight: 600 }}>
                ✓ Image-to-Video Mode
              </span>
            ) : (
              <span style={{ fontSize: 11, color: "#9ca3af" }}>
                Text-to-Video Mode
              </span>
            )
          }
        >
          <Upload size={16} /> Source Image (Optional for Image-to-Video)
        </SectionTitle>

        <DropZone
          accept="image/png,image/jpeg,image/jpg,image/webp"
          label="Upload an image to animate into video"
          onFile={handleImageFile}
          preview={sourcePreview}
          uploading={uploadingImage}
          onClear={() => {
            setSourceImage(null);
            setSourcePreview(null);
            setUploadedSourcePath(null);
          }}
        />

        {photoGallery.length > 0 && !sourcePreview && (
          <div style={{ marginTop: 14 }}>
            <div style={{ fontSize: 12, color: "#6b7280", marginBottom: 8 }}>
              Or choose from your generated Photo Gallery:
            </div>
            <div
              style={{
                display: "flex",
                gap: 8,
                overflowX: "auto",
                paddingBottom: 4,
              }}
            >
              {photoGallery.slice(0, 6).map((f) => (
                <img
                  key={f.filename}
                  src={mediaUrl("photos", f.filename)}
                  alt={f.filename}
                  onClick={() => pickFromGallery(f)}
                  style={{
                    width: 64,
                    height: 64,
                    objectFit: "cover",
                    borderRadius: 6,
                    cursor: "pointer",
                    border: "1px solid rgba(255,255,255,0.1)",
                    flexShrink: 0,
                    transition: "border-color 0.2s",
                  }}
                  crossOrigin="anonymous"
                  title={`Use ${f.filename}`}
                />
              ))}
            </div>
          </div>
        )}
      </Card>

      <Card>
        <SectionTitle>
          <Film size={16} /> Motion Animation Prompt
        </SectionTitle>
        <textarea
          value={motionPrompt}
          onChange={(e) => setMotionPrompt(e.target.value)}
          placeholder="Gentle camera zoom in, wind blowing softly, cinematic slow motion..."
          rows={3}
          style={{
            width: "100%",
            background: "rgba(255,255,255,0.04)",
            border: "1px solid rgba(255,255,255,0.08)",
            borderRadius: 8,
            padding: 12,
            color: "#e5e7eb",
            fontSize: 14,
            resize: "vertical",
            outline: "none",
            fontFamily: "inherit",
          }}
        />
      </Card>

      <Card>
        <SectionTitle
          badge={
            <StepCounterBadge
              current={steps}
              max={30}
              label="LCM Steps"
              tuningNote={`${durationSec}s video`}
            />
          }
        >
          <Layers size={16} /> Video & Step Tuning
        </SectionTitle>

        {/* Frames slider with duration estimate */}
        <SliderControl
          label="Frames"
          value={frames}
          min={8}
          max={24}
          onChange={setFrames}
          tuningHint={`Est. duration: ${durationSec}s`}
          presets={[
            { label: "Short (8f)", value: 8 },
            { label: "Standard (16f)", value: 16 },
            { label: "Extended (24f)", value: 24 },
          ]}
        />

        {/* Steps slider with presets */}
        <SliderControl
          label="Inference Steps"
          value={steps}
          min={8}
          max={30}
          onChange={setSteps}
          tuningHint="AnimateDiff + LCM"
          presets={[
            { label: "Fast", value: 12 },
            { label: "Standard", value: 20 },
            { label: "Smooth", value: 28 },
          ]}
        />

        {/* FPS selector */}
        <div style={{ marginTop: 8 }}>
          <div style={{ color: "#9ca3af", fontSize: 13, marginBottom: 8 }}>
            Playback Framerate (FPS)
          </div>
          <div style={{ display: "flex", gap: 8 }}>
            {fpsOptions.map((f) => (
              <button
                key={f}
                type="button"
                onClick={() => setFps(f)}
                style={{
                  flex: 1,
                  padding: "8px 0",
                  borderRadius: 6,
                  border:
                    fps === f
                      ? "1px solid #06b6d4"
                      : "1px solid rgba(255,255,255,0.08)",
                  background:
                    fps === f
                      ? "rgba(6,182,212,0.18)"
                      : "rgba(255,255,255,0.03)",
                  color: fps === f ? "#22d3ee" : "#6b7280",
                  fontSize: 13,
                  cursor: "pointer",
                  fontWeight: fps === f ? 600 : 400,
                  transition: "all 0.2s",
                }}
              >
                {f} FPS
              </button>
            ))}
          </div>
        </div>
      </Card>

      <PrimaryButton
        onClick={generate}
        disabled={!motionPrompt.trim()}
        loading={loading}
        icon={<Video size={18} />}
        label={loading ? "Generating Video on RTX 2050..." : "Generate Video"}
      />

      {loading && progressMsg && (
        <div
          style={{
            textAlign: "center",
            color: "#22d3ee",
            fontSize: 13,
            padding: 10,
            background: "rgba(6,182,212,0.08)",
            borderRadius: 8,
            border: "1px solid rgba(6,182,212,0.2)",
            animation: "pulse 2s ease-in-out infinite",
          }}
        >
          {progressMsg}
        </div>
      )}

      {videoUrl && (
        <Card>
          <SectionTitle
            badge={
              <DownloadButton
                onClick={handleDownload}
                loading={downloading}
                label="Download Video"
                filename={videoFilename || "video.mp4"}
                format="MP4"
              />
            }
          >
            <Video size={16} /> Generated Video
          </SectionTitle>

          <div style={{ position: "relative", borderRadius: 8, overflow: "hidden" }}>
            <video
              src={videoUrl}
              controls
              loop
              autoPlay
              style={{
                width: "100%",
                borderRadius: 8,
                display: "block",
                background: "#000",
                maxHeight: 480,
              }}
            />
          </div>

          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              marginTop: 12,
              padding: "8px 12px",
              background: "rgba(255,255,255,0.02)",
              borderRadius: 6,
              fontSize: 12,
              color: "#9ca3af",
            }}
          >
            <span>{videoFilename}</span>
            <span>{frames} frames @ {fps} fps ({durationSec}s)</span>
          </div>
        </Card>
      )}
    </div>
  );
}

/* ═══════════════════════════════════════════════════════════
   VOICE TAB
   ═══════════════════════════════════════════════════════════ */

function VoiceTab({ token }: { token: string }) {
  const [sampleFile, setSampleFile] = useState<File | null>(null);
  const [sampleAudioSrc, setSampleAudioSrc] = useState<string | null>(null);
  const [uploadedSamplePath, setUploadedSamplePath] = useState<string | null>(null);
  const [uploadingSample, setUploadingSample] = useState(false);
  const [refText, setRefText] = useState("");
  const [script, setScript] = useState("");
  const [loading, setLoading] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const [audioFilename, setAudioFilename] = useState<string | null>(null);
  const [error, setError] = useState("");

  const handleSampleFile = async (file: File) => {
    setSampleFile(file);
    const objectUrl = URL.createObjectURL(file);
    setSampleAudioSrc(objectUrl);

    // Auto-upload sample audio to backend cache
    try {
      setUploadingSample(true);
      const res = await uploadSampleFile(file, token);
      setUploadedSamplePath(res.path);
    } catch (e: any) {
      setError(e.message || "Failed to upload voice sample");
    } finally {
      setUploadingSample(false);
    }
  };

  const generate = async () => {
    if (!script.trim()) return;
    setLoading(true);
    setError("");
    try {
      let samplePath = uploadedSamplePath;

      // If user provided a file but it hasn't uploaded yet, upload now
      if (sampleFile && !samplePath) {
        const uploadRes = await uploadSampleFile(sampleFile, token);
        samplePath = uploadRes.path;
        setUploadedSamplePath(uploadRes.path);
      }

      const result = await fetchJson<{ filename?: string; path?: string }>(
        `${API()}/voice`,
        token,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            text: script.trim(),
            script: script.trim(),
            sampleAudioPath: samplePath || undefined,
            refText: refText.trim() || undefined,
          }),
        },
      );

      const fn = extractFilename(result);
      if (fn) {
        setAudioUrl(mediaUrl("voices", fn));
        setAudioFilename(fn);
      }
    } catch (e: any) {
      setError(e.message || "Voice generation failed");
    } finally {
      setLoading(false);
    }
  };

  const handleDownload = async () => {
    if (!audioFilename) return;
    try {
      setDownloading(true);
      const blob = await fetchBlob(mediaUrl("voices", audioFilename), token);
      downloadBlob(blob, audioFilename);
    } catch (e: any) {
      setError(e.message || "Download failed");
    } finally {
      setDownloading(false);
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      {error && <ErrorBanner message={error} onDismiss={() => setError("")} />}

      {/* Voice Cloning Pipeline Progression Badges */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: 6,
          overflowX: "auto",
          padding: "4px 0",
        }}
      >
        <span
          style={{
            fontSize: 11,
            padding: "4px 8px",
            borderRadius: 4,
            background: sampleFile ? "rgba(16,185,129,0.15)" : "rgba(6,182,212,0.1)",
            border: sampleFile ? "1px solid rgba(16,185,129,0.3)" : "1px solid rgba(6,182,212,0.2)",
            color: sampleFile ? "#34d399" : "#22d3ee",
            fontWeight: 600,
          }}
        >
          1. Sample Audio {sampleFile ? "✓" : ""}
        </span>
        <span style={{ color: "#4b5563" }}>→</span>
        <span
          style={{
            fontSize: 11,
            padding: "4px 8px",
            borderRadius: 4,
            background: refText.trim() ? "rgba(16,185,129,0.15)" : "rgba(255,255,255,0.03)",
            border: refText.trim() ? "1px solid rgba(16,185,129,0.3)" : "1px solid rgba(255,255,255,0.08)",
            color: refText.trim() ? "#34d399" : "#9ca3af",
          }}
        >
          2. Reference Transcript
        </span>
        <span style={{ color: "#4b5563" }}>→</span>
        <span
          style={{
            fontSize: 11,
            padding: "4px 8px",
            borderRadius: 4,
            background: script.trim() ? "rgba(16,185,129,0.15)" : "rgba(255,255,255,0.03)",
            border: script.trim() ? "1px solid rgba(16,185,129,0.3)" : "1px solid rgba(255,255,255,0.08)",
            color: script.trim() ? "#34d399" : "#9ca3af",
          }}
        >
          3. Target Script
        </span>
        <span style={{ color: "#4b5563" }}>→</span>
        <span
          style={{
            fontSize: 11,
            padding: "4px 8px",
            borderRadius: 4,
            background: "rgba(6,182,212,0.08)",
            border: "1px solid rgba(6,182,212,0.2)",
            color: "#22d3ee",
          }}
        >
          4. F5-TTS Synthesis
        </span>
      </div>

      <Card>
        <SectionTitle
          badge={
            uploadedSamplePath ? (
              <span style={{ fontSize: 11, color: "#10b981", fontWeight: 600 }}>
                ✓ Sample Cached
              </span>
            ) : null
          }
        >
          <Upload size={16} /> Step 1: Voice Sample Audio
        </SectionTitle>
        <DropZone
          accept="audio/wav,audio/mpeg,audio/mp3,audio/ogg,audio/m4a,.wav,.mp3,.ogg,.m4a"
          label="Upload reference voice audio (.wav or .mp3, 5-15s recommended)"
          onFile={handleSampleFile}
          preview={sampleFile ? sampleFile.name : null}
          previewType="audio"
          audioSrc={sampleAudioSrc}
          uploading={uploadingSample}
          onClear={() => {
            setSampleFile(null);
            setSampleAudioSrc(null);
            setUploadedSamplePath(null);
          }}
        />
      </Card>

      <Card>
        <SectionTitle badge={<span style={{ fontSize: 11, color: "#6b7280" }}>Improves accuracy</span>}>
          <Mic size={16} /> Step 2: Reference Transcript (Optional)
        </SectionTitle>
        <input
          value={refText}
          onChange={(e) => setRefText(e.target.value)}
          placeholder="Type exactly what the sample audio says (e.g. 'Hello, this is Jarvis speaking.')..."
          style={{
            width: "100%",
            background: "rgba(255,255,255,0.04)",
            border: "1px solid rgba(255,255,255,0.08)",
            borderRadius: 8,
            padding: 10,
            color: "#e5e7eb",
            fontSize: 13,
            outline: "none",
            fontFamily: "inherit",
          }}
        />
      </Card>

      <Card>
        <SectionTitle
          badge={
            <span style={{ fontSize: 11, color: "#9ca3af" }}>
              {script.length} characters
            </span>
          }
        >
          <Sparkles size={16} /> Step 3: Target Script to Speak
        </SectionTitle>
        <textarea
          value={script}
          onChange={(e) => setScript(e.target.value)}
          placeholder="Type the message you want the cloned voice to articulate clearly..."
          rows={4}
          style={{
            width: "100%",
            background: "rgba(255,255,255,0.04)",
            border: "1px solid rgba(255,255,255,0.08)",
            borderRadius: 8,
            padding: 12,
            color: "#e5e7eb",
            fontSize: 14,
            resize: "vertical",
            outline: "none",
            fontFamily: "inherit",
          }}
        />
      </Card>

      <PrimaryButton
        onClick={generate}
        disabled={!script.trim()}
        loading={loading}
        icon={<Mic size={18} />}
        label={loading ? "Synthesizing Voice on RTX 2050 (F5-TTS)..." : "Clone & Synthesize Voice"}
      />

      {audioUrl && (
        <Card>
          <SectionTitle
            badge={
              <DownloadButton
                onClick={handleDownload}
                loading={downloading}
                label="Download Voice"
                filename={audioFilename || "voice.wav"}
                format="WAV"
              />
            }
          >
            <Volume2 size={16} /> Generated Cloned Audio
          </SectionTitle>

          {/* Futuristic Waveform Visualization */}
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: 3,
              justifyContent: "center",
              padding: "16px 0",
              marginBottom: 12,
              background: "rgba(6,182,212,0.04)",
              borderRadius: 8,
            }}
          >
            {Array.from({ length: 44 }).map((_, i) => {
              const h = 10 + Math.sin(i * 0.4) * 16 + (i % 3) * 6;
              return (
                <div
                  key={i}
                  style={{
                    width: 3,
                    height: h,
                    borderRadius: 2,
                    background: "linear-gradient(to top, #0891b2, #22d3ee)",
                    opacity: 0.6 + ((i % 5) * 0.1),
                  }}
                />
              );
            })}
          </div>

          <audio
            src={audioUrl}
            controls
            autoPlay
            style={{
              width: "100%",
              borderRadius: 8,
            }}
          />

          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              marginTop: 12,
              padding: "8px 12px",
              background: "rgba(255,255,255,0.02)",
              borderRadius: 6,
              fontSize: 12,
              color: "#9ca3af",
            }}
          >
            <span>{audioFilename}</span>
            <span>F5-TTS Neural Voice • High Fidelity</span>
          </div>
        </Card>
      )}
    </div>
  );
}

/* ═══════════════════════════════════════════════════════════
   COMPOSE TAB
   ═══════════════════════════════════════════════════════════ */

function ComposeTab({ token }: { token: string }) {
  const [videos, setVideos] = useState<MediaFile[]>([]);
  const [voices, setVoices] = useState<MediaFile[]>([]);
  const [selectedVideo, setSelectedVideo] = useState("");
  const [selectedVoice, setSelectedVoice] = useState("");
  const [loading, setLoading] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [outputUrl, setOutputUrl] = useState<string | null>(null);
  const [outputFilename, setOutputFilename] = useState<string | null>(null);
  const [error, setError] = useState("");

  const loadFiles = useCallback(async () => {
    try {
      const [v, a] = await Promise.all([
        fetchJson<any>(`${API()}/files/videos`, token),
        fetchJson<any>(`${API()}/files/voices`, token),
      ]);
      setVideos(parseFilesList(v));
      setVoices(parseFilesList(a));
    } catch {}
  }, [token]);

  useEffect(() => {
    loadFiles();
  }, [loadFiles]);

  const merge = async () => {
    if (!selectedVideo || !selectedVoice) return;
    setLoading(true);
    setError("");
    try {
      const result = await fetchJson<{ filename?: string; path?: string }>(
        `${API()}/compose`,
        token,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            videoPath: selectedVideo,
            video_path: selectedVideo,
            audioPath: selectedVoice,
            audio_path: selectedVoice,
          }),
        },
      );
      const fn = extractFilename(result);
      if (fn) {
        setOutputUrl(mediaUrl("videos", fn));
        setOutputFilename(fn);
      }
    } catch (e: any) {
      setError(e.message || "Merge failed");
    } finally {
      setLoading(false);
    }
  };

  const handleDownload = async () => {
    if (!outputFilename) return;
    try {
      setDownloading(true);
      const blob = await fetchBlob(
        mediaUrl("videos", outputFilename),
        token,
      );
      downloadBlob(blob, outputFilename);
    } catch (e: any) {
      setError(e.message || "Download failed");
    } finally {
      setDownloading(false);
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      {error && <ErrorBanner message={error} onDismiss={() => setError("")} />}

      {/* Composition Pipeline Progression Badges */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: 6,
          overflowX: "auto",
          padding: "4px 0",
        }}
      >
        <span
          style={{
            fontSize: 11,
            padding: "4px 8px",
            borderRadius: 4,
            background: selectedVideo ? "rgba(16,185,129,0.15)" : "rgba(6,182,212,0.1)",
            border: selectedVideo ? "1px solid rgba(16,185,129,0.3)" : "1px solid rgba(6,182,212,0.2)",
            color: selectedVideo ? "#34d399" : "#22d3ee",
            fontWeight: 600,
          }}
        >
          1. Video Track {selectedVideo ? "✓" : ""}
        </span>
        <span style={{ color: "#4b5563" }}>+</span>
        <span
          style={{
            fontSize: 11,
            padding: "4px 8px",
            borderRadius: 4,
            background: selectedVoice ? "rgba(16,185,129,0.15)" : "rgba(6,182,212,0.1)",
            border: selectedVoice ? "1px solid rgba(16,185,129,0.3)" : "1px solid rgba(6,182,212,0.2)",
            color: selectedVoice ? "#34d399" : "#22d3ee",
            fontWeight: 600,
          }}
        >
          2. Voice Track {selectedVoice ? "✓" : ""}
        </span>
        <span style={{ color: "#4b5563" }}>→</span>
        <span
          style={{
            fontSize: 11,
            padding: "4px 8px",
            borderRadius: 4,
            background: "rgba(6,182,212,0.08)",
            border: "1px solid rgba(6,182,212,0.2)",
            color: "#22d3ee",
          }}
        >
          3. FFmpeg Muxing
        </span>
      </div>

      <Card>
        <SectionTitle
          badge={
            <button
              onClick={loadFiles}
              style={{
                background: "none",
                border: "none",
                color: "#6b7280",
                cursor: "pointer",
                padding: 2,
              }}
              title="Refresh available files"
            >
              <RefreshCw size={13} />
            </button>
          }
        >
          <Video size={16} /> Step 1: Select Video Track
        </SectionTitle>
        <select
          value={selectedVideo}
          onChange={(e) => setSelectedVideo(e.target.value)}
          style={{
            width: "100%",
            background: "rgba(255,255,255,0.04)",
            border: "1px solid rgba(255,255,255,0.08)",
            borderRadius: 8,
            padding: 10,
            color: "#e5e7eb",
            fontSize: 14,
            outline: "none",
            fontFamily: "inherit",
          }}
        >
          <option value="" style={{ background: "#111118" }}>
            Choose an MP4 video from your library...
          </option>
          {videos.map((v) => (
            <option
              key={v.filename}
              value={v.filename}
              style={{ background: "#111118" }}
            >
              {v.filename} {v.size ? `(${formatBytes(v.size)})` : ""}
            </option>
          ))}
        </select>
        {!videos.length && (
          <div style={{ color: "#4b5563", fontSize: 12, marginTop: 8 }}>
            No video files available. Generate a clip in the Video tab first.
          </div>
        )}
      </Card>

      <Card>
        <SectionTitle>
          <Volume2 size={16} /> Step 2: Select Audio / Voice Track
        </SectionTitle>
        <select
          value={selectedVoice}
          onChange={(e) => setSelectedVoice(e.target.value)}
          style={{
            width: "100%",
            background: "rgba(255,255,255,0.04)",
            border: "1px solid rgba(255,255,255,0.08)",
            borderRadius: 8,
            padding: 10,
            color: "#e5e7eb",
            fontSize: 14,
            outline: "none",
            fontFamily: "inherit",
          }}
        >
          <option value="" style={{ background: "#111118" }}>
            Choose an audio clip from your library...
          </option>
          {voices.map((v) => (
            <option
              key={v.filename}
              value={v.filename}
              style={{ background: "#111118" }}
            >
              {v.filename} {v.size ? `(${formatBytes(v.size)})` : ""}
            </option>
          ))}
        </select>
        {!voices.length && (
          <div style={{ color: "#4b5563", fontSize: 12, marginTop: 8 }}>
            No audio files available. Clone a voice in the Voice tab first.
          </div>
        )}
      </Card>

      <PrimaryButton
        onClick={merge}
        disabled={!selectedVideo || !selectedVoice}
        loading={loading}
        icon={<Layers size={18} />}
        label={loading ? "Muxing Audio & Video with FFmpeg..." : "Merge Video + Voice Track"}
      />

      {outputUrl && (
        <Card>
          <SectionTitle
            badge={
              <DownloadButton
                onClick={handleDownload}
                loading={downloading}
                label="Download MP4"
                filename={outputFilename || "composed.mp4"}
                format="MP4"
              />
            }
          >
            <Film size={16} /> Composed Video Output
          </SectionTitle>

          <div style={{ position: "relative", borderRadius: 8, overflow: "hidden" }}>
            <video
              src={outputUrl}
              controls
              autoPlay
              style={{
                width: "100%",
                borderRadius: 8,
                display: "block",
                background: "#000",
                maxHeight: 480,
              }}
            />
          </div>

          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              marginTop: 12,
              padding: "8px 12px",
              background: "rgba(255,255,255,0.02)",
              borderRadius: 6,
              fontSize: 12,
              color: "#9ca3af",
            }}
          >
            <span>{outputFilename}</span>
            <span>Muxed with FFmpeg AAC • Ready to share</span>
          </div>
        </Card>
      )}
    </div>
  );
}

/* ═══════════════════════════════════════════════════════════
   MAIN PANEL
   ═══════════════════════════════════════════════════════════ */

export default function MediaStudioPanel({ token }: MediaStudioPanelProps) {
  const [activeTab, setActiveTab] = useState<TabId>("photo");
  const [gpuStatus, setGpuStatus] = useState<EngineStatus | null>(null);
  const [checkingGpu, setCheckingGpu] = useState(false);
  const [showSetupTip, setShowSetupTip] = useState(false);
  const [copiedCmd, setCopiedCmd] = useState(false);

  const checkEngine = useCallback(async () => {
    setCheckingGpu(true);
    try {
      const status = await fetchJson<EngineStatus>(`${API()}/status`, token);
      setGpuStatus(status);
    } catch {
      setGpuStatus({ online: false, status: "offline" });
    } finally {
      setCheckingGpu(false);
    }
  }, [token]);

  useEffect(() => {
    checkEngine();
  }, [checkEngine]);

  const copySetupCommand = () => {
    navigator.clipboard.writeText("powershell -File scripts/start-media-studio.ps1");
    setCopiedCmd(true);
    setTimeout(() => setCopiedCmd(false), 2000);
  };

  const tabs: { id: TabId; label: string; icon: React.ReactNode }[] = [
    { id: "photo", label: "Photo Gen", icon: <Image size={15} /> },
    { id: "video", label: "Video Animation", icon: <Video size={15} /> },
    { id: "voice", label: "Voice Cloning", icon: <Mic size={15} /> },
    { id: "compose", label: "Composition", icon: <Layers size={15} /> },
  ];

  const isOnline = gpuStatus?.online === true;
  const gpuName = gpuStatus?.gpu?.gpu_name || "NVIDIA GeForce RTX 2050";
  const vramText = gpuStatus?.gpu?.total_mb
    ? `${(gpuStatus.gpu.total_mb / 1024).toFixed(1)} GB VRAM`
    : "4.0 GB VRAM";

  return (
    <section
      style={{
        height: "100%",
        display: "flex",
        flexDirection: "column",
        background: "#0a0a0f",
        overflow: "hidden",
      }}
    >
      {/* Header */}
      <div
        style={{
          padding: "18px 24px 0",
          borderBottom: "1px solid rgba(255,255,255,0.06)",
        }}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            marginBottom: 16,
            flexWrap: "wrap",
            gap: 12,
          }}
        >
          {/* Title Area */}
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <div
              style={{
                width: 38,
                height: 38,
                borderRadius: 10,
                background:
                  "linear-gradient(135deg, rgba(6,182,212,0.2), rgba(6,182,212,0.05))",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                border: "1px solid rgba(6,182,212,0.3)",
                boxShadow: "0 0 16px rgba(6,182,212,0.15)",
              }}
            >
              <Sparkles size={18} style={{ color: "#22d3ee" }} />
            </div>
            <div>
              <h2
                style={{
                  color: "#f9fafb",
                  fontSize: 19,
                  fontWeight: 700,
                  margin: 0,
                  letterSpacing: "-0.02em",
                }}
              >
                Media Studio
              </h2>
              <div style={{ color: "#6b7280", fontSize: 12, marginTop: 2 }}>
                Local generative media engine with SD 1.5, AnimateDiff & F5-TTS
              </div>
            </div>
          </div>

          {/* RTX 2050 GPU Status Indicator */}
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <div
              onClick={() => setShowSetupTip(!showSetupTip)}
              style={{
                display: "flex",
                alignItems: "center",
                gap: 8,
                padding: "6px 12px",
                borderRadius: 8,
                background: isOnline
                  ? "rgba(16,185,129,0.08)"
                  : "rgba(245,158,11,0.08)",
                border: isOnline
                  ? "1px solid rgba(16,185,129,0.3)"
                  : "1px solid rgba(245,158,11,0.3)",
                cursor: "pointer",
                transition: "all 0.2s ease",
              }}
              title="Click for RTX 2050 engine details"
            >
              <Cpu
                size={14}
                style={{ color: isOnline ? "#34d399" : "#fbbf24" }}
              />
              <span
                style={{
                  width: 7,
                  height: 7,
                  borderRadius: "50%",
                  background: isOnline ? "#10b981" : "#f59e0b",
                  boxShadow: isOnline
                    ? "0 0 8px #10b981"
                    : "0 0 8px #f59e0b",
                }}
              />
              <span
                style={{
                  fontSize: 12,
                  fontWeight: 600,
                  color: isOnline ? "#34d399" : "#fbbf24",
                }}
              >
                {isOnline ? "RTX 2050 • Ready" : "RTX 2050 • Offline"}
              </span>
              <span style={{ fontSize: 11, color: "#6b7280" }}>
                ({vramText})
              </span>
            </div>

            <button
              onClick={checkEngine}
              disabled={checkingGpu}
              style={{
                background: "rgba(255,255,255,0.03)",
                border: "1px solid rgba(255,255,255,0.08)",
                borderRadius: 6,
                padding: 6,
                color: "#6b7280",
                cursor: "pointer",
              }}
              title="Recheck GPU status"
            >
              <RefreshCw
                size={13}
                style={{
                  animation: checkingGpu ? "spin 1s linear infinite" : "none",
                }}
              />
            </button>
          </div>
        </div>

        {/* Setup Tip Drawer (Visible when offline or clicked) */}
        {showSetupTip && (
          <div
            style={{
              marginBottom: 16,
              background: "rgba(245,158,11,0.06)",
              border: "1px solid rgba(245,158,11,0.25)",
              borderRadius: 8,
              padding: "12px 16px",
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 12,
            }}
          >
            <div>
              <div
                style={{
                  color: "#fbbf24",
                  fontSize: 12,
                  fontWeight: 600,
                  marginBottom: 2,
                }}
              >
                Media Studio Python Engine ({isOnline ? "Running" : "Offline"})
              </div>
              <div style={{ color: "#9ca3af", fontSize: 11 }}>
                GPU: {gpuName} • Port 18089 • To start server:
                <code
                  style={{
                    color: "#22d3ee",
                    marginLeft: 6,
                    background: "rgba(0,0,0,0.4)",
                    padding: "2px 6px",
                    borderRadius: 4,
                  }}
                >
                  powershell -File scripts/start-media-studio.ps1
                </code>
              </div>
            </div>
            <div style={{ display: "flex", gap: 6 }}>
              <button
                onClick={copySetupCommand}
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: 4,
                  padding: "5px 10px",
                  borderRadius: 6,
                  border: "1px solid rgba(245,158,11,0.4)",
                  background: "rgba(245,158,11,0.1)",
                  color: "#fbbf24",
                  fontSize: 11,
                  cursor: "pointer",
                }}
              >
                {copiedCmd ? <Check size={12} /> : <Copy size={12} />}
                {copiedCmd ? "Copied" : "Copy Command"}
              </button>
              <button
                onClick={() => setShowSetupTip(false)}
                style={{
                  background: "none",
                  border: "none",
                  color: "#6b7280",
                  cursor: "pointer",
                  padding: 4,
                }}
              >
                <X size={14} />
              </button>
            </div>
          </div>
        )}

        {/* Tab navigation */}
        <div
          style={{
            display: "flex",
            gap: 8,
            paddingBottom: 16,
            overflowX: "auto",
          }}
        >
          {tabs.map((tab) => (
            <TabButton
              key={tab.id}
              active={activeTab === tab.id}
              onClick={() => setActiveTab(tab.id)}
              icon={tab.icon}
              label={tab.label}
            />
          ))}
        </div>
      </div>

      {/* Tab content */}
      <div
        style={{
          flex: 1,
          overflowY: "auto",
          padding: 24,
        }}
      >
        {activeTab === "photo" && <PhotoTab token={token} />}
        {activeTab === "video" && <VideoTab token={token} />}
        {activeTab === "voice" && <VoiceTab token={token} />}
        {activeTab === "compose" && <ComposeTab token={token} />}
      </div>

      {/* CSS animations */}
      <style>{`
        @keyframes spin {
          from { transform: rotate(0deg); }
          to { transform: rotate(360deg); }
        }
        @keyframes pulse {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.5; }
        }
        .media-tab-btn:hover {
          border-color: rgba(6,182,212,0.4) !important;
          color: #22d3ee !important;
        }
      `}</style>
    </section>
  );
}
