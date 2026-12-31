from fastapi import Depends, Request, BackgroundTasks
from sqlalchemy.orm import Session

from app.core.db.database import get_db



class CommonDependencies:
    def __init__(
        self,
        request: Request,
        background_tasks: BackgroundTasks,
        db: Session = Depends(get_db),
    ):
        self.request = request
        self.background_tasks = background_tasks
        self.db = db