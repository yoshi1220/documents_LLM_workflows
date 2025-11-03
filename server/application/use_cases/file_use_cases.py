"""
ファイル関連のユースケース

ファイルのアップロードと管理を提供します。
"""
from typing import Optional
from uuid import uuid4
from datetime import datetime
import os
import shutil

from domain.entities import UploadedFile
from domain.repositories import IFileRepository, IWorkflowRepository


class UploadFileUseCase:
    """ファイルアップロードユースケース"""

    def __init__(
        self,
        file_repository: IFileRepository,
        workflow_repository: IWorkflowRepository,
        upload_dir: str
    ):
        """
        Args:
            file_repository: ファイルリポジトリ
            workflow_repository: ワークフローリポジトリ
            upload_dir: アップロードディレクトリ
        """
        self.file_repository = file_repository
        self.workflow_repository = workflow_repository
        self.upload_dir = upload_dir
        os.makedirs(self.upload_dir, exist_ok=True)

    def execute(
        self,
        workflow_id: str,
        filename: str,
        content_type: str,
        file_content: bytes
    ) -> UploadedFile:
        """
        ファイルをアップロード

        Args:
            workflow_id: ワークフローID
            filename: ファイル名
            content_type: コンテンツタイプ
            file_content: ファイル内容

        Returns:
            アップロードされたファイル情報

        Raises:
            ValueError: ワークフローが存在しない、またはファイルが不正な場合
        """
        # ワークフローを取得
        workflow = self.workflow_repository.get_by_id(workflow_id)
        if not workflow:
            raise ValueError(f"Workflow not found: {workflow_id}")

        # ファイルIDを生成
        file_id = str(uuid4())

        # ファイルパスを生成
        file_ext = os.path.splitext(filename)[1]
        saved_filename = f"{file_id}{file_ext}"
        file_path = os.path.join(self.upload_dir, saved_filename)

        # ファイルを保存
        with open(file_path, "wb") as f:
            f.write(file_content)

        # ファイルサイズを取得
        file_size = os.path.getsize(file_path)

        # ファイルエンティティを作成
        uploaded_file = UploadedFile(
            id=file_id,
            workflow_id=workflow_id,
            filename=filename,
            file_path=file_path,
            content_type=content_type,
            file_size=file_size,
            uploaded_at=datetime.utcnow()
        )

        # バリデーション
        uploaded_file.validate()

        # データベースに保存
        return self.file_repository.create(uploaded_file)


class GetFileUseCase:
    """ファイル取得ユースケース"""

    def __init__(self, file_repository: IFileRepository):
        """
        Args:
            file_repository: ファイルリポジトリ
        """
        self.file_repository = file_repository

    def execute(self, file_id: str) -> Optional[UploadedFile]:
        """
        ファイル情報を取得

        Args:
            file_id: ファイルID

        Returns:
            ファイル情報（存在しない場合None）
        """
        return self.file_repository.get_by_id(file_id)
