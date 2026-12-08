"""Synthetic Phase 3B tests. Run as unittest locally or through project pytest."""

import errno
from dataclasses import asdict, replace
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path, PureWindowsPath
import stat
import subprocess
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from finopsflow_analytics import manifest_validation as mv


class ManifestTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        workspace = Path(temp.name).resolve(strict=True)
        self.root = workspace / "landing"
        self.scratch = workspace / "scratch"
        self.root.mkdir()
        self.scratch.mkdir()
        self.a = self.make("a.parquet", b"synthetic-a")
        self.b = self.make("batch/B.parquet", b"synthetic-b")

    def make(self, name, data):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        return mv.ManifestEntry(
            name, "sample", sha256(name.encode()).hexdigest(),
            sha256(data).hexdigest(), len(data),
        )

    def payload(self, *entries, version=1):
        return json.dumps({"version": version, "entries": [asdict(e) for e in entries]}).encode()

    def artifacts(self, *entries, **kw):
        kwargs = {"max_total_bytes": 32 << 20, "min_free_bytes": 0} | kw
        return mv.verified_artifacts(self.root, self.scratch, entries, **kwargs)

    def refuse(self, entry, match=None):
        with self.assertRaisesRegex(mv.ManifestError, match or "."):
            with self.artifacts(entry):
                self.fail("invalid artifact reached consumer")
        self.assertEqual(list(self.scratch.iterdir()), [])

    def test_manifest_order_identity_and_only_explicit_paths(self):
        self.make("ignored.parquet", b"not requested")
        ordered = mv.parse_manifest(self.payload(self.b, self.a))
        self.assertEqual(ordered, (self.a, self.b))
        with self.artifacts(self.b, self.a) as artifacts:
            self.assertEqual([x.entry for x in artifacts], list(ordered))
            self.assertEqual([x.staged_path.name for x in artifacts], ["0000.parquet", "0001.parquet"])
            for x, expected in zip(artifacts, (b"synthetic-a", b"synthetic-b"), strict=True):
                self.assertEqual(x.staged_path.read_bytes(), expected)
                self.assertEqual(x.entry.artifact_sha256, sha256(expected).hexdigest())
                self.assertNotEqual(x.entry.original_file_sha256, x.entry.artifact_sha256)
        self.assertTrue(all(not x.staged_path.exists() for x in artifacts))

    def test_same_artifact_digest_distinct_originals_are_permitted(self):
        other = self.make("same-bytes.parquet", b"synthetic-a")
        self.assertEqual(other.artifact_sha256, self.a.artifact_sha256)
        self.assertEqual(len(mv.parse_manifest(self.payload(other, self.a))), 2)

    def test_duplicate_path_and_original_identity(self):
        cases = ((replace(self.b, path="A.PARQUET"), "duplicate artifact path"),
            (replace(self.b, original_file_sha256=self.a.original_file_sha256), "duplicate original-source"))
        for entry, expected in cases:
            with self.subTest(expected=expected), self.assertRaisesRegex(mv.ManifestError, expected):
                mv.parse_manifest(self.payload(self.a, entry))

    def test_unsafe_paths(self):
        cases = (
            "../a.parquet", "a/../../b.parquet", "/a.parquet", "a/./b.parquet", "a//b.parquet",
            "C:/a.parquet", "C:a.parquet", "s3://bucket/a.parquet", "file:///a.parquet",
            "//host/share/a.parquet", r"\\host\share\a.parquet", r"\\?\C:\a.parquet",
            r"\\.\C:\a.parquet", r"a\b.parquet", "a.parquet:stream", "a/*.parquet", "a?.parquet",
            "a/[bc].parquet", "a/\"b.parquet", "a\x00.parquet", "a\n.parquet",
            "Aux.parquet", "prn.backup.parquet", "CON/x.parquet", "nUl.parquet",
            "COM0.parquet", "COM9/bin.parquet", "LPT1.parquet", "LPT².parquet",
            "conin$.parquet", "conout$.parquet", "A~1.parquet", "a./b.parquet", "a /b.parquet",
            "a.parquet ", ".hidden.parquet", "a.csv", "é.parquet", "a/" * 16 + "b.parquet",
            "a" * 121 + ".parquet", ("a" * 123 + "/") * 5 + "b.parquet",
        )
        for path in cases:
            with self.subTest(path=repr(path)), self.assertRaisesRegex(mv.ManifestError, "path"):
                mv.parse_manifest(self.payload(replace(self.a, path=path)))

    def test_path_bounds_allowed(self):
        name = "a" * 120 + ".PARQUET"
        self.assertEqual(mv.parse_manifest(self.payload(replace(self.a, path=name)))[0].path, name)

    def test_malformed_json_and_duplicate_keys(self):
        good = self.payload(self.a)
        cases = (b"", b"\xff", b"{", b"[" * 1500 + b"]" * 1500, b"\xef\xbb\xbf" + good,
                 b" " * ((1 << 20) + 1), b'{"version":1,"version":1,"entries":[]}',
                 good.replace(b'"size_bytes":', b'"size_bytes":1,"size_bytes":'))
        for payload in cases:
            with self.subTest(length=len(payload)), self.assertRaises(mv.ManifestError):
                mv.parse_manifest(payload)

    def test_bad_shapes_and_sizes(self):
        for payload in (self.payload(), self.payload(self.a, version=True),
            self.payload(self.a, version=2), self.payload(*([self.a] * 1025)),
            self.payload(replace(self.a, size_bytes=True)), self.payload(replace(self.a, size_bytes=0)),
            self.payload(replace(self.a, size_bytes=1 << 63)), self.payload(replace(self.a, size_bytes=1.0)),
            self.payload(replace(self.a, artifact_sha256="A"*64)),
            self.payload(replace(self.a, source_namespace="x/y")),
            self.payload(self.a).replace(b'"path":', b'"unexpected":')):
            with self.subTest(length=len(payload)), self.assertRaises(mv.ManifestError):
                mv.parse_manifest(payload)

    def test_missing_bad_size_bad_hash(self):
        self.refuse(replace(self.a, path="missing.parquet"), "I/O failed")
        self.refuse(replace(self.a, size_bytes=1), "size mismatch")
        self.refuse(replace(self.a, artifact_sha256="0"*64), "SHA-256 mismatch")

    def test_source_change_after_stage_does_not_touch_copy(self):
        with self.artifacts(self.a) as (artifact,):
            original = self.root / self.a.path
            original.unlink()
            original.write_bytes(b"replacement")
            self.assertEqual(artifact.staged_path.read_bytes(), b"synthetic-a")
        self.assertFalse(artifact.staged_path.exists())

    @unittest.skipIf(os.name == "nt", "Windows uses a real deny-write/delete handle test")
    def test_source_replaced_mid_copy_fails_closed(self):
        original = self.root / self.a.path
        copy = mv._copy

        def replace_during_copy(src, dst, size):
            result = copy(src, dst, size)
            original.rename(original.with_suffix(".old"))
            original.write_bytes(b"synthetic-a")  # Same bytes, different file identity.
            return result

        with patch.object(mv, "_copy", replace_during_copy):
            self.refuse(self.a, "changed while reading")

    @unittest.skipIf(os.name == "nt", "Windows uses a real deny-write/delete handle test")
    def test_in_place_source_write_detected(self):
        original = self.root / self.a.path
        copy = mv._copy
        before = original.stat()

        def write_during_copy(src, dst, size):
            result = copy(src, dst, size)
            original.write_bytes(b"x" * size)
            os.utime(original, ns=(before.st_atime_ns, before.st_mtime_ns - 2_000_000_000))
            return result

        with patch.object(mv, "_copy", write_during_copy):
            self.refuse(self.a, "changed while reading")

    @unittest.skipUnless(os.name == "nt", "requires Windows share enforcement")
    def test_windows_source_handle_denies_write_and_rename(self):
        path = self.root / self.a.path
        copy = mv._copy

        def check_locks(src, dst, size):
            with self.assertRaises(PermissionError):
                path.write_bytes(b"unauthorized test write")
            with self.assertRaises(PermissionError):
                path.rename(path.with_suffix(".old"))
            return copy(src, dst, size)

        with patch.object(mv, "_copy", check_locks):
            with self.artifacts(self.a) as (staged,):
                self.assertEqual(staged.staged_path.read_bytes(), b"synthetic-a")

    def test_link_and_linked_parent_rejected(self):
        if os.name == "nt":
            self.skipTest("Windows junction is covered separately; symlink privilege not assumed")
        file_link = self.root / "link.parquet"
        file_link.symlink_to(self.root / self.a.path)
        directory_link = self.root / "link-dir"
        directory_link.symlink_to(self.root / "batch", target_is_directory=True)
        self.refuse(replace(self.a, path="link.parquet"), "link")
        self.refuse(replace(self.b, path="link-dir/B.parquet"), "link")

    @unittest.skipUnless(os.name == "nt", "requires Windows junction")
    def test_windows_junction_in_landing_and_scratch_root(self):
        junction = self.root / "alias"
        target = self.root / "batch"
        command = Path(os.environ["SystemRoot"]) / "System32" / "cmd.exe"
        created = subprocess.run(
            [str(command), "/d", "/c", "mklink", "/J", str(junction), str(target)],
            capture_output=True, text=True, check=False,
        )
        if created.returncode:
            self.skipTest("could not create junction in the synthetic temp tree: " + created.stderr.strip())
        self.addCleanup(os.rmdir, junction)
        self.assertTrue(junction.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
        self.refuse(replace(self.b, path="alias/B.parquet"), "reparse")
        with self.assertRaisesRegex(mv.ManifestError, "reparse"):
            with mv.verified_artifacts(self.scratch, junction, (self.a,), max_total_bytes=1024):
                self.fail("junction root accepted")

    @unittest.skipUnless(os.name == "nt", "requires Windows root parsing")
    def test_windows_roots_deny_unc_extended_and_drive_relative_before_api(self):
        with patch.object(mv, "_windows_kernel", side_effect=AssertionError("filesystem API called")):
            for raw in (r"\\server\share\landing", r"\\?\C:\landing", r"\\.\C:\landing", r"C:landing"):
                with self.subTest(raw=raw), self.assertRaises(mv.ManifestError):
                    mv._root_path(PureWindowsPath(raw))

    def test_hard_link_rejected(self):
        link = self.root / "hard.parquet"
        try:
            os.link(self.root / self.a.path, link)
        except OSError as exc:
            self.skipTest(f"temporary filesystem does not permit hard links: {exc}")
        self.refuse(replace(self.a, path=link.name), "single-link")

    def test_directory_with_parquet_suffix_rejected(self):
        (self.root / "dir.parquet").mkdir()
        self.refuse(replace(self.a, path="dir.parquet"), "regular")

    @unittest.skipUnless(hasattr(os, "mkfifo"), "requires POSIX FIFO")
    def test_fifo_rejected_without_reading(self):
        os.mkfifo(self.root / "fifo.parquet")
        self.refuse(replace(self.a, path="fifo.parquet"), "regular")

    def test_failed_second_file_never_exposes_batch_and_cleans(self):
        with self.assertRaisesRegex(mv.ManifestError, "SHA-256 mismatch"):
            with self.artifacts(self.a, replace(self.b, artifact_sha256="0"*64)):
                self.fail("batch exposed after failure")
        self.assertEqual(list(self.scratch.iterdir()), [])

    def test_disk_full_after_partial_write_cleans(self):
        def exhaust_disk(source, destination, size):
            destination.write(source.read(1))
            raise OSError(errno.ENOSPC, "synthetic full disk")

        with patch.object(mv, "_copy", exhaust_disk):
            self.refuse(self.a, "staging I/O failed")

    @unittest.skipIf(os.name == "nt", "Windows junction covers linked scratch")
    def test_linked_approved_roots_rejected(self):
        alias = self.root.parent / "alias"
        for i, destination in enumerate((self.root, self.scratch)):
            alias.symlink_to(destination, target_is_directory=True)
            source, scratch = (alias, self.scratch) if i == 0 else (self.root, alias)
            with self.assertRaises(mv.ManifestError):
                with mv.verified_artifacts(source, scratch, (self.a,), max_total_bytes=1024):
                    self.fail("linked approved root accepted")
            alias.unlink()

    def test_consumer_exception_propagates_and_cleans(self):
        with self.assertRaisesRegex(OSError, "consumer failed"):
            with self.artifacts(self.a):
                raise OSError("consumer failed")
        self.assertEqual(list(self.scratch.iterdir()), [])

    def test_budget_exact_and_one_byte_over(self):
        total = self.a.size_bytes + self.b.size_bytes
        with self.artifacts(self.b, self.a, max_total_bytes=total) as artifacts:
            self.assertEqual(len(artifacts), 2)
        with self.assertRaisesRegex(mv.ManifestError, "byte budget"):
            with self.artifacts(self.b, self.a, max_total_bytes=total - 1):
                self.fail("budget exceeded")

    def test_free_space_preflight(self):
        with patch.object(mv.shutil, "disk_usage", return_value=SimpleNamespace(free=1)):
            with self.assertRaisesRegex(mv.ManifestError, "scratch disk space"):
                with self.artifacts(self.a):
                    self.fail("insufficient disk space accepted")

    def test_roots_must_not_overlap_or_be_relative(self):
        nested = self.root / "nested"
        nested.mkdir()
        for source, scratch in ((self.root, nested), (self.root, self.root),
                                (nested, self.root), (Path("relative"), self.scratch)):
            with self.subTest(source=source, scratch=scratch), self.assertRaises(mv.ManifestError):
                with mv.verified_artifacts(source, scratch, (self.a,), max_total_bytes=1024):
                    self.fail("unsafe roots accepted")

    def test_chunk_bounds_and_multichunk_disk_copy(self):
        payload = b"a" * (2 * mv._CHUNK) + b"xyz"
        artifact = self.make("large.parquet", payload)
        observed = []

        class BoundedSource(BytesIO):
            def read(self, n=-1):
                observed.append(n)
                return super().read(n)

        destination = BytesIO()
        self.assertEqual(mv._copy(BoundedSource(payload), destination, len(payload)), sha256(payload).hexdigest())
        self.assertEqual(observed, [mv._CHUNK, mv._CHUNK, 3, 1])
        with self.artifacts(artifact) as (staged,):
            self.assertEqual(staged.staged_path.stat().st_size, len(payload))
            self.assertEqual(staged.staged_path.read_bytes(), payload)

    def test_copy_growth_truncation_short_write(self):
        for data, size, expected in ((b"abc", 2, "grew"), (b"ab", 3, "truncated")):
            with self.subTest(expected=expected), self.assertRaisesRegex(mv.ManifestError, expected):
                mv._copy(BytesIO(data), BytesIO(), size)
        with self.assertRaisesRegex(mv.ManifestError, "incomplete staging write"):
            mv._copy(BytesIO(b"x"), Mock(write=lambda _: 0), 1)


if __name__ == "__main__":
    unittest.main()
