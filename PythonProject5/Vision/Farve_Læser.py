import cv2
import numpy as np


def odd(n):
    """Kernestørrelser skal være ulige tal."""
    n = int(n)
    return n if n % 2 == 1 else n + 1


class ColorDetector:
    def __init__(self, width):
        # ---------------- Indstillinger ----------------
        self.scale = width / 640                     # værdierne herunder er tunet til 640 px bredde
        self.min_area = int(3000 * self.scale ** 2)  # mindste område der tæller som et produkt
        self.blur_size = odd(7 * self.scale)         # sløringskernen, fjerner kamerastøj
        self.open_size = odd(5 * self.scale)         # kerne der fjerner små pletter

        self.products = {
            "PCB": {
                "lower": np.array([45, 60, 25]),     # laveste HSV-værdi
                "upper": np.array([92, 255, 200]),   # højeste HSV-værdi
                "draw": (0, 200, 0),                 # tegnefarve (BGR)
                "close_size": odd(25 * self.scale),  # stor: fylder huller mellem komponenter
            },
            "Kasse": {
                "lower": np.array([100, 130, 60]),   # laveste HSV-værdi
                "upper": np.array([128, 255, 255]),  # højeste HSV-værdi
                "draw": (255, 100, 0),               # tegnefarve (BGR)
                "close_size": odd(9 * self.scale),   # lille: kassen har ingen huller
            },
        }
        # ------------------------------------------

    def _get_mask(self, hsv, product):
        """Binær maske for ét produkt: farveområde, fjern pletter, fyld huller."""
        # hvid hvor pixelfarven er inden for HSV-området
        mask = cv2.inRange(hsv, product["lower"], product["upper"])

        # opening fjerner små pletter
        open_kernel = np.ones((self.open_size, self.open_size), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, open_kernel)

        # closing fylder små huller og mellemrum
        close_kernel = np.ones((product["close_size"], product["close_size"]), np.uint8)
        return cv2.morphologyEx(mask, cv2.MORPH_CLOSE, close_kernel)

    def detect(self, color_image):
        """Find produkterne i billedet.

        Returnerer (boxes, output, combined_mask):
          boxes          dict  navn -> rektangel (4 hjørnepunkter) for hvert fundet produkt
          output         BGR-billede med detektionerne tegnet på
          combined_mask  BGR-billede med de udfyldte produktrektangler
        """
        # ---------- Klargør billedet ----------
        # slør for at fjerne støj, konverter derefter til HSV til farvesammenligning
        blurred = cv2.GaussianBlur(color_image, (self.blur_size, self.blur_size), 0)
        hsv = cv2.cvtColor(blurred, cv2.COLOR_BGR2HSV)

        output = color_image.copy()                 # billedet vi tegner på
        combined_mask = np.zeros_like(color_image)  # udfyldte rektangler af produkterne
        boxes = {}                                  # navn -> rektangel for hvert fundet produkt

        # ---------- Find hvert produkt ----------
        for name, product in self.products.items():
            mask = self._get_mask(hsv, product)

            # brug det største område, ignorer det hvis det er for småt
            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if not contours:
                continue
            largest = max(contours, key=cv2.contourArea)
            if cv2.contourArea(largest) < self.min_area:
                continue

            # ret rektangel omkring området (x, y = øverste venstre hjørne)
            x, y, w, h = cv2.boundingRect(largest)
            boxes[name] = np.array([[x, y], [x + w, y], [x + w, y + h], [x, y + h]], np.int32)
            color = product["draw"]
            cx, cy = x + w // 2, y + h // 2       # rektanglets midtpunkt

            # ---------- Tegn resultatet ----------
            # udfyldt rektangel i masken, derefter kontur, midterprik og navn
            cv2.rectangle(combined_mask, (x, y), (x + w, y + h), color, -1)
            cv2.rectangle(output, (x, y), (x + w, y + h), color, 2)
            cv2.circle(output, (cx, cy), 5, (255, 255, 255), -1)
            cv2.putText(output, name, (x, max(20, y - 10)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

        return boxes, output, combined_mask