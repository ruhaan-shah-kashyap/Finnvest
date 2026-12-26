"""Speak only an authenticated user's saved Finny replies, using a dedicated local neural speech model."""
import asyncio
import io
import base64
import wave
import json
import subprocess
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from .. import models, security
from ..database import get_db

router = APIRouter(prefix='/chat', tags=['Finny voice'])
voice_throttle = security.Throttle(limit=12, window_s=60)


ROOT = Path(__file__).resolve().parents[2]
VOICE_PYTHON = ROOT / '.venv-voice' / 'bin' / 'python'
speech_slots = asyncio.Semaphore(1)


def installed_voices():
    folder = ROOT / 'models' / 'finny-voice'
    if not VOICE_PYTHON.is_file() or not all((folder/name).is_file() for name in ('kokoro-v1.0.onnx', 'voices-v1.0.bin')):
        return []
    return [
        {'id':'af_heart', 'name':'Finny · Warm', 'language':'en-US', 'source':'neural'},
        {'id':'am_michael', 'name':'Finny · Calm', 'language':'en-US', 'source':'neural'},
    ]


def synthesize(text, voice):
    result = subprocess.run([str(VOICE_PYTHON), str(ROOT/'app'/'voice_worker.py')],
                            input=json.dumps({'text':text, 'voice':voice}).encode(),
                            capture_output=True, timeout=120, check=True)
    payload = json.loads(result.stdout)
    audio = base64.b64decode(payload['audio'], validate=True)
    with wave.open(io.BytesIO(audio)) as wav:
        if wav.getnframes() == 0:
            raise ValueError('No voice audio was produced')
    return audio, payload['cues']


@router.get('/voices')
async def voices(user: models.User = Depends(security.authenticated_user)):
    found = await asyncio.to_thread(installed_voices)
    return {'voices':found, 'default':found[0]['id'] if found else None, 'message':None if found else 'Run SETUP-FINNY-VOICE-MAC.command in your Finnvest folder, then restart Finnvest.'}


class SpeechIn(BaseModel):
    voice: str = Field(min_length=1, max_length=80)


@router.post('/{response_id}/speech')
async def speech(response_id: int, body: SpeechIn, user: models.User = Depends(security.authenticated_user),
                 db: Session = Depends(get_db)):
    row = db.query(models.FinnyExchange).filter_by(id=response_id,user_id=user.id).first()
    if row is None:
        raise HTTPException(404,'Finny response not found')
    found = await asyncio.to_thread(installed_voices)
    if body.voice not in {v['id'] for v in found}:
        raise HTTPException(422,'That voice is unavailable. Set up Finny’s natural voice and restart Finnvest.')
    voice_throttle.check(str(user.id)); voice_throttle.hit(str(user.id))
    try:
        if speech_slots.locked():
            raise HTTPException(429, 'Finny is already preparing speech. Try again in a moment.')
        async with speech_slots:
            audio, cues = await asyncio.to_thread(synthesize,row.reply[:6000],body.voice)
    except (OSError, subprocess.SubprocessError, ValueError, wave.Error) as exc:
        raise HTTPException(503,'Finny’s natural voice could not play. Run SETUP-FINNY-VOICE-MAC.command, restart Finnvest, and try again.') from exc
    return JSONResponse({'audio':base64.b64encode(audio).decode(), 'cues':cues, 'mime_type':'audio/wav'},headers={'Cache-Control':'no-store'})
