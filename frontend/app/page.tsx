"use client";

import { ArrowDownToLine, ArrowRight, Camera, Clipboard, FileVideo, Film, Link2, Music2, Play, Upload, UsersRound, X } from "lucide-react";
import Link from "next/link";
import { FormEvent, useEffect, useRef, useState } from "react";

const API = (process.env.NEXT_PUBLIC_MEDIA_API_URL || "http://localhost:8000").replace(/\/$/, "") + "/api/v1";
type Format = { id: string; label: string; kind: "audio" | "video" };
type Metadata = { title: string; platform: string; duration: number; creator: string | null; source_bytes: number; has_thumbnail: boolean; formats: Format[] };
type Job = { job_id: string; stage: string; percent: number | null; bytes_per_second?: number; eta_seconds?: number; metadata: Metadata | null; error?: { message: string }; download_ticket?: string };
type Access = { job_id: string; access_token: string };
type Official = { eligible: false; platform: string; source_url: string; official_url: string; guidance: string };
type Initial = Official | (Job & Access & { eligible: true });

const active = ["queued", "analyzing", "downloading", "processing"];
const stageLabels: Record<string, string> = { queued: "Queued", analyzing: "Analyzing", downloading: "Downloading source", processing: "Processing media", ready: "Ready to save", failed: "Processing failed", cancelled: "Cancelled" };
const mb = (bytes: number) => (bytes / 1_000_000).toFixed(bytes < 10_000_000 ? 1 : 0) + " MB";
const duration = (value: number) => Math.floor(value / 60) + ":" + String(Math.floor(value % 60)).padStart(2, "0");

async function api<T>(path: string, opts?: RequestInit): Promise<T> {
  const reply = await fetch(API + path, opts);
  const payload = await reply.json();
  if (!reply.ok) throw new Error(payload.error?.message || "The media service could not complete the request.");
  return payload as T;
}

function uploadMedia(file: File, xhr: XMLHttpRequest, update: (percent: number | null) => void) {
  return new Promise<Initial>((resolve, reject) => {
    xhr.open("POST", API + "/uploads");
    xhr.responseType = "json";
    xhr.timeout = 125_000;
    xhr.setRequestHeader("Content-Type", "application/octet-stream");
    xhr.setRequestHeader("X-Media-Authorized", "true");
    xhr.setRequestHeader("X-Filename", encodeURIComponent(file.name));
    xhr.upload.onprogress = (event) => update(event.lengthComputable ? event.loaded / event.total * 100 : null);
    xhr.onload = () => xhr.status < 300 && xhr.response?.job_id ? resolve(xhr.response) :
      reject(new Error(xhr.response?.error?.message || "The upload could not be processed."));
    xhr.onerror = () => reject(new Error("The media service could not be reached."));
    xhr.ontimeout = () => reject(new Error("The upload took too long."));
    xhr.onabort = () => reject(new DOMException("Upload cancelled", "AbortError"));
    xhr.send(file);
  });
}

export default function Home() {
  const [mode, setMode] = useState<"link" | "file">("link");
  const [url, setUrl] = useState("");
  const [file, setFile] = useState<File>();
  const [authorized, setAuthorized] = useState(false);
  const [official, setOfficial] = useState<Official>();
  const [job, setJob] = useState<Job>();
  const [access, setAccess] = useState<Access>();
  const [format, setFormat] = useState("");
  const [preview, setPreview] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<number | null>(null);
  const [maxBytes, setMaxBytes] = useState(200_000_000);
  const xhrRef = useRef<XMLHttpRequest | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);
  const urlRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    api<{ max_bytes: number }>("/health").then((health) => setMaxBytes(health.max_bytes)).catch(() => {});
  }, []);

  const jobPath = access ? "/jobs/" + access.job_id : "";
  const token = access?.access_token;
  const polling = job && active.includes(job.stage);

  useEffect(() => {
    if (!token || !polling) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    let failures = 0;
    async function poll() {
      try {
        const result = await api<Job>(jobPath, { headers: { Authorization: "Bearer " + token }, signal: controller.signal });
        failures = 0;
        setError("");
        setJob(result);
        if (active.includes(result.stage)) timer = setTimeout(poll, 700);
      } catch (e) {
        if (!controller.signal.aborted) {
          setError((e as Error).message);
          if (++failures < 3) timer = setTimeout(poll, 2500);
          else setJob((current) => current && { ...current, stage: "failed", error: undefined });
        }
      }
    }
    timer = setTimeout(poll, 500);
    return () => { controller.abort(); clearTimeout(timer); };
  }, [jobPath, token, polling]);

  const hasThumbnail = Boolean(job?.metadata?.has_thumbnail);
  useEffect(() => {
    if (!token || !hasThumbnail) return;
    const controller = new AbortController();
    let objectUrl = "";
    fetch(API + jobPath + "/thumbnail", { headers: { Authorization: "Bearer " + token }, signal: controller.signal })
      .then((response) => response.ok ? response.blob() : null)
      .then((blob) => {
        if (blob && !controller.signal.aborted) {
          objectUrl = URL.createObjectURL(blob);
          setPreview(objectUrl);
        }
      }).catch(() => {});
    return () => { controller.abort(); if (objectUrl) URL.revokeObjectURL(objectUrl); };
  }, [jobPath, token, hasThumbnail]);

  async function discard() {
    if (!token) return;
    try { await api(jobPath, { method: "DELETE", headers: { Authorization: "Bearer " + token } }); } catch {}
  }

  async function analyze(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(""); setOfficial(undefined); setJob(undefined); setAccess(undefined); setPreview(""); setFormat("");
    setBusy(true); setUploadProgress(null);
    void discard();
    try {
      let result: Initial;
      if (mode === "file") {
        if (!file) throw new Error("Choose a media file first.");
        if (file.size > maxBytes) throw new Error("This file exceeds the upload size limit.");
        setUploading(true);
        xhrRef.current = new XMLHttpRequest();
        result = await uploadMedia(file, xhrRef.current, setUploadProgress);
      } else {
        result = await api<Initial>("/analyze", {
          method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ url, authorized }),
        });
      }
      if (result.eligible) {
        setAccess({ job_id: result.job_id, access_token: result.access_token });
        setJob(result);
      } else {
        setOfficial(result);
      }
    } catch (e) {
      if ((e as Error).name !== "AbortError") setError((e as Error).message === "Failed to fetch" ? "The media service could not be reached." : (e as Error).message);
    } finally { setBusy(false); setUploading(false); xhrRef.current = null; }
  }

  async function startDownload() {
    if (!access || !job?.metadata) return;
    const selected = format || job.metadata.formats[0]?.id;
    if (!selected) return;
    setBusy(true); setError("");
    try {
      setJob(await api<Job>("/download", {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: "Bearer " + access.access_token },
        body: JSON.stringify({ format_id: selected, job_id: access.job_id }),
      }));
    } catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  }

  async function cancel() {
    if (xhrRef.current) { xhrRef.current.abort(); return; }
    if (!token) return;
    try {
      setJob(await api<Job>(jobPath, { method: "DELETE", headers: { Authorization: "Bearer " + token } }));
      setPreview("");
    } catch (e) { setError((e as Error).message); }
  }

  async function paste() {
    try { setUrl((await navigator.clipboard.readText()).trim()); }
    catch { setError("Clipboard access is unavailable. Paste the URL into the field."); }
    urlRef.current?.focus();
  }

  const metadata = job?.metadata;
  return <main className="main shell" id="main">
    <section className="intro">
      <h1>Media Downloader</h1>
      <p>Save authorized video and audio. Paste a link or convert a file you already have.</p>
      <div className="platforms" aria-label="Recognized platforms">
        <span><Play size={17} className="youtube" aria-hidden /> YouTube</span>
        <span><Camera size={16} className="instagram" aria-hidden /> Instagram</span>
        <span><UsersRound size={16} className="facebook" aria-hidden /> Facebook</span>
      </div>
    </section>

    <section className="tool-card" aria-label="Analyze media">
      <div className="tabs" aria-label="Media input">
        <button type="button" aria-pressed={mode === "link"} disabled={busy || Boolean(polling)} onClick={() => setMode("link")}><Link2 size={17} /> Paste a link</button>
        <button type="button" aria-pressed={mode === "file"} disabled={busy || Boolean(polling)} onClick={() => setMode("file")}><Upload size={17} /> Upload a file</button>
      </div>
      <form onSubmit={analyze} className="tool-form">
        {mode === "link" ? <>
          <label htmlFor="media-url">Video URL</label>
          <div className="url-field">
            <Link2 size={19} aria-hidden />
            <input ref={urlRef} type="url" id="media-url" name="url" required placeholder="https://www.youtube.com/watch?v=…" maxLength={2048} value={url} onChange={(event) => setUrl(event.target.value)} />
            {url && <button className="icon-button clear" type="button" aria-label="Clear URL" onClick={() => { setUrl(""); urlRef.current?.focus(); }}><X size={16} /></button>}
            <button className="paste" type="button" onClick={paste}><Clipboard size={15} /> Paste</button>
          </div>
        </> : <>
          <label htmlFor="file-input">Video or audio file</label>
          <input ref={fileRef} id="file-input" className="visually-hidden" type="file" accept="video/*,audio/*,.mkv,.m4a,.flac" onChange={(event) => setFile(event.target.files?.[0])} />
          <button type="button" className="file-picker" onClick={() => fileRef.current?.click()}>
            <FileVideo size={22} /><span>{file ? file.name : "Choose a video or audio file"}</span><small>{file ? mb(file.size) : "Up to " + mb(maxBytes)}</small>
          </button>
        </>}
        <label className="permission"><input type="checkbox" required checked={authorized} onChange={(event) => setAuthorized(event.target.checked)} /> I have permission to download or process this media.</label>
        <button type="submit" className="primary" disabled={busy || Boolean(polling) || (mode === "file" && !file)}>
          {uploading ? "Uploading…" : mode === "link" ? "Analyze video" : "Analyze file"} <ArrowRight size={18} />
        </button>
        {uploading && <div className="progress-row"><progress max={100} value={uploadProgress ?? undefined} aria-label="Upload progress" /><button type="button" className="secondary" onClick={cancel}>Cancel upload</button></div>}
      </form>
      {error && <p className="message error" role="alert">{error}</p>}
    </section>

    {official && <section className="result-card" aria-live="polite">
      <h2>{official.platform} video</h2><p>{official.guidance}</p>
      <div className="result-actions">
        <a className="primary" href={official.official_url} target="_blank" rel="noreferrer">Official download options <ArrowRight size={17} /></a>
        <a className="secondary" href={official.source_url} target="_blank" rel="noreferrer">Open original</a>
        <button className="secondary" onClick={() => { setMode("file"); setOfficial(undefined); }}>Upload an exported file</button>
      </div>
    </section>}

    {job && <section className="result-card" aria-live="polite">
      {metadata && <>
        <div className="media-heading">
          {preview ? <div className="preview" style={{ backgroundImage: "url(" + preview + ")" }} aria-hidden /> :
            <div className="preview preview-empty" aria-hidden>{metadata.formats.some((option) => option.kind === "video") ? <Play size={24} /> : <Music2 size={24} />}</div>}
          <div><h2>{metadata.title}</h2><p>{[metadata.platform, duration(metadata.duration), mb(metadata.source_bytes) + " source", metadata.creator].filter(Boolean).join(" · ")}</p></div>
        </div>
        <label htmlFor="format">Download format</label>
        <select id="format" value={format || metadata.formats[0]?.id} disabled={Boolean(polling)} onChange={(event) => setFormat(event.target.value)}>
          {["video", "audio"].map((kind) => metadata.formats.some((option) => option.kind === kind) &&
            <optgroup key={kind} label={kind === "video" ? "Video" : "Audio"}>{metadata.formats.filter((option) => option.kind === kind)
              .map((option) => <option key={option.id} value={option.id}>{option.label}</option>)}</optgroup>)}
        </select>
      </>}
      {job.stage !== "analyzed" && <p role="status" className={job.error ? "error" : ""}>{job.error?.message || stageLabels[job.stage]}
        {polling && typeof job.percent === "number" ? " · " + Math.floor(job.percent) + "%" : ""}
        {job.bytes_per_second ? " · " + mb(job.bytes_per_second) + "/s" : ""}
        {typeof job.eta_seconds === "number" && job.eta_seconds > 0 ? " · about " + job.eta_seconds + "s left" : ""}
      </p>}
      {polling && <progress max={100} value={job.percent ?? undefined} aria-label="Media processing progress" />}
      <div className="result-actions">
        {job.download_ticket && job.stage === "ready" && <a className="primary" href={API + jobPath + "/download?ticket=" + encodeURIComponent(job.download_ticket)} rel="noreferrer">
          <ArrowDownToLine size={18} /> Save file
        </a>}
        {metadata && ["analyzed", "ready"].includes(job.stage) && <button className={job.stage === "analyzed" ? "primary" : "secondary"} disabled={busy} type="button" onClick={startDownload}>
          <ArrowDownToLine size={18} /> {job.stage === "analyzed" ? "Prepare download" : "Convert another format"}
        </button>}
        {(polling || metadata && !["failed", "cancelled"].includes(job.stage)) &&
          <button type="button" className="secondary" onClick={cancel}>{polling ? "Cancel" : "Delete temporary files"}</button>}
      </div>
    </section>}

    <section className="tips" aria-label="Formats and help">
      <div><span className="tile-icon"><Film size={18} /></span><div><h2>Video formats</h2><p>MP4 at source size or lower.</p></div></div>
      <div><span className="tile-icon"><Music2 size={18} /></span><div><h2>Audio formats</h2><p>MP3, M4A, or original audio when available.</p></div></div>
      <Link href="/help/"><div><h2>Need help?</h2><p>See supported links and file limits.</p></div><ArrowRight size={18} /></Link>
    </section>
  </main>;
}
