"""Label translations router — CRUD for the user's row-label display
translations (English UI / English export).

Labels are matched normalized (case- and whitespace-insensitive), so
creating "Miete" after "miete " updates the existing row instead of
duplicating it.
"""

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.label_translation import (
    LabelRename,
    LabelTranslationCreate,
    LabelTranslationResponse,
    LabelTranslationUpdate,
    RenameResultResponse,
    UsedLabelResponse,
)
from app.services.label_translations import (
    delete_translation,
    list_translations,
    rename_label,
    update_translation,
    upsert_translation,
    used_labels,
)

router = APIRouter(
    prefix="/api/label-translations", tags=["label-translations"]
)


@router.get(
    "",
    response_model=list[LabelTranslationResponse],
    summary="List the user's label translations",
)
def list_label_translations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[LabelTranslationResponse]:
    """All of the user's label translations, newest first."""
    return list_translations(db, current_user)


@router.get(
    "/used-labels",
    response_model=list[UsedLabelResponse],
    summary="List every distinct row label the user has entered",
)
def list_used_labels(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[UsedLabelResponse]:
    """Every distinct label across all of the user's budgets (expense
    items and income rows), most-used first, with its current English
    display name — the basis of the Settings translations page."""
    return used_labels(db, current_user)


@router.post(
    "/rename-label",
    response_model=RenameResultResponse,
    summary="Rename a stored row label everywhere it appears",
)
def rename_stored_label(
    payload: LabelRename,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RenameResultResponse:
    """Rename every stored occurrence of a label (items and income
    rows, across all of the user's budgets) to the new name. Renaming
    to another existing label is rejected — merging rows is a manual
    decision."""
    counts = rename_label(db, current_user, payload.label, payload.new_label)
    return RenameResultResponse(**counts)


@router.post(
    "",
    response_model=LabelTranslationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create or update a label translation",
)
def create_label_translation(
    payload: LabelTranslationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> LabelTranslationResponse:
    """Create a translation for a row label — or update the existing
    entry when a translation for the same label (normalized) already
    exists."""
    return upsert_translation(
        db, current_user, payload.label, payload.translation
    )


@router.put(
    "/{translation_id}",
    response_model=LabelTranslationResponse,
    summary="Update a label translation",
)
def update_label_translation(
    translation_id: int,
    payload: LabelTranslationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> LabelTranslationResponse:
    """Change the display name of one of the user's translations."""
    return update_translation(
        db, current_user, translation_id, payload.translation
    )


@router.delete(
    "/{translation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a label translation",
)
def delete_label_translation(
    translation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    """Remove a translation — the label falls back to the built-in
    dictionary or its stored name."""
    delete_translation(db, current_user, translation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
