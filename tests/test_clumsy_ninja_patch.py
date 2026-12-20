import base64
import itertools
import struct
import unittest
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "bin" / "clumsy-ninja-patch"
loader = SourceFileLoader("clumsy_ninja_patch", str(TOOL))
spec = spec_from_loader(loader.name, loader)
assert spec
patch = module_from_spec(spec)
loader.exec_module(patch)

HAS_CODE, LARGE_HEAP = 0x0101000C, 0x0101035A


def axml(ids, attrs):
	"""A binary manifest with a resource map and one element; attrs are (name index, type, data)."""
	res_map = struct.pack(f"<HHI{len(ids)}I", 0x0180, 8, 8 + 4 * len(ids), *ids)
	body = b"".join(struct.pack("<IIiHBBI", 0, name, -1, 8, 0, kind, data) for name, kind, data in attrs)
	ext = struct.pack("<IIHHHHHH", 0xFFFFFFFF, 0, 20, 20, len(attrs), 0, 0, 0)
	element = struct.pack("<HHIII", 0x0102, 16, 16 + len(ext) + len(body), 1, 0xFFFFFFFF) + ext + body
	chunks = res_map + element
	return struct.pack("<HHI", 0x0003, 8, 8 + len(chunks)) + chunks


class Manifest(unittest.TestCase):
	def test_allow_backup_becomes_debuggable(self):
		ids = [HAS_CODE, patch.ATTR_ALLOW_BACKUP, LARGE_HEAP]
		src = axml(ids, [(0, 0x12, 0xFFFFFFFF), (1, 0x12, 0), (2, 0x12, 0xFFFFFFFF)])
		out = patch.patch_manifest(src)
		self.assertEqual(len(out), len(src))
		self.assertEqual(struct.unpack_from("<3I", out, 16), (HAS_CODE, patch.ATTR_DEBUGGABLE, LARGE_HEAP))
		value = 8 + 20 + 16 + 20 + 20 + 12  # typed value of the second attribute
		self.assertEqual(struct.unpack_from("<HBBI", out, value), (8, 0, 0x12, 0xFFFFFFFF))

	def test_refuses_a_manifest_without_allow_backup(self):
		with self.assertRaises(SystemExit):
			patch.patch_manifest(axml([HAS_CODE, LARGE_HEAP], [(0, 0x12, 0xFFFFFFFF)]))

	def test_refuses_a_debuggable_manifest(self):
		ids = [HAS_CODE, patch.ATTR_DEBUGGABLE, patch.ATTR_ALLOW_BACKUP]
		with self.assertRaises(SystemExit):
			patch.patch_manifest(axml(ids, [(2, 0x12, 0)]))


class Cutout(unittest.TestCase):
	def test_application_class_is_replaced_in_place(self):
		old, new = (name.encode("utf-16-le") for name in patch.APP_CLASS)
		out = patch.patch_app_class(b"head" + old + b"tail")
		self.assertEqual(out, b"head" + new + b"tail")
		self.assertEqual(len(old), len(new))

	def test_refuses_a_manifest_with_another_application_class(self):
		with self.assertRaises(SystemExit):
			patch.patch_app_class("some.other.Application".encode("utf-16-le"))

	def test_dex_holds_the_class_the_manifest_names(self):
		dex = base64.b64decode("".join(patch.CUTOUT_DEX))
		self.assertEqual(dex[:4], b"dex\n")
		self.assertEqual(struct.unpack_from("<I", dex, 32)[0], len(dex))  # file size in the header
		self.assertIn(("L" + patch.APP_CLASS[1].replace(".", "/") + ";").encode(), dex)
		self.assertIn(b"layoutInDisplayCutoutMode", dex)


class Library(unittest.TestCase):
	def test_refuses_an_unknown_library(self):
		with self.assertRaises(SystemExit):
			patch.patch_lib(b"\0" * 64, 60)

	def test_refuses_unexpected_bytes(self):
		with self.assertRaises(SystemExit):
			patch.patch_bytes(bytearray(8), 0, b"\x02\0\0\0", b"\x01\0\0\0")

	CODE = (
		"DRAG",
		"STORE",
		"RESUME_HOOK",
		"RESUME_CAVE",
		"LOADING_HOOK",
		"LOADING_CAVE",
		"WAKE_HOOK",
		"WAKE_CAVE",
		"DRAIN",
	)

	def test_code_patches_replace_whole_instructions(self):
		for offset, old, new in (getattr(patch, name) for name in self.CODE):
			self.assertEqual(len(old), len(new))
			self.assertEqual(len(old) % 4, 0)
			self.assertEqual(offset % 4, 0)

	def test_code_patches_do_not_overlap(self):
		spans = sorted((offset, offset + len(old)) for offset, old, _ in (getattr(patch, name) for name in self.CODE))
		for (_, end), (start, _) in itertools.pairwise(spans):
			self.assertLessEqual(end, start)

	def test_replaces_expected_bytes(self):
		data = bytearray(b"\x02\0\0\0rest")
		patch.patch_bytes(data, 0, b"\x02\0\0\0", b"\x01\0\0\0")
		self.assertEqual(bytes(data), b"\x01\0\0\0rest")


if __name__ == "__main__":
	unittest.main()
