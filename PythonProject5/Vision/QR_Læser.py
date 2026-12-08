import time

import cv2
import numpy as np

# ---------------- Indstillinger ----------------
QR_EVERY_N_FRAMES = 3                             # afkod kun hvert n'te billede (afkodning er langsom)
QR_COLOR = (0, 255, 255)                          # gul (BGR)
# ------------------------------------------


class QRReader:
    def __init__(self):
        self.detector = cv2.QRCodeDetector()      # OpenCVs indbyggede QR-detektor/afkoder
        self.results = []                         # seneste (tekst, hjørner), genbruges mellem afkodningsbilleder
        self.frame_count = 0                      # tæller billeder til QR_EVERY_N_FRAMES
        # Senest afkodede kode. Deles med PLC-modulet (kun læsning dér).
        # text = cifrene, product = produktet koden sidder på (eller None), time = hvornår den sidst blev set
        self.state = {"text": "", "product": None, "time": 0.0}

    def process(self, color_image, hulls, output):
        """Afkod QR-koder, tegn dem på `output` og opdater self.state."""
        # ---------- Afkod ----------
        # Kør kun den langsomme afkodning hvert n'te billede; de andre billeder genbruger det seneste resultat
        if self.frame_count % QR_EVERY_N_FRAMES == 0:
            self.results = self._read(color_image)
        self.frame_count += 1

        # ---------- Håndter hver kode ----------
        for text, pts in self.results:
            cx, cy = pts.mean(axis=0)             # kodens midtpunkt (gennemsnit af de 4 hjørner)
            on_product = self._product_at(hulls, cx, cy)   # hvilket produkt sidder koden på?

            # tegn kodens kontur og dens tekst over den
            x, y = pts.min(axis=0).astype(int)    # kodens øverste venstre hjørne, bruges som tekstposition
            label = f"QR: {text}" + (f"  [on {on_product}]" if on_product else "")
            cv2.polylines(output, [pts.astype(np.int32)], True, QR_COLOR, 3)
            cv2.putText(output, label, (x, max(20, y - 10)),   # max() holder teksten inde i billedet
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, QR_COLOR, 2)

            # husk denne kode og tidspunktet, så PLC-modulet kan tjekke hvor frisk den er
            self.state.update(text=text, product=on_product, time=time.time())

    def _read(self, color_image):
        """Returner [(tal, hjørnepunkter)] for hver QR-kode der kun består af cifre."""
        gray = cv2.cvtColor(color_image, cv2.COLOR_BGR2GRAY)   # gråtoner er nok til QR-koder
        try:
            ok, texts, points, _ = self.detector.detectAndDecodeMulti(gray)   # finder flere koder på én gang
        except cv2.error:                         # OpenCV kan fejle på mærkelige billeder; behandl som "ingen kode"
            return []
        if not ok:                                # intet fundet
            return []

        results = []
        for text, pts in zip(texts, points):
            text = text.strip()
            # isascii() er nødvendig fordi isdigit() også accepterer andre skrifttypers cifre
            if text.isascii() and text.isdigit():
                results.append((text, pts))
        return results

    @staticmethod
    def _product_at(hulls, x, y):
        """Navn på produktet hvis kontur indeholder punktet, ellers None."""
        for name, hull in hulls.items():
            # >= 0 betyder at punktet er inde i eller præcis på konturen
            if cv2.pointPolygonTest(hull, (float(x), float(y)), False) >= 0:
                return name
        return None
