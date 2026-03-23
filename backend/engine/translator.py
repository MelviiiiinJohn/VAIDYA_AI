from langdetect import detect, DetectorFactory, LangDetectException
from groq import Groq
from config import settings
import logging

DetectorFactory.seed = 0
logger = logging.getLogger(__name__)

LANG_NAMES = {
    "en": "English", "hi": "Hindi", "mr": "Marathi",
    "bn": "Bengali", "ta": "Tamil", "te": "Telugu",
    "kn": "Kannada", "ml": "Malayalam", "gu": "Gujarati",
    "pa": "Punjabi"
}

PRESERVE_TERMS = {
    "vata", "pitta", "kapha", "prakriti", "ashwagandha", 
    "brahmi", "triphala", "tulsi", "neem", "guduchi"
}

class Translator:
    def __init__(self):
        self._client = None

    def _get_client(self):
        if self._client is None:
            self._client = Groq(api_key=settings.groq_api_key)
        return self._client

    def detect_language(self, text: str) -> str:
        """Detect language using langdetect."""
        try:
            if not text or len(text.strip()) < 3:
                return "en"
            lang = detect(text.strip())
            return lang.split("-")[0]
        except LangDetectException:
            return "en"

    def translate_to_english(self, text: str, source_lang: str) -> str:
        """Translate to English using Groq, preserving Sanskrit terms."""
        if source_lang == "en" or not text:
            return text
        try:
            terms_to_preserve = [t for t in PRESERVE_TERMS if t in text.lower()]
            preserve_msg = f" Preserve these terms: {', '.join(terms_to_preserve)}." if terms_to_preserve else ""
            
            prompt = (
                f"Translate the following text from {LANG_NAMES.get(source_lang, source_lang)} to English.{preserve_msg}\n"
                f"Return ONLY the translated text.\n\n"
                f"Text: {text}"
            )
            
            completion = self._get_client().chat.completions.create(
                model=settings.groq_model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=500,
            )
            return completion.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"Translation to English failed: {e}")
            return text

    def translate_from_english(self, text: str, target_lang: str) -> str:
        """Translate from English using Groq, preserving Sanskrit terms."""
        if target_lang == "en" or not text:
            return text
        try:
            terms_to_preserve = [t for t in PRESERVE_TERMS if t in text.lower()]
            preserve_msg = f" Preserve these terms: {', '.join(terms_to_preserve)}." if terms_to_preserve else ""
            
            prompt = (
                f"Translate the following text from English to {LANG_NAMES.get(target_lang, target_lang)}.{preserve_msg}\n"
                f"Return ONLY the translated text.\n\n"
                f"Text: {text}"
            )
            
            completion = self._get_client().chat.completions.create(
                model=settings.groq_model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=500,
            )
            return completion.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"Translation from English failed: {e}")
            return text

translator = Translator()
