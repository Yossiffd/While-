# -*- coding: utf-8 -*-
"""
Lucky Wheel - عجلة الحظ
تطبيق لاختيار شخص عشوائي باستخدام عجلة الحظ
"""

import random
import math
from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen, SlideTransition
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.widget import Widget
from kivy.graphics import (
    Color, Ellipse, Line, Rectangle, RoundedRectangle,
    PushMatrix, PopMatrix, Rotate, Triangle
)
from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.utils import get_color_from_hex
from kivy.core.text import LabelBase

# ─── الألوان الرئيسية ────────────────────────────────────────────────────────
BG_DARK       = get_color_from_hex("#0D0D1A")
BG_CARD       = get_color_from_hex("#161628")
ACCENT_GOLD   = get_color_from_hex("#FFD700")
ACCENT_ORANGE = get_color_from_hex("#FF6B35")
ACCENT_PINK   = get_color_from_hex("#FF3CAC")
TEXT_WHITE    = get_color_from_hex("#FFFFFF")
TEXT_GRAY     = get_color_from_hex("#AAAACC")

# ألوان قطاعات العجلة
WHEEL_COLORS = [
    "#FF3CAC", "#784BA0", "#2B86C5", "#06D6A0",
    "#FFD166", "#EF476F", "#118AB2", "#F4A261",
]

# ─── بيانات العجلات ──────────────────────────────────────────────────────────
WHEELS_DATA = [
    {"id": 1, "name": "العجلة الأولى",  "count": 2},
    {"id": 2, "name": "العجلة الثانية", "count": 4},
    {"id": 3, "name": "العجلة الثالثة", "count": 7},
    {"id": 4, "name": "العجلة الرابعة", "count": 8},
    {"id": 5, "name": "العجلة الخامسة","count": 4},
    {"id": 6, "name": "العجلة السادسة", "count": 3},
]


# ─── مساعد رسم نص عربي معكوس ─────────────────────────────────────────────────
def arabic_label(text, font_size=sp(16), color=TEXT_WHITE, bold=False, **kwargs):
    """إنشاء Label مع ضبط محاذاة النص العربي."""
    lbl = Label(
        text=text,
        font_size=font_size,
        color=color,
        bold=bold,
        halign="center",
        valign="middle",
        **kwargs
    )
    lbl.bind(size=lbl.setter("text_size"))
    return lbl


# ═══════════════════════════════════════════════════════════════════════════════
#  عنصر رسم العجلة
# ═══════════════════════════════════════════════════════════════════════════════
class WheelWidget(Widget):
    """
    رسم عجلة الحظ بشكل برمجي باستخدام Canvas.
    يدعم التدوير المتحرك وإبراز القطاع الفائز.
    """

    def __init__(self, names, **kwargs):
        super().__init__(**kwargs)
        self.names = names if names else ["؟"] * 2
        self.count = len(self.names)
        self.rotation_angle = 0.0      # درجة الدوران الحالية
        self.spinning = False
        self.winner_index = -1
        self._anim = None
        self.bind(pos=self._redraw, size=self._redraw)

    def _redraw(self, *_):
        self.canvas.clear()
        self._draw_wheel()

    def _draw_wheel(self):
        cx = self.x + self.width / 2
        cy = self.y + self.height / 2
        radius = min(self.width, self.height) / 2 - dp(12)
        slice_angle = 360.0 / self.count

        with self.canvas:
            # ظل خلفي للعجلة
            Color(0, 0, 0, 0.4)
            Ellipse(
                pos=(cx - radius - dp(6), cy - radius - dp(6)),
                size=(radius * 2 + dp(12), radius * 2 + dp(12))
            )

            for i in range(self.count):
                start_deg = self.rotation_angle + i * slice_angle
                # لون القطاع
                hex_c = WHEEL_COLORS[i % len(WHEEL_COLORS)]
                r, g, b = (
                    int(hex_c[1:3], 16) / 255,
                    int(hex_c[3:5], 16) / 255,
                    int(hex_c[5:7], 16) / 255,
                )
                # تفتيح القطاع الفائز
                if i == self.winner_index:
                    r = min(1.0, r + 0.25)
                    g = min(1.0, g + 0.25)
                    b = min(1.0, b + 0.25)
                Color(r, g, b, 1)
                Ellipse(
                    pos=(cx - radius, cy - radius),
                    size=(radius * 2, radius * 2),
                    angle_start=start_deg,
                    angle_end=start_deg + slice_angle - 1,
                )

            # حافة دائرة داخلية بيضاء
            Color(1, 1, 1, 0.15)
            Line(circle=(cx, cy, radius), width=dp(2))

            # مركز العجلة
            hub_r = dp(18)
            Color(*get_color_from_hex("#FFD700"), 1)
            Ellipse(
                pos=(cx - hub_r, cy - hub_r),
                size=(hub_r * 2, hub_r * 2)
            )
            Color(0.1, 0.1, 0.2, 1)
            Ellipse(
                pos=(cx - hub_r / 2, cy - hub_r / 2),
                size=(hub_r, hub_r)
            )

        # رسم النصوص فوق القطاعات
        self._draw_labels(cx, cy, radius, slice_angle)
        # رسم مؤشر السهم
        self._draw_pointer(cx, cy, radius)

    def _draw_labels(self, cx, cy, radius, slice_angle):
        """رسم أسماء الأشخاص داخل القطاعات."""
        self.canvas.after.clear()
        for i, name in enumerate(self.names):
            mid_angle = math.radians(
                self.rotation_angle + i * slice_angle + slice_angle / 2
            )
            text_r = radius * 0.62
            tx = cx + text_r * math.cos(mid_angle)
            ty = cy + text_r * math.sin(mid_angle)

            # نرسم نصاً بسيطاً عبر Label مؤقت على Canvas
            with self.canvas.after:
                from kivy.graphics import Color as GColor
                GColor(1, 1, 1, 1)
                # نستخدم CoreLabel لرسم النص
                from kivy.core.text import Label as CoreLabel
                core_lbl = CoreLabel(
                    text=name or "؟",
                    font_size=sp(13),
                    bold=True,
                )
                core_lbl.refresh()
                tex = core_lbl.texture
                w, h = tex.size
                from kivy.graphics import Rectangle as GRect
                GRect(
                    texture=tex,
                    pos=(tx - w / 2, ty - h / 2),
                    size=(w, h)
                )

    def _draw_pointer(self, cx, cy, radius):
        """رسم مؤشر سهم يشير إلى أعلى العجلة."""
        tip_y = cy + radius + dp(4)
        pw = dp(14)
        ph = dp(22)
        with self.canvas.after:
            Color(*ACCENT_GOLD)
            Triangle(points=[
                cx, tip_y + ph,
                cx - pw / 2, tip_y,
                cx + pw / 2, tip_y,
            ])
            Color(1, 1, 1, 0.9)
            Line(points=[
                cx, tip_y + ph,
                cx - pw / 2, tip_y,
                cx + pw / 2, tip_y,
                cx, tip_y + ph,
            ], width=dp(1.5))

    def update_names(self, names):
        """تحديث الأسماء وإعادة الرسم."""
        self.names = names if names else ["؟"] * 2
        self.count = len(self.names)
        self.winner_index = -1
        self.rotation_angle = 0.0
        self._redraw()

    def spin(self, on_done):
        """
        تدوير العجلة بشكل متحرك ثم الإعلان عن الفائز.
        on_done(winner_name) يُستدعى عند الانتهاء.
        """
        if self.spinning:
            return
        self.spinning = True
        self.winner_index = -1

        # دوران عشوائي بين 5 و 10 لفات كاملة + زاوية عشوائية
        extra = random.uniform(0, 360)
        total_rotation = random.randint(5, 10) * 360 + extra
        target_angle = self.rotation_angle + total_rotation

        anim = Animation(
            rotation_angle=target_angle,
            duration=random.uniform(3.5, 5.0),
            t="out_cubic",
        )

        def _on_complete(_anim, _widget):
            self.spinning = False
            # حساب القطاع الفائز: نحول الزاوية إلى قطاع
            normalized = self.rotation_angle % 360
            slice_angle = 360.0 / self.count
            # المؤشر يشير إلى أعلى (90 درجة)
            pointer_deg = (90 - normalized) % 360
            idx = int(pointer_deg / slice_angle) % self.count
            self.winner_index = idx
            self._redraw()
            on_done(self.names[idx])

        anim.bind(on_complete=_on_complete)
        anim.start(self)
        self._anim = anim

    def on_rotation_angle(self, *_):
        self._redraw()


# ═══════════════════════════════════════════════════════════════════════════════
#  شاشة الاختيار الرئيسية
# ═══════════════════════════════════════════════════════════════════════════════
class HomeScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._build_ui()

    def _build_ui(self):
        root = BoxLayout(orientation="vertical", spacing=0)

        # ── رأس الصفحة ──────────────────────────────────────────────────────
        with root.canvas.before:
            Color(*BG_DARK)
            self._bg_rect = Rectangle(pos=root.pos, size=root.size)
        root.bind(
            pos=lambda *_: setattr(self._bg_rect, "pos", root.pos),
            size=lambda *_: setattr(self._bg_rect, "size", root.size),
        )

        header = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=dp(120),
            padding=[dp(20), dp(20), dp(20), dp(10)],
        )
        with header.canvas.before:
            Color(*BG_CARD)
            self._hdr_rect = RoundedRectangle(
                pos=header.pos, size=header.size,
                radius=[0, 0, dp(24), dp(24)]
            )
        header.bind(
            pos=lambda *_: setattr(self._hdr_rect, "pos", header.pos),
            size=lambda *_: setattr(self._hdr_rect, "size", header.size),
        )

        title_lbl = arabic_label(
            "🎡  عجلة الحظ",
            font_size=sp(28),
            bold=True,
            color=ACCENT_GOLD,
            size_hint_y=None,
            height=dp(50),
        )
        sub_lbl = arabic_label(
            "اختر عجلتك لتبدأ",
            font_size=sp(15),
            color=TEXT_GRAY,
            size_hint_y=None,
            height=dp(28),
        )
        header.add_widget(title_lbl)
        header.add_widget(sub_lbl)
        root.add_widget(header)

        # ── شبكة العجلات ────────────────────────────────────────────────────
        scroll = ScrollView(size_hint=(1, 1))
        grid = GridLayout(
            cols=2,
            spacing=dp(14),
            padding=[dp(16), dp(16), dp(16), dp(24)],
            size_hint_y=None,
        )
        grid.bind(minimum_height=grid.setter("height"))

        for wdata in WHEELS_DATA:
            card = self._make_wheel_card(wdata)
            grid.add_widget(card)

        scroll.add_widget(grid)
        root.add_widget(scroll)
        self.add_widget(root)

    def _make_wheel_card(self, wdata):
        """إنشاء بطاقة عجلة واحدة."""
        card = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=dp(130),
            padding=dp(12),
            spacing=dp(6),
        )

        # خلفية البطاقة
        with card.canvas.before:
            Color(*BG_CARD)
            card._bg = RoundedRectangle(
                pos=card.pos, size=card.size, radius=[dp(18)]
            )
            # حافة ملونة
            Color(*ACCENT_GOLD, 0.5)
            card._border = Line(
                rounded_rectangle=(
                    card.x, card.y,
                    card.width, card.height, dp(18)
                ),
                width=dp(1.2),
            )
        card.bind(
            pos=lambda c, _: (
                setattr(c._bg, "pos", c.pos),
                setattr(c._border, "rounded_rectangle",
                        (c.x, c.y, c.width, c.height, dp(18))),
            ),
            size=lambda c, _: (
                setattr(c._bg, "size", c.size),
                setattr(c._border, "rounded_rectangle",
                        (c.x, c.y, c.width, c.height, dp(18))),
            ),
        )

        icon_lbl = arabic_label(
            "🎡",
            font_size=sp(32),
            size_hint_y=None,
            height=dp(42),
        )
        name_lbl = arabic_label(
            wdata["name"],
            font_size=sp(15),
            bold=True,
            color=TEXT_WHITE,
            size_hint_y=None,
            height=dp(26),
        )
        count_lbl = arabic_label(
            f"{wdata['count']} أشخاص",
            font_size=sp(13),
            color=ACCENT_GOLD,
            size_hint_y=None,
            height=dp(22),
        )

        card.add_widget(icon_lbl)
        card.add_widget(name_lbl)
        card.add_widget(count_lbl)

        # تفاعل اللمس
        def _on_touch(touch):
            if card.collide_point(*touch.pos):
                self._open_wheel(wdata)

        card.bind(on_touch_down=lambda c, t: _on_touch(t))
        return card

    def _open_wheel(self, wdata):
        """الانتقال إلى شاشة إدخال الأسماء."""
        app = App.get_running_app()
        wheel_screen = self.manager.get_screen("wheel")
        wheel_screen.load_wheel(wdata)
        self.manager.transition = SlideTransition(direction="left")
        self.manager.current = "wheel"


# ═══════════════════════════════════════════════════════════════════════════════
#  شاشة العجلة وإدخال الأسماء
# ═══════════════════════════════════════════════════════════════════════════════
class WheelScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.wheel_data = None
        self.name_inputs = []
        self._content = None
        self._wheel_widget = None
        self._spin_btn = None
        self._names_section = None

    def load_wheel(self, wdata):
        """تهيئة الشاشة ببيانات العجلة المختارة."""
        self.wheel_data = wdata
        self.name_inputs = []
        self.clear_widgets()
        self._build_ui()

    def _build_ui(self):
        root = BoxLayout(orientation="vertical", spacing=0)

        with root.canvas.before:
            Color(*BG_DARK)
            self._bg = Rectangle(pos=root.pos, size=root.size)
        root.bind(
            pos=lambda *_: setattr(self._bg, "pos", root.pos),
            size=lambda *_: setattr(self._bg, "size", root.size),
        )

        # ── شريط العنوان ───────────────────────────────────────────────────
        navbar = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(56),
            padding=[dp(10), dp(8), dp(10), dp(8)],
            spacing=dp(8),
        )
        with navbar.canvas.before:
            Color(*BG_CARD)
            self._nav_rect = Rectangle(pos=navbar.pos, size=navbar.size)
        navbar.bind(
            pos=lambda *_: setattr(self._nav_rect, "pos", navbar.pos),
            size=lambda *_: setattr(self._nav_rect, "size", navbar.size),
        )

        back_btn = Button(
            text="◄  رجوع",
            size_hint=(None, 1),
            width=dp(90),
            background_normal="",
            background_color=(*ACCENT_ORANGE, 0.85),
            color=TEXT_WHITE,
            font_size=sp(14),
            bold=True,
        )
        back_btn.bind(on_release=self._go_back)

        title = arabic_label(
            self.wheel_data["name"],
            font_size=sp(18),
            bold=True,
            color=ACCENT_GOLD,
        )

        navbar.add_widget(title)
        navbar.add_widget(back_btn)
        root.add_widget(navbar)

        # ── القسم القابل للتمرير ───────────────────────────────────────────
        scroll = ScrollView(size_hint=(1, 1))
        inner = BoxLayout(
            orientation="vertical",
            spacing=dp(14),
            padding=[dp(16), dp(16), dp(16), dp(24)],
            size_hint_y=None,
        )
        inner.bind(minimum_height=inner.setter("height"))

        # رسم العجلة
        wheel_size = min(Window.width, Window.height) * 0.62
        self._wheel_widget = WheelWidget(
            names=["؟"] * self.wheel_data["count"],
            size_hint=(None, None),
            size=(wheel_size, wheel_size),
        )
        wheel_box = BoxLayout(
            size_hint_y=None,
            height=wheel_size + dp(8),
        )
        wheel_box.add_widget(Widget())  # spacer
        wheel_box.add_widget(self._wheel_widget)
        wheel_box.add_widget(Widget())  # spacer
        inner.add_widget(wheel_box)

        # ── حقول الأسماء ───────────────────────────────────────────────────
        section_lbl = arabic_label(
            "أدخل الأسماء",
            font_size=sp(17),
            bold=True,
            color=ACCENT_GOLD,
            size_hint_y=None,
            height=dp(34),
        )
        inner.add_widget(section_lbl)

        for i in range(self.wheel_data["count"]):
            row = BoxLayout(
                orientation="horizontal",
                size_hint_y=None,
                height=dp(48),
                spacing=dp(8),
            )
            num_lbl = Label(
                text=f"{i + 1}",
                size_hint=(None, 1),
                width=dp(30),
                color=ACCENT_ORANGE,
                font_size=sp(16),
                bold=True,
            )
            inp = TextInput(
                hint_text=f"الاسم {i + 1}",
                multiline=False,
                size_hint=(1, 1),
                font_size=sp(15),
                foreground_color=TEXT_WHITE,
                hint_text_color=TEXT_GRAY,
                background_color=(*BG_CARD,),
                cursor_color=ACCENT_GOLD,
                padding=[dp(12), dp(10)],
            )
            # تطبيق تنسيق على حقل الإدخال
            with inp.canvas.before:
                Color(*ACCENT_GOLD, 0.25)
                inp._border_line = RoundedRectangle(
                    pos=inp.pos, size=inp.size, radius=[dp(10)]
                )
            inp.bind(
                pos=lambda w, _: setattr(w._border_line, "pos", w.pos),
                size=lambda w, _: setattr(w._border_line, "size", w.size),
            )
            self.name_inputs.append(inp)
            row.add_widget(num_lbl)
            row.add_widget(inp)
            inner.add_widget(row)

        # ── زر الدوران ─────────────────────────────────────────────────────
        spin_container = BoxLayout(
            size_hint_y=None,
            height=dp(60),
            padding=[dp(30), dp(6)],
        )
        self._spin_btn = Button(
            text="🎡  ابدأ الدوران",
            size_hint=(1, 1),
            background_normal="",
            background_color=(*ACCENT_PINK, 1),
            color=TEXT_WHITE,
            font_size=sp(18),
            bold=True,
        )
        with self._spin_btn.canvas.before:
            Color(*ACCENT_PINK, 0.3)
            self._spin_glow = RoundedRectangle(
                pos=self._spin_btn.pos,
                size=self._spin_btn.size,
                radius=[dp(22)],
            )
        self._spin_btn.bind(
            pos=lambda w, _: setattr(self._spin_glow, "pos", w.pos),
            size=lambda w, _: setattr(self._spin_glow, "size", w.size),
        )
        self._spin_btn.bind(on_release=self._start_spin)
        spin_container.add_widget(self._spin_btn)
        inner.add_widget(spin_container)

        scroll.add_widget(inner)
        root.add_widget(scroll)
        self.add_widget(root)

    def _go_back(self, *_):
        self.manager.transition = SlideTransition(direction="right")
        self.manager.current = "home"

    def _get_names(self):
        """استخراج الأسماء من حقول الإدخال."""
        names = []
        for inp in self.name_inputs:
            name = inp.text.strip()
            names.append(name if name else f"شخص {len(names) + 1}")
        return names

    def _start_spin(self, *_):
        """بدء التدوير."""
        if self._wheel_widget.spinning:
            return
        names = self._get_names()
        self._wheel_widget.update_names(names)
        self._spin_btn.disabled = True
        self._spin_btn.text = "⏳  جاري الدوران..."
        self._spin_btn.background_color = (*TEXT_GRAY, 0.6)

        def _on_done(winner):
            self._spin_btn.disabled = False
            self._spin_btn.text = "🎡  ابدأ الدوران"
            self._spin_btn.background_color = (*ACCENT_PINK, 1)
            self._show_winner(winner)

        self._wheel_widget.spin(on_done=_on_done)

    def _show_winner(self, winner_name):
        """عرض نافذة الفائز المنبثقة."""
        # المحتوى الداخلي للنافذة
        content = BoxLayout(
            orientation="vertical",
            spacing=dp(16),
            padding=dp(20),
        )

        # أيقونة احتفالية
        icon_lbl = Label(
            text="🏆",
            font_size=sp(52),
            size_hint_y=None,
            height=dp(70),
        )

        title_lbl = arabic_label(
            "الفائز هو!",
            font_size=sp(20),
            bold=True,
            color=ACCENT_GOLD,
            size_hint_y=None,
            height=dp(36),
        )

        name_lbl = arabic_label(
            winner_name,
            font_size=sp(26),
            bold=True,
            color=TEXT_WHITE,
            size_hint_y=None,
            height=dp(50),
        )

        congrats_lbl = arabic_label(
            "🎉 تهانينا! 🎉",
            font_size=sp(17),
            color=ACCENT_ORANGE,
            size_hint_y=None,
            height=dp(32),
        )

        # أزرار
        btn_row = BoxLayout(
            orientation="horizontal",
            spacing=dp(10),
            size_hint_y=None,
            height=dp(48),
        )

        spin_again_btn = Button(
            text="🔄  دور مرة ثانية",
            background_normal="",
            background_color=(*ACCENT_PINK, 1),
            color=TEXT_WHITE,
            font_size=sp(15),
            bold=True,
        )

        close_btn = Button(
            text="✔  إغلاق",
            background_normal="",
            background_color=(*get_color_from_hex("#2B2B4E"), 1),
            color=TEXT_WHITE,
            font_size=sp(15),
        )

        btn_row.add_widget(spin_again_btn)
        btn_row.add_widget(close_btn)

        content.add_widget(icon_lbl)
        content.add_widget(title_lbl)
        content.add_widget(name_lbl)
        content.add_widget(congrats_lbl)
        content.add_widget(btn_row)

        popup = Popup(
            title="",
            content=content,
            size_hint=(0.82, None),
            height=dp(340),
            background="",
            background_color=(*BG_CARD, 0.97),
            separator_height=0,
            title_size=0,
        )

        def _spin_again(_):
            popup.dismiss()
            Clock.schedule_once(lambda dt: self._start_spin(), 0.3)

        spin_again_btn.bind(on_release=_spin_again)
        close_btn.bind(on_release=popup.dismiss)
        popup.open()


# ═══════════════════════════════════════════════════════════════════════════════
#  تطبيق Lucky Wheel
# ═══════════════════════════════════════════════════════════════════════════════
class LuckyWheelApp(App):

    def build(self):
        Window.clearcolor = BG_DARK

        sm = ScreenManager()
        sm.add_widget(HomeScreen(name="home"))
        sm.add_widget(WheelScreen(name="wheel"))
        return sm


if __name__ == "__main__":
    LuckyWheelApp().run()
