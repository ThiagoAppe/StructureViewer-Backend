import json
import uuid
from pathlib import Path
from fastapi import UploadFile, Form, File, HTTPException
from typing import Annotated
from sqlalchemy.orm import Session
from PIL import Image

from app.services.documents.analize.analizeUtils.ocr import PerformOCR
from app.services.documents.analize.analizeUtils.preProcessor import PreProcessExtractedCodes
from app.services.documents.analize.analizeUtils.pdfManage import SaveUploadedPDF, SaveCoordsJSON
from app.services.documents.analize.analizeUtils.prepOCR import CropPDFRegion
from app.services.documents.analize.analizeUtils.comparator import CompareExtractedCodesWithStructure

# =========================
# DEBUG FLAG
# =========================
DEBUG_MODE = False

CACHE_DIR = Path(__file__).resolve().parents[2] / "___cache___"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

from PIL import Image
from fastapi import HTTPException
import json

async def AnalyzeDocument(PdfBytes: bytes, CoordsData: dict, Codigo: str, DbSession):

    try:
        # =========================
        # NOMBRES UNICOS (debug friendly)
        # =========================
        unique_id = str(uuid.uuid4())[:8]

        TempPdfPath = CACHE_DIR / f"__temp_analysis__{unique_id}.pdf"
        TempJsonPath = CACHE_DIR / f"__temp_analysis__{unique_id}.json"
        TempImagePath = CACHE_DIR / f"__temp_analysis__{unique_id}.png"

        # =========================
        # GUARDADO DE INPUTS
        # =========================
        with open(TempPdfPath, "wb") as f:
            f.write(PdfBytes)

        with open(TempJsonPath, "w", encoding="utf-8") as f:
            json.dump(CoordsData, f, indent=4)

        if DEBUG_MODE:
            print(f"[DEBUG] PDF guardado en: {TempPdfPath}")
            print(f"[DEBUG] JSON coords guardado en: {TempJsonPath}")

        # =========================
        # CROP
        # =========================
        cropped_image: Image.Image = CropPDFRegion(
            TempPdfPath, CoordsData, page_number=CoordsData.get("page", 0)
        )

        # guardar imagen recortada para debug
        if DEBUG_MODE:
            cropped_image.save(TempImagePath)
            print(f"[DEBUG] Imagen recortada guardada en: {TempImagePath}")

        # =========================
        # OCR
        # =========================
        ocr_result = PerformOCR(cropped_image, TempPdfPath)

        if DEBUG_MODE:
            print(f"[DEBUG] OCR TEXT:\n{ocr_result['text']}")
            print(f"[DEBUG] OCR CODES: {ocr_result['codes']}")

        # =========================
        # NORMALIZACION
        # =========================
        codigos_normalizados = PreProcessExtractedCodes(ocr_result["codes"])

        if DEBUG_MODE:
            print(f"[DEBUG] NORMALIZED CODES: {codigos_normalizados}")

        # =========================
        # COMPARACION
        # =========================
        report = await CompareExtractedCodesWithStructure(
            MainCode=Codigo,
            ExtractedCodes=codigos_normalizados,
            DbSession=DbSession
        )

        return {
            "success": True,
            "ocr_text": ocr_result["text"],
            "raw_codes": ocr_result["codes"],
            "normalized_codes": codigos_normalizados,
            "coords": CoordsData,
            "comparison_report": report
        }

    except HTTPException as he:
        raise he

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        # =========================
        # CLEANUP CONDICIONAL
        # =========================
        if not DEBUG_MODE:
            for path in [TempPdfPath, TempJsonPath, TempImagePath]:
                try:
                    if path.exists():
                        path.unlink()
                except Exception as cleanup_error:
                    print(f"[⚠️] No se pudo eliminar temporal {path}: {cleanup_error}")
        else:
            print("[DEBUG] Modo debug activo -> no se eliminan temporales")