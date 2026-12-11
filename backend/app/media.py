import asyncio
import json
import math
import re
from pathlib import Path

from .sources import MediaError

RESOLUTIONS = (360, 480, 720, 1080, 1440, 2160)
AUDIO_RATES = (128, 192, 320)
INPUT_FLAGS = [
    "-protocol_whitelist", "file,pipe", "-format_whitelist",
    "mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,mp3,wav,flac,ogg,aac",
    "-probesize", "10000000", "-analyzeduration", "5000000",
]
VIDEO_CODECS = {"h264", "hevc", "av1", "vp8", "vp9", "mpeg4", "mjpeg", "prores", "theora"}
AUDIO_CODECS = {"aac", "mp3", "opus", "vorbis", "flac", "alac", "pcm_s16le", "pcm_s24le", "pcm_f32le"}


async def run(args: list[str], deadline: float, cwd: Path, *, tick=None, reserve=None):
    process = await asyncio.create_subprocess_exec(
        *args, cwd=cwd, stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
    )
    result = bytearray()
    try:
        async with asyncio.timeout(deadline):
            while line := await process.stdout.readline():
                if tick:
                    tick(line)
                else:
                    result.extend(line)
                    if len(result) > 1_000_000:
                        raise MediaError("INVALID_MEDIA", "Media metadata exceeds allowed limits.")
                if reserve:
                    reserve()
            if await process.wait():
                raise MediaError("INVALID_MEDIA", "FFmpeg could not read or process this media.")
    except TimeoutError:
        raise MediaError("MEDIA_TIMEOUT", "Media processing exceeded its time limit.", 504) from None
    except ValueError:
        raise MediaError("INVALID_MEDIA", "Media metadata exceeds allowed limits.") from None
    finally:
        if process.returncode is None:
            try:
                process.kill()
            except ProcessLookupError:
                pass
            await process.communicate()
    return bytes(result)


def number(value, default=0.0):
    try:
        result = float(value)
        return result if math.isfinite(result) and result >= 0 else default
    except (TypeError, ValueError):
        return default


async def probe(path: Path, limit: int):
    raw = await run([
        "ffprobe", "-v", "error", "-max_alloc", "67108864", *INPUT_FLAGS,
        "-show_entries", "format=duration,format_name,bit_rate:format_tags=title,artist,author,creator,copyright:"
        "stream=index,codec_name,codec_type,width,height,pix_fmt,channels,bit_rate,avg_frame_rate:stream_disposition=attached_pic:"
        "stream_side_data=rotation",
        "-of", "json", path.name,
    ], 15, path.parent)
    data = json.loads(raw)
    info = data.get("format", {})
    duration = number(info.get("duration"))
    if duration <= 0:
        raise MediaError("INVALID_MEDIA", "A finite media duration could not be verified.")
    if duration > limit + 0.1:
        raise MediaError("DURATION_LIMIT", f"Media must be {limit // 60} minutes or shorter.")
    video = next((s for s in data.get("streams", []) if s["codec_type"] == "video"
                  and not s.get("disposition", {}).get("attached_pic")), None)
    audio = next((s for s in data.get("streams", []) if s["codec_type"] == "audio"), None)
    if not video and not audio:
        raise MediaError("INVALID_MEDIA", "No audio or video stream was found.")
    if video:
        width, height = video.get("width", 0), video.get("height", 0)
        frames, _, denominator = video.get("avg_frame_rate", "0/1").partition("/")
        frame_rate = number(frames) / (number(denominator) or 1)
        if video.get("codec_name") not in VIDEO_CODECS or not 0 < width * height <= 4096 * 2160 or max(width, height) > 4096 or frame_rate > 120:
            raise MediaError("UNSUPPORTED_MEDIA", "The video codec, frame size or frame rate is unsupported.")
    if audio and (audio.get("codec_name") not in AUDIO_CODECS or not 0 < audio.get("channels", 0) <= 8):
        raise MediaError("UNSUPPORTED_MEDIA", "The audio codec or channel count is unsupported.")
    return info, duration, video, audio


def dimensions(video):
    width, height = video["width"], video["height"]
    if any(int(number(abs(side.get("rotation", 0)))) % 180 == 90 for side in video.get("side_data_list", [])):
        return height, width
    return width, height


def inspect_formats(info, video, audio):
    options = []
    if video:
        width, height = dimensions(video)
        options.append({"id": "mp4-original", "label": f"MP4 · source size ({width}×{height})", "kind": "video"})
        for resolution in RESOLUTIONS:
            if resolution < min(width, height):
                options.append({"id": f"mp4-{resolution}", "label": f"MP4 · {resolution}p", "kind": "video"})
    if audio:
        options.append({"id": "m4a", "label": "M4A · AAC", "kind": "audio"})
        known_rate = number(audio.get("bit_rate"))
        for rate in AUDIO_RATES:
            if rate == 128 or known_rate >= rate * 1000:
                options.append({"id": f"mp3-{rate}", "label": f"MP3 · {rate} kbps target", "kind": "audio"})
        if info.get("format_name") in {"mp3", "wav", "flac", "ogg", "aac"} and not video:
            options.append({"id": "audio-original", "label": "Original audio file", "kind": "audio"})
        elif audio.get("codec_name") in {"aac", "alac", "mp3"}:
            options.append({"id": "audio-copy", "label": "Original audio stream", "kind": "audio"})
    return options


async def thumbnail(source: Path, output: Path, video):
    await run([
        "ffmpeg", "-nostdin", "-v", "error", "-max_alloc", "67108864", "-threads", "2",
        "-filter_threads", "1", *INPUT_FLAGS, "-i", source.name, "-map", f"0:{video['index']}",
        "-frames:v", "1", "-vf", "scale=480:480:force_original_aspect_ratio=decrease",
        "-threads", "1", "-f", "image2", "-update", "1", output.name,
    ], 8, source.parent)


def audio_filter(audio):
    rate = int(number(audio.get("bit_rate")))
    return ["-b:a", str(min(rate, 160000) if rate else 128000), "-ac", str(min(audio["channels"], 2))]


async def verify_playback(path: Path, video, audio):
    streams = [stream for stream in (video, audio) if stream]
    mapping = [arg for stream in streams for arg in ("-map", f"0:{stream['index']}")]
    await run([
        "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-max_alloc", "67108864",
        "-threads", "2", *INPUT_FLAGS, "-i", path.name, *mapping, "-f", "null", "-",
    ], 90, path.parent)


async def convert(source: Path, key: str, details, settings, update):
    info, duration, video, audio = details
    args = [
        "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-max_alloc", "67108864",
        "-threads", "2", "-filter_threads", "2", *INPUT_FLAGS, "-i", source.name,
        "-map_metadata", "-1", "-map_chapters", "-1", "-sn", "-dn",
    ]
    tags = {k.lower(): str(v)[:300] for k, v in info.get("tags", {}).items()}
    for tag in ("title", "artist", "author", "creator", "copyright"):
        if tag in tags:
            args.extend(["-metadata", f"{tag}={tags[tag].replace(chr(0), '')}"])

    if key == "audio-original":
        await verify_playback(source, video, audio)
        return source, info["format_name"]
    if key.startswith("mp4-"):
        extension = "mp4"
        args += ["-map", f"0:{video['index']}", "-c:v", "libx264", "-threads:v", "2",
                 "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p"]
        width, height = dimensions(video)
        if key == "mp4-original" and video["codec_name"] == "h264" and video.get("pix_fmt") == "yuv420p":
            args += ["-c:v", "copy"]
        else:
            if key != "mp4-original":
                target = int(key.split("-")[1])
                w, h = ("-2", str(target)) if width >= height else (str(target), "-2")
            else:
                w, h = "trunc(iw/2)*2", "trunc(ih/2)*2"
            args += ["-vf", f"scale={w}:{h}"]
        if audio:
            args += ["-map", f"0:{audio['index']}", "-c:a", "copy"] if audio["codec_name"] == "aac" else [
                "-map", f"0:{audio['index']}", "-c:a", "aac", *audio_filter(audio),
            ]
    else:
        args += ["-map", f"0:{audio['index']}", "-vn"]
        if key == "audio-copy":
            extension = "mp3" if audio["codec_name"] == "mp3" else "m4a"
            args += ["-c:a", "copy"]
        elif key == "m4a":
            extension = "m4a"
            args += ["-c:a", "copy"] if audio["codec_name"] == "aac" else ["-c:a", "aac", *audio_filter(audio)]
        else:
            extension = "mp3"
            args += ["-c:a", "libmp3lame", "-ac", str(min(audio["channels"], 2)), "-b:a", key.split("-")[1] + "k"]
    if extension in {"mp4", "m4a"}:
        args += ["-movflags", "+faststart"]
    output = source.parent / f"result.{extension}"

    def tick(line):
        match = re.fullmatch(rb"out_time_us=([0-9]+)\n", line)
        if match:
            update(min(99, int(match[1]) * 100 / (duration * 1_000_000)))

    await run(
        [*args, "-fs", str(settings.max_bytes), "-progress", "pipe:1", "-nostats", output.name],
        settings.process_timeout, source.parent, tick=tick,
    )
    _, output_duration, output_video, output_audio = await probe(output, settings.max_seconds)
    if (not 0 < output.stat().st_size <= settings.max_bytes
        or abs(output_duration - duration) > max(0.5, min(2, duration * 0.02))
        or bool(output_video) != (extension == "mp4")
        or bool(output_audio) != bool(audio)
        or (output_video and any(a > b for a, b in zip(dimensions(output_video), dimensions(video))))):
        raise MediaError("OUTPUT_INVALID", "The result failed media verification or exceeded the file limit.")
    if output_video and key != "mp4-original" and min(dimensions(output_video)) != int(key.split("-")[1]):
        raise MediaError("OUTPUT_INVALID", "The result did not match the selected resolution.")
    await verify_playback(output, output_video, output_audio)
    return output, extension
