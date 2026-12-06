"""OCI Object Storage Vault + Local Filesystem Mirror for Content Studio (01..08, versions/vN, master)."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SEGREGATED_FOLDERS: dict[str, dict[str, str]] = {
    "01_lesson_plans": {
        "label": "Lesson Plans",
        "description": "Core lesson blueprints, pacing, objectives, and instructional flow.",
    },
    "02_teacher_guides": {
        "label": "Teacher Guides",
        "description": "Teacher scripts, scaffolding, differentiation, and misconception alerts.",
    },
    "03_practice_items": {
        "label": "Practice Items",
        "description": "Guided practice tasks, AI-literacy prompts, and transfer exercises.",
    },
    "04_assessments": {
        "label": "Assessments",
        "description": "Formative checkpoints, summative tasks, and accessibility rubrics.",
    },
    "05_answer_keys": {
        "label": "Answer Keys",
        "description": "Verified worked solutions, scoring keys, and exemplar criteria.",
    },
    "06_design_and_ux": {
        "label": "Design & Figma UX",
        "description": "Instructional UX recommendations, visual hierarchy, and Figma specs.",
    },
    "07_media_and_pdf_specs": {
        "label": "Media & PDF Specs",
        "description": "Print-ready PDF specifications, educational image briefs, and visual assets.",
    },
    "08_agent_reviews_and_audit": {
        "label": "Agent Reviews & Audit",
        "description": "14-agent quality gate reports, 12-question reasoning logs, and audit trails.",
    },
}

RESERVED_SUBDIRS = set(SEGREGATED_FOLDERS.keys()) | {"versions", "master", "_inbox"}


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class StudioVaultStorage:
    """Stores segregated curriculum files locally AND optionally mirrors to OCI Object Storage."""

    def __init__(
        self,
        default_root: Path,
        *,
        oci_namespace: str | None = None,
        oci_bucket: str | None = None,
    ) -> None:
        self.default_root = Path(default_root).expanduser().resolve()
        self.oci_namespace = (oci_namespace or os.getenv("OCI_OBJECT_NAMESPACE") or "").strip()
        self.oci_bucket = (oci_bucket or os.getenv("OCI_OBJECT_BUCKET") or "").strip()

    @property
    def oci_enabled(self) -> bool:
        return bool(self.oci_namespace and self.oci_bucket and os.getenv("OCI_STORAGE_ENABLED", "false").lower() == "true")

    def ensure_layout(self, root_dir: str | Path | None = None) -> Path:
        root = Path(root_dir).expanduser().resolve() if root_dir else self.default_root
        root.mkdir(parents=True, exist_ok=True)
        for folder in SEGREGATED_FOLDERS:
            (root / folder).mkdir(parents=True, exist_ok=True)
        (root / "_inbox").mkdir(parents=True, exist_ok=True)
        (root / "versions").mkdir(parents=True, exist_ok=True)
        (root / "master").mkdir(parents=True, exist_ok=True)
        return root

    def _get_oci_client(self) -> Any:
        import oci  # type: ignore

        try:
            cfg = oci.config.from_file()
            return oci.object_storage.ObjectStorageClient(cfg)
        except Exception:
            signer = oci.auth.signers.InstancePrincipalsSecurityTokenSigner()
            return oci.object_storage.ObjectStorageClient({}, signer=signer)

    def put_object(self, root: Path, rel_path: str, content: str | bytes) -> dict[str, Any]:
        """Write file safely inside `root`, and upload to OCI Object Storage when enabled."""
        target = (root / rel_path).resolve()
        if not str(target).startswith(str(root.resolve())):
            raise ValueError("Path traversal outside studio workspace is blocked.")
        target.parent.mkdir(parents=True, exist_ok=True)
        raw = content.encode("utf-8") if isinstance(content, str) else content
        target.write_bytes(raw)
        digest = sha256_bytes(raw)

        oci_uri = None
        if self.oci_enabled:
            client = self._get_oci_client()
            object_key = rel_path.replace("\\", "/").lstrip("/")
            client.put_object(self.oci_namespace, self.oci_bucket, object_key, raw)
            oci_uri = f"oci://{self.oci_bucket}@{self.oci_namespace}/{object_key}"

        return {
            "relativePath": rel_path.replace("\\", "/"),
            "sizeBytes": len(raw),
            "sha256": digest,
            "ociUri": oci_uri,
        }

    def clear_dir_files(self, folder: Path) -> None:
        if not folder.exists():
            return
        for item in folder.iterdir():
            if item.is_file():
                item.unlink()
            elif item.is_dir():
                shutil.rmtree(item)

    def load_index(self, root: Path) -> dict[str, Any]:
        idx_path = root / ".studio_index.json"
        if idx_path.is_file():
            return json.loads(idx_path.read_text(encoding="utf-8"))
        return {"versions": [], "masterVersion": None, "segregationHistory": []}

    def save_index(self, root: Path, index: dict[str, Any]) -> None:
        idx_path = root / ".studio_index.json"
        idx_path.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
