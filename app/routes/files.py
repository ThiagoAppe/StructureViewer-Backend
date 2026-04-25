from fastapi import APIRouter, Query, HTTPException, Depends
from fastapi.responses import FileResponse
from pathlib import Path
from app.validation import auth_required
import os

router = APIRouter(prefix="/files", tags=["Files"])


def get_base_path() -> Path:
    """
    Obtiene y valida la carpeta raíz configurada en .env
    """
    pdf_base_path = os.getenv("PDF_BASE_PATH")

    if not pdf_base_path:
        raise HTTPException(
            status_code=500,
            detail="PDF_BASE_PATH no configurado en .env"
        )

    base = Path(pdf_base_path)

    if not base.exists():
        raise HTTPException(
            status_code=500,
            detail="La ruta base no existe"
        )

    if not base.is_dir():
        raise HTTPException(
            status_code=500,
            detail="PDF_BASE_PATH no es una carpeta válida"
        )

    return base


def get_excluded_paths(base_path: Path) -> list[Path]:
    """
    Lee PDF_EXCLUDE_PATHS del .env
    Separador ; ejemplo:

    PDF_EXCLUDE_PATHS=Obsoletos;Viejos;TMP/Subcarpeta
    """
    excluded_raw = os.getenv("PDF_EXCLUDE_PATHS", "")
    excluded = []

    for item in excluded_raw.split(";"):
        item = item.strip()

        if item:
            excluded.append((base_path / item).resolve())

    return excluded


def is_excluded(path: Path, excluded_paths: list[Path]) -> bool:
    """
    Verifica si path está dentro de alguna carpeta excluida
    """
    path = path.resolve()

    for excluded in excluded_paths:
        try:
            path.relative_to(excluded)
            return True
        except ValueError:
            pass

    return False


def build_candidate_names(filename: str) -> list[str]:
    """
    Genera nombres posibles a buscar.

    Ej:
    11687G -> ['11687g.pdf']
    11687- -> ['11687-.pdf', '11687.pdf']
    """
    name = filename.strip()

    if not name.lower().endswith(".pdf"):
        name += ".pdf"

    name = name.lower()

    candidates = [name]

    stem = name[:-4]

    # Si termina en '-', también buscar sin '-'
    if stem.endswith("-"):
        candidates.append(stem[:-1] + ".pdf")

    # Evitar duplicados conservando orden
    unique = []
    for item in candidates:
        if item not in unique:
            unique.append(item)

    return unique


def find_pdf(filename: str) -> Path | None:
    """
    Busca PDF dentro de la raíz y subcarpetas.
    Respeta exclusiones.
    """
    base_path = get_base_path()
    excluded_paths = get_excluded_paths(base_path)

    candidate_names = build_candidate_names(filename)

    for file in base_path.rglob("*.pdf"):

        if is_excluded(file, excluded_paths):
            continue

        if file.name.lower() in candidate_names:
            return file

    return None


@router.get("/search-pdf")
def search_pdf(
    filename: str = Query(..., description="Nombre del archivo PDF"),
    payload=Depends(auth_required)
):
    """
    Busca un PDF y devuelve metadata + URL pública
    """
    try:
        file = find_pdf(filename)

        if not file:
            raise HTTPException(
                status_code=404,
                detail="PDF no encontrado"
            )

        base_path = get_base_path()

        return {
            "found": True,
            "filename": file.name,
            "relative_path": str(file.relative_to(base_path)),
            "view_url": f"/files/view-pdf?filename={file.stem}"
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Error interno buscando PDF"
        )


@router.get("/view-pdf")
def view_pdf(
    filename: str = Query(..., description="Nombre del archivo PDF"),
    payload=Depends(auth_required)
):
    """
    Sirve el PDF inline al navegador sin modificar el original
    """
    try:
        file = find_pdf(filename)

        if not file:
            raise HTTPException(
                status_code=404,
                detail="PDF no encontrado"
            )

        return FileResponse(
            path=str(file),
            media_type="application/pdf",
            filename=file.name,
            headers={
                "Content-Disposition": f'inline; filename="{file.name}"'
            }
        )

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Error interno sirviendo PDF"
        )