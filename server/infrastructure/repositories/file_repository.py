"""ファイルリポジトリの実装"""
from typing import Optional, List
from sqlalchemy.orm import Session

from domain.entities import UploadedFile
from domain.repositories import IFileRepository
from database import UploadedFileDB


class FileRepository(IFileRepository):
    """SQLAlchemyを使用したファイル情報の永続化"""

    def __init__(self, session: Session):
        self.session = session

    def create(self, file: UploadedFile) -> UploadedFile:
        db_file = UploadedFileDB(
            id=file.id,
            workflow_id=file.workflow_id,
            filename=file.filename,
            file_path=file.file_path,
            content_type=file.content_type,
            file_size=file.file_size,
            uploaded_at=file.uploaded_at,
        )

        self.session.add(db_file)
        self.session.commit()
        self.session.refresh(db_file)

        return self._to_entity(db_file)

    def get_by_id(self, file_id: str) -> Optional[UploadedFile]:
        db_file = (
            self.session.query(UploadedFileDB)
            .filter(UploadedFileDB.id == file_id)
            .first()
        )

        if not db_file:
            return None

        return self._to_entity(db_file)

    def get_by_workflow_id(self, workflow_id: str) -> List[UploadedFile]:
        db_files = (
            self.session.query(UploadedFileDB)
            .filter(UploadedFileDB.workflow_id == workflow_id)
            .all()
        )

        return [self._to_entity(f) for f in db_files]

    def delete(self, file_id: str) -> bool:
        db_file = (
            self.session.query(UploadedFileDB)
            .filter(UploadedFileDB.id == file_id)
            .first()
        )

        if not db_file:
            return False

        self.session.delete(db_file)
        self.session.commit()

        return True

    def _to_entity(self, db_file: UploadedFileDB) -> UploadedFile:
        """データベースモデルをエンティティに変換"""
        return UploadedFile(
            id=db_file.id,
            workflow_id=db_file.workflow_id,
            filename=db_file.filename,
            file_path=db_file.file_path,
            content_type=db_file.content_type,
            file_size=db_file.file_size,
            uploaded_at=db_file.uploaded_at,
        )
