import json
from types import SimpleNamespace
from unittest import mock

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from assistant import ai, cutting


def _overlaps(a, b, kerf):
    return not (
        a["x"] + a["w"] + kerf <= b["x"] or b["x"] + b["w"] + kerf <= a["x"]
        or a["y"] + a["h"] + kerf <= b["y"] or b["y"] + b["h"] + kerf <= a["y"]
    )


class CuttingTests(TestCase):
    def test_parts_fit_inside_sheet_without_overlap(self):
        result = cutting.calculate(
            [{"length": 720, "width": 560, "qty": 10}, {"length": 2000, "width": 600, "qty": 3}, {"length": 764, "width": 100, "qty": 20}],
            sheet_length=2800, sheet_width=2070, kerf=4, trim=10,
        )
        self.assertEqual(result["parts_total"], 33)
        for sheet in result["layout"]:
            parts = sheet["parts"]
            for i, a in enumerate(parts):
                self.assertGreaterEqual(a["x"], 10)
                self.assertGreaterEqual(a["y"], 10)
                self.assertLessEqual(a["x"] + a["w"], 2790)
                self.assertLessEqual(a["y"] + a["h"], 2060)
                for b in parts[i + 1:]:
                    self.assertFalse(_overlaps(a, b, 4), (a, b))

    def test_sheet_count_is_at_least_area_bound(self):
        result = cutting.calculate([{"length": 1000, "width": 1000, "qty": 12}])
        # Площадь 12 м² при листе 5,8 м² — минимум 3 листа; в лист 2780×2050 влезает 4 квадрата.
        self.assertEqual(result["sheets_needed"], 3)

    def test_grain_prevents_rotation(self):
        # 2000×300 стоит поперёк листа, только если повернуть — с текстурой не помещается по ширине.
        free = cutting.calculate([{"length": 2060, "width": 300, "qty": 1}], sheet_length=2070, sheet_width=2800)
        self.assertEqual(free["sheets_needed"], 1)
        fixed = cutting.calculate([{"length": 2900, "width": 300, "qty": 1, "can_rotate": False}])
        self.assertEqual(fixed["sheets_needed"], 0)
        self.assertEqual(len(fixed["unfit_parts"]), 1)

    def test_edge_banding_length(self):
        result = cutting.calculate([{"length": 1000, "width": 500, "qty": 2, "edge_long": 2, "edge_short": 1}])
        self.assertEqual(result["edge_banding_m"], 5.0)  # 2 × (2×1000 + 500) мм

    def test_invalid_input(self):
        with self.assertRaises(cutting.CuttingError):
            cutting.calculate([])
        with self.assertRaises(cutting.CuttingError):
            cutting.calculate([{"length": "abc", "width": 100}])
        with self.assertRaises(cutting.CuttingError):
            cutting.calculate([{"length": 100, "width": 100, "qty": 5000}])


class CalcApiTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_calc_returns_layout(self):
        response = self.client.post(
            reverse("assistant_api:calc"),
            data=json.dumps({"parts": [{"length": 720, "width": 560, "qty": 4}], "sheet_length": 2800, "sheet_width": 2070}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["sheets_needed"], 1)
        self.assertEqual(len(data["layout"][0]["parts"]), 4)

    def test_calc_rejects_bad_input(self):
        response = self.client.post(reverse("assistant_api:calc"), data=json.dumps({"parts": []}), content_type="application/json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.json())

    def test_calculator_page_in_all_languages(self):
        for url in ("/kalkulyator/", "/ky/kalkulyator/", "/en/kalkulyator/"):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, url)
            self.assertContains(response, "data-calc-form")
            self.assertContains(response, "data-order-form")

    def test_drawer_on_regular_pages(self):
        response = self.client.get("/")
        self.assertContains(response, 'id="assistant"')
        self.assertContains(response, 'data-asst-open="calc"')

    @override_settings(ASSISTANT_ENABLED=False)
    def test_chat_tab_hidden_without_key(self):
        response = self.client.get("/")
        self.assertNotContains(response, 'data-pane="chat"')
        chat = self.client.post(reverse("assistant_api:chat"), data=json.dumps({"messages": [{"role": "user", "content": "Привет"}]}), content_type="application/json")
        self.assertEqual(chat.status_code, 503)
        self.assertTrue(chat.json()["unavailable"])


def _block(**kwargs):
    return SimpleNamespace(**kwargs)


def _response(stop_reason, content):
    return SimpleNamespace(stop_reason=stop_reason, content=content)


@override_settings(ASSISTANT_ENABLED=True, ASSISTANT_RATE_LIMIT=3, ASSISTANT_RATE_WINDOW=60)
class ChatApiTests(TestCase):
    url = "/api/assistant/chat/"

    def setUp(self):
        cache.clear()

    def _post(self, messages, lang="ru"):
        return self.client.post(self.url, data=json.dumps({"messages": messages, "lang": lang}), content_type="application/json")

    def test_tool_loop_runs_calculator(self):
        client = mock.Mock()
        client.beta.messages.create.side_effect = [
            _response("tool_use", [
                _block(type="text", text="Считаю."),
                _block(type="tool_use", id="tu_1", name="calculate_cutting",
                       input={"parts": [{"length_mm": 720, "width_mm": 560, "qty": 4}]}),
            ]),
            _response("end_turn", [_block(type="text", text="Нужен 1 лист 2800×2070.")]),
        ]
        with mock.patch.object(ai, "_client", return_value=client):
            response = self._post([{"role": "user", "content": "4 боковины 720×560, сколько листов?"}])
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["reply"], "Нужен 1 лист 2800×2070.")
        self.assertEqual(data["cutting"]["sheets_needed"], 1)

        first, second = client.beta.messages.create.call_args_list
        kwargs = first.kwargs
        self.assertEqual(kwargs["model"], "claude-opus-5-5")
        self.assertEqual(kwargs["fallbacks"], "default")
        self.assertIn("server-side-fallback-2026-07-01", kwargs["betas"])
        self.assertNotIn("thinking", kwargs)
        self.assertIn("Прайс", kwargs["system"])
        self.assertIn("русском", kwargs["system"])
        # Второй запрос: ответ модели и результаты инструментов в одном сообщении пользователя.
        msgs = second.kwargs["messages"]
        self.assertEqual(msgs[-2]["role"], "assistant")
        tool_result = msgs[-1]["content"][0]
        self.assertEqual(tool_result["type"], "tool_result")
        self.assertEqual(tool_result["tool_use_id"], "tu_1")
        self.assertFalse(tool_result["is_error"])
        self.assertNotIn("layout", json.loads(tool_result["content"]))

    def test_tool_error_is_reported_to_model(self):
        client = mock.Mock()
        client.beta.messages.create.side_effect = [
            _response("tool_use", [_block(type="tool_use", id="tu_1", name="calculate_cutting", input={"parts": []})]),
            _response("end_turn", [_block(type="text", text="Уточните размеры.")]),
        ]
        with mock.patch.object(ai, "_client", return_value=client):
            response = self._post([{"role": "user", "content": "посчитай"}])
        self.assertEqual(response.status_code, 200)
        result = client.beta.messages.create.call_args_list[1].kwargs["messages"][-1]["content"][0]
        self.assertTrue(result["is_error"])

    def test_estimate_cost_math(self):
        out = ai.estimate_cost({"lines": [{"label": "распил", "quantity": 2, "unit_price": 350}, {"label": "кромка", "quantity": 18.4, "unit_price": 25}]})
        self.assertEqual(out["total_som"], 700 + 460)

    def test_reply_in_visitor_language(self):
        client = mock.Mock()
        client.beta.messages.create.return_value = _response("end_turn", [_block(type="text", text="Hello")])
        with mock.patch.object(ai, "_client", return_value=client):
            self._post([{"role": "user", "content": "Hi"}], lang="en")
        self.assertIn("английском", client.beta.messages.create.call_args.kwargs["system"])

    def test_refusal_gives_fallback_text(self):
        client = mock.Mock()
        client.beta.messages.create.return_value = _response("refusal", [])
        with mock.patch.object(ai, "_client", return_value=client):
            response = self._post([{"role": "user", "content": "?"}])
        self.assertEqual(response.status_code, 200)
        self.assertIn("WhatsApp", response.json()["reply"])

    def test_api_error_returns_503(self):
        import anthropic

        client = mock.Mock()
        client.beta.messages.create.side_effect = anthropic.APIConnectionError(request=mock.Mock())
        with mock.patch.object(ai, "_client", return_value=client):
            response = self._post([{"role": "user", "content": "Привет"}])
        self.assertEqual(response.status_code, 503)

    def test_history_validation(self):
        self.assertEqual(self._post([]).status_code, 400)
        self.assertEqual(self._post([{"role": "assistant", "content": "x"}]).status_code, 400)
        self.assertEqual(self._post([{"role": "system", "content": "x"}]).status_code, 400)
        self.assertEqual(self._post([{"role": "user", "content": "a"}, {"role": "user", "content": "b"}]).status_code, 400)

    def test_rate_limit(self):
        client = mock.Mock()
        client.beta.messages.create.return_value = _response("end_turn", [_block(type="text", text="ok")])
        with mock.patch.object(ai, "_client", return_value=client):
            codes = [self._post([{"role": "user", "content": "Привет"}]).status_code for _ in range(4)]
        self.assertEqual(codes, [200, 200, 200, 429])

    def test_csrf_required(self):
        from django.test import Client

        strict = Client(enforce_csrf_checks=True)
        response = strict.post(self.url, data=json.dumps({"messages": [{"role": "user", "content": "x"}]}), content_type="application/json")
        self.assertEqual(response.status_code, 403)


class ExportStaticTests(TestCase):
    def test_export_builds_pages_with_prefix(self):
        import tempfile
        from pathlib import Path

        from django.core.management import call_command

        from main.management.commands.export_static import Command  # noqa: F401
        from main.models import SiteSettings

        SiteSettings.load()
        with tempfile.TemporaryDirectory() as tmp:
            call_command("export_static", base="raspil-site", site_url="https://example.github.io", out=tmp, stdout=__import__("io").StringIO())
            root = Path(tmp)
            for page in ("index.html", "en/index.html", "ky/kalkulyator/index.html", "404.html", ".nojekyll", "static/js/assistant.js"):
                self.assertTrue((root / page).exists(), page)
            html = (root / "kalkulyator" / "index.html").read_text(encoding="utf-8")
            self.assertIn('href="/raspil-site/static/css/main.css"', html)
            self.assertIn('data-calc-url=""', html)
            self.assertNotIn("data-order-form", html)
            self.assertIn('rel="canonical" href="https://example.github.io/raspil-site/kalkulyator/"', html)
