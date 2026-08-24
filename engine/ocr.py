import hashlib
import re
import cv2
from rapidocr_onnxruntime import RapidOCR

class OCREngine:
    def __init__(self, provider="CPU"):
        # Initialize RapidOCR model with provider
        kwargs = {}
        if provider == "GPU (CUDA)":
            kwargs = {'text_det_use_cuda': True, 'text_rec_use_cuda': True, 'text_cls_use_cuda': True}
        elif provider == "GPU (DirectML)":
            kwargs = {'text_det_use_dml': True, 'text_rec_use_dml': True, 'text_cls_use_dml': True}
            
        self.ocr = RapidOCR(**kwargs)
        self.last_hash = None

    def process_image(self, img_array) -> str | None:
        """
        Process the image numpy array and return extracted text if it changed.
        Returns None if no text or if text hasn't changed.
        """
        # 1. Pre-process Image for Better OCR Accuracy
        # Convert to Grayscale
        if len(img_array.shape) == 3:
            if img_array.shape[2] == 4:
                gray = cv2.cvtColor(img_array, cv2.COLOR_BGRA2GRAY)
            else:
                gray = cv2.cvtColor(img_array, cv2.COLOR_BGR2GRAY)
        else:
            gray = img_array
            
        # Upscale 2.0x using INTER_CUBIC. 
        # This is CRITICAL for the AI to see spaces between words in condensed fonts.
        # (The cv2.resize function itself takes < 5 milliseconds. It is very fast.)
        h, w = gray.shape
        upscaled = cv2.resize(gray, (w * 2, h * 2), interpolation=cv2.INTER_CUBIC)
            
        # 2. Process with RapidOCR
        # use_cls=False saves ~30% performance. The 2x upscale only adds slight overhead to detection.
        ocr_result, _ = self.ocr(upscaled, use_det=True, use_cls=False, use_rec=True)
        
        if ocr_result is None or len(ocr_result) == 0:
            return None

        # Extract text blocks
        texts = [item[1] for item in ocr_result if item[1].strip()]
        extracted_text = " ".join(texts)
        
        if not extracted_text.strip():
            return None
            
        # 3. Post-process Text (Filters requested by user)
        import re
        import wordninja
        
        # Split camelCase accidentally merged by OCR (e.g., "TheFog" -> "The Fog")
        extracted_text = re.sub(r'([a-z])([A-Z])', r'\1 \2', extracted_text)
        
        # Wordninja: Split glued words like "Somuchrice" -> "So much rice"
        def split_glued(match):
            word = match.group(0)
            # Only apply to unusually long continuous alphabet blocks (more than 8 letters)
            if len(word) > 8:
                return " ".join(wordninja.split(word))
            return word
            
        extracted_text = re.sub(r'[a-zA-Z]+', split_glued, extracted_text)
        
        # Ensure space after comma
        extracted_text = extracted_text.replace(',', ', ')
        
        # Clean up multiple spaces
        extracted_text = re.sub(r' +', ' ', extracted_text).strip()
            
        # Normalize text to ignore punctuation jitter from OCR
        normalized_text = re.sub(r'[^a-zA-Z0-9]', '', extracted_text).lower()
        if not normalized_text:
            return None
            
        # Deduplication using MD5 on the normalized text
        current_hash = hashlib.md5(normalized_text.encode()).hexdigest()
        if current_hash == self.last_hash:
            return None  # Skip if unchanged
            
        self.last_hash = current_hash
        return extracted_text
