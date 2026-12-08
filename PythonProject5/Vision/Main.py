import cv2
import numpy as np
import pyrealsense2 as rs

from Farve_Læser import ColorDetector
from QR_Læser import QRReader
from OPCUA_Write import latest, qr_number, status, update

WIDTH, HEIGHT, FPS = 1280, 720, 30

# ---------- Start kameraet (RealSense, kun farvestream) ----------
pipeline = rs.pipeline()
config = rs.config()
config.enable_stream(rs.stream.color, WIDTH, HEIGHT, rs.format.bgr8, FPS)
pipeline.start(config)

color_detector = ColorDetector(WIDTH)
qr_reader = QRReader()

try:
    while True:
        # hent næste farvebillede; spring over hvis der ikke kom noget
        color_frame = pipeline.wait_for_frames().get_color_frame()
        if not color_frame:
            continue
        image = np.asanyarray(color_frame.get_data())

        # find produkter (farve) og QR-koder, og tegn begge på output
        hulls, output, _ = color_detector.detect(image)
        qr_reader.process(image, hulls, output)

        # send til PLC: produkttype kun hvis præcis ét produkt er fundet (True = Kasse, False = PCB),
        # ellers None (= intet nyt). QR-nummeret sendes kun hvis det er frisk.
        update(next(iter(hulls)) == "Kasse" if len(hulls) == 1 else None,
               qr_number(qr_reader.state))

        # lav statuslinjen nederst i billedet: PLC-forbindelse, produkt og QR-nummer
        product, number = latest["product"], latest["number"]
        product = "-" if product is None else ("Kasse (True)" if product else "PCB (False)")
        cv2.putText(output, f"PLC {status['text']} | Product={product} | QR={'-' if number is None else number}",
                    (10, HEIGHT - 15), cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                    (0, 160, 0) if status["text"] == "connected" else (0, 100, 255), 2)   # grøn = forbundet, orange = ikke

        cv2.imshow("Detection", output)
        if cv2.waitKey(1) & 0xFF == 1:    # afslut programmet ved tastetryk
            break
finally:
    # ryd altid op, også ved fejl
    pipeline.stop()
    cv2.destroyAllWindows()