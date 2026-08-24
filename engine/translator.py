from deep_translator import GoogleTranslator, MyMemoryTranslator
from config import config

class TranslationEngine:
    _cached_argos_translation = None
    
    def __init__(self, source='en', target='th'):
        self.source = source
        self.target = target
        self.last_valid_translation = ""
        
        self.setup_argos()

    def normalize_thai_pronouns(self, text: str) -> str:
        """
        Safely replace gendered Thai pronouns with neutral ones by targeting common phrase patterns.
        This avoids the 'เส้นผม' -> 'เส้นฉัน' (hair -> my) replacement bug in Thai.
        """
        replacements = {
            # "I" replacements (ผม -> ฉัน)
            "ผมคิด": "ฉันคิด",
            "ผมจะ": "ฉันจะ",
            "ผมไม่": "ฉันไม่",
            "ผมรู้": "ฉันรู้",
            "ผมเห็น": "ฉันเห็น",
            "ผมเข้าใจ": "ฉันเข้าใจ",
            "ผมว่า": "ฉันว่า",
            "สำหรับผม": "สำหรับฉัน",
            "ตัวผม": "ตัวฉัน",
            "แต่ผม": "แต่ฉัน",
            "และผม": "และฉัน",
            
            # "You" replacements (นาย -> คุณ, แก -> คุณ)
            "พวกนาย": "พวกคุณ",
            "นายต้อง": "คุณต้อง",
            "นายจะ": "คุณจะ",
            "นายทำ": "คุณทำ",
            "ตัวนาย": "ตัวคุณ",
            "แต่นาย": "แต่คุณ",
            "พวกแก": "พวกคุณ",
            
            # "She/He" to "They" (เธอ -> เขา) - optional but useful
            "พวกเธอ": "พวกเขา",
        }
        
        for old_phrase, new_phrase in replacements.items():
            text = text.replace(old_phrase, new_phrase)
            
        return text

    def setup_argos(self):
        if TranslationEngine._cached_argos_translation:
            self.argos_translation = TranslationEngine._cached_argos_translation
            return
            
        print("[Translator] Initializing Argos Translate (Offline)...")
        try:
            import argostranslate.package
            import argostranslate.translate
            
            installed = argostranslate.translate.get_installed_languages()
            source_lang = next((lang for lang in installed if lang.code == self.source), None)
            target_lang = next((lang for lang in installed if lang.code == self.target), None)
            
            if not source_lang or not target_lang or source_lang.get_translation(target_lang) is None:
                print(f"[Translator] Downloading Argos offline model ({self.source}->{self.target}). This may take a minute...")
                argostranslate.package.update_package_index()
                available = argostranslate.package.get_available_packages()
                package_to_install = next(
                    filter(lambda x: x.from_code == self.source and x.to_code == self.target, available), None
                )
                if package_to_install:
                    argostranslate.package.install_from_path(package_to_install.download())
                    print("[Translator] Offline model downloaded successfully.")
                    installed = argostranslate.translate.get_installed_languages()
                    source_lang = next((lang for lang in installed if lang.code == self.source), None)
                    target_lang = next((lang for lang in installed if lang.code == self.target), None)
                else:
                    print(f"[Translator] Error: Argos model for {self.source}->{self.target} not found in index.")
                    return

            self.argos_translation = source_lang.get_translation(target_lang)
            TranslationEngine._cached_argos_translation = self.argos_translation
            print("[Translator] Argos Translate ready.")
        except Exception as e:
            print(f"[Translator] Failed to setup Argos Translate: {e}")

    def translate_local(self, text: str) -> str:
        if not text or not text.strip():
            return ""

        if not hasattr(self, '_local_cache'):
            self._local_cache = {}

        clean_key = text.strip()
        if clean_key in self._local_cache:
            return self._local_cache[clean_key]

        try:
            if hasattr(self, 'argos_translation') and self.argos_translation:
                translated = self.argos_translation.translate(clean_key)
                if translated:
                    translated = self.normalize_thai_pronouns(translated)
                    if len(self._local_cache) > 300:
                        self._local_cache.pop(next(iter(self._local_cache)))
                    self._local_cache[clean_key] = translated
                    self.last_valid_translation = translated
                    return translated
            else:
                print("[Translator] Argos is not ready.")
                return self.last_valid_translation
        except Exception as e:
            print(f"[Translator] Exception during local translation: {e}")
            return self.last_valid_translation
            
        return self.last_valid_translation
        
    def translate_google(self, text: str) -> str:
        if not text or not text.strip():
            return ""

        if not hasattr(self, '_google_cache'):
            self._google_cache = {}

        clean_key = text.strip()
        if clean_key in self._google_cache:
            return self._google_cache[clean_key]
                
        try:
            translator = GoogleTranslator(source=self.source, target=self.target)
            translated = translator.translate(clean_key)
            if translated:
                translated = self.normalize_thai_pronouns(translated)
                if len(self._google_cache) > 300:
                    self._google_cache.pop(next(iter(self._google_cache)))
                self._google_cache[clean_key] = translated
                self.last_valid_translation = translated
                return translated
        except Exception as e:
            print(f"[Translator] Exception during Google translation: {e}")
            return self.last_valid_translation
            
        return self.last_valid_translation
