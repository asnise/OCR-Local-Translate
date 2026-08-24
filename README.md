# Game Subtitle Translator (EN -> TH)

แอปพลิเคชันสำหรับแปลภาษาในเกมแบบ Real-time จากภาษาอังกฤษเป็นภาษาไทย โดยใช้เทคนิคการจับภาพหน้าจอ (Screen Capture) ผสานกับระบบรู้จำตัวอักษร (OCR) และ Google Translate API

## วิธีการใช้งาน (How to Use)
1. เปิดโปรแกรมด้วยคำสั่ง `python main.py`
2. จะปรากฏ "กรอบหน้าต่างโปร่งใส" (Floating Box) ขึ้นมาบนหน้าจอ
3. **เลื่อนและปรับขนาดกรอบ** ให้ครอบพอดีกับบริเวณที่มีข้อความภาษาอังกฤษในเกม (เช่น กล่องซับไตเติ้ลสนทนา)
4. สามารถปรับ **การจัดตำแหน่งข้อความ (Alignment: Center/Left/Right)** และ **ขนาดตัวอักษร (Font Size)** ได้ที่แถบควบคุมด้านบน
5. กดปุ่ม **Start** (สีเขียว)
6. โปรแกรมจะเริ่มอ่านข้อความในกรอบและแสดงคำแปลภาษาไทยที่ขอบล่างของหน้าต่างแบบเรียลไทม์!

---

## หลักการทำงานของโปรแกรม (How it Works)

โปรแกรมนี้ถูกออกแบบมาให้มีการแบ่งการทำงานแบบ Multi-threading โดยแยก **UI Thread** (จัดการหน้าต่างและการแสดงผล) ออกจาก **Worker Thread** (จัดการการแคปจอและแปล) เพื่อให้สามารถแคปจอได้อย่างต่อเนื่องโดยที่ UI ไม่ค้างหรือกระตุก

### Data Flow Diagram

```mermaid
sequenceDiagram
    participant User
    participant UI as "Main Window (PyQt6)"
    participant Thread as "Capture Thread"
    participant Capture as "Screen Capture (BetterCam/MSS)"
    participant OCR as "RapidOCR"
    participant Trans as "Deep-Translator"

    User->>UI: Adjust Frame & Click "Start"
    UI->>Thread: Start translation loop with exact Capture Region (QRect)
    
    loop Every 150ms
        Thread->>Capture: Grab pixels inside QRect
        Capture-->>Thread: Return Image (NumPy Array)
        
        Thread->>OCR: Process Image (Extract Text)
        OCR-->>Thread: Return English Text
        
        opt If text has changed (MD5 Hash Check prevents spamming API)
            Thread->>Trans: Translate Request (EN -> TH)
            Trans-->>Thread: Return Thai Text
            Thread->>UI: Emit Signal `subtitle_ready`
            UI->>User: Render Thai text on Subtitle Label
        end
    end
    
    User->>UI: Click "Stop" or "X"
    UI->>Thread: Terminate loop gracefully
```

### เจาะลึกแต่ละส่วนประกอบ (Key Components)

1. **Floating Box UI (`main_window.py`)** 
   - สร้างโดย PyQt6 โดยเจาะจงให้พื้นที่ตรงกลางโปร่งใส (Transparent)
   - มีการคำนวณ `geometry()` เพื่อเว้นแถบปุ่มกดด้านบน และเว้นข้อความแปลด้านล่าง **ทำให้ OCR ไม่เผลอแคปหน้าจอติดตัวอักษรของตัวเอง** ไปแปลซ้ำซ้อน

2. **Screen Capture Engine (`capture.py`)** 
   - ทำงานวนลูปอยู่ใน `QThread` ทุกๆ 150 milliseconds
   - พยายามใช้ `BetterCam` เป็นตัวเลือกแรก เพราะดึงภาพผ่าน Windows DXGI (Desktop Duplication API) ซึ่งไวและกิน CPU น้อยมาก 
   - หากผู้ใช้ไม่มีอุปกรณ์ที่รองรับ จะสลับไปใช้ `mss` อัตโนมัติ (Fallback)

3. **OCR Engine (`ocr.py`)** 
   - ใช้โมเดล `rapidocr-onnxruntime` เป็น AI สำหรับอ่านตัวอักษรจากภาพแบบออฟไลน์
   - **ระบบ Deduplication:** มีกลไกเข้ารหัส (Hashing) ข้อความที่อ่านได้ด้วย MD5 เพื่อเปรียบเทียบกับข้อความก่อนหน้า หากเป็นข้อความเดิม โปรแกรมจะไม่ส่งไปแปลซ้ำเพื่อประหยัดโควต้า API

4. **Translator Engine (`translator.py`)** 
   - ใช้ไลบรารี `deep-translator` ส่งข้อความไปแปลผ่าน Google Translate API แบบรวดเร็ว
   - มีระบบดักจับ Error กรณี OCR แคปเจอสัญลักษณ์ขยะ (Garbage Code) โดยจะทำตัวเงียบๆ (Silent Ignore) เพื่อไม่ให้กระทบประสบการณ์ผู้ใช้
