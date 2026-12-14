"""Tests for playbooks_kobo. Expected values are written by hand, never computed by the module."""
import argparse
import hashlib
import io
import os
import sqlite3
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ["PLAYBOOKS_KOBO_LANG"] = "pt"
os.environ["PLAYBOOKS_KOBO_COUNTRY"] = "PT"
import playbooks_kobo as pk  # noqa: E402


def epub_bytes(title: str = "x") -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", "<container/>")
        z.writestr("content.opf", f"<title>{title}</title>")
    return buf.getvalue()


def item(vid, title, authors, kind="uploaded"):
    access = {}
    if kind == "uploaded":
        access = {"pdf": {"isAvailable": True,
                          "downloadLink": f"http://books.google.pt/books/download/x?id={vid}&output=uploaded_content&source=gbs_api"}}
    elif kind == "drm":
        access = {"epub": {"isAvailable": True, "acsTokenLink": f"http://books.google.pt/books/download/x.acsm?id={vid}"}}
    return {"id": vid, "volumeInfo": {"title": title, "authors": authors}, "accessInfo": access}


class TempHome(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.old = os.environ.get("PLAYBOOKS_KOBO_HOME")
        os.environ["PLAYBOOKS_KOBO_HOME"] = str(self.base / "home")

    def tearDown(self):
        if self.old is None:
            os.environ.pop("PLAYBOOKS_KOBO_HOME", None)
        else:
            os.environ["PLAYBOOKS_KOBO_HOME"] = self.old
        self.tmp.cleanup()


class Matching(unittest.TestCase):
    def test_same_book_positive(self):
        cases = [
            (("Jane Eyre", ["Charlotte Brontë"]), ("Jane Eyre", ["Charlotte Bronte"]), "exact"),
            (("A Glória dos Traidores", ["George R. R. Martin"]), ("A Gloria dos Traidores", ["George R.R. Martin"]), "exact"),
            (("Longmire 01 - The Cold Dish", ["Johnson, Craig"]), ("The Cold Dish", ["Craig Johnson"]), "partial"),
            (("A Balada dos Dragões Caídos – Moonfall #2", ["Sarah A. Parker"]), ("A Balada dos Dragões Caídos", ["Sarah A. Parker"]), "partial"),
            (("O Intruso", ["Stephen King"]), ("O Intruso", []), "exact"),
            (("Echoes - Kingdom Saga #2", ["Ana Silva"]), ("Echoes", ["Ana Silva"]), "partial"),
            (("Spoiler Alert the Hero Dies.pdf", []), ("Spoiler Alert: The Hero Dies", ["Michael Ausiello"]), "exact"),
            (("Dracula.EPUB", ["Bram Stoker"]), ("Dracula", ["Bram Stoker"]), "exact"),
        ]
        for (t1, a1), (t2, a2), want in cases:
            with self.subTest(t1=t1, t2=t2):
                self.assertEqual(pk.same_book(t1, a1, t2, a2), want)

    def test_same_book_negative(self):
        cases = [
            (("Dracula", ["Bram Stoker"]), ("Dracula", ["Someone Else"])),
            (("Holly", ["Stephen King"]), ("Holly Jolly", ["Stephen King"])),
            (("It", ["Stephen King"]), ("It Ends with Us", ["Colleen Hoover"])),
            (("Longmire 01 - The Cold Dish", []), ("The Cold Dish", ["Craig Johnson"])),
            (("Kindred", ["Octavia E. Butler"]), ("Kindred Spirits", ["Octavia E. Butler"])),
            (("Dune", ["Frank Herbert"]), ("Dune Messiah", ["Frank Herbert"])),
            (("Shining", ["Stephen King"]), ("Shining Girls", ["Stephen King"])),
            (("Wolf Hall 2", ["Hilary Mantel"]), ("Wolf Hall", ["Hilary Mantel"])),
            (("The Cold Dish 2", ["Craig Johnson"]), ("The Cold Dish", ["Craig Johnson"])),
            (("", ["Stephen King"]), ("", ["Stephen King"])),
        ]
        for (t1, a1), (t2, a2) in cases:
            with self.subTest(t1=t1, t2=t2):
                self.assertIsNone(pk.same_book(t1, a1, t2, a2))

    def test_find_match_prefers_exact(self):
        books = [{"title": "Longmire 01 - The Cold Dish", "authors": ["Craig Johnson"]},
                 {"title": "The Cold Dish", "authors": ["Craig Johnson"]}]
        found, how = pk.find_match({"title": "The Cold Dish", "authors": ["Johnson, Craig"]}, books)
        self.assertEqual((found["title"], how), ("The Cold Dish", "exact"))


class Parsing(unittest.TestCase):
    def test_uploaded_item_has_link_and_no_drm(self):
        rec = pk.parse_item(item("A1", "Dracula", ["Bram Stoker"]))
        self.assertEqual(rec["link"], "http://books.google.pt/books/download/x?id=A1&output=uploaded_content&source=gbs_api")
        self.assertFalse(rec["drm"])

    def test_bought_item_with_acs_only_is_drm(self):
        rec = pk.parse_item(item("B1", "Bought", ["X"], kind="drm"))
        self.assertTrue(rec["drm"])
        self.assertIsNone(rec["link"])

    def test_missing_fields(self):
        rec = pk.parse_item({"id": "C1"})
        self.assertEqual((rec["title"], rec["authors"], rec["link"], rec["drm"]), ("", [], None, False))


class Network(unittest.TestCase):
    def test_host_allowed(self):
        self.assertTrue(pk.host_allowed("https://books.google.pt/books/download/x"))
        self.assertTrue(pk.host_allowed("https://books.googleusercontent.com/books/content?x=1"))
        self.assertTrue(pk.host_allowed("https://www.googleapis.com/books/v1/x"))
        self.assertFalse(pk.host_allowed("http://books.google.pt/books/download/x"))
        self.assertFalse(pk.host_allowed("https://books.google.pt.evil.com/x"))
        self.assertFalse(pk.host_allowed("https://evilgoogle.com/x"))
        self.assertFalse(pk.host_allowed("https://127.0.0.1/x"))

    def test_https_upgrade(self):
        self.assertEqual(pk.https("http://books.google.pt/a?b=1"), "https://books.google.pt/a?b=1")
        self.assertEqual(pk.https("https://x.google.com/"), "https://x.google.com/")

    def test_http_get_refuses_foreign_host_before_sending(self):
        with self.assertRaises(pk.SyncError):
            pk.http_get("https://example.com/book.epub", "token")


class Files(unittest.TestCase):
    def test_book_kind(self):
        self.assertEqual(pk.book_kind(epub_bytes()), "epub")
        self.assertEqual(pk.book_kind(b"%PDF-1.7\n..."), "pdf")
        self.assertIsNone(pk.book_kind(b"<html><body>Sign in</body></html>"))
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("readme.txt", "not a book")
        self.assertIsNone(pk.book_kind(buf.getvalue()))
        self.assertIsNone(pk.book_kind(b"PK\x03\x04garbage"))

    def test_file_name(self):
        self.assertEqual(pk.file_name("Quem: eu? <sim>", ["Ana / B"], "epub", "ID"), "Ana B - Quem eu sim.epub")
        self.assertEqual(pk.file_name("", [], "pdf", "ID9"), "ID9.pdf")
        self.assertEqual(pk.file_name("Dracula", [], "epub", "ID"), "Dracula.epub")
        self.assertLessEqual(len(pk.file_name("x" * 300, ["A"], "epub", "ID")), 115)


class Kobo(TempHome):
    def make_kobo(self, rows):
        root = self.base / "kobo"
        (root / ".kobo").mkdir(parents=True)
        con = sqlite3.connect(str(root / ".kobo" / "KoboReader.sqlite"))
        con.execute("CREATE TABLE content (ContentID TEXT, ContentType INTEGER, Title TEXT, Attribution TEXT)")
        con.executemany("INSERT INTO content VALUES (?,?,?,?)", rows)
        con.commit()
        con.close()
        return root

    def test_read_kobo_books_only_type_6(self):
        root = self.make_kobo([
            ("file:///mnt/onboard/a.epub", 6, "The Cold Dish", "Craig Johnson"),
            ("file:///mnt/onboard/a.epub#ch1", 9, "Chapter 1", None),
            ("store-id", 6, "Dark Water Daughter", "H. M. Long"),
            ("file:///mnt/onboard/b.epub", 6, None, None),
        ])
        books = pk.read_kobo_books(root)
        self.assertEqual(books, [
            {"title": "The Cold Dish", "authors": ["Craig Johnson"]},
            {"title": "Dark Water Daughter", "authors": ["H. M. Long"]},
            {"title": "", "authors": []},
        ])


class Classify(TempHome):
    def library(self):
        return [pk.parse_item(i) for i in [
            item("N1", "Paradox Hotel", ["Rob Hart"]),
            item("D1", "Jane Eyre", ["Charlotte Brontë"]),
            item("D2", "Jane Eyre", ["Charlotte Bronte"]),
            item("K1", "Longmire 01 - The Cold Dish", ["Johnson, Craig"]),
            item("B1", "Bought Book", ["Some Author"], kind="drm"),
            item("OLD", "Already Seen", ["Someone"]),
        ]]

    def kobo(self):
        return [{"title": "The Cold Dish", "authors": ["Craig Johnson"]}]

    def test_all_mode(self):
        state = pk.new_state()
        counts = pk.classify(self.library(), state, self.kobo(), start_mode="all")
        got = {vid: rec["status"] for vid, rec in state["volumes"].items()}
        self.assertEqual(got, {"N1": "to_download", "D1": "to_download", "D2": "duplicate",
                               "K1": "on_kobo", "B1": "drm", "OLD": "to_download"})
        self.assertEqual(state["volumes"]["D2"]["twin"], "D1")
        self.assertEqual(state["volumes"]["K1"]["match"], "partial")
        self.assertEqual(counts, {"to_download": 3, "duplicate": 1, "on_kobo": 1, "drm": 1})

    def test_new_only_mode_sends_nothing_now(self):
        state = pk.new_state()
        pk.classify(self.library(), state, self.kobo(), start_mode="new")
        got = {vid: rec["status"] for vid, rec in state["volumes"].items()}
        self.assertEqual(got, {"N1": "known", "D1": "known", "D2": "duplicate", "K1": "known", "B1": "drm", "OLD": "known"})

    def test_later_run_only_touches_unseen_ids(self):
        state = pk.new_state()
        pk.classify(self.library(), state, self.kobo(), start_mode="new")
        later = self.library() + [pk.parse_item(item("NEW", "Holly", ["Stephen King"])),
                                  pk.parse_item(item("NEW2", "Paradox Hotel", ["Rob Hart"])),
                                  pk.parse_item(item("NEW3", "The Cold Dish", ["Craig Johnson"]))]
        counts = pk.classify(later, state, self.kobo())
        self.assertEqual(state["volumes"]["NEW"]["status"], "to_download")
        self.assertEqual(state["volumes"]["NEW2"]["status"], "duplicate")
        self.assertEqual(state["volumes"]["NEW3"]["status"], "duplicate")
        self.assertEqual(state["volumes"]["N1"]["status"], "known")
        self.assertEqual(counts, {"to_download": 1, "duplicate": 2})


class Exclusions(TempHome):
    def test_load_exclusions(self):
        base = self.base / "x"
        base.mkdir()
        (base / "exclude.txt").write_text(
            "﻿# comentário\n\nAAA1  # Read - Livro\n  BBB2\t# Grow\nCCC3 resto da linha\n#DDD4\n", encoding="utf-8")
        self.assertEqual(pk.load_exclusions(base), {"AAA1", "BBB2", "CCC3"})
        self.assertEqual(pk.load_exclusions(self.base / "missing"), set())

    def test_excluded_book_and_its_twin_are_not_sent(self):
        library = [pk.parse_item(i) for i in [
            item("TWIN", "Atomic Habits", ["James Clear"]),
            item("SHELF", "Atomic Habits", ["James Clear"]),
            item("N1", "Paradox Hotel", ["Rob Hart"]),
        ]]
        state = pk.new_state()
        counts = pk.classify(library, state, [], start_mode="all", excluded={"SHELF"})
        got = {vid: rec["status"] for vid, rec in state["volumes"].items()}
        self.assertEqual(got, {"SHELF": "excluded", "TWIN": "duplicate", "N1": "to_download"})
        self.assertEqual(counts, {"excluded": 1, "duplicate": 1, "to_download": 1})

    def test_exclusion_added_later_stops_a_waiting_book(self):
        library = [pk.parse_item(item("N1", "Paradox Hotel", ["Rob Hart"])),
                   pk.parse_item(item("N2", "Holly", ["Stephen King"]))]
        state = pk.new_state()
        pk.classify(library, state, [], start_mode="all")
        state["volumes"]["N2"]["status"] = "delivered"
        pk.classify(library, state, [], excluded={"N1", "N2"})
        self.assertEqual(state["volumes"]["N1"]["status"], "excluded")
        self.assertEqual(state["volumes"]["N2"]["status"], "delivered")


class Deliver(TempHome):
    def setUp(self):
        super().setUp()
        self.kobo = self.base / "kobo"
        self.kobo.mkdir()
        self.outbox = self.base / "outbox"
        self.outbox.mkdir()

    def pending(self, vid, title, authors, data):
        name = pk.file_name(title, authors, "epub", vid)
        (self.outbox / name).write_bytes(data)
        return {"id": vid, "title": title, "authors": authors, "status": "pending", "file": name,
                "size": len(data), "sha256": hashlib.sha256(data).hexdigest()}

    def test_copies_verifies_and_clears_outbox(self):
        data = epub_bytes("paradox")
        state = {"volumes": {"N1": self.pending("N1", "Paradox Hotel", ["Rob Hart"], data)}}
        copied, skipped = pk.deliver(state, self.kobo, [], self.outbox)
        self.assertEqual((copied, skipped), (1, 0))
        target = self.kobo / "Play Books" / "Rob Hart - Paradox Hotel.epub"
        self.assertEqual(target.read_bytes(), data)
        self.assertFalse((self.outbox / "Rob Hart - Paradox Hotel.epub").exists())
        self.assertEqual(state["volumes"]["N1"]["status"], "delivered")
        self.assertEqual(list((self.kobo / "Play Books").glob("*.part")), [])

    def test_skips_book_that_appeared_on_kobo_meanwhile(self):
        state = {"volumes": {"N1": self.pending("N1", "Holly", ["Stephen King"], epub_bytes("h"))}}
        copied, skipped = pk.deliver(state, self.kobo, [{"title": "Holly", "authors": ["Stephen King"]}], self.outbox)
        self.assertEqual((copied, skipped), (0, 1))
        self.assertEqual(state["volumes"]["N1"]["status"], "on_kobo")
        self.assertFalse((self.kobo / "Play Books").exists())

    def test_name_clash_with_other_file_keeps_both(self):
        (self.kobo / "Play Books").mkdir()
        (self.kobo / "Play Books" / "Rob Hart - Paradox Hotel.epub").write_bytes(b"other book")
        state = {"volumes": {"N1": self.pending("N1", "Paradox Hotel", ["Rob Hart"], epub_bytes("p"))}}
        pk.deliver(state, self.kobo, [], self.outbox)
        self.assertEqual((self.kobo / "Play Books" / "Rob Hart - Paradox Hotel.epub").read_bytes(), b"other book")
        self.assertTrue((self.kobo / "Play Books" / "Rob Hart - Paradox Hotel (2).epub").is_file())

    def test_same_file_already_there_is_not_copied_twice(self):
        data = epub_bytes("p")
        (self.kobo / "Play Books").mkdir()
        (self.kobo / "Play Books" / "Rob Hart - Paradox Hotel.epub").write_bytes(data)
        state = {"volumes": {"N1": self.pending("N1", "Paradox Hotel", ["Rob Hart"], data)}}
        pk.deliver(state, self.kobo, [], self.outbox)
        self.assertEqual(sorted(p.name for p in (self.kobo / "Play Books").iterdir()), ["Rob Hart - Paradox Hotel.epub"])
        self.assertEqual(state["volumes"]["N1"]["status"], "delivered")

    def test_corrupted_copy_is_refused_and_left_out(self):
        state = {"volumes": {"N1": self.pending("N1", "Paradox Hotel", ["Rob Hart"], epub_bytes("p"))}}
        real_copy = pk.shutil.copyfile

        def bad_copy(src, dst):
            Path(dst).write_bytes(b"truncated")
        pk.shutil.copyfile = bad_copy
        try:
            with self.assertRaises(pk.SyncError):
                pk.deliver(state, self.kobo, [], self.outbox)
        finally:
            pk.shutil.copyfile = real_copy
        self.assertEqual(list((self.kobo / "Play Books").iterdir()), [])
        self.assertEqual(state["volumes"]["N1"]["status"], "pending")
        self.assertTrue((self.outbox / "Rob Hart - Paradox Hotel.epub").is_file())

    def test_missing_outbox_file_goes_back_to_download(self):
        rec = self.pending("N1", "Paradox Hotel", ["Rob Hart"], epub_bytes("p"))
        (self.outbox / rec["file"]).unlink()
        state = {"volumes": {"N1": rec}}
        self.assertEqual(pk.deliver(state, self.kobo, [], self.outbox), (0, 0))
        self.assertEqual(state["volumes"]["N1"]["status"], "to_download")


class Progress(TempHome):
    def test_say_reaches_listeners(self):
        got = []
        pk.LISTENERS.append(got.append)
        try:
            pk.say("olá")
        finally:
            pk.LISTENERS.remove(got.append)
        self.assertEqual(got, ["olá"])

    def test_download_reports_each_book(self):
        class FakeSession:
            def get(self, url):
                return epub_bytes(url)
        state = pk.new_state()
        pk.classify([pk.parse_item(item("A1", "Primeiro", ["X"])), pk.parse_item(item("B2", "Segundo", ["Y"]))],
                    state, [], start_mode="all")
        got = []
        pk.LISTENERS.append(got.append)
        try:
            done, failed = pk.download_new(state, FakeSession(), self.base / "outbox")
        finally:
            pk.LISTENERS.remove(got.append)
        self.assertEqual((done, failed), (2, 0))
        self.assertEqual(got, ["A descarregar 1 de 2: Primeiro", "A descarregar 2 de 2: Segundo"])
        self.assertEqual({r["status"] for r in state["volumes"].values()}, {"pending"})


class Settings(TempHome):
    def setUp(self):
        super().setUp()
        self.saved_env = {k: os.environ.pop(k, None) for k in ("PLAYBOOKS_KOBO_LANG", "PLAYBOOKS_KOBO_COUNTRY")}
        self.saved_locale = pk.system_locale

    def tearDown(self):
        pk.system_locale = self.saved_locale
        for key, value in self.saved_env.items():
            if value is not None:
                os.environ[key] = value
        super().tearDown()

    def test_locale_then_config_then_environment(self):
        pk.system_locale = lambda: "pt-PT"
        self.assertEqual(pk.settings(), {"language": "pt", "country": "PT"})
        pk.system_locale = lambda: "en-GB"
        self.assertEqual(pk.settings(), {"language": "en", "country": "GB"})
        pk.system_locale = lambda: ""
        self.assertEqual(pk.settings(), {"language": "en", "country": "US"})
        home = self.base / "home"
        home.mkdir()
        (home / "config.json").write_text('{"country": "br", "language": "pt-BR"}', encoding="utf-8")
        self.assertEqual(pk.settings(), {"language": "pt", "country": "BR"})
        os.environ["PLAYBOOKS_KOBO_COUNTRY"] = "de"
        os.environ["PLAYBOOKS_KOBO_LANG"] = "en"
        self.assertEqual(pk.settings(), {"language": "en", "country": "DE"})

    def test_broken_config_falls_back_to_locale(self):
        pk.system_locale = lambda: "pt-PT"
        home = self.base / "home"
        home.mkdir()
        (home / "config.json").write_text("{not json", encoding="utf-8")
        self.assertEqual(pk.settings(), {"language": "pt", "country": "PT"})

    def test_t_uses_the_language(self):
        os.environ["PLAYBOOKS_KOBO_LANG"] = "en"
        self.assertEqual(pk.t("progress.download", i=1, n=2, title="X"), "Downloading 1 of 2: X")
        os.environ["PLAYBOOKS_KOBO_LANG"] = "pt"
        self.assertEqual(pk.t("progress.download", i=1, n=2, title="X"), "A descarregar 1 de 2: X")


class Messages(unittest.TestCase):
    def test_every_message_has_both_languages_with_the_same_fields(self):
        import string as _string
        fields = lambda s: sorted(f for _, f, _, _ in _string.Formatter().parse(s) if f)
        for key, pair in pk.MESSAGES.items():
            with self.subTest(key=key):
                self.assertEqual(len(pair), 2)
                english, portuguese = pair
                self.assertTrue(english.strip() and portuguese.strip())
                self.assertEqual(fields(english), fields(portuguese))
                self.assertNotEqual(english, portuguese)

    def test_every_status_has_a_message(self):
        for status in ("known", "on_kobo", "duplicate", "to_download", "pending", "delivered", "failed", "drm", "excluded"):
            self.assertIn(f"status.{status}", pk.MESSAGES)


class Migration(TempHome):
    def test_old_names_are_renamed_once_and_never_overwrite(self):
        base = self.base / "data"
        base.mkdir()
        (base / "estado.json").write_text('{"volumes": {}}', encoding="utf-8")
        (base / "a-enviar").mkdir()
        (base / "a-enviar" / "book.epub").write_bytes(b"x")
        (base / "nao-enviar.txt").write_text("OLD", encoding="utf-8")
        (base / "exclude.txt").write_text("NEW", encoding="utf-8")
        pk.migrate_legacy_names(base)
        self.assertEqual((base / "state.json").read_text(encoding="utf-8"), '{"volumes": {}}')
        self.assertTrue((base / "outbox" / "book.epub").is_file())
        self.assertEqual((base / "exclude.txt").read_text(encoding="utf-8"), "NEW")
        self.assertTrue((base / "nao-enviar.txt").is_file())
        self.assertFalse((base / "estado.json").exists())
        pk.migrate_legacy_names(base)
        self.assertEqual(sorted(p.name for p in base.iterdir()), ["exclude.txt", "nao-enviar.txt", "outbox", "state.json"])


class KoboDiscovery(TempHome):
    def test_find_kobo_picks_the_folder_with_the_database(self):
        empty, kobo = self.base / "usb", self.base / "KOBOeReader"
        empty.mkdir()
        (kobo / ".kobo").mkdir(parents=True)
        (kobo / ".kobo" / "KoboReader.sqlite").write_bytes(b"")
        saved = pk.kobo_candidates
        pk.kobo_candidates = lambda: [self.base / "missing", empty, kobo]
        try:
            self.assertEqual(pk.find_kobo(), kobo)
            pk.kobo_candidates = lambda: [empty]
            self.assertIsNone(pk.find_kobo())
        finally:
            pk.kobo_candidates = saved


class FirstRunGuard(TempHome):
    def setUp(self):
        super().setUp()
        self.saved_find = pk.find_kobo
        pk.find_kobo = lambda: None

    def tearDown(self):
        pk.find_kobo = self.saved_find
        super().tearDown()

    def test_first_sync_without_mode_asks_user(self):
        self.assertEqual(pk.main(["sincronizar"]), 2)

    def test_missing_credential_asks_user(self):
        self.assertEqual(pk.main(["sincronizar", "--inicio", "novos"]), 2)
        self.assertEqual(pk.main(["plano"]), 2)


class FetchSchedule(unittest.TestCase):
    def test_fetch_due(self):
        base = pk.dt.datetime(2026, 12, 14, 12, 0, 0).timestamp()
        state = {"last_fetch": "2026-12-14T12:00:00"}
        self.assertTrue(pk.fetch_due({}, False, base))
        self.assertFalse(pk.fetch_due(state, False, base + 5 * 3600))
        self.assertTrue(pk.fetch_due(state, False, base + 6 * 3600))
        self.assertFalse(pk.fetch_due(state, True, base + 14 * 60))
        self.assertTrue(pk.fetch_due(state, True, base + 15 * 60))


class RenewFlow(TempHome):
    def setUp(self):
        super().setUp()
        home = self.base / "home"
        home.mkdir()
        (home / "client_secret.json").write_text('{"installed": {"client_id": "c", "client_secret": "s"}}', encoding="utf-8")
        (home / "token.json").write_text('{"refresh_token": "r"}', encoding="utf-8")
        self.calls = {"fetch": 0, "authorize": 0}
        self.saved = {n: getattr(pk, n) for n in ("fetch_library", "authorize", "ask_to_renew", "find_kobo")}

        def fetch(session):
            self.calls["fetch"] += 1
            if self.calls["fetch"] == 1:
                raise pk.AuthExpired("expired")
            return [pk.parse_item(item("N1", "Paradox Hotel", ["Rob Hart"]))]

        def authorize(base):
            self.calls["authorize"] += 1
            return 0
        pk.fetch_library, pk.authorize, pk.find_kobo = fetch, authorize, (lambda: None)

    def tearDown(self):
        for name, value in self.saved.items():
            setattr(pk, name, value)
        super().tearDown()

    def test_scheduled_run_renews_when_user_says_ok(self):
        pk.ask_to_renew = lambda: True
        self.assertEqual(pk.main(["sincronizar", "--inicio", "novos", "--agendado"]), 0)
        self.assertEqual(self.calls, {"fetch": 2, "authorize": 1})

    def test_scheduled_run_stops_when_user_cancels(self):
        pk.ask_to_renew = lambda: False
        self.assertEqual(pk.main(["sincronizar", "--inicio", "novos", "--agendado"]), 2)
        self.assertEqual(self.calls, {"fetch": 1, "authorize": 0})

    def test_scheduled_run_skips_google_when_not_due(self):
        pk.ask_to_renew = lambda: True
        self.assertEqual(pk.main(["sincronizar", "--inicio", "novos", "--agendado"]), 0)
        self.assertEqual(self.calls["fetch"], 2)
        self.assertEqual(pk.main(["sincronizar", "--agendado"]), 0)
        self.assertEqual(self.calls["fetch"], 2)
        self.assertEqual(pk.main(["sincronizar"]), 0)
        self.assertEqual(self.calls["fetch"], 3)

    def test_window_run_uses_its_own_dialog(self):
        asked = []

        def windows_dialog():
            raise AssertionError("scheduled-task dialog used by the window")
        pk.ask_to_renew = windows_dialog
        ns = argparse.Namespace(cmd="sync", start="new", scheduled=False,
                                renew=lambda: asked.append(1) or True)
        self.assertEqual(pk.run(ns), 0)
        self.assertEqual((asked, self.calls["authorize"]), ([1], 1))

    def test_manual_run_never_shows_the_dialog(self):
        def must_not_ask():
            raise AssertionError("dialog shown in a manual run")
        pk.ask_to_renew = must_not_ask
        self.assertEqual(pk.main(["sincronizar", "--inicio", "novos"]), 2)
        self.assertEqual(self.calls["authorize"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=1)
