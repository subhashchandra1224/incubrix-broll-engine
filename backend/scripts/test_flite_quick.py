import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['ENVIRONMENT'] = 'dev'
os.environ['TTS_PROVIDER'] = 'flite'
from app.config import reset_settings
reset_settings()
from app.providers.factory import get_tts_provider
tts = get_tts_provider()
result = tts.synthesize('Saving money starts with small decisions.')
print('Provider:', tts.name)
print('Duration:', result.duration)
print('Audio path:', result.audio_path)
print('File exists:', os.path.isfile(result.audio_path) if result.audio_path else False)
print('File size:', os.path.getsize(result.audio_path) if result.audio_path and os.path.isfile(result.audio_path) else 0)
print('test_data:', result.test_data)
print('Words:', len(result.words))
