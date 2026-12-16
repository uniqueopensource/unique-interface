import unittest
from unittest.mock import patch
from unique_interface import ChatInterface, FileInterface


class Interfaces(unittest.TestCase):
    def test_chat_clears_prompt_before_callback_and_formats_time(self):
        observed = []

        def answer(message, history):
            observed.append((message, app.prompt.value, app.log.value))
            return "Done"

        app = ChatInterface(answer)
        for trigger, elapsed, expected in (
            (lambda: app.prompt._submission_callbacks(app.prompt), 0.024, "24 ms"),
            (app.send.click, 1.25, "1.25 s"),
        ):
            app.prompt.value = "  question  "
            with patch("unique_interface.perf_counter", side_effect=[0, elapsed]):
                trigger()
            self.assertEqual(observed[-1][:2], ("question", ""))
            self.assertIn("question", observed[-1][2])
            self.assertEqual(app.prompt.value, "")
            self.assertEqual(app.status.value, f"Response time: {expected}")

    def test_chat_failed_send_restores_draft_and_retry_keeps_new_draft(self):
        def fail(*_):
            raise ValueError("Try again")

        app = ChatInterface(fail)
        app.prompt.value = "  keep this draft  "
        app.send.click()
        self.assertEqual(app.prompt.value, "  keep this draft  ")
        self.assertFalse(app.history)
        self.assertEqual(app.status.value, "Try again")
        app.fn = lambda *_: "Done"
        app.send.click()
        app.prompt.value = "next question"
        app.retry.click()
        self.assertEqual(app.prompt.value, "next question")

    def test_chat(self):
        calls = []
        def answer(message, history):
            calls.append((message, history))
            return "<hello>"
        ui = ChatInterface(answer)
        ui.prompt.value = "Hi"
        ui.send.click()
        ui.prompt.value = "Again"
        ui.send.click()
        ui.retry.click()
        self.assertEqual(len(ui.history), 4)
        self.assertEqual(len(calls[-1][1]), 2)
        self.assertIn("&lt;hello&gt;", ui.log.value)
        ui.clear.click()
        self.assertFalse(ui.history)

    def test_file(self):
        from datetime import datetime, timezone
        def review(path, folder):
            out = folder / "copy.csv"
            out.write_bytes(path.read_bytes())
            return "<done>", out
        ui = FileInterface(review)
        ui.upload.value = (dict(name="demo.csv", size=3, type="text/csv",
                                content=memoryview(b"a,b"),last_modified=datetime.now(timezone.utc)),)
        ui.run.click()
        self.assertIn("&lt;done&gt;", ui.result.value)
        self.assertIn('download="copy.csv"', ui.result.value)

    def test_stream_and_threads(self):
        def stream(message, history):
            yield "first "
            yield "second"
        app = ChatInterface(stream)
        updates = []
        app.log.observe(lambda event: updates.append(event["new"]), names="value")
        app.prompt.value = "question"
        app.send.click()
        self.assertTrue(any("first " in html and "second" not in html for html in updates))
        self.assertEqual(app.history[-1]["content"], "first second")
        self.assertIn("uc-user", app.log.value)
        self.assertIn("uc-assistant", app.log.value)
        app.new.click()
        self.assertFalse(app.history)
        app._select(0)
        self.assertEqual(app.history[0]["content"], "question")

    def test_word_reveal_and_failed_retry(self):
        app = ChatInterface(lambda *_: "two words")
        app.prompt.value = "question"
        app.send.click()
        self.assertEqual(app.log.value.count('class="uc-word"'), 2)
        def broken(*_):
            yield "partial"
            raise ValueError("failed")
        app.fn = broken
        app.retry.click()
        self.assertEqual(app.history[-1]["content"], "two words")
        self.assertNotIn("partial", app.log.value)


    def test_links_and_enter(self):
        app = ChatInterface(lambda msg, history: msg, public_url="https://example.org/chat")
        self.assertIn('target="_blank"', app.links.value)
        with self.assertRaises(ValueError):
            app.set_links(private_url="javascript:alert(1)")
        app.prompt.value = "via Enter"
        app.prompt._submission_callbacks(app.prompt)
        self.assertEqual(app.history[-1]["content"], "via Enter")

    def test_space_export(self):
        from unique_interface import export_space
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as tmp:
            path = export_space(Path(tmp) / "index.html", title="</script>")
            html = path.read_text()
            self.assertIn('"mode": "browser"', html)
            self.assertNotIn("__CONFIG__", html)
            self.assertNotIn("__LOGO__", html)
            with self.assertRaises(FileExistsError):
                export_space(path)
