import re
import json
import cv2
import numpy as np
from PIL import Image
import pytesseract
from pathlib import Path
from typing import Optional

from ___loggin___.config import LogArea, LogCategory
from ___loggin___.logger import get_logger

logger = get_logger(LogArea.SIM, LogCategory.SIMOCRSCANNER)

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

DEBUG_OCR = True


def preprocess_for_ocr(pil_image: Image.Image):
    img = np.array(pil_image)

    # grayscale
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # upscale (MUY importante)
    gray = cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)

    # binarización
    _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY_INV)

    # limpiar ruido
    kernel = np.ones((2, 2), np.uint8)
    processed = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)

    return processed


def PerformOCR(image: Image.Image, save_base_path: Optional[Path] = None) -> dict:
    logger.info("Iniciando OCR sobre imagen")

    try:
        processed = preprocess_for_ocr(image)

        # distintos modos para probar
        configs = {
            "psm6": r'--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789',
            "psm11": r'--oem 3 --psm 11 -c tessedit_char_whitelist=0123456789',
        }

        results = {}

        for name, config in configs.items():
            texto = pytesseract.image_to_string(processed, config=config).strip()
            codigos = re.findall(r"\d+", texto)

            results[name] = {
                "text": texto,
                "codes": codigos
            }

            if DEBUG_OCR:
                logger.debug(f"[{name}] TEXT:\n{texto}")
                logger.debug(f"[{name}] CODES: {codigos}")

        # elegir mejor resultado (más códigos)
        best = max(results.values(), key=lambda x: len(x["codes"]))

        if save_base_path:
            try:
                # guardar imágenes debug
                if DEBUG_OCR:
                    cv2.imwrite(str(save_base_path.with_name(save_base_path.name + "_processed.png")), processed)

                # guardar texto
                with open(save_base_path.with_suffix(".txt"), "w", encoding="utf-8") as f:
                    f.write(best["text"] or "[No se encontró texto]")

                # guardar json
                with open(save_base_path.with_suffix(".json"), "w", encoding="utf-8") as f:
                    json.dump(best["codes"], f, indent=4)

                # guardar comparativa
                if DEBUG_OCR:
                    with open(save_base_path.with_name(save_base_path.name + "_all_results.json"), "w", encoding="utf-8") as f:
                        json.dump(results, f, indent=4)

                logger.info(f"Resultados OCR guardados en {save_base_path.parent}")

            except Exception:
                logger.exception("Error guardando resultados OCR")

        return {
            "text": best["text"],
            "codes": best["codes"]
        }

    except Exception:
        logger.exception("Error inesperado durante OCR")
        raise