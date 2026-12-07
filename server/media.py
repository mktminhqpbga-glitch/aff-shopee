import io
import json
import subprocess
from pathlib import Path
from PIL import Image, ImageOps
from .store import MEDIA, uid


def file_path(name):
    if not name or Path(name).name != name:
        raise ValueError('Tệp không hợp lệ.')
    path = MEDIA / name
    if not path.is_file():
        raise ValueError('Không tìm thấy tệp tư liệu.')
    return path


def probe(path):
    result = subprocess.run(['ffprobe', '-v', 'error', '-show_format', '-show_streams', '-of', 'json', str(path)],
                            capture_output=True, timeout=30)
    if result.returncode:
        raise ValueError('Tệp âm thanh hoặc video không đọc được.')
    return json.loads(result.stdout)


def save_asset(data, kind):
    if len(data) > 40 * 1024 * 1024:
        raise ValueError('Mỗi tư liệu tối đa 40 MB.')
    name = uid('asset') + ('.png' if kind == 'image' else '.mp3')
    path = MEDIA / name
    try:
        if kind == 'image':
            with Image.open(io.BytesIO(data)) as source:
                if source.width * source.height > 40_000_000:
                    raise ValueError('Ảnh quá lớn.')
                image = ImageOps.exif_transpose(source).convert('RGB')
                image.thumbnail((2048, 2048))
                image.save(path, 'PNG')
        elif kind == 'audio':
            source = MEDIA / (uid('source') + '.audio')
            try:
                source.write_bytes(data)
                metadata = probe(source)
                if not any(s['codec_type'] == 'audio' for s in metadata['streams']):
                    raise ValueError('Tệp cần có âm thanh.')
                if float(metadata['format']['duration']) > 120:
                    raise ValueError('Âm thanh mỗi cảnh tối đa 120 giây.')
                subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(source),
                                '-vn', '-c:a', 'libmp3lame', '-ar', '44100', str(path)],
                               check=True, capture_output=True, timeout=60)
            finally:
                source.unlink(missing_ok=True)
        else:
            raise ValueError('Loại tư liệu không hợp lệ.')
    except Exception:
        path.unlink(missing_ok=True)
        raise ValueError('Tư liệu không hợp lệ. Dùng ảnh PNG/JPEG/WebP hoặc audio tối đa 120 giây.')
    return name


def srt_time(value):
    ms = round(value * 1000)
    return f'{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}'


def render(item, work):
    work.mkdir(parents=True, exist_ok=True)
    segments = []
    subtitle_parts = []
    elapsed = 0
    for index, scene in enumerate(item['scenes']):
        image = file_path(scene.get('image'))
        audio = None if item.get('silent') else file_path(scene.get('audio'))
        duration = float(scene.get('duration', 4))
        if audio:
            duration = max(duration, float(probe(audio)['format']['duration']))
        if not 1 <= duration <= 120:
            raise ValueError('Thời lượng cảnh cần trong khoảng 1–120 giây.')
        output = work / f'{index}.mp4'
        command = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-loop', '1', '-i', str(image)]
        if audio:
            command += ['-i', str(audio)]
        else:
            command += ['-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo']
        command += ['-vf', 'scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2:color=0x132d2b,setsar=1',
                    '-t', str(duration), '-r', '24', '-c:v', 'libx264', '-preset', 'ultrafast', '-threads', '2', '-pix_fmt', 'yuv420p',
                    '-af', 'apad', '-ar', '44100', '-ac', '2', '-c:a', 'aac', '-shortest', str(output)]
        subprocess.run(command, check=True, capture_output=True, timeout=240)
        segments.append(output)
        subtitle_parts.append(f'{index + 1}\n{srt_time(elapsed)} --> {srt_time(elapsed + duration)}\n{scene["text"].replace(chr(10), " ")}\n')
        elapsed += duration
    subtitles = work / 'captions.srt'
    subtitles.write_text('\n'.join(subtitle_parts), encoding='utf-8')
    listing = work / 'segments.txt'
    listing.write_text('\n'.join(f"file '{p.name}'" for p in segments))
    name = uid('video') + '.mp4'
    target = MEDIA / name
    # File paths consist solely of server-generated IDs.
    filters = f"subtitles={subtitles}:force_style='FontName=DejaVu Sans,FontSize=20,PrimaryColour=&H00FFFFFF,Outline=2,MarginV=65'"
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(listing),
                    '-vf', filters, '-c:v', 'libx264', '-preset', 'fast', '-threads', '2', '-c:a', 'aac', '-movflags', '+faststart', str(target)],
                   check=True, capture_output=True, timeout=300)
    metadata = probe(target)
    if not any(s['codec_type'] == 'video' for s in metadata['streams']):
        raise ValueError('Đầu ra thiếu video.')
    return name
