import time

import cv2
import numpy as np

# ---------------- Settings ----------------
QR_EVERY_N_FRAMES = 3                             # only decode every n-th frame (decoding is slow)
QR_COLOR = (0, 255, 255)                          # yellow (BGR)
# ------------------------------------------


class QRReader:
    def __init__(self):
        self.detector = cv2.QRCodeDetector()      # OpenCV's built-in QR detector/decoder
        self.results = []                         # last (text, corners) results, reused between decode frames
        self.frame_count = 0                      # counts frames for QR_EVERY_N_FRAMES
        # Latest decoded code. Shared with the PLC module (read-only there).
        # text = the digits, product = product the code sits on (or None), time = when it was last seen
        self.state = {"text": "", "product": None, "time": 0.0}

    def process(self, color_image, hulls, output):
        """Decode QR codes, draw them on `output` and update self.state."""
        # ---------- Decode ----------
        # Only run the slow decoding every n-th frame; other frames reuse the last result
        if self.frame_count % QR_EVERY_N_FRAMES == 0:
            self.results = self._read(color_image)
        self.frame_count += 1

        # ---------- Handle each code ----------
        for text, pts in self.results:
            cx, cy = pts.mean(axis=0)             # centre of the code (average of its 4 corners)
            on_product = self._product_at(hulls, cx, cy)   # which product is the code on?

            # draw the code outline and its label above it
            x, y = pts.min(axis=0).astype(int)    # top-left of the code, used as label position
            label = f"QR: {text}" + (f"  [on {on_product}]" if on_product else "")
            cv2.polylines(output, [pts.astype(np.int32)], True, QR_COLOR, 3)
            cv2.putText(output, label, (x, max(20, y - 10)),   # max() keeps the text inside the image
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, QR_COLOR, 2)

            # remember this code and the time, so the PLC module can check how fresh it is
            self.state.update(text=text, product=on_product, time=time.time())

    def _read(self, color_image):
        """Return [(number, corner points)] for every QR code that is only digits."""
        gray = cv2.cvtColor(color_image, cv2.COLOR_BGR2GRAY)   # grayscale is enough for QR codes
        try:
            ok, texts, points, _ = self.detector.detectAndDecodeMulti(gray)   # finds several codes at once
        except cv2.error:                         # OpenCV can throw on odd images; treat as "no code"
            return []
        if not ok:                                # nothing found
            return []

        results = []
        for text, pts in zip(texts, points):
            text = text.strip()
            # isascii() is needed because isdigit() also accepts other scripts' digits
            if text.isascii() and text.isdigit():
                results.append((text, pts))
        return results

    @staticmethod
    def _product_at(hulls, x, y):
        """Name of the product whose outline contains the point, or None."""
        for name, hull in hulls.items():
            # >= 0 means the point is inside or exactly on the outline
            if cv2.pointPolygonTest(hull, (float(x), float(y)), False) >= 0:
                return name
        return None
