"""python3 -m unittest discover tests      No network, no models. Each test is a mistake that really happened, or a rule a tradition depends on."""
import json, shutil, struct, subprocess, sys, tempfile, unittest, wave, zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from harness import audit, cli, gates, people, plan, sources, store, text, work


def png(path, colour):
    raw = b"".join(b"\0" + bytes(colour) * 8 for _ in range(8))
    chunk = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 8, 8, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
    return path


class Base(unittest.TestCase):
    tradition = "christian"
    TEXT = ["Blessed is the quiet morning.", "Let every heart be thankful."]      # a made-up practice text, not Scripture

    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d)
        cli.main(["init", str(self.d / "lib"), "--tradition", self.tradition, "--title", "Test"])
        self.p = store.Project(self.d / "lib")
        self.page = {}
        real, sources.fetch = sources.fetch, lambda u, never=(): self.page[u]
        self.addCleanup(setattr, sources, "fetch", real)

    def item(self, i="one", **k):
        self.p.put(i, "item.json", dict(dict(id=i, title="One", kind=self.p.profile["library"]["kinds"][0], figure="psalms", reference="Test 1", count=2), **k))
        return i

    def sourced(self, i="one", edition="World English Bible", other=None, host="a.example"):
        self.page[f"https://{host}/x"] = json.dumps({"v": [{"t": t} for t in self.TEXT]})
        self.page["https://b.example/x"] = "<p>" + "</p><p>".join(other or self.TEXT) + "</p>"
        sources.add(self.p, i, f"https://{host}/x", json_path="v.*.t", base=True, edition=edition, licence="test")
        sources.add(self.p, i, "https://b.example/x", licence="test")

    def meant(self, i="one", words=("The morning is calm.", "All hearts give thanks.")):
        f = self.d / "m.json"
        store.write(f, {"units": [{"n": n + 1, "meaning": {"en": w}} for n, w in enumerate(words)]})
        work.take_meaning(self.p, i, f, "writer")

    def reviewed(self, notes=(), by="reviewer", i="one"):
        f = self.d / "r.json"
        store.write(f, {"notes": list(notes)})
        return work.take_review(self.p, i, f, by)

    def painted(self, shows=("river",), verdict="PASS", i="one", checker="judge", figure="psalms", seen=None):
        work.take_picture(self.p, i, png(self.d / "a.png", (9, 90, 200)), figure, list(shows), "painter", True)
        if verdict:
            store.write(self.d / "c.json", dict(shows=list(seen or shows), living_beings=False, right_figure=figure == "psalms", verdict=verdict, errors=["x"] if verdict == "FAIL" else [], fix="move the hand" if verdict == "FAIL" else ""))
            work.take_check(self.p, i, self.d / "c.json", checker)

    def bad(self, stage, i="one"):
        return " | ".join(gates.GATES[stage](self.p, i))


class Texts(Base):
    def test_two_sources_pass(self):
        self.item(); self.sourced()
        self.assertEqual(self.bad("sourced"), "")

    def test_one_source_is_not_enough(self):
        self.item(); self.sourced()
        t = self.p.get("one", "text.json"); t["sources"].pop(); self.p.put("one", "text.json", t)
        self.assertIn("2 different sites", self.bad("sourced"))

    def test_disagreement_is_found(self):
        self.item(); self.sourced(other=[self.TEXT[0], "Let every mouth be silent now."])
        self.assertIn("disagrees at", self.bad("sourced"))

    def test_a_piece_never_passes_for_the_whole(self):
        self.item(count=None); self.sourced(); self.assertIn("how many parts", self.bad("sourced"))

    def test_same_site_owner_must_match(self):
        self.assertTrue(text.from_publisher("https://github.com/shabados/database/x", ["github.com/shabados/database"]))
        self.assertFalse(text.from_publisher("https://github.com/someone/shabados-copy/x", ["github.com/shabados/database"]))

    def test_link_from_a_model_is_refused(self):
        self.item(); self.sourced()
        t = self.p.get("one", "text.json"); t["sources"][1].pop("opened"); self.p.put("one", "text.json", t)
        self.assertIn("nobody opened", self.bad("sourced"))

    def test_promised_count(self):
        self.item(count=108); self.sourced()
        self.assertIn("promises 108", self.bad("sourced"))

    def test_line_not_on_page_is_refused(self):
        self.item(); self.page["https://a.example/x"] = "<p>Something else</p>"
        f = self.d / "u.txt"; f.write_text("A line from memory\n")
        with self.assertRaises(SystemExit):
            sources.add(self.p, "one", "https://a.example/x", base=True, units_file=f)

    def test_blocked_site_behind_a_user_name(self):
        self.assertEqual(text.domain("https://a@blocked.example/x"), "blocked.example")

    def test_repeated_line_is_refused(self):
        self.item(); self.page["https://a.example/x"] = "<p>Peace</p>"
        f = self.d / "u.txt"; f.write_text("Peace\nPeace\n")
        with self.assertRaises(SystemExit):
            sources.add(self.p, "one", "https://a.example/x", base=True, units_file=f)

    def test_unknown_figure(self):
        self.item(figure="typo"); self.assertIn("in no group", self.bad("found"))

    def test_scripts(self):
        self.assertLess(text.script_share("hello", "te"), .1)
        self.assertGreater(text.script_share("నమస్కారం", "te"), .9)


class Strict(Base):
    tradition = "islam"
    # single words, to test how marks are compared
    TEXT = ["\u0643\u0650\u062a\u064e\u0627\u0628", "\u0642\u064e\u0644\u064e\u0645"]

    def test_only_a_canonical_edition(self):
        self.item(kind="quran", figure="quran"); self.sourced(edition="Tanzil Uthmani")      # the right name, but not from its publisher
        self.assertIn("canonical edition", self.bad("sourced"))

    def test_one_changed_mark_is_caught(self):
        self.item(kind="quran", figure="quran"); self.sourced(edition="Tanzil Uthmani", host="tanzil.net", other=[self.TEXT[0].replace("\u0650", "\u064f"), self.TEXT[1]])
        self.assertIn("disagrees", self.bad("sourced"))

    def test_stretching_stroke_is_not_a_difference(self):
        self.item(kind="quran", figure="quran"); self.sourced(edition="Tanzil Uthmani", host="tanzil.net", other=[self.TEXT[0][:2] + "\u0640" + self.TEXT[0][2:], self.TEXT[1]])
        self.assertEqual(self.bad("sourced"), "")

    def test_altered_text_is_caught(self):
        self.item(kind="quran", figure="quran"); self.sourced(edition="Tanzil Uthmani", host="tanzil.net")
        t = self.p.get("one", "text.json"); t["units"][0]["text"] += " x"; self.p.put("one", "text.json", t)
        self.assertIn("changed after", self.bad("sourced"))

    def test_meanings_must_be_published(self):
        self.item(kind="quran", figure="quran"); self.sourced(edition="Tanzil Uthmani", host="tanzil.net"); self.meant()
        self.assertIn("published translation", self.bad("meant"))
        self.page["https://tr.example/x"] = json.dumps({"v": ["First meaning", "Second meaning"]})
        sources.translation(self.p, "one", "en", "https://tr.example/x", "v.*", "A Named Translation", "CC BY"); self.assertEqual(self.bad("meant"), "")
        m = self.p.get("one", "meaning.json"); m["units"][0]["meaning"]["en"] = "Changed"; self.p.put("one", "meaning.json", m)
        self.assertIn("was altered", self.bad("meant"))

    def test_no_person_and_no_prophet(self):
        self.item(kind="quran", figure="quran"); self.painted(shows=("person", "prophet"), figure="quran")
        self.assertIn("does not show", self.bad("pictured")); self.assertIn("only writing", self.bad("pictured"))

    def test_no_machine_reciter(self):
        self.item(kind="quran", figure="quran"); self.sourced(edition="Tanzil Uthmani", host="tanzil.net")
        with self.assertRaises(SystemExit):
            work.synth(self.p, "one")

    def test_hadith_needs_grading(self):
        self.item(kind="hadith", figure="hadith", grading="good"); self.sourced(edition="Any")
        self.assertIn("grading", self.bad("sourced"))
        self.item(kind="hadith", figure="hadith", grading="sound; name of the grader"); self.assertEqual(self.bad("sourced"), "")


class Meanings(Base):
    def setUp(self):
        super().setUp(); self.item(); self.sourced()

    def test_promises_are_refused(self):
        self.meant(words=("This cures illness.", "All give thanks."))
        self.assertIn("promise", self.bad("meant"))

    def test_shifted_numbers_are_refused(self):
        store.write(self.d / "m.json", {"units": [{"n": 2, "meaning": {"en": "x"}}, {"n": 1, "meaning": {"en": "y"}}]})
        with self.assertRaises(SystemExit):
            work.take_meaning(self.p, "one", self.d / "m.json", "writer")

    def test_sure_fix_applied_open_note_blocks(self):
        self.meant(); self.reviewed([dict(n=1, lang="en", old="The morning is calm.", new="The morning is quiet.", sure=True), dict(n=2, lang="en", old="All hearts give thanks.", new="?", sure=False)])
        self.assertEqual(self.p.get("one", "meaning.json")["units"][0]["meaning"]["en"], "The morning is quiet.")
        self.assertIn("no outcome", self.bad("reviewed"))
        work.settle(self.p, "one", 1, "declined", "the text says hearts")
        self.assertNotIn("no outcome", self.bad("reviewed"))

    def test_reviewer_cannot_close_its_own_doubt(self):
        self.meant(); self.reviewed([dict(n=1, lang="en", old="The morning is calm.", new="?", sure=False, outcome="settled")]); self.assertIn("no outcome", self.bad("reviewed"))

    def test_approval_covers_only_what_was_seen(self):
        self.p.put("one", "item.json", dict(self.p.get("one", "item.json"), series="s")); self.meant(); self.reviewed(); people.approve(self.p, "texts", "s", True, "test person")
        self.assertTrue(self.p.approved("texts", "one")); self.item("two", series="s"); self.assertFalse(self.p.approved("texts", "two"))

    def test_misquoted_fix_is_not_applied(self):
        self.meant(); n = self.reviewed([dict(n=1, lang="en", old="Different words", new="Bad", sure=True)])
        self.assertEqual(n[0]["outcome"], "declined")

    def test_no_self_review_and_person_needed(self):
        self.meant()
        with self.assertRaises(SystemExit):
            self.reviewed(by="writer")
        self.reviewed(); self.assertIn("learned reader", self.bad("reviewed"))
        people.approve(self.p, "texts", "one", True, "test person"); self.assertEqual(self.bad("reviewed"), "")

    def test_change_after_review_is_caught(self):
        self.meant(); self.reviewed(); m = self.p.get("one", "meaning.json"); m["units"][0]["meaning"]["en"] = "New"; self.p.put("one", "meaning.json", m)
        self.assertIn("changed after the review", self.bad("reviewed"))


class Pictures(Base):
    def setUp(self):
        super().setUp(); self.item()

    def test_good_picture(self):
        self.painted(); self.assertEqual(self.bad("pictured"), "")

    def test_failed_and_unchecked(self):
        self.painted(verdict="FAIL"); self.assertIn("failed it", self.bad("pictured"))

    def test_forgotten_picture_is_reported(self):
        self.painted(verdict=None); self.assertIn("0 independent", self.bad("pictured"))

    def test_changed_picture_needs_a_new_check(self):
        self.painted(); png(self.p.dir / self.p.get("one", "picture.json")["file"], (200, 9, 9)); self.assertIn("changed after", self.bad("pictured"))

    def test_maker_is_not_the_checker(self):
        with self.assertRaises(SystemExit):
            self.painted(checker="painter")

    def test_wrong_figure(self):
        store.write(self.p.dir / "x.json", {}); (self.p.dir / "project.toml").write_text((self.p.dir / "project.toml").read_text() + '\n[override.pictures]\nmode = "figures"\n'); self.p = store.Project(self.p.dir)
        self.painted(figure="another saint"); self.assertIn("not of psalms", self.bad("pictured"))


    def test_checker_sees_what_the_maker_hid(self):
        self.painted(seen=("river", "man")); self.assertIn("only writing", self.bad("pictured"))

    def test_one_approved_picture_for_each_figure(self):
        self.painted(); png(self.d / "b.png", (1, 2, 3))
        with self.assertRaises(SystemExit):
            work.take_picture(self.p, "one", self.d / "b.png", "psalms", ["river"], "painter", True)


class Owner(Base):
    def test_answer_must_be_applied(self):
        people.ask(self.p, "Is the wording right?"); people.answer(self.p, 1, "yes"); self.assertEqual(len(people.waiting(self.p)[1]), 1)
        people.applied(self.p, 1, "done"); self.assertEqual(people.waiting(self.p), ([], []))

    def test_never_ask_twice(self):
        people.ask(self.p, "Which voice?")
        with self.assertRaises(SystemExit):
            people.ask(self.p, "Which voice?")

    def test_turns_between_figures(self):
        for i, f in (("a1", "psalms"), ("a2", "psalms"), ("b1", "jesus")):
            self.item(i, figure=f)
        self.assertEqual([j["item"] for j in plan.next_jobs(self.p)], ["a1", "b1", "a2"])


class Whole(Base):
    """text to film, book, site and audit"""
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs ffmpeg")
    def test_from_text_to_site(self):
        (self.p.dir / "project.toml").write_text((self.p.dir / "project.toml").read_text().replace('approved_voice = ""', 'approved_voice = "tone"\nkeep_ahead = 0') + '\n[override.recitation]\nmode = "approved_synthetic"\n'); self.p = store.Project(self.p.dir)
        self.item(); self.sourced(); self.meant(); self.reviewed(); people.approve(self.p, "texts", "one", True, "test person"); self.painted()
        for n in (1, 2):
            with wave.open(str(self.d / f"{n}.wav"), "wb") as w:
                w.setparams((1, 2, 16000, 0, "NONE", "")); w.writeframes(b"".join(struct.pack("<h", 6000 if (k // 40) % 2 else -6000) for k in range(16000)))
        work.take_voice(self.p, "one", self.d, "synthetic", voice="other"); self.assertIn("not the approved voice", self.bad("voiced"))
        work.take_voice(self.p, "one", self.d, "synthetic", voice="tone"); self.assertEqual(self.bad("voiced"), "")
        for q in ("texts", "pictures", "voice", "community"):
            people.approve(self.p, q, "all", True, "test person", "teacher")
        try:
            from harness.render import chrome; chrome()
        except SystemExit:
            self.skipTest("needs Chrome")
        cli.main(["-C", str(self.p.dir), "film", "one"]); cli.main(["-C", str(self.p.dir), "book", "one"]); cli.main(["-C", str(self.p.dir), "site"])
        self.assertEqual(self.bad("filmed") + self.bad("booked"), ""); self.assertFalse(audit.library(self.p))
        work.share(self.p, "one", "website", "http://127.0.0.1:9/"); self.assertIn("did not open", self.bad("published"))
        m = self.p.get("one", "voice.json"); m["note"] = "changed"; self.p.put("one", "voice.json", m)
        self.assertIn("changed after the film", self.bad("filmed"))


    def test_nothing_is_shown_without_approval(self):
        self.item(); self.assertIn("no person has approved", " ".join(gates.release(self.p, "one"))); self.assertIn("community", " ".join(gates.release(self.p, "one")))


class Itself(unittest.TestCase):
    def test_rules_skills_and_checks_agree(self):
        self.assertFalse(audit.doctor())


if __name__ == "__main__":
    unittest.main()
