import hashlib
import re
import cv2
import wordninja
from rapidocr_onnxruntime import RapidOCR

class OCREngine:
    def __init__(self, provider="CPU"):
        kwargs = {
            'det_limit_side_len': 736,
            'det_limit_type': 'max',
            'det_db_unclip_ratio': 1.5,
            'intra_op_num_threads': 4
        }
        if provider == "GPU (CUDA)":
            kwargs.update({'text_det_use_cuda': True, 'text_rec_use_cuda': True, 'text_cls_use_cuda': True})
        elif provider == "GPU (DirectML)":
            kwargs.update({'text_det_use_dml': True, 'text_rec_use_dml': True, 'text_cls_use_dml': True})
            
        self.ocr = RapidOCR(**kwargs)
        self.last_hash = None

    def process_image(self, img_array) -> str | None:
        if img_array is None or img_array.size == 0:
            return None

        # 1. Pre-process Image for Better OCR Accuracy
        # Ensure 3 channels for RapidOCR
        if len(img_array.shape) == 2:
            base_img = cv2.cvtColor(img_array, cv2.COLOR_GRAY2BGR)
        elif img_array.shape[2] == 4:
            base_img = cv2.cvtColor(img_array, cv2.COLOR_BGRA2BGR)
        else:
            base_img = img_array
            
        # 2.0x Upscale (Maintained as requested for optimal word space separation)
        h, w = base_img.shape[:2]
        upscaled = cv2.resize(base_img, (w * 2, h * 2), interpolation=cv2.INTER_CUBIC)
            
        # 2. Fast RapidOCR Processing
        ocr_result, _ = self.ocr(upscaled, use_det=True, use_cls=False, use_rec=True)
        if not ocr_result:
            return None

        # Extract text blocks
        texts = [item[1] for item in ocr_result if item[1].strip()]
        extracted_text = " ".join(texts)
        if not extracted_text.strip():
            return None
            
        # 3. Fast Post-process Text Filters
        extracted_text = re.sub(r'([a-z])([A-Z])', r'\1 \2', extracted_text)
        
        def split_glued(match):
            word = match.group(0)
            if len(word) > 8:
                return " ".join(wordninja.split(word))
            return word
            
        extracted_text = re.sub(r'[a-zA-Z]+', split_glued, extracted_text)
        extracted_text = extracted_text.replace(',', ', ')
        extracted_text = re.sub(r' +', ' ', extracted_text).strip()
            
        # 4. Normalize and Hash Deduplication
        normalized_text = re.sub(r'[^a-zA-Z0-9]', '', extracted_text).lower()
        if not normalized_text:
            return None
            
        current_hash = hashlib.md5(normalized_text.encode()).hexdigest()
        if current_hash == self.last_hash:
            return None
            
        self.last_hash = current_hash
        return extracted_text
