"""Upload local Markdown documents to s3://S3_BUCKET/S3_DOCS_PREFIX.

    python -m scripts.upload_data
(CI uses `aws s3 sync` instead; this is for manual use.)
"""

from pathlib import Path

import boto3

from app.config import get_settings


def main():
    s = get_settings()
    if not s.s3_bucket:
        raise SystemExit("S3_BUCKET is not configured")
    s3 = boto3.client("s3", region_name=s.aws_region)
    root = Path(s.data_dir)
    files = sorted(root.rglob("*.md"))
    for f in files:
        key = s.s3_docs_prefix + f.relative_to(root).as_posix()
        s3.upload_file(str(f), s.s3_bucket, key, ExtraArgs={"ContentType": "text/markdown"})
        print(f"uploaded s3://{s.s3_bucket}/{key}")
    print(f"{len(files)} files uploaded")


if __name__ == "__main__":
    main()
