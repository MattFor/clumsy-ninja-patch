import base64
import hashlib
import itertools
import re
import struct
import unittest
import zlib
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

	def test_adds_config_changes_to_the_game_only(self):
		ids = [HAS_CODE, 0x0101001F]
		movie = axml(ids, [(1, 0x11, 0x480)])
		out = patch.patch_config_changes(movie + axml(ids, [(1, 0x11, 0x4A0)]))
		self.assertEqual(out, movie + axml(ids, [(1, 0x11, 0x6F0)]))
		with self.assertRaises(SystemExit):
			patch.patch_config_changes(movie)


def string_pool(*strings):
	data, offsets = b"", []
	for text in strings:
		offsets.append(len(data))
		data += struct.pack("<H", len(text)) + text.encode("utf-16-le") + b"\0\0"
	data += bytes(-len(data) % 4)
	start = 28 + 4 * len(strings)
	return (
		struct.pack(f"<HHIIIIII{len(offsets)}I", 1, 28, start + len(data), len(strings), 0, 0, start, 0, *offsets)
		+ data
	)


def elements(axml):
	"""The elements of a binary manifest: (name, {resource id: string or typed value}), or (/name, {}) for an end."""
	size, count, _, _, start = struct.unpack_from("<IIIII", axml, 12)
	strings, found = [], []
	for offset in struct.unpack_from(f"<{count}I", axml, 36):
		at = 8 + start + offset
		length = struct.unpack_from("<H", axml, at)[0]
		strings.append(axml[at + 2 : at + 2 + 2 * length].decode("utf-16-le"))
	at = 8 + size
	ids = struct.unpack_from(f"<{struct.unpack_from('<I', axml, at + 4)[0] // 4 - 2}I", axml, at + 8)
	while at < len(axml):
		kind, header, size = struct.unpack_from("<HHI", axml, at)
		if kind == 0x0102:
			attributes = {}
			for i in range(struct.unpack_from("<H", axml, at + header + 12)[0]):
				_, name, raw, _, _, kind, value = struct.unpack_from("<IIIHBBI", axml, at + header + 20 + 20 * i)
				assert raw == (value if kind == 3 else 0xFFFFFFFF)
				attributes[ids[name], strings[name]] = strings[value] if kind == 3 else (kind, value)
			found.append((strings[struct.unpack_from("<I", axml, at + header + 4)[0]], attributes))
		elif kind == 0x0103:
			found.append(("/" + strings[struct.unpack_from("<I", axml, at + header + 4)[0]], {}))
		at += size
	assert at == len(axml)
	return found


def node(kind, name, *attributes):
	"""The start (0x0102) or end (0x0103) of an element; attributes are (name index, raw value, type, data)."""
	body = b"".join(struct.pack("<IIIHBBI", 0, i, raw, 8, 0, t, v) for i, raw, t, v in attributes)
	ext = struct.pack("<HHHHHH", 20, 20, len(attributes), 0, 0, 0) + body if kind == 0x0102 else b""
	return struct.pack("<HHIIiiI", kind, 16, 24 + len(ext), 1, -1, -1, name) + ext


class SaveKit(unittest.TestCase):
	def manifest(self):
		pool = string_pool("name", "application", "activity", "the.game")
		res_map = struct.pack("<HHII", 0x0180, 8, 12, 0x01010003)
		game = node(0x0102, 2, (0, 3, 3, 3)) + node(0x0103, 2)
		chunks = pool + res_map + node(0x0102, 1) + game + node(0x0103, 1)
		return struct.pack("<HHI", 3, 8, 8 + len(chunks)) + chunks

	def test_parts_go_to_the_end_of_the_application(self):
		before, out = elements(self.manifest()), patch.add_save_kit(self.manifest())
		self.assertEqual(struct.unpack_from("<I", out, 4)[0], len(out))
		after = elements(out)
		self.assertEqual(after[:3] + after[-1:], before)
		parts = [(tag, dict(attributes)) for tag, attributes in patch.SAVE_KIT]
		self.assertEqual(after[3:-1:2], parts)
		self.assertEqual(after[4:-1:2], [("/" + tag, {}) for tag, _ in parts])

	def test_attributes_are_in_the_order_of_their_ids(self):
		for _, attributes in patch.SAVE_KIT:
			ids = [res_id for (res_id, _), _ in attributes]
			self.assertEqual(ids, sorted(ids))

	def test_dex_holds_the_classes_the_manifest_names(self):
		dex = zlib.decompress(base64.b64decode(patch.SAVE_KIT_DEX))
		self.assertEqual(struct.unpack_from("<I", dex, 32)[0], len(dex))
		for tag, attributes in patch.SAVE_KIT:
			if tag != "meta-data":
				self.assertIn(("L" + str(dict(attributes)[patch.NAME]).replace(".", "/") + ";").encode(), dex)


class Storage(unittest.TestCase):
	def manifest(self, *storage):
		"""A manifest with INTERNET and largeHeap; storage names two more permissions and two more flags."""
		names = ["name", *storage[2:], "largeHeap", "uses-permission", "application", "INTERNET", *storage[:2]]
		pool = string_pool(*names)
		res_map = struct.pack("<HHI4I", 0x0180, 8, 24, 0x01010003, 0x01010603, 0x01010614, LARGE_HEAP)
		asked = b"".join(node(0x0102, 4, (0, i, 3, i)) + node(0x0103, 4) for i in (6, 7, 8))
		flags = [(i, 0xFFFFFFFF, 0x12, 0xFFFFFFFF) for i in (1, 2, 3)]
		chunks = pool + res_map + asked + node(0x0102, 5, *flags) + node(0x0103, 5)
		return struct.pack("<HHI", 3, 8, 8 + len(chunks)) + chunks

	def test_only_the_storage_parts_leave_the_manifest(self):
		out = patch.remove_storage_access(self.manifest(*sorted(patch.STORAGE_ACCESS)))
		self.assertEqual(struct.unpack_from("<I", out, 4)[0], len(out))
		expected = [
			("uses-permission", {(0x01010003, "name"): "INTERNET"}),
			("/uses-permission", {}),
			("application", {(LARGE_HEAP, "largeHeap"): (0x12, 0xFFFFFFFF)}),
			("/application", {}),
		]
		self.assertEqual(elements(out), expected)

	def test_refuses_a_manifest_without_the_storage_parts(self):
		with self.assertRaises(SystemExit):
			patch.remove_storage_access(self.manifest("CAMERA", "VIBRATE", "one", "two"))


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
		"SCREEN_ON",
		"STORAGE",
		"SEARCH_FIRST",
		"SEARCH_OBB",
		"SEARCH_APK",
		"NAME_HOOK",
		"NAME_CAVE",
		"TYPED_HOOK",
		"TYPED_CAVE",
		"EDITION_LINK",
		"EDITION_TEXT",
		"EDITION_SIZE",
		"EDITION_READ",
		"EDITION_HOOK",
		"EDITION_CAVE",
	)

	def test_settings_page_shows_the_version_of_the_tool(self):
		offset, _, text = patch.EDITION_TEXT
		self.assertEqual(text.rstrip(b"\0"), patch.EDITION)
		self.assertIn(f"\nMattFor Edition v{patch.VERSION}\n".encode(), patch.EDITION)
		self.assertRegex(patch.VERSION, r"^\d+\.\d+\.\d+$")
		# mov w21, #size and adr x10, text
		self.assertEqual(struct.unpack("<I", patch.EDITION_SIZE[2])[0], 0x52800015 | len(patch.EDITION) << 5)
		at, _, adr = patch.EDITION_READ
		adr = struct.unpack("<I", adr)[0]
		distance = (adr >> 5 & 0x7FFFF) << 2 | adr >> 29 & 3
		self.assertEqual((adr & 0x9F00001F, at + distance - (1 << 21)), (0x1000000A, offset))

	def test_version_is_not_older_than_the_changelog(self):
		changelog = (TOOL.parent.parent / "CHANGELOG.md").read_text(encoding="utf-8")
		released = re.search(r"^## \[(\d+)\.(\d+)\.(\d+)\]", changelog, re.MULTILINE)
		assert released
		self.assertGreaterEqual([int(n) for n in patch.VERSION.split(".")], [int(n) for n in released.groups()])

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


def branches(code):
	"""Every jump of a script as (position, target); fails when a jump or a function ends inside an instruction."""
	found, starts, ends, at = [], set(), set(), 0
	while at < len(code):
		starts.add(at)
		after = at + (1 if code[at] < 0x80 else 3 + struct.unpack_from("<H", code, at + 1)[0])
		if code[at] in (patch.JUMP, patch.IF):
			found.append((at, after + struct.unpack_from("<h", code, after - 2)[0]))
		elif code[at] in (patch.FUNCTION, patch.FUNCTION2):
			ends.add(after + struct.unpack_from("<H", code, after - 2)[0])
		at = after
	assert at == len(code) and {target for _, target in found} | ends <= starts | {at}
	return found


def jump(length):
	return struct.pack("<BHh", patch.JUMP, 2, length)


class Screens(unittest.TestCase):
	STOP = b"\x07"

	def test_edits_are_whole_scripts_in_order(self):
		for *_, edits in patch.SCREENS:
			for start, end, new in edits:
				self.assertLessEqual(start, end)
				branches(new)
			for (_, end, _), (start, _, _) in itertools.pairwise(edits):
				self.assertLessEqual(end, start)

	def test_push_keeps_the_type_of_a_value(self):
		self.assertEqual(patch.push("a", 1, True, False), b"\x96\x0c\0" + b"\0a\0" + b"\7\1\0\0\0" + b"\5\1" + b"\5\0")

	def test_splice_corrects_jumps_and_function_sizes(self):
		# a function with a loop: jump over the old code to the end, old code, jump back to the start
		loop = jump(3 + 5) + self.STOP * 3 + jump(-13)
		code = self.STOP + patch.function(loop) + self.STOP
		at = code.index(self.STOP * 3)
		for new in (patch.push("longer", 1), b"", self.STOP):
			out = patch.splice(code, at, at + 3, new)
			self.assertEqual(
				out, self.STOP + patch.function(jump(len(new) + 5) + new + jump(-10 - len(new))) + self.STOP
			)
			branches(out)

	def test_splice_leaves_other_code_alone(self):
		before = patch.function(jump(1) + self.STOP) + self.STOP
		after = patch.unless(patch.read("name"), self.STOP)
		self.assertEqual(patch.splice(before + after, len(before), len(before), self.STOP), before + self.STOP + after)

	def test_screen_sizes_follow_the_new_script(self):
		def screen(script):
			tag = struct.pack("<HI", 12 << 6 | 63, len(script)) + script
			size = struct.pack("<I", 8 + len(tag) + 2)
			return size, b"GFX\x08" + size + tag + b"\0\0"

		size, movie = screen(self.STOP * 2)
		gfx = b"\0$Nmg\0\0\0\0Z\0F" + size + zlib.compress(movie)
		edits = ((14, 15, b""), (15, 16, patch.push("text")))
		out = patch.patch_screen(gfx, hashlib.sha256(gfx).hexdigest(), 8, edits)
		size, movie = screen(patch.push("text"))
		self.assertEqual(out[:16], gfx[:12] + size)
		self.assertEqual(zlib.decompress(out[16:]), movie)
		with self.assertRaises(SystemExit):
			patch.patch_screen(gfx, "0" * 64, 8, edits)


if __name__ == "__main__":
	unittest.main()
