import cv2
import numpy as np


def odd(n):
    """Kernel sizes must be odd numbers."""
    n = int(n)
    return n if n % 2 == 1 else n + 1


class ColorDetector:
    def __init__(self, width):
        # ---------------- Settings ----------------
        self.scale = width / 640                     # the values below are tuned for 640 px wide
        self.min_area = int(3000 * self.scale ** 2)  # smallest blob that counts as a product
        self.blur_size = odd(7 * self.scale)         # blur kernel, removes camera noise
        self.open_size = odd(5 * self.scale)         # kernel that removes small specks

        self.products = {
            "PCB": {
                "lower": np.array([45, 60, 25]),     # lowest HSV value
                "upper": np.array([92, 255, 200]),   # highest HSV value
                "draw": (0, 200, 0),                 # drawing colour (BGR)
                "close_size": odd(25 * self.scale),  # big: fills gaps between components
            },
            "Kasse": {
                "lower": np.array([100, 130, 60]),   # lowest HSV value
                "upper": np.array([128, 255, 255]),  # highest HSV value
                "draw": (255, 100, 0),               # drawing colour (BGR)
                "close_size": odd(9 * self.scale),   # small: the box has no gaps
            },
        }
        # ------------------------------------------

    def _get_mask(self, hsv, product):
        """Binary mask of one product: colour range, remove specks, fill gaps."""
        # white where the pixel colour is inside the HSV range
        mask = cv2.inRange(hsv, product["lower"], product["upper"])

        # opening removes small specks
        open_kernel = np.ones((self.open_size, self.open_size), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, open_kernel)

        # closing fills small holes and gaps
        close_kernel = np.ones((product["close_size"], product["close_size"]), np.uint8)
        return cv2.morphologyEx(mask, cv2.MORPH_CLOSE, close_kernel)

    def detect(self, color_image):
        """Find the products in the frame.

        Returns (boxes, output, combined_mask):
          boxes          dict  name -> rectangle (4 corner points) of each detected product
          output         BGR image with the detections drawn on it
          combined_mask  BGR image with the filled product rectangles
        """
        # ---------- Prepare the image ----------
        # blur to remove noise, then convert to HSV for colour matching
        blurred = cv2.GaussianBlur(color_image, (self.blur_size, self.blur_size), 0)
        hsv = cv2.cvtColor(blurred, cv2.COLOR_BGR2HSV)

        output = color_image.copy()                 # picture we draw on
        combined_mask = np.zeros_like(color_image)  # filled rectangles of the products
        boxes = {}                                  # name -> rectangle of each product found

        # ---------- Find each product ----------
        for name, product in self.products.items():
            mask = self._get_mask(hsv, product)

            # use the largest blob, ignore it if it is too small
            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if not contours:
                continue
            largest = max(contours, key=cv2.contourArea)
            if cv2.contourArea(largest) < self.min_area:
                continue

            # straight rectangle around the blob (x, y = top-left corner)
            x, y, w, h = cv2.boundingRect(largest)
            boxes[name] = np.array([[x, y], [x + w, y], [x + w, y + h], [x, y + h]], np.int32)
            color = product["draw"]
            cx, cy = x + w // 2, y + h // 2       # centre of the rectangle

            # ---------- Draw the result ----------
            # filled rectangle in the mask, then outline, centre dot and name
            cv2.rectangle(combined_mask, (x, y), (x + w, y + h), color, -1)
            cv2.rectangle(output, (x, y), (x + w, y + h), color, 2)
            cv2.circle(output, (cx, cy), 5, (255, 255, 255), -1)
            cv2.putText(output, name, (x, max(20, y - 10)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

        return boxes, output, combined_mask
