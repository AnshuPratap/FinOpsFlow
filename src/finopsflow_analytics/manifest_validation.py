"""Provisional Phase 3B manifest boundary; no DuckDB or producer contract.

Callers must provide approved local directories controlled by the operator, with
no concurrent untrusted writers. Use only the verified staging paths, within
the context's lifetime. Do not reopen the original paths for ingestion.
"""

from collections.abc import Iterator
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import stat
from tempfile import TemporaryDirectory

_MAX_JSON = 1 << 20
_MAX_ENTRIES = 1024
_CHUNK = 1 << 20
_MAX_SIZE = (1 << 63) - 1
_HEX = re.compile(r"[0-9a-f]{64}")
_PART = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}")
_DEVICE = re.compile(r"(?:CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|COM[0-9¹²³]|LPT[0-9¹²³])", re.I)


class ManifestError(ValueError):
    """Invalid manifest, unsafe input, or unverifiable artifact."""


@dataclass(frozen=True, slots=True)
class ManifestEntry:
    path: str
    source_namespace: str
    original_file_sha256: str
    artifact_sha256: str
    size_bytes: int


@dataclass(frozen=True, slots=True)
class VerifiedArtifact:
    entry: ManifestEntry
    staged_path: Path


_FIELDS = {"path", "source_namespace", "original_file_sha256", "artifact_sha256", "size_bytes"}


def _objects(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ManifestError("duplicate JSON key")
        result[key] = value
    return result


def _parts(value: str) -> tuple[str, ...]:
    if not isinstance(value, str) or not (1 <= len(value) <= 512):
        raise ManifestError("invalid relative path")
    parts = tuple(value.split("/"))
    if (len(parts) > 16
        or not parts[-1].lower().endswith(".parquet")
        or any(not _PART.fullmatch(p) or p.endswith(".")
               or _DEVICE.fullmatch(p.split(".", 1)[0]) for p in parts)):
        raise ManifestError("unsafe relative Parquet path")
    return parts


def _validated(entries: tuple[ManifestEntry, ...]) -> tuple[ManifestEntry, ...]:
    if type(entries) is not tuple or not 1 <= len(entries) <= _MAX_ENTRIES:
        raise ManifestError("invalid manifest entry count")
    paths, identities = set(), set()
    for entry in entries:
        if not isinstance(entry, ManifestEntry):
            raise ManifestError("invalid entry")
        _parts(entry.path)
        ns = entry.source_namespace
        if not isinstance(ns, str) or not _PART.fullmatch(ns):
            raise ManifestError("invalid source namespace")
        if not all(isinstance(h, str) and _HEX.fullmatch(h)
                   for h in (entry.original_file_sha256, entry.artifact_sha256)):
            raise ManifestError("expected separate lowercase SHA-256 values")
        if type(entry.size_bytes) is not int or not 1 <= entry.size_bytes <= _MAX_SIZE:
            raise ManifestError("invalid artifact size")
        path_key = entry.path.casefold()
        identity = (ns, entry.original_file_sha256)
        if path_key in paths:
            raise ManifestError("duplicate artifact path")
        if identity in identities:
            raise ManifestError("duplicate original-source identity")
        paths.add(path_key)
        identities.add(identity)
    return tuple(sorted(entries, key=lambda x: x.path.casefold()))


def parse_manifest(payload: bytes) -> tuple[ManifestEntry, ...]:
    """Parse bounded UTF-8 bytes using the provisional version-1 fixture shape."""
    if type(payload) is not bytes or not 1 <= len(payload) <= _MAX_JSON:
        raise ManifestError("manifest byte limit")
    try:
        obj = json.loads(payload.decode("utf-8"), object_pairs_hook=_objects)
    except ManifestError:
        raise
    except (ValueError, RecursionError) as exc:
        raise ManifestError("invalid UTF-8 JSON manifest") from exc
    if (not isinstance(obj, dict) or set(obj) != {"version", "entries"}
        or type(obj["version"]) is not int or obj["version"] != 1
        or not isinstance(obj["entries"], list)
        or not 1 <= len(obj["entries"]) <= _MAX_ENTRIES):
        raise ManifestError("unsupported manifest shape or version")
    if any(not isinstance(row, dict) or set(row) != _FIELDS for row in obj["entries"]):
        raise ManifestError("unexpected manifest entry fields")
    return _validated(tuple(ManifestEntry(**row) for row in obj["entries"]))


def _safe_info(info: os.stat_result) -> os.stat_result:
    if stat.S_ISLNK(info.st_mode) or (
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    ):
        raise ManifestError("symbolic link or reparse point is not allowed")
    return info


def _windows_kernel():
    import ctypes
    from ctypes import wintypes as w

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetDriveTypeW.argtypes = [w.LPCWSTR]
    kernel.GetDriveTypeW.restype = w.UINT
    kernel.GetFileAttributesW.argtypes = [w.LPCWSTR]
    kernel.GetFileAttributesW.restype = w.DWORD
    kernel.CreateFileW.argtypes = [
        w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p, w.DWORD, w.DWORD, w.HANDLE
    ]
    kernel.CreateFileW.restype = w.HANDLE
    kernel.GetFileInformationByHandleEx.argtypes = [
        w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD
    ]
    kernel.GetFileInformationByHandleEx.restype = w.BOOL
    kernel.GetFileType.argtypes = [w.HANDLE]
    kernel.GetFileType.restype = w.DWORD
    kernel.CloseHandle.argtypes = [w.HANDLE]
    kernel.CloseHandle.restype = w.BOOL
    return kernel


def _windows_open(path: Path, *, directory: bool):
    """Open one component itself, reject *all* reparse tags, and pin it.

    Directories share read/write but not delete; data files share only read.
    The caller owns the returned handle. An existing incompatible open fails
    closed instead of falling back to a weaker mode.
    """
    import ctypes
    from ctypes import wintypes as w

    class AttributeTag(ctypes.Structure):
        _fields_ = [("attributes", w.DWORD), ("tag", w.DWORD)]

    kernel = _windows_kernel()
    read_attributes, generic_read = 0x80, 0x80000000
    share_read, share_write = 1, 2
    open_existing = 3
    open_reparse_point, backup_semantics = 0x00200000, 0x02000000
    if not directory:
        # Classify a directory before the file-only open returns ACCESS_DENIED.
        # This attribute check can race; the opened handle is validated below.
        attributes = kernel.GetFileAttributesW(str(path))
        if attributes == 0xFFFFFFFF:  # INVALID_FILE_ATTRIBUTES
            raise ctypes.WinError(ctypes.get_last_error())
        if attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ManifestError("symbolic link or reparse point is not allowed")
        if attributes & stat.FILE_ATTRIBUTE_DIRECTORY:
            raise ManifestError("artifact must be a regular single-link file")
    handle = kernel.CreateFileW(
        str(path),
        read_attributes if directory else generic_read,
        share_read | share_write if directory else share_read,
        None, open_existing,
        open_reparse_point | (backup_semantics if directory else 0),
        None,
    )
    if handle == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        info = AttributeTag()
        attribute_tag_info = 9
        if not kernel.GetFileInformationByHandleEx(
            handle, attribute_tag_info, ctypes.byref(info), ctypes.sizeof(info)
        ):
            raise ctypes.WinError(ctypes.get_last_error())
        if info.attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ManifestError("symbolic link or reparse point is not allowed")
        is_directory = bool(info.attributes & stat.FILE_ATTRIBUTE_DIRECTORY)
        if is_directory != directory or kernel.GetFileType(handle) != 1:
            raise ManifestError("unexpected Windows file type")
        return kernel, handle
    except BaseException:
        kernel.CloseHandle(handle)
        raise


def _root_path(path: Path) -> Path:
    path = Path(path)
    if not path.is_absolute() or ".." in path.parts or path == Path(path.anchor):
        raise ManifestError("root must be a specific approved absolute local directory")
    if os.name == "nt":
        # Reject UNC, extended/device namespaces, and drive-relative paths
        # before any filesystem access; GetDriveTypeW denies mapped network drives.
        if not re.fullmatch(r"[A-Za-z]:", path.drive) or path.root != "\\":
            raise ManifestError("root must be on a fixed local drive")
        for part in path.parts[1:]:
            # Root names may contain spaces, unlike provisional artifact names.
            if (part.endswith((" ", ".")) or re.search(r'[<>:"|?*\x00-\x1f]', part)
                or _DEVICE.fullmatch(part.split(".", 1)[0].rstrip(" "))):
                raise ManifestError("unsafe approved-root spelling")
        if _windows_kernel().GetDriveTypeW(path.anchor) != 3:
            raise ManifestError("root must be on a fixed local drive")
    elif os.name != "posix" or path.anchor != "/":
        raise ManifestError("unsupported local root")
    return path


@contextmanager
def _directories(path: Path):
    """Inspect and pin each directory from the volume root to path."""
    with ExitStack() as stack:
        parents = (*reversed(path.parents), path)
        if os.name == "nt":
            for component in parents:
                kernel, handle = _windows_open(component, directory=True)
                stack.callback(kernel.CloseHandle, handle)
            yield None
        else:
            fd = None
            flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
            for component in parents:
                fd = (os.open(component, flags) if fd is None else
                      os.open(component.name, flags, dir_fd=fd))
                stack.callback(os.close, fd)
            yield fd


def _identity(info: os.stat_result) -> tuple[int, int]:
    return info.st_dev, info.st_ino


def _stamp(info: os.stat_result) -> tuple[int, ...]:
    # Windows ctime is deprecated as a creation-time API; use birthtime
    # explicitly there. The Windows source handle also denies write sharing.
    auxiliary_ns = info.st_birthtime_ns if os.name == "nt" else info.st_ctime_ns
    return (*_identity(info), info.st_size, info.st_mtime_ns, auxiliary_ns, info.st_nlink)


def _path_info(root: Path, path: Path, root_identity: tuple[int, int]) -> os.stat_result:
    # Also recheck the path after copying, rather than trusting a descriptor
    # for an object that may since have been moved out of the landing tree.
    for parent in reversed(path.parents):
        info = _safe_info(parent.lstat())
        if not stat.S_ISDIR(info.st_mode):
            raise ManifestError("artifact has a non-directory ancestor")
        if parent == root and _identity(info) != root_identity:
            raise ManifestError("approved source root changed")
        if parent.is_relative_to(root) and info.st_dev != root_identity[0]:
            raise ManifestError("artifact crossed a filesystem boundary")
    info = _safe_info(path.lstat())
    if info.st_dev != root_identity[0]:
        raise ManifestError("artifact crossed a filesystem boundary")
    _regular(info)
    return info


def _regular(info: os.stat_result) -> None:
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ManifestError("artifact must be a regular single-link file")


def _open_file(path: Path, dir_fd: int | None) -> int:
    if os.name == "nt":
        import msvcrt
        kernel, handle = _windows_open(path, directory=False)
        try:
            # Device ownership transfers only after conversion succeeds.
            return msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
        except BaseException:
            kernel.CloseHandle(handle)
            raise
    # O_NONBLOCK prevents a type swap to FIFO from hanging the validator.
    return os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=dir_fd)


def _copy(source, snapshot, size: int) -> str:
    digest, remaining = sha256(), size
    while remaining:
        block = source.read(min(_CHUNK, remaining))
        if not block:
            raise ManifestError("artifact truncated while reading")
        if snapshot.write(block) != len(block):
            raise ManifestError("incomplete staging write")
        digest.update(block)
        remaining -= len(block)
    if source.read(1):
        raise ManifestError("artifact grew while reading")
    return digest.hexdigest()


def _stage(root: Path, root_identity: tuple[int, int], entry: ManifestEntry, target: Path):
    path = root.joinpath(*_parts(entry.path))
    # Windows lstat alone does not handle every reparse tag as a no-follow
    # operation. Pin and check the directory and file handles before path stat.
    before = _path_info(root, path, root_identity) if os.name != "nt" else None
    with _directories(path.parent) as parent, os.fdopen(_open_file(path, parent), "rb") as source:
        opened = os.fstat(source.fileno())
        _regular(opened)
        if ((before is not None and _stamp(opened) != _stamp(before))
            or _stamp(_path_info(root, path, root_identity)) != _stamp(opened)):
            raise ManifestError("artifact changed before reading")
        if opened.st_size != entry.size_bytes:
            raise ManifestError("artifact size mismatch")
        with target.open("xb") as snapshot:
            digest = _copy(source, snapshot, entry.size_bytes)
        if (_stamp(os.fstat(source.fileno())) != _stamp(opened)
            or _stamp(_path_info(root, path, root_identity)) != _stamp(opened)):
            raise ManifestError("artifact changed while reading")
        if digest != entry.artifact_sha256:
            raise ManifestError("artifact SHA-256 mismatch")


def _disjoint(source: Path, scratch: Path) -> None:
    # Resolve only after both paths have passed the non-following directory walk.
    a, b = source.resolve(strict=True), scratch.resolve(strict=True)
    if a.is_relative_to(b) or b.is_relative_to(a):
        raise ManifestError("source and scratch roots must be separate")
    # Catch aliases (e.g. alternate drive spelling) by filesystem identity too.
    a_id, b_id = _identity(a.stat()), _identity(b.stat())
    if (b_id in {_identity(p.stat()) for p in (*a.parents, a)}
        or a_id in {_identity(p.stat()) for p in (*b.parents, b)}):
        raise ManifestError("source and scratch roots must be separate")


@contextmanager
def verified_artifacts(
    root: Path, scratch_root: Path, entries: tuple[ManifestEntry, ...], *,
    max_total_bytes: int, min_free_bytes: int = 64 << 20,
) -> Iterator[tuple[VerifiedArtifact, ...]]:
    """Expose only complete digest-verified disk copies, until context exit.

    Use an operator-controlled local scratch root with restrictive permissions
    or ACLs; do not share it with producers. The producer manifest must come
    from a trusted source. No protection is promised from a hostile process
    with equal privileges to modify the scratch directory during use.
    """
    ordered = _validated(entries)
    if type(max_total_bytes) is not int or not 1 <= max_total_bytes <= _MAX_SIZE:
        raise ManifestError("an explicit positive staging byte budget is required")
    if type(min_free_bytes) is not int or not 0 <= min_free_bytes <= _MAX_SIZE:
        raise ManifestError("invalid scratch free-space reserve")
    total = sum(e.size_bytes for e in ordered)
    if total > max_total_bytes:
        raise ManifestError("manifest exceeds staging byte budget")
    with ExitStack() as stack:
        try:
            source, scratch = _root_path(root), _root_path(scratch_root)
            stack.enter_context(_directories(source))
            stack.enter_context(_directories(scratch))
            _disjoint(source, scratch)
            root_identity = _identity(_safe_info(source.lstat()))
            available = shutil.disk_usage(scratch).free
            if available < total + min_free_bytes:
                raise ManifestError("not enough scratch disk space")
            directory = stack.enter_context(TemporaryDirectory(prefix="finops-manifest-", dir=scratch))
            staged = []
            for index, entry in enumerate(ordered):
                path = Path(directory) / f"{index:04d}.parquet"
                _stage(source, root_identity, entry, path)
                staged.append(VerifiedArtifact(entry, path))
        except OSError as exc:
            raise ManifestError("artifact or staging I/O failed") from exc
        # Consumer errors are not translated: let the caller see the original.
        yield tuple(staged)
