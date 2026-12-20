"""
apps/core/storage.py — Private S3-compatible storage helpers.

``PrivateStorage`` is the default Django file-storage backend wired through
``STORAGES["default"]``. All objects are stored with no ACL (bucket-owner
only), and every access URL is a time-limited presigned URL — no object is
ever publicly accessible.

``build_key``, ``presigned_upload``, and ``presigned_download`` are thin
helpers that isolate S3 semantics from domain code and enforce key path
hygiene (no traversal, no control characters).

Buckets configured here: ``spsems-private`` (all uploaded files).
No bucket policy is applied that grants public read; ``querystring_auth=True``
ensures every URL carries a valid signature.
"""

import unicodedata
import uuid
from typing import Any

from django.conf import settings
from storages.backends.s3boto3 import S3Boto3Storage


class PrivateStorage(S3Boto3Storage):
    """
    Private S3-compatible storage for all spsems-backend file uploads.

    All objects stored through this backend are:
        - Written without an ACL (``default_acl = None``), so bucket-owner
          permissions apply — no object becomes publicly readable.
        - Accessed via presigned query-string URLs (``querystring_auth = True``).
        - Never overwritten when a name collision occurs (``file_overwrite = False``).

    The ``querystring_expire`` default (300 s / 5 min) is intentionally short;
    callers that need longer-lived links should call ``presigned_download``
    directly with an explicit ``expires`` argument.
    """

    # No ACL means bucket-owner-enforced privacy; never set "public-read".
    default_acl = None
    # Every generated URL carries a signature — no unauthenticated access.
    querystring_auth = True
    # 5-minute default; presigned_download allows per-call override.
    querystring_expire = 300
    # Avoid silent data loss by never overwriting an existing object.
    file_overwrite = False


def _validate_part(part: str) -> None:
    """
    Raise ``ValueError`` for any S3 key part that would be unsafe or ambiguous.

    Validation rules:
        - Non-empty.
        - No ``..`` component (directory traversal).
        - No leading or trailing ``/`` (would create empty-named path segments).
        - No whitespace anywhere.
        - No Unicode control characters (category starting with ``C``).

    Args:
        part: a single path segment to validate.

    Raises:
        ValueError: describing the specific violation.
    """
    if not part:
        raise ValueError("S3 key part must not be empty.")
    if part == "..":
        raise ValueError("S3 key part must not be '..'.")
    if "/" in part:
        raise ValueError("S3 key part must not contain '/'.")
    if part != part.strip():
        raise ValueError("S3 key part must not have leading or trailing whitespace.")
    if any(c.isspace() for c in part):
        raise ValueError("S3 key part must not contain whitespace.")
    if any(unicodedata.category(c).startswith("C") for c in part):
        raise ValueError("S3 key part must not contain control characters.")


def build_key(*parts: str) -> str:
    """
    Build a validated, collision-resistant S3 object key.

    Each part is validated by ``_validate_part``; the parts are joined with
    ``/`` and a ``uuid4().hex`` suffix is appended so keys are unique even
    when the same path is used multiple times.

    Args:
        *parts: path segment strings (e.g. ``"institutions"``, ``"logos"``).

    Returns:
        A validated S3 key string, e.g.
        ``"institutions/logos/3f1a...b2c.jpg"``.

    Raises:
        ValueError: if any part fails validation or no parts are provided.
    """
    if not parts:
        raise ValueError("At least one path part is required.")
    for part in parts:
        _validate_part(part)
    return "/".join(parts) + "/" + uuid.uuid4().hex


def presigned_upload(
    key: str,
    *,
    content_type: str,
    max_bytes: int,
    expires: int = 300,
) -> dict[str, Any]:
    """
    Generate an S3 presigned POST payload for a direct client-to-bucket upload.

    The ``content-length-range`` condition enforces that clients may not upload
    an object smaller than 1 byte or larger than ``max_bytes``.

    Args:
        key: the S3 object key the client should upload to.
        content_type: the exact MIME type the upload must carry.
        max_bytes: maximum permitted upload size in bytes.
        expires: presigned URL lifetime in seconds (default 300).

    Returns:
        A dict with ``"url"`` (the POST target) and ``"fields"`` (form data
        the client must include), as returned by ``generate_presigned_post``.

    Raises:
        botocore.exceptions.ClientError: on S3 API errors.
    """
    storage = PrivateStorage()
    client = storage.connection.meta.client
    return client.generate_presigned_post(
        Bucket=settings.AWS_STORAGE_BUCKET_NAME,
        Key=key,
        Fields={"Content-Type": content_type},
        Conditions=[
            {"Content-Type": content_type},
            # Enforce a minimum of 1 byte and the caller-supplied maximum.
            ["content-length-range", 1, max_bytes],
        ],
        ExpiresIn=expires,
    )


def presigned_download(
    key: str,
    *,
    filename: str | None = None,
    inline: bool = False,
    expires: int = 300,
) -> str:
    """
    Generate a presigned GET URL for downloading a private S3 object.

    Args:
        key: the S3 object key to generate a download URL for.
        filename: when provided and ``inline`` is ``False``, sets the
            ``Content-Disposition`` to ``attachment; filename="<sanitised>"``.
            Sanitisation strips all characters outside printable ASCII to
            prevent header injection.
        inline: when ``True``, sets ``Content-Disposition`` to ``inline``
            (browser renders rather than downloads). Ignored when ``filename``
            is provided alongside ``True`` — inline wins.
        expires: presigned URL lifetime in seconds (default 300).

    Returns:
        A signed HTTPS URL string the client can use to download the object.

    Raises:
        botocore.exceptions.ClientError: on S3 API errors.
    """
    storage = PrivateStorage()
    client = storage.connection.meta.client

    params: dict[str, Any] = {
        "Bucket": settings.AWS_STORAGE_BUCKET_NAME,
        "Key": key,
    }

    if inline:
        params["ResponseContentDisposition"] = "inline"
    elif filename:
        # Strip non-printable and non-ASCII characters to prevent injection.
        safe_name = "".join(c for c in filename if c.isprintable() and ord(c) < 128)
        params["ResponseContentDisposition"] = f'attachment; filename="{safe_name}"'

    return client.generate_presigned_url(
        "get_object",
        Params=params,
        ExpiresIn=expires,
    )
