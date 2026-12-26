"""BOT-CHAT: the journal in the companion's own Bot Chat, a Hermes session that is no gateway platform.

What must hold: only the Bot Chat's rows are read, across the sessions Hermes keeps it in; another bot's message and a
job's output there are never his words; his reply is saved once, when its turn starts or by the sweep; ``/x`` and an
open window hold, whatever fails; ``/j`` saves; and a message goes in framed as the journal's own."""
import json
import sys
import tempfile
import types
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from helpers import CHAT, CleanEnv, add_prompt, make_cfg
from test_sweep import FakeSessions

from journal import capture, channel, config, configdiff, conversations, inbound, ledger, mirror, privacy, sweep, tick
from journal import commands as jcommands
from journal.hermes import botchat, commands, cron, deliver, hooks, runtime, transcript

T0 = datetime(2026, 10, 14, 0, 30, tzinfo=timezone.utc)
KEY = "agent:ada:local:dm:first"


def m(minutes):
    return T0 + timedelta(minutes=minutes)


class BotChat(CleanEnv):
    def setUp(self):
        super().setUp()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        t = Path(self.tmp.name)
        self.db = FakeSessions(t / "state.db")
        self.db.sql("alter table sessions add column title text")
        for sid, key, title in (("first", KEY, "Bot Chat"), ("next", KEY, None), ("desk", "agent:ada:local:dm:desk", None)):
            self.db.sql("insert into sessions (id, source, chat_id, session_key, title, started_at) "
                        "values (?, 'tui', ?, ?, ?, 5.0)", sid, sid, key, title)
        self.cfg = make_cfg(t)
        self.cfg.platform, self.cfg.chat_id = config.BOT_CHAT, config.BOT_CHAT_ID
        self.cfg.hermes["state_db"] = str(self.db.path)
        privacy._CACHE.clear()
        conversations.run(self.cfg, T0 - timedelta(hours=1), [])  # first run: the cursor starts here

    def turn(self, text, mid="a" * 32, session="first", at=None, row=True, kind=None):
        """One turn as Hermes runs it: its row is stored, then ``pre_llm_call`` fires. The context it gets, or None."""
        if row and isinstance(text, str):
            self.db.add(text, at or m(5), mid, session=session)
        with mock.patch.object(runtime, "load_config", lambda: self.cfg), \
                mock.patch.object(runtime, "session_value", lambda name: None), \
                mock.patch.object(hooks, "datetime", mock.Mock(now=lambda tz=None: at or m(5))):
            out = hooks.on_llm_call(user_message=text, platform="tui", session_id=session, turn_id="t1",
                                    conversation_history=[{"role": "user", "content": text, "platform_message_id": mid,
                                                           "display_kind": kind}])
        return (out or {}).get("context")

    def captures(self):
        return [c for p in ledger.snapshot(self.cfg.ledger_path)["prompts"] for c in p.get("captures") or []]

    def written(self):
        return "".join(p.read_text(encoding="utf-8") for p in sorted(self.cfg.root.rglob("*.md")))


class RowsTest(BotChat):
    def test_the_chat_is_every_session_on_the_titled_ones_route_and_no_other(self):
        self.db.add("one", m(0), "1" * 32, session="first")
        self.db.add("two", m(1), "2" * 32, session="next")
        self.db.add("elsewhere", m(2), "3" * 32, session="desk")
        self.db.add("on telegram", m(3), "10")
        self.assertEqual([r.text for r in self.cfg.transcript().rows()], ["one", "two"])
        self.assertTrue(transcript.in_bot_chat(self.db.path, "next"))
        self.assertFalse(transcript.in_bot_chat(self.db.path, "desk"))
        self.assertFalse(transcript.in_bot_chat(Path(self.tmp.name) / "none.db", "first"))

    def test_what_was_said_in_the_bot_chat_before_this_one_is_still_read(self):
        self.db.add("in the old one", m(0), "1" * 32, session="first")
        self.assertEqual(len(self.cfg.transcript().rows()), 1)
        self.db.sql("update sessions set title = 'Archived' where id = 'first'")
        self.assertEqual(len(self.cfg.transcript().rows()), 1)  # (it ends here, with no new Bot Chat yet)
        self.db.add("renamed: another chat", m(0.5), "9" * 32, session="first")
        self.db.sql("insert into sessions (id, source, session_key, title, started_at) "
                    "values ('new', 'tui', 'agent:ada:local:dm:new', 'Bot Chat', 9.0)")
        self.db.add("in the new one", m(1), "2" * 32, session="new")
        self.assertEqual([r.text for r in self.cfg.transcript().rows()], ["in the old one", "in the new one"])
        self.db.add("the old one is another chat now", m(2), "3" * 32, session="first")
        self.assertEqual([r.text for r in self.cfg.transcript().rows()], ["in the old one", "in the new one"])
        self.assertFalse(transcript.in_bot_chat(self.db.path, "first"))

    def test_a_bot_chat_handed_off_to_a_platform_is_not_read(self):
        self.db.sql("insert into sessions (id, source, session_key, title, started_at) "
                    "values ('off', 'telegram', 'agent:ada:telegram:dm:42', 'Bot Chat', 9.0)")
        self.db.add("someone there", m(1), "9", session="off")
        self.assertEqual(self.cfg.transcript().rows(), [])
        self.assertFalse(transcript.in_bot_chat(self.db.path, "off"))

    def test_other_bots_jobs_and_notices_are_never_his_words(self):
        rows = [("Message from 🤖 Bee (@bee): how is he?", None, "4" * 32),
                ("anything at all", None, "bot:" + "5" * 64),
                ('[Cronjob "watch" output — scheduled job, not the user.]\n\nall quiet', "internal_notification", None),
                ("[IMPORTANT: Background process done]", "process_complete", None),
                (botchat.FRAME + "\n\nMorning. How did you sleep?", "internal_notification", "bot:" + "6" * 64)]
        add_prompt(self.cfg, sent=T0)
        for i, (text, kind, mid) in enumerate(rows):
            self.db.add(text, m(1 + i), mid, session="first", display_kind=kind)
        read = self.cfg.transcript().rows()
        self.assertEqual([r.kind for r in read], ["system"] * 4 + ["mirror"])
        self.assertEqual([r.meta["loose"] for r in read[:4]], [""] * 4)
        sweep.run(self.cfg, m(30), [])
        self.assertEqual(self.captures(), [])


class ArriveTest(BotChat):
    def test_a_reply_is_saved_as_its_turn_starts_and_once(self):
        add_prompt(self.cfg, sent=T0)
        context = self.turn("Slept badly, the wind.")
        self.assertIn("[Journal reply — ", context)
        self.assertNotIn("Slept badly", context.split("annotations are written automatically.")[0][-40:])
        self.assertIn("Slept badly, the wind.", self.written())
        self.turn("Slept badly, the wind.", row=False)  # the turn run again
        sweep.run(self.cfg, m(30), [])
        self.assertEqual(len(self.captures()), 1)

    def test_the_sweep_saves_what_the_hook_did_not_see(self):
        add_prompt(self.cfg, sent=T0)
        self.db.add("A quiet morning.", m(5), "b" * 32, session="next")
        sweep.run(self.cfg, m(30), [])
        self.assertIn("A quiet morning.", self.written())

    def test_with_no_message_id_nothing_is_saved_twice(self):
        add_prompt(self.cfg, sent=T0)
        self.turn("No id yet.", mid=None, row=False)
        self.assertEqual(self.captures(), [])
        self.db.add("No id yet.", m(5), "c" * 32, session="first")
        sweep.run(self.cfg, m(30), [])
        self.assertEqual(len(self.captures()), 1)

    def test_a_turn_elsewhere_or_of_another_bot_is_not_the_journals(self):
        add_prompt(self.cfg, sent=T0)
        for text, mid, session in (("in another session", "d" * 32, "desk"),
                                   ("Message from 🤖 Bee (@bee): hello", "e" * 32, "first"),
                                   ("told to the bot", "bot:" + "f" * 64, "first"),
                                   (botchat.FRAME + "\n\nEvening.", "bot:" + "0" * 64, "first"),
                                   ("[IMPORTANT: Background process done]", "1" * 32, "first")):
            with self.subTest(text=text):
                self.assertNotIn("[Journal reply", self.turn(text, mid, session, row=False) or "")
        self.turn("words of no known shape", "2" * 32, row=False, kind="internal_notification")
        self.assertEqual(self.captures(), [])

    def test_a_message_taken_back_and_sent_again_is_saved_once(self):
        add_prompt(self.cfg, sent=T0)
        self.turn("Slept badly, the wind.", "a" * 32)
        self.db.sql("update messages set active = 0")  # the app's retry: the first row retired, a new id for the second
        self.turn("Slept badly, the wind.", "b" * 32, at=m(6))
        sweep.run(self.cfg, m(30), [])
        self.assertEqual(len(self.captures()), 1)
        first, again = self.cfg.transcript().rows()
        self.assertEqual(again.copy, first.id)
        self.assertEqual([r.copy for r in self.cfg.transcript().tail(1)], [first.id])  # (the first is out of the window)

    def test_the_same_words_said_twice_are_two_messages(self):
        self.db.add("yes", m(1), "1" * 32, session="first")
        self.db.add("no, wait", m(2), "2" * 32, session="first")
        self.db.sql("update messages set active = 0 where content = 'yes'")
        self.db.add("yes", m(3), "3" * 32, session="first")
        self.db.add("yes", m(4), "4" * 32, session="first")
        self.assertEqual([r.copy for r in self.cfg.transcript().rows()], [None] * 4)

    def test_a_picture_is_left_to_the_sweep(self):
        add_prompt(self.cfg, sent=T0)
        self.turn([{"type": "text", "text": "the lake"}, {"type": "image_url", "image_url": {"url": "x"}}])
        self.assertEqual(self.captures(), [])


    def test_the_conversation_is_kept_and_what_bots_say_is_not(self):
        self.turn("I keep thinking about the lake house.", at=m(1))
        self.db.add("What is it that stays with you?", m(2), session="first", role="assistant")
        self.db.add("Message from 🤖 Bee (@bee): is he up?", m(3), "bot:1", session="first",
                    display_kind="internal_notification")
        self.db.add("Bee, he is up.", m(4), session="first", role="assistant")
        conversations.run(self.cfg, m(200), [])
        text = self.written()
        self.assertIn("I keep thinking about the lake house.", text)
        self.assertIn("What is it that stays with you?", text)
        self.assertNotIn("is he up", text)
        self.assertNotIn("Bee, he is up", text)


class PrivacyTest(BotChat):
    def off_turn(self):
        return json.dumps(json.loads((self.cfg.state_dir / "hook-state.json").read_text())) \
            if (self.cfg.state_dir / "hook-state.json").exists() else ""

    def assert_private(self, secret):
        sweep.run(self.cfg, m(200), [])
        conversations.run(self.cfg, m(200), [])
        self.assertEqual(self.captures(), [])
        self.assertNotIn(secret, self.written())

    def test_x_with_words_reaches_her_marked_and_is_never_saved(self):
        add_prompt(self.cfg, sent=T0)
        context = self.turn("/x the secret")
        self.assertRegex(context, r"^\[Off the record — ")
        self.assertIn("first", self.off_turn())
        self.assert_private("the secret")

    def test_the_command_opens_the_window_and_every_message_in_it_is_private(self):
        add_prompt(self.cfg, sent=T0)
        conversations.note_off(self.cfg, None, m(4), thread_start=True)  # (/x, which Hermes runs as a command)
        self.assertRegex(self.turn("the secret"), r"^\[Off the record — ")
        self.assertRegex(self.turn([{"type": "text", "text": "a secret picture"}], mid="2" * 32, at=m(6)),
                         r"^\[Off the record — ")
        self.assert_private("the secret")

    def test_it_fails_closed(self):
        add_prompt(self.cfg, sent=T0)
        with mock.patch.object(privacy, "view", return_value=privacy.View(closed=True)):
            self.assertRegex(self.turn("the secret"), r"^\[Off the record — ")
        self.assertEqual(self.captures(), [])
        self.assertFalse(conversations.snapshot(self.cfg).get("off_threads"))  # (only not known: the sweep decides)
        with mock.patch.object(botchat, "arrive", side_effect=RuntimeError("bug")):
            self.assertRegex(self.turn("a word", mid="3" * 32), r"^\[Off the record — ")


    def test_a_message_that_waited_while_the_window_closed_is_private(self):
        conversations.note_off(self.cfg, None, m(1), thread_start=True)
        self.db.add("the first secret", m(2), "1" * 32, session="first")
        self.db.add("I hear you.", m(4), session="first", role="assistant")
        add_prompt(self.cfg, sent=m(3))  # (it ends the window while the second one waits behind her turn)
        self.assertRegex(self.turn("the secret", at=m(4) + timedelta(seconds=2)), r"^\[Off the record — ")
        self.assert_private("the secret")

    def test_so_is_a_second_one_behind_it_and_behind_a_long_turn(self):
        conversations.note_off(self.cfg, None, m(1), thread_start=True)
        self.db.add("the first secret", m(2), "1" * 32, session="first")
        for i in range(90):
            self.db.add(f"step {i}", m(3) + timedelta(seconds=i), session="first", role="assistant")
        add_prompt(self.cfg, sent=m(3))
        self.assertRegex(self.turn("the second secret", "2" * 32, at=m(4.6)), r"^\[Off the record — ")
        self.db.add("Yes.", m(6), session="first", role="assistant")
        self.assertRegex(self.turn("the third secret", "3" * 32, at=m(6.1)), r"^\[Off the record — ")
        self.db.add("Mm.", m(7), session="first", role="assistant")
        self.assertIn("[Journal reply", self.turn("Slept well.", "4" * 32, at=m(9)))  # (the chat was idle: on the record)
        for secret in ("the second secret", "the third secret"):
            self.assertNotIn(secret, self.written())

    def test_one_that_waited_and_cannot_be_told_stays_private(self):
        self.db.add("a question", m(2), "1" * 32, session="first")
        self.db.add("An answer.", m(4), session="first", role="assistant")
        with mock.patch.object(privacy, "view", return_value=privacy.View(closed=True)):
            self.turn("the secret", at=m(4.1))
        sweep.run(self.cfg, m(200), [])
        conversations.run(self.cfg, m(200), [])
        self.assertIn("a question", self.written())
        self.assertNotIn("the secret", self.written())

    def test_an_x_while_a_prompt_is_being_delivered_outlasts_it(self):
        class Chat:
            caps = mock.Mock(edit=False)

            def send(chat, *a, **k):
                conversations.note_off(self.cfg, None, datetime.now(timezone.utc), thread_start=True)
                return "m1"
        with mock.patch.object(type(self.cfg), "channel", lambda cfg: Chat()):
            now = datetime.now(timezone.utc)
            tick.send_prompt(self.cfg, {"id": "2026-10-14-evening", "kind": "evening", "local_date": "2026-10-14",
                                        "scheduled": now.isoformat(), "chat_id": "bot-chat", "html": "Evening.",
                                        "plain_text": "Evening."}, [])
        prompt, = ledger.snapshot(self.cfg.ledger_path)["prompts"]
        self.assertEqual(prompt["message_id"], "m1")
        now = datetime.now(timezone.utc)
        self.assertTrue(privacy.view(self.cfg, now).open_at(now))

    def test_a_scheduled_send_waits_for_the_window_to_close(self):
        def send(at):
            log = []
            with mock.patch.object(tick, "datetime", mock.Mock(wraps=datetime, now=lambda tz=None: at)), \
                    mock.patch.object(tick.schedule, "slots_due", return_value=[slot]), \
                    mock.patch.object(tick, "_opener", side_effect=Built):
                tick.send_due(self.cfg, at.astimezone(self.cfg.tz), log)
            return log

        class Built(Exception):
            pass
        slot = mock.Mock(local_date="2026-10-14", prompt_id="2026-10-14-evening", at=m(5))
        conversations.note_off(self.cfg, None, m(4), thread_start=True)
        self.assertIn("held", " ".join(send(m(5))))
        with self.assertRaises(Built):  # (gone quiet: the opener is asked for)
            send(m(300))
        self.cfg.platform = "telegram"
        with self.assertRaises(Built):
            send(m(5))

    def test_a_second_x_soon_after_the_first_opens_a_window_of_its_own(self):
        now = datetime.now(timezone.utc)
        conversations.note_off(self.cfg, None, now - timedelta(seconds=60), thread_start=True)
        add_prompt(self.cfg, sent=now - timedelta(seconds=30))
        jcommands.off_record_reply(self.cfg)
        self.assertTrue(privacy.view(self.cfg, datetime.now(timezone.utc)).open_at(datetime.now(timezone.utc)))


class TelegramBesideTest(BotChat):
    """``channel.telegram: true``: his Telegram chat is a second way into the same conversation."""

    def setUp(self):
        super().setUp()
        self.cfg.telegram_beside = CHAT

    def telegram(self, text, mid, at=None, chat=CHAT, **kw):
        out = inbound.receive(self.cfg, inbound.Inbound(platform="telegram", chat_id=chat, at=at or m(5), user_id=chat,
                                                        message_id=mid, text=text, **kw))
        if chat == CHAT:
            self.db.add(out.text or text, at or m(5), mid)
        return out

    def test_a_reply_there_answers_the_open_prompt_once(self):
        add_prompt(self.cfg, sent=T0)
        self.assertEqual(self.telegram("Slept badly, the wind.", "11").action, "rewrite")
        self.turn("And then well.", "b" * 32, at=m(9))
        sweep.run(self.cfg, m(30), [])
        conversations.run(self.cfg, m(200), [])
        text = self.written()
        self.assertEqual((text.count("Slept badly, the wind."), text.count("And then well.")), (1, 1))

    def test_the_sweep_and_the_conversation_read_both_in_order(self):
        self.db.add("on telegram", m(1), "10")
        self.db.add("in the bot chat", m(2), "2" * 32, session="first")
        self.db.add("elsewhere", m(3), "3" * 32, session="desk")
        self.db.add("another chat", m(4), "12", session="other")
        self.assertEqual([r.text for r in self.cfg.transcript().rows()], ["on telegram", "in the bot chat"])
        conversations.run(self.cfg, m(200), [])
        self.assertIn("on telegram", self.written())
        self.assertIn("in the bot chat", self.written())
        self.cfg.telegram_beside = ""
        self.assertEqual([r.text for r in self.cfg.transcript().rows()], ["in the bot chat"])

    def test_x_in_either_chat_covers_both(self):
        add_prompt(self.cfg, sent=T0)
        self.telegram("/x", "11", at=m(4))
        self.assertRegex(self.turn("the secret", at=m(5)), r"^\[Off the record — ")
        self.assertRegex(self.telegram("the second secret", "12", at=m(6)).text or "", r"^\[Off the record — |^$")
        sweep.run(self.cfg, m(200), [])
        conversations.run(self.cfg, m(200), [])
        self.assertNotIn("secret", self.written())

    def short_window(self):
        # No Bot Chat row falls inside the window. The prompt ends it before her turn finishes.
        self.db.add("one question", m(1), "1" * 32, session="first")
        self.telegram("/x", "11", at=m(2))
        add_prompt(self.cfg, sent=m(3))
        self.db.add("first answer", m(4), session="first", role="assistant")

    def test_a_whole_private_window_between_rows_protects_a_queued_turn(self):
        self.short_window()
        at = m(4) + timedelta(seconds=20)
        context = self.turn("secret question", at=at, row=False)
        self.db.add("secret question", at, "a" * 32, session="first")
        self.assertNotIn("secret", self.written())
        self.assertRegex(context, r"^\[Off the record — ")
        self.check_queued_turn()

    def test_a_long_turn_still_reaches_the_start_of_the_window(self):
        self.short_window()
        with mock.patch.object(botchat, "LOOK_BACK", 2):  # Telegram and her answer fill the first read
            context = self.turn("secret question", at=m(4.1), row=False)
        self.assertRegex(context, r"^\[Off the record — ")
        self.assertNotIn("secret", self.written())

    def test_a_window_ending_at_the_start_of_the_previous_turn_does_not_overlap(self):
        conversations.note_off(self.cfg, None, m(1), thread_start=True)
        add_prompt(self.cfg, sent=m(2))
        self.db.add("one question", m(2), "1" * 32, session="first")
        self.db.add("first answer", m(4), session="first", role="assistant")
        self.assertIn("[Journal reply", self.turn("public words", at=m(4.1)))
        self.assertIn("public words", self.written())

    def test_the_sweep_protects_the_same_turn_even_without_the_hook(self):
        self.short_window()
        self.db.add("secret question", m(4.1), "a" * 32, session="first")
        self.check_queued_turn()

    def check_queued_turn(self):
        self.db.add("secret answer", m(5), session="first", role="assistant")
        privacy.update(self.cfg, m(5.1))
        sweep.run(self.cfg, m(5.1), [])
        conversations.run(self.cfg, m(5.1), [])
        self.assertNotIn("a" * 32, [c.get("platform_message_id") for c in self.captures()])
        self.assertIn("[Journal reply", self.turn("public again", "b" * 32, at=m(5) + timedelta(seconds=21)))
        sweep.run(self.cfg, m(200), [])
        conversations.run(self.cfg, m(200), [])
        text = self.written()
        self.assertNotIn("secret", text)
        self.assertIn("one question", text)
        self.assertEqual(text.count("public again"), 1)

    def test_x_in_the_bot_chat_covers_telegram(self):
        add_prompt(self.cfg, sent=T0)
        jcommands.off_record_reply(self.cfg)
        now = datetime.now(timezone.utc) + timedelta(seconds=1)
        self.telegram("the secret", "11", at=now)
        sweep.run(self.cfg, now + timedelta(hours=2), [])
        conversations.run(self.cfg, now + timedelta(hours=2), [])
        self.assertNotIn("secret", self.written())

    def test_a_reply_to_a_prompt_sent_on_telegram_before_still_finds_it(self):
        self.cfg.platform, self.cfg.chat_id = "telegram", CHAT  # (as it was before the journal moved)
        add_prompt(self.cfg, sent=T0, message_id="7")
        self.cfg.platform, self.cfg.chat_id = config.BOT_CHAT, config.BOT_CHAT_ID
        self.telegram("Late, but well.", "11", reply_to="7")
        self.assertEqual([c["rule"] for c in self.captures()], ["direct-reply"])

    def rows(self, *rows):
        """``(chat, who, text)`` a minute apart: in the Bot Chat (``b``) or on Telegram (``t``)."""
        for i, (where, who, text) in enumerate(rows, 1):
            self.db.add(text, m(i), f"{i:032d}" if where == "b" else str(100 + i), role=who,
                        session="first" if where == "b" else "tg")

    def test_a_private_answer_stays_private_while_she_answers_in_the_other_chat(self):
        for a, b in (("t", "b"), ("b", "t")):
            with self.subTest(private=a):
                self.setUp()
                self.rows((a, "user", "/x the secret"), (b, "user", "one"), (b, "assistant", "first answer"),
                          (b, "user", "two"), (a, "assistant", "the secret answer"), (b, "assistant", "second answer"),
                          (a, "user", "three"), (a, "assistant", "third answer"))
                conversations.run(self.cfg, m(200), [])
                text = self.written()
                self.assertNotIn("secret", text)
                for said in ("one", "first answer", "two", "second answer", "three", "third answer"):
                    self.assertEqual(text.count(said), 1, said)

    def test_both_answers_are_kept_when_she_answers_in_two_chats_at_once(self):
        self.rows(("b", "user", "one"), ("t", "user", "two"), ("b", "assistant", "to one"), ("t", "assistant", "to two"),
                  ("t", "user", "three"), ("b", "user", "four"), ("t", "assistant", "to three"),
                  ("b", "assistant", "to four"))
        conversations.run(self.cfg, m(200), [])
        text = self.written()
        for said in ("to one", "to two", "to three", "to four"):
            self.assertEqual(text.count(said), 1, said)
        self.assertLess(text.index("to one"), text.index("to two"))

    def test_both_answers_are_kept_across_ticks_and_a_prompt(self):
        self.rows(("t", "user", "one"), ("b", "user", "two"))
        conversations.run(self.cfg, m(5), [])
        privacy.remember_sends(self.cfg, [m(6).isoformat()])
        for text, at, sid in (("to two", m(7), "first"), ("to one", m(8), "tg")):
            self.db.add(text, at, None, role="assistant", session=sid)
        conversations.run(self.cfg, m(15), [])
        conversations.run(self.cfg, m(200), [])
        text = self.written()
        self.assertEqual((text.count("to one"), text.count("to two")), (1, 1))

    def test_a_private_turn_there_refuses_the_journals_tools_there_only(self):
        self.rows(("t", "user", "/x the secret"), ("t", "assistant", "the secret answer"), ("b", "user", "hello"))
        v = privacy.view(self.cfg, m(4))
        self.assertEqual((v.tainted(), v.tainted("telegram"), v.tainted("")), (True, True, False))
        chat = self.cfg.transcript()
        self.assertEqual((chat.chat_of("first"), chat.chat_of("tg"), chat.chat_of("desk")), ("", "telegram", None))

    def test_a_message_that_waited_is_found_past_telegram_rows(self):
        self.rows(("b", "user", "one"), ("b", "assistant", "to one"))
        self.db.add("on telegram", m(2) + timedelta(seconds=1), "50")
        self.assertEqual(botchat._waited(self.cfg, m(2) + timedelta(seconds=5)), [m(2), m(1)])

    def test_the_sweep_finds_an_old_telegram_prompt_by_its_quote(self):
        self.cfg.platform, self.cfg.chat_id = "telegram", CHAT
        add_prompt(self.cfg, sent=T0, message_id="7")
        self.cfg.platform, self.cfg.chat_id = config.BOT_CHAT, config.BOT_CHAT_ID
        data = ledger.snapshot(self.cfg.ledger_path)
        quote = "1. How did you sleep?"
        self.assertIsNotNone(sweep.by_quote(self.cfg, data, quote, m(5)))
        self.cfg.telegram_beside = ""
        self.assertIsNone(sweep.by_quote(self.cfg, data, quote, m(5)))

    def test_his_telegram_words_are_his_however_they_begin(self):
        words = "[Cronjob \"tea\"] is what I would call it."
        self.rows(("t", "user", words))
        conversations.run(self.cfg, m(200), [])
        self.assertIn(words, self.written())

    def test_the_overlay_check_tells_true_from_one(self):
        def diff(value):
            return configdiff.compare({"channel": {"telegram": True}}, {"channel": {"telegram": value}})
        self.assertEqual([len(diff(v)) for v in (True, 1)], [0, 1])

    def test_nobody_elses_telegram_chat_is_the_journals(self):
        add_prompt(self.cfg, sent=T0)
        self.assertEqual(self.telegram("hello", "11", chat="42").action, inbound.PASS.action)
        self.assertFalse(channel.turn_ours(self.cfg, "telegram", "42"))
        self.assertFalse(channel.ours(self.cfg, "telegram", config.BOT_CHAT_ID))
        self.assertFalse(channel.ours(self.cfg, config.BOT_CHAT, CHAT))
        self.assertTrue(channel.turn_ours(self.cfg, "telegram", CHAT))
        self.assertEqual(self.captures(), [])


class CommandTest(BotChat):
    def run_j(self, text, session="first"):
        with mock.patch.object(runtime, "load_config", lambda: self.cfg):
            return commands.bot_chat_note(text, session_id=session, platform="tui")

    def test_j_from_any_other_chat_saves_nothing(self):
        for session in ("tg", "desk", "", None):
            with self.subTest(session=session):
                self.assertIn("Not saved", self.run_j("someone's words", session))
        self.assertEqual(self.written(), "")
        with mock.patch.object(runtime, "load_config", side_effect=OSError("broken")):
            self.assertIn("/j <anything", commands.bot_chat_note(""))

    def test_j_saves_the_note_because_nothing_ran_before_the_command(self):
        self.assertRegex(self.run_j("the heron came back"), r"^Saved to your journal \(\S+-j\.md\)\.$")
        self.assertIn("the heron came back", self.written())
        self.assertIn("/j <anything", self.run_j(""))

    def test_j_x_saves_nothing_and_opens_the_window(self):
        self.assertIn("isn't saved", self.run_j("/x the secret"))
        self.assertEqual(self.written(), "")
        self.assertTrue(conversations.snapshot(self.cfg).get("off_threads"))

    def test_on_a_platform_j_is_as_it_was(self):
        self.cfg.platform = "discord"
        self.assertIn("/j <anything", self.run_j("words arrival already saved"))
        self.assertEqual(self.written(), "")

    def test_a_note_that_cannot_be_saved_says_so(self):
        with mock.patch.object(capture, "capture_note", side_effect=OSError("full")):
            self.assertIn("Nothing was written", self.run_j("a thought"))


class SendTest(BotChat):
    def hermes(self, answers, owner=True, receipt=None):
        self.calls = []

        class PreDialError(ValueError):
            pass

        def deliver_to(home, own, message, *, delivery_id):
            self.calls.append((message, delivery_id))
            answer = answers[min(len(self.calls), len(answers)) - 1]
            if isinstance(answer, dict):
                return answer
            if answer == "predial":
                raise PreDialError("down")
            if isinstance(answer, Exception):
                raise answer
            return {"status": answer, "error": "why"}
        live = types.ModuleType("bots.live_delivery")
        live.PreDialError, live.deliver_to_live_owner = PreDialError, deliver_to
        self.settled = []

        def settle(home, own, message, *, delivery_id):
            self.settled.append(delivery_id)
            return deliver_to(home, own, message, delivery_id=delivery_id)
        live.settle_held_delivery, live.read_delivery_result = settle, lambda home, key: receipt
        live.find_canonical_live_owner = lambda home: {"session_id": "first"} if owner else None
        const = types.ModuleType("hermes_constants")
        const.get_hermes_home = lambda: self.tmp.name
        self.enterContext(mock.patch.dict(sys.modules, {"bots": types.ModuleType("bots"), "bots.live_delivery": live,
                                                        "hermes_constants": const}))
        self.enterContext(mock.patch.object(botchat.time, "sleep", lambda s: None))

    def test_a_message_goes_in_framed_as_the_journals_own(self):
        self.hermes(["queued"])
        mid = deliver.deliver("bot_chat", "bot-chat", "Morning. How did you sleep?")
        (message, key), = self.calls
        self.assertEqual(mid, key)
        self.assertTrue(mirror.is_mirror(message))
        self.assertTrue(message.endswith("\n\nMorning. How did you sleep?"))

    def test_an_unsure_answer_is_asked_about_with_the_same_id(self):
        self.hermes([TimeoutError("lost"), "predial", "settled"])
        botchat.send("Evening.")
        self.assertEqual(len(self.calls), 3)
        self.assertEqual(len(set(self.calls)), 1)
        self.assertEqual(self.settled, [self.calls[0][1]])  # (asked twice, then settled: one delivery or none)

    def test_a_message_hermes_holds_is_sent_whatever_became_of_it(self):
        self.hermes([{"status": "failed", "admission_id": "x", "error": "no credit"}])
        self.assertTrue(botchat.send("Evening."))
        self.hermes([TimeoutError("lost")], receipt={"status": "queued", "admission_id": "x"})
        self.assertTrue(botchat.send("Evening."))

    def test_one_written_off_is_a_failed_send(self):
        self.hermes([TimeoutError("lost"), TimeoutError("lost"), {"status": "failed", "refused": True, "error": "no"}])
        with self.assertRaises(botchat.SendError):
            botchat.send("Evening.")

    def test_a_refusal_and_a_gateway_that_is_down_are_failed_sends(self):
        for answers, owner in (([{"refused": True}], True), (["predial"], True), ([], False)):
            with self.subTest(answers=answers):
                self.hermes(answers, owner)
                with self.assertRaises(deliver.DeliverError):
                    deliver.deliver("bot_chat", "bot-chat", "Evening.")


class ConfigTest(CleanEnv):
    def test_the_setting_needs_only_the_platform(self):
        platform, chat, owners = config._channel({"platform": "bot_chat", "user_ids": ["7"]}, "4242", said := [])
        self.assertEqual((platform, chat, owners), ("bot_chat", "bot-chat", ()))
        self.assertEqual(len(said), 1)

    def test_telegram_beside_it_is_asked_for_by_name(self):
        for channel_, chat, beside, said in (({"platform": "bot_chat", "telegram": True}, "4242", "4242", 0),
                                             ({"platform": "bot_chat"}, "4242", "", 0),
                                             ({"platform": "bot_chat", "telegram": True}, "", "", 1),
                                             ({"platform": "bot_chat", "telegram": True}, "-1004242", "", 1),
                                             ({"platform": "telegram", "telegram": True}, "4242", "", 1),
                                             ({"platform": "bot_chat", "telegram": "yes"}, "4242", "", 1)):
            with self.subTest(channel=channel_, chat=chat):
                warnings = []
                self.assertEqual(config._telegram_beside(channel_, channel_["platform"], chat, warnings), beside)
                self.assertEqual(len(warnings), said)

    def test_names_failures_and_the_mirror(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = make_cfg(Path(tmp))
            cfg.platform, cfg.chat_id = config.BOT_CHAT, config.BOT_CHAT_ID
            self.assertEqual(channel.label(cfg), "Bot Chat")
            self.assertEqual(channel.cite(cfg), "chat")
            self.assertEqual(cron.failure_target(cfg), "bot-chat")
            cfg.hermes_home = Path(tmp)
            with mock.patch.object(mirror, "_write", side_effect=AssertionError("written twice")):
                self.assertTrue(mirror.to_chat(cfg, "a prompt", "Morning."))


if __name__ == "__main__":
    unittest.main()
