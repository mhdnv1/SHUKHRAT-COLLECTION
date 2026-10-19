"""Optimize new uploads; preserve the original on errors or when conversion is larger."""
import logging
import shutil
import subprocess
import tempfile
from io import BytesIO
from pathlib import Path
from django.core.files.base import ContentFile
from PIL import Image, ImageOps

logger=logging.getLogger(__name__)

def optimize_upload(upload,kind='image'):
    try:
        upload.seek(0)
        if kind=='image':
            with Image.open(upload) as source:
                if getattr(source,'is_animated',False):return upload
                image=ImageOps.exif_transpose(source)
                image.thumbnail((2000,2000),Image.Resampling.LANCZOS)
                image=image.convert('RGBA' if 'A' in image.getbands() or 'transparency' in image.info else 'RGB')
                out=BytesIO();image.save(out,format='WEBP',quality=90,method=6)
                payload=out.getvalue();suffix='.webp'
        else:
            encoder=shutil.which('ffmpeg')
            if not encoder:
                logger.warning('Video optimization unavailable: ffmpeg not installed; keeping original')
                return upload
            with tempfile.TemporaryDirectory(prefix='shukhrat-media-') as directory:
                source=Path(directory)/('input'+Path(upload.name).suffix.lower())
                with source.open('wb') as stream:
                    for chunk in upload.chunks():stream.write(chunk)
                target=Path(directory)/'output.mp4'
                subprocess.run([encoder,'-nostdin','-hide_banner','-loglevel','error','-y','-i',str(source),'-map','0:v:0','-map','0:a:0?',
                    '-vf','scale=w=min(1920\\,iw):h=min(1920\\,ih):force_original_aspect_ratio=decrease:force_divisible_by=2',
                    '-c:v','libx264','-crf','20','-preset','fast','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart',str(target)],
                    check=True,timeout=50,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                payload=target.read_bytes();suffix='.mp4'
        if len(payload)>=upload.size:return upload
        return ContentFile(payload,name=Path(upload.name).stem+suffix)
    except (OSError,ValueError,Image.DecompressionBombError,subprocess.SubprocessError):
        logger.warning('Media optimization failed; keeping original',exc_info=True)
        return upload
    finally:
        upload.seek(0)
