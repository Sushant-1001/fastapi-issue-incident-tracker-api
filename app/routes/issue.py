from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Issue
from app.schemas import IssueCreate, IssueOut, IssuePriority, IssueStatus, IssueUpdate

router = APIRouter(prefix="/api/v1/issues", tags=["issues"])


@router.get("/", response_model=list[IssueOut])
def get_issues(
    issue_status: Optional[IssueStatus] = Query(default=None, alias="status"),
    priority: Optional[IssuePriority] = None,
    db: Session = Depends(get_db),
):
    """Retrieve all issues with optional status and priority filters."""
    query = db.query(Issue)
    if issue_status is not None:
        query = query.filter(Issue.status == issue_status.value)
    if priority is not None:
        query = query.filter(Issue.priority == priority.value)
    return query.order_by(Issue.created_at.desc()).all()


@router.post("/", response_model=IssueOut, status_code=status.HTTP_201_CREATED)
def create_issue(payload: IssueCreate, db: Session = Depends(get_db)):
    """Create a new issue."""
    new_issue = Issue(
        title=payload.title,
        description=payload.description,
        priority=payload.priority.value,
        status=IssueStatus.open.value,
    )
    db.add(new_issue)
    db.commit()
    db.refresh(new_issue)
    return new_issue


@router.get("/{issue_id}", response_model=IssueOut)
def get_issue(issue_id: str, db: Session = Depends(get_db)):
    """Retrieve a specific issue by ID."""
    issue = db.query(Issue).filter(Issue.id == issue_id).first()
    if issue is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Issue not found")
    return issue


@router.put("/{issue_id}", response_model=IssueOut)
def update_issue(issue_id: str, payload: IssueUpdate, db: Session = Depends(get_db)):
    """Update an existing issue."""
    issue = db.query(Issue).filter(Issue.id == issue_id).first()
    if issue is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Issue not found")

    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(issue, field, value.value if hasattr(value, "value") else value)

    db.commit()
    db.refresh(issue)
    return issue


@router.delete("/{issue_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_issue(issue_id: str, db: Session = Depends(get_db)):
    """Delete an existing issue."""
    issue = db.query(Issue).filter(Issue.id == issue_id).first()
    if issue is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Issue not found")

    db.delete(issue)
    db.commit()