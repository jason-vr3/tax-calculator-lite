import ast
import operator
import re
import tkinter as tk
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from tkinter import ttk

# 尝试开启 Windows 高分屏 DPI 适配，避免界面模糊
try:
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass


# ==================== 安全四则运算求值器 ====================
_SAFE_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}
_SAFE_UNARY_OPS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def safe_eval_expr(expr: str) -> Decimal:
    """使用 AST + Decimal 安全计算四则运算表达式，避免浮点误差与 eval 风险。"""
    cleaned = (
        expr.strip()
        .replace(",", "")
        .replace(" ", "")
        .replace("×", "*")
        .replace("÷", "/")
        .replace("（", "(")
        .replace("）", ")")
    )
    if not cleaned:
        raise ValueError("Empty expression")

    node = ast.parse(cleaned, mode="eval")

    def _eval(n):
        if isinstance(n, ast.Expression):
            return _eval(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return Decimal(str(n.value))
        if isinstance(n, ast.UnaryOp) and type(n.op) in _SAFE_UNARY_OPS:
            return _SAFE_UNARY_OPS[type(n.op)](_eval(n.operand))
        if isinstance(n, ast.BinOp) and type(n.op) in _SAFE_BIN_OPS:
            left = _eval(n.left)
            right = _eval(n.right)
            if isinstance(n.op, ast.Div) and right == 0:
                raise ZeroDivisionError("Division by zero")
            return _SAFE_BIN_OPS[type(n.op)](left, right)
        raise ValueError("Unsupported expression")

    return _eval(node)


def clean_pasted_number(text: str) -> str:
    """清理从 Excel / 微信 / PDF 复制过来的常见货币符号与空白字符。"""
    cleaned = text.strip()
    cleaned = re.sub(r"^[¥￥$€£\s]+", "", cleaned)
    cleaned = re.sub(r"[元圆%\s]+$", "", cleaned)
    return cleaned.strip()


def format_decimal_clean(val: Decimal, max_decimals: int = 6) -> str:
    """格式化 Decimal，去掉多余尾随 0（保留整数 0）。"""
    q = Decimal(10) ** (-max_decimals)
    rounded = val.quantize(q, rounding=ROUND_HALF_UP)
    s = f"{rounded:.{max_decimals}f}"
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def decimal_to_rmb_upper(value_str: str) -> str:
    """将金额字符串转换为财务规范人民币中文大写（支持负数与角分厘）。"""
    cleaned = value_str.replace(",", "").strip()
    if not cleaned:
        return ""
    try:
        val = Decimal(cleaned).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError):
        return "数据格式异常"

    if val == 0:
        return "零圆整"

    prefix = ""
    if val < 0:
        prefix = "负"
        val = abs(val)

    num_dict = ["零", "壹", "贰", "叁", "肆", "伍", "陆", "柒", "捌", "玖"]
    unit_dict = [
        "", "拾", "佰", "仟",
        "万", "拾", "佰", "仟",
        "亿", "拾", "佰", "仟",
        "兆", "拾", "佰", "仟",
        "京", "拾", "佰", "仟",
    ]
    dec_dict = ["角", "分", "厘"]

    val_str = f"{val:.3f}"
    int_part, dec_part = val_str.split(".")

    if len(int_part) > len(unit_dict):
        return "数值超出大写范围"

    # 小数部分处理（修正角+0分+厘补零问题）
    res_dec = ""
    for i, d in enumerate(dec_part):
        if d != "0":
            if i == 2 and dec_part[0] != "0" and dec_part[1] == "0":
                res_dec += "零"
            res_dec += num_dict[int(d)] + dec_dict[i]

    # 整数部分处理
    res_int = ""
    if int_part != "0":
        rev_int = int_part[::-1]
        zero_flag = False
        has_non_zero = False
        for i, d in enumerate(rev_int):
            if d == "0":
                if has_non_zero:
                    zero_flag = True
                if i % 4 == 0:
                    if i == 0 or rev_int[i : i + 4] != "0000":
                        res_int += unit_dict[i]
                        zero_flag = False
            else:
                has_non_zero = True
                if zero_flag:
                    res_int += "零"
                    zero_flag = False
                res_int += unit_dict[i] + num_dict[int(d)]
        res_int = res_int[::-1] + "圆"

    if not res_dec:
        res_dec = "整"
    elif int_part != "0" and dec_part[0] == "0":
        res_dec = "零" + res_dec

    return prefix + res_int + res_dec


# ==================== 内置简易计算器类 (优化版) ====================
class BuiltInCalculator(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("简易计算器")
        self.resizable(False, False)
        self.configure(bg="#f4f7fb")
        self.attributes("-topmost", True)

        self.expr_var = tk.StringVar()
        self.history_var = tk.StringVar()
        self.calculated = False
        self._context_widget = None

        self.setup_ui()
        self.setup_context_menu()

        # 自适应高分屏 DPI 尺寸，避免窗口裁切
        self.update_idletasks()
        w = max(self.winfo_reqwidth() + 16, 330)
        h = max(self.winfo_reqheight() + 16, 460)
        x = master.winfo_x() + (master.winfo_width() // 2) - (w // 2)
        y = master.winfo_y() + (master.winfo_height() // 2) - (h // 2)
        self.geometry(f"{w}x{h}+{max(x, 20)}+{max(y, 20)}")
        self.display.focus_set()

    def setup_ui(self):
        disp_frame = tk.Frame(
            self,
            bg="#ffffff",
            highlightthickness=1,
            highlightcolor="#2563eb",
            highlightbackground="#cbd5e1",
        )
        disp_frame.pack(fill=tk.X, padx=16, pady=(18, 12))

        self.history_display = tk.Entry(
            disp_frame,
            textvariable=self.history_var,
            font=("Consolas", 11),
            bg="#ffffff",
            fg="#94a3b8",
            justify="right",
            bd=0,
            readonlybackground="#ffffff",
        )
        self.history_display.pack(fill=tk.X, padx=10, pady=(8, 0))
        self.history_display.config(state="readonly")

        self.display = tk.Entry(
            disp_frame,
            textvariable=self.expr_var,
            font=("Consolas", 22, "bold"),
            bg="#ffffff",
            fg="#0f172a",
            justify="right",
            bd=0,
        )
        self.display.pack(fill=tk.X, padx=10, pady=(2, 10))
        self.display.bind("<Return>", self.calculate_result)
        self.display.bind("<KP_Enter>", self.calculate_result)
        self.display.bind("<Escape>", lambda e: self.clear_all())

        # 快捷复制/粘贴条
        tool_bar = tk.Frame(self, bg="#f4f7fb")
        tool_bar.pack(fill=tk.X, padx=16, pady=(0, 10))

        self._make_mini_btn(tool_bar, "复制结果", "#10b981", "#059669", self.copy_display).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4)
        )
        self._make_mini_btn(tool_bar, "粘贴算式", "#0ea5e9", "#0284c7", self.paste_display).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 0)
        )

        btn_frame = tk.Frame(self, bg="#f4f7fb")
        btn_frame.pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 16))

        buttons = [
            ("C", 0, 0, "#ef4444", "#ffffff"),
            ("(", 0, 1, "#dbeafe", "#1e3a8a"),
            (")", 0, 2, "#dbeafe", "#1e3a8a"),
            ("÷", 0, 3, "#f59e0b", "#ffffff"),
            ("7", 1, 0, "#ffffff", "#1e293b"),
            ("8", 1, 1, "#ffffff", "#1e293b"),
            ("9", 1, 2, "#ffffff", "#1e293b"),
            ("×", 1, 3, "#f59e0b", "#ffffff"),
            ("4", 2, 0, "#ffffff", "#1e293b"),
            ("5", 2, 1, "#ffffff", "#1e293b"),
            ("6", 2, 2, "#ffffff", "#1e293b"),
            ("-", 2, 3, "#f59e0b", "#ffffff"),
            ("1", 3, 0, "#ffffff", "#1e293b"),
            ("2", 3, 1, "#ffffff", "#1e293b"),
            ("3", 3, 2, "#ffffff", "#1e293b"),
            ("+", 3, 3, "#f59e0b", "#ffffff"),
            ("0", 4, 0, "#ffffff", "#1e293b"),
            (".", 4, 1, "#ffffff", "#1e293b"),
            ("DEL", 4, 2, "#cbd5e1", "#1e293b"),
            ("=", 4, 3, "#10b981", "#ffffff"),
        ]

        for text, r, c, bg_color, fg_color in buttons:
            btn = tk.Button(
                btn_frame,
                text=text,
                font=("Microsoft YaHei", 13, "bold"),
                bg=bg_color,
                fg=fg_color,
                relief="flat",
                cursor="hand2",
                bd=0,
                takefocus=False,
                activebackground="#cbd5e1",
            )
            btn.grid(row=r, column=c, padx=3, pady=3, sticky="nsew")

            if text == "=":
                btn.config(command=self.calculate_result)
            elif text == "C":
                btn.config(command=self.clear_all)
            elif text == "DEL":
                btn.config(command=self.backspace)
            else:
                actual_char = "/" if text == "÷" else ("*" if text == "×" else text)
                btn.config(command=lambda t=actual_char: self.append_expr(t))

        for i in range(5):
            btn_frame.rowconfigure(i, weight=1)
        for i in range(4):
            btn_frame.columnconfigure(i, weight=1)

    def _make_mini_btn(self, parent, text, bg, hover_bg, cmd):
        btn = tk.Button(
            parent,
            text=text,
            font=("Microsoft YaHei", 9, "bold"),
            bg=bg,
            fg="#ffffff",
            activebackground=hover_bg,
            activeforeground="#ffffff",
            relief="flat",
            bd=0,
            cursor="hand2",
            takefocus=False,
            pady=4,
            command=cmd,
        )
        btn.bind("<Enter>", lambda e: btn.config(bg=hover_bg))
        btn.bind("<Leave>", lambda e: btn.config(bg=bg))
        return btn

    def setup_context_menu(self):
        self.context_menu = tk.Menu(self, tearoff=0, font=("Microsoft YaHei", 10))
        self.context_menu.add_command(label="复制", command=self.ctx_copy)
        self.context_menu.add_command(label="粘贴", command=self.ctx_paste)
        self.context_menu.add_command(label="剪切", command=self.ctx_cut)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="全选", command=self.ctx_select_all)

        self.display.bind("<Button-3>", self.show_context_menu)
        self.history_display.bind("<Button-3>", self.show_context_menu)

    def show_context_menu(self, event):
        self._context_widget = event.widget
        try:
            event.widget.focus_set()
            self.context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.context_menu.grab_release()

    def _get_target(self):
        return self._context_widget or self.display

    def ctx_copy(self):
        w = self._get_target()
        try:
            text = w.selection_get() if w.selection_present() else w.get()
            if text:
                self.clipboard_clear()
                self.clipboard_append(text)
                self.update_idletasks()
        except tk.TclError:
            pass

    def ctx_paste(self):
        w = self._get_target()
        if str(w.cget("state")) == "readonly":
            return
        try:
            text = self.clipboard_get().strip()
        except tk.TclError:
            return
        if not text:
            return
        try:
            if w.selection_present():
                w.delete("sel.first", "sel.last")
            w.insert(tk.INSERT, text)
            self.calculated = False
        except tk.TclError:
            pass

    def ctx_cut(self):
        w = self._get_target()
        if str(w.cget("state")) == "readonly":
            return
        try:
            if w.selection_present():
                text = w.selection_get()
                self.clipboard_clear()
                self.clipboard_append(text)
                w.delete("sel.first", "sel.last")
                self.update_idletasks()
        except tk.TclError:
            pass

    def ctx_select_all(self):
        w = self._get_target()
        if hasattr(w, "select_range"):
            w.select_range(0, tk.END)
            w.icursor(tk.END)

    def copy_display(self):
        text = self.expr_var.get().strip()
        if text and text != "错误":
            self.clipboard_clear()
            self.clipboard_append(text)
            self.update_idletasks()

    def paste_display(self):
        self._context_widget = self.display
        self.ctx_paste()

    def append_expr(self, char):
        if self.calculated:
            if char.isdigit() or char in ("(", "."):
                self.expr_var.set("")
                self.history_display.config(state="normal")
                self.history_var.set("")
                self.history_display.config(state="readonly")
            self.calculated = False

        current = self.expr_var.get()
        if current == "错误":
            current = ""
        self.expr_var.set(current + char)
        self.display.icursor(tk.END)

    def calculate_result(self, event=None):
        try:
            expr = self.expr_var.get().strip()
            if not expr:
                return
            result = safe_eval_expr(expr)
            result_str = format_decimal_clean(result, max_decimals=8)
            display_expr = expr.replace("*", "×").replace("/", "÷")

            self.history_display.config(state="normal")
            self.history_var.set(display_expr + " =")
            self.history_display.config(state="readonly")

            self.expr_var.set(result_str)
            self.calculated = True
            self.display.icursor(tk.END)
        except Exception:
            self.expr_var.set("错误")
            self.history_display.config(state="normal")
            self.history_var.set("")
            self.history_display.config(state="readonly")
            self.calculated = True

    def clear_all(self):
        self.expr_var.set("")
        self.history_display.config(state="normal")
        self.history_var.set("")
        self.history_display.config(state="readonly")
        self.calculated = False

    def backspace(self):
        if self.calculated:
            self.history_display.config(state="normal")
            self.history_var.set("")
            self.history_display.config(state="readonly")
            self.calculated = False
        self.expr_var.set(self.expr_var.get()[:-1])


# ==================== 主程序计算器 (v2.0 优化版) ====================
class TaxCalculator(tk.Tk):
    COLORS = {
        "bg": "#f4f7fb",
        "card": "#ffffff",
        "border": "#dbe4f0",
        "title": "#0f172a",
        "text": "#334155",
        "muted": "#64748b",
        "primary": "#2563eb",
        "primary_hover": "#1d4ed8",
        "copy": "#10b981",
        "copy_hover": "#059669",
        "paste": "#0ea5e9",
        "paste_hover": "#0284c7",
        "danger": "#ef4444",
        "danger_hover": "#dc2626",
        "pad_bg": "#dbeafe",
        "pad_key": "#f8fbff",
        "pad_key_hover": "#dbeafe",
        "rmb": "#c0392b",
        "formula_bg": "#f8fafc",
    }

    def __init__(self):
        super().__init__()

        self.title("税费及价款计算工具 v2.0 - By jason-vr3")
        self.configure(bg=self.COLORS["bg"], padx=16, pady=12)
        self.resizable(True, True)

        self.font_small = ("Microsoft YaHei", 9)
        self.font_main = ("Microsoft YaHei", 10)
        self.font_bold = ("Microsoft YaHei", 10, "bold")
        self.font_input = ("Microsoft YaHei", 11)
        self.font_keypad = ("Microsoft YaHei", 13, "bold")
        self.font_keypad_action = ("Microsoft YaHei", 10, "bold")
        self.font_formula = ("Consolas", 11)

        self.var_P = tk.StringVar()
        self.var_T = tk.StringVar()
        self.var_Total = tk.StringVar()
        self.var_R = tk.StringVar(value="6")
        self.var_decimals = tk.StringVar(value="2")

        self.var_RMB_in = tk.StringVar()
        self.var_RMB_out = tk.StringVar()
        self.var_status = tk.StringVar(value="就绪 · 可直接点输入框旁或小键盘的“复制/粘贴”")

        self.is_updating = False
        self.edit_history = ["R"]
        self.active_widget = None
        self._context_widget = None
        self._calc_timer = None
        self._status_timer = None
        self._calc_window = None

        self.configure_styles()
        self.setup_header()
        self.setup_ui()
        self.setup_traces()
        self.update_dynamic_formula(None, None, None, None, None)

        # 根据当前系统 DPI 自动计算完整显示所需的窗口宽高，彻底避免高分屏裁切
        self.update_idletasks()
        req_w = self.winfo_reqwidth() + 24
        req_h = self.winfo_reqheight() + 20
        scr_w = self.winfo_screenwidth()
        scr_h = self.winfo_screenheight()
        win_w = min(req_w, scr_w - 40)
        win_h = min(req_h, scr_h - 80)
        pos_x = max((scr_w - win_w) // 2, 10)
        pos_y = max((scr_h - win_h) // 2 - 20, 10)
        self.geometry(f"{win_w}x{win_h}+{pos_x}+{pos_y}")
        self.minsize(min(req_w, scr_w - 40), min(req_h, scr_h - 80))

        self.ent_p.focus_set()
        self.active_widget = self.ent_p

    def configure_styles(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("TFrame", background=self.COLORS["bg"])
        style.configure("Card.TFrame", background=self.COLORS["card"])
        style.configure(
            "Card.TLabelframe",
            background=self.COLORS["card"],
            bordercolor=self.COLORS["border"],
            relief="solid",
            borderwidth=1,
        )
        style.configure(
            "Card.TLabelframe.Label",
            background=self.COLORS["card"],
            foreground=self.COLORS["primary"],
            font=("Microsoft YaHei", 10, "bold"),
        )
        style.configure(
            "Card.TLabel",
            background=self.COLORS["card"],
            foreground=self.COLORS["text"],
            font=self.font_main,
        )
        style.configure(
            "Rmb.TLabel",
            background=self.COLORS["card"],
            foreground=self.COLORS["rmb"],
            font=self.font_bold,
        )
        style.configure(
            "TEntry",
            fieldbackground="#ffffff",
            foreground="#0f172a",
            bordercolor="#cbd5e1",
            lightcolor="#2563eb",
            darkcolor="#cbd5e1",
            padding=(6, 4),
        )
        style.map(
            "TEntry",
            bordercolor=[("focus", "#2563eb")],
            fieldbackground=[("readonly", "#fff5f5")],
        )
        style.configure(
            "TSpinbox",
            fieldbackground="#ffffff",
            foreground="#0f172a",
            bordercolor="#cbd5e1",
            padding=(6, 4),
        )
        style.configure(
            "Rate.TButton",
            font=("Microsoft YaHei", 9, "bold"),
            background="#eff6ff",
            foreground="#1d4ed8",
            bordercolor="#bfdbfe",
            padding=(6, 4),
        )
        style.map(
            "Rate.TButton",
            background=[("active", "#dbeafe")],
        )

    def setup_header(self):
        header_frame = tk.Frame(self, bg=self.COLORS["bg"])
        header_frame.pack(fill=tk.X, pady=(0, 10))

        title_box = tk.Frame(header_frame, bg=self.COLORS["bg"])
        title_box.pack(side=tk.LEFT, padx=(0, 20))

        tk.Label(
            title_box,
            text="税费及价款实时计算工具",
            font=("Microsoft YaHei", 13, "bold"),
            bg=self.COLORS["bg"],
            fg=self.COLORS["title"],
        ).pack(side=tk.LEFT)

        tk.Label(
            title_box,
            text=" v2.0 ",
            font=("Consolas", 9, "bold"),
            bg="#dbeafe",
            fg="#1d4ed8",
            padx=4,
            pady=1,
        ).pack(side=tk.LEFT, padx=(8, 12))

        self.lbl_about = tk.Label(
            title_box,
            text="ℹ️ 使用说明与关于",
            fg=self.COLORS["primary"],
            bg=self.COLORS["bg"],
            cursor="hand2",
            font=self.font_main,
        )
        self.lbl_about.pack(side=tk.LEFT)
        self.lbl_about.bind("<Button-1>", self.show_about_dialog)
        self.lbl_about.bind(
            "<Enter>", lambda e: self.lbl_about.config(font=("Microsoft YaHei", 10, "underline"))
        )
        self.lbl_about.bind("<Leave>", lambda e: self.lbl_about.config(font=self.font_main))

        self.lbl_status = tk.Label(
            header_frame,
            textvariable=self.var_status,
            font=self.font_small,
            bg=self.COLORS["bg"],
            fg=self.COLORS["muted"],
        )
        self.lbl_status.pack(side=tk.RIGHT)

    def set_status(self, msg: str, color: str = None, reset_ms: int = 2600):
        self.var_status.set(msg)
        self.lbl_status.config(fg=color or self.COLORS["copy"])
        if self._status_timer:
            self.after_cancel(self._status_timer)
        if reset_ms:
            self._status_timer = self.after(
                reset_ms,
                lambda: (
                    self.var_status.set("就绪 · 点击输入框后可使用小键盘或“复制/粘贴”按钮"),
                    self.lbl_status.config(fg=self.COLORS["muted"]),
                ),
            )

    def show_about_dialog(self, event=None):
        about_win = tk.Toplevel(self)
        about_win.title("关于本工具")
        about_win.resizable(False, False)
        about_win.configure(bg="#ffffff", padx=24, pady=18)

        tk.Label(
            about_win,
            text="税费及价款实时计算器",
            font=("Microsoft YaHei", 15, "bold"),
            bg="#ffffff",
            fg="#0f172a",
        ).pack(pady=(6, 4))
        tk.Label(
            about_win,
            text="Version 2.0 (复制粘贴与高精度优化版)",
            font=self.font_small,
            bg="#ffffff",
            fg="#64748b",
        ).pack(pady=(0, 12))

        desc = (
            "【使用说明】\n"
            "1. 锚定计算：默认保持【税率】不变，修改任意金额自动反推。\n"
            "   （如需反算税率，请先清空税率框，再输入任意两个金额）\n"
            "2. 精准财务舍入：采用 Decimal 四舍五入，杜绝浮点误差。\n"
            "3. 一键复制粘贴：输入框旁与小键盘均提供“复制/粘贴”按钮，\n"
            "   粘贴自动清理 ¥/￥/空格，无需右键操作。\n"
            "4. 财务大写：支持一键填入总价、支持负数与角分厘转换。"
        )

        txt_desc = tk.Text(
            about_win,
            width=46,
            height=8,
            font=self.font_main,
            bg="#ffffff",
            fg="#334155",
            bd=0,
            highlightthickness=0,
            wrap="word",
            cursor="xterm",
        )
        txt_desc.insert("1.0", desc)
        txt_desc.bind("<Key>", self._readonly_text_key_guard)
        txt_desc.bind("<Button-3>", self.show_context_menu)
        txt_desc.pack(anchor="w", pady=(0, 12))

        tk.Label(
            about_win,
            text="版权所有 © 2026 保留所有权利",
            font=self.font_small,
            bg="#ffffff",
            fg="#94a3b8",
        ).pack(pady=(4, 2))
        tk.Label(
            about_win,
            text="Author: jason-vr3",
            font=("Consolas", 11, "bold"),
            bg="#ffffff",
            fg="#1e293b",
        ).pack(pady=(0, 4))

        about_win.update_idletasks()
        w = about_win.winfo_reqwidth() + 20
        h = about_win.winfo_reqheight() + 16
        x = self.winfo_x() + (self.winfo_width() // 2) - (w // 2)
        y = self.winfo_y() + (self.winfo_height() // 2) - (h // 2)
        about_win.geometry(f"{w}x{h}+{max(x, 20)}+{max(y, 20)}")

        about_win.transient(self)
        about_win.grab_set()

    def setup_ui(self):
        top_frame = ttk.Frame(self)
        top_frame.pack(fill=tk.X, pady=(0, 12))

        # ==================== 左侧：数据录入区 ====================
        input_frame = ttk.LabelFrame(top_frame, text=" 数据录入 ", style="Card.TLabelframe")
        input_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 12))

        def add_row_label(row_idx, badge_text, label_text, is_rmb=False):
            lbl_box = ttk.Frame(input_frame, style="Card.TFrame")
            lbl_box.grid(row=row_idx, column=0, sticky="w", pady=9, padx=(14, 10))
            badge_bg = "#fee2e2" if is_rmb else "#eff6ff"
            badge_fg = self.COLORS["rmb"] if is_rmb else "#1d4ed8"
            tk.Label(
                lbl_box,
                text=badge_text,
                font=("Microsoft YaHei", 9, "bold"),
                bg=badge_bg,
                fg=badge_fg,
                width=2,
                anchor="center",
            ).pack(side=tk.LEFT, padx=(0, 6))
            ttk.Label(
                lbl_box,
                text=label_text,
                style="Rmb.TLabel" if is_rmb else "Card.TLabel",
            ).pack(side=tk.LEFT)

        add_row_label(0, "①", "税率 (%)")
        rate_frame = ttk.Frame(input_frame, style="Card.TFrame")
        rate_frame.grid(row=0, column=1, sticky="w", pady=9, padx=(0, 12))

        # 易点击的 [ − ] [ 输入框 ] [ ＋ ] 步进器（替代极小的 Spinbox 箭头）
        self._make_stepper_btn(rate_frame, "−", lambda: self.step_rate(-1)).pack(side=tk.LEFT)
        self.spin_r = ttk.Entry(rate_frame, textvariable=self.var_R, font=self.font_input, width=5, justify="center")
        self.spin_r.pack(side=tk.LEFT, padx=3)
        self._make_stepper_btn(rate_frame, "+", lambda: self.step_rate(1)).pack(side=tk.LEFT, padx=(0, 8))

        for rate in ("1", "3", "6", "9", "13"):
            ttk.Button(
                rate_frame,
                text=f"{rate}%",
                width=4,
                style="Rate.TButton",
                command=lambda r=rate: self.set_quick_rate(r),
            ).pack(side=tk.LEFT, padx=2)

        add_row_label(1, "②", "价款 (不含税)")
        p_row = ttk.Frame(input_frame, style="Card.TFrame")
        p_row.grid(row=1, column=1, pady=9, padx=(0, 12), sticky="ew")
        self.ent_p = ttk.Entry(p_row, textvariable=self.var_P, font=self.font_input, width=20)
        self.ent_p.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self._make_inline_btn(p_row, "复制", "#ecfdf5", "#d1fae5", "#047857", lambda: self._copy_from_widget(self.ent_p, whole=True)).pack(side=tk.LEFT, padx=(6, 0))
        self._make_inline_btn(p_row, "粘贴", "#e0f2fe", "#bae6fd", "#0369a1", lambda: self._paste_to_widget(self.ent_p, replace_all=True)).pack(side=tk.LEFT, padx=(4, 0))

        add_row_label(2, "③", "税款 (税额)")
        t_row = ttk.Frame(input_frame, style="Card.TFrame")
        t_row.grid(row=2, column=1, pady=9, padx=(0, 12), sticky="ew")
        self.ent_t = ttk.Entry(t_row, textvariable=self.var_T, font=self.font_input, width=20)
        self.ent_t.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self._make_inline_btn(t_row, "复制", "#ecfdf5", "#d1fae5", "#047857", lambda: self._copy_from_widget(self.ent_t, whole=True)).pack(side=tk.LEFT, padx=(6, 0))
        self._make_inline_btn(t_row, "粘贴", "#e0f2fe", "#bae6fd", "#0369a1", lambda: self._paste_to_widget(self.ent_t, replace_all=True)).pack(side=tk.LEFT, padx=(4, 0))

        add_row_label(3, "④", "总价 (含税)")
        total_row = ttk.Frame(input_frame, style="Card.TFrame")
        total_row.grid(row=3, column=1, pady=9, padx=(0, 12), sticky="ew")
        self.ent_total = ttk.Entry(total_row, textvariable=self.var_Total, font=self.font_input, width=20)
        self.ent_total.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self._make_inline_btn(total_row, "复制", "#ecfdf5", "#d1fae5", "#047857", lambda: self._copy_from_widget(self.ent_total, whole=True)).pack(side=tk.LEFT, padx=(6, 0))
        self._make_inline_btn(total_row, "粘贴", "#e0f2fe", "#bae6fd", "#0369a1", lambda: self._paste_to_widget(self.ent_total, replace_all=True)).pack(side=tk.LEFT, padx=(4, 0))

        add_row_label(4, "⑤", "转换数值")
        rmb_in_frame = ttk.Frame(input_frame, style="Card.TFrame")
        rmb_in_frame.grid(row=4, column=1, pady=9, padx=(0, 12), sticky="ew")

        self.ent_rmb_in = ttk.Entry(rmb_in_frame, textvariable=self.var_RMB_in, font=self.font_input, width=14)
        self.ent_rmb_in.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self._make_inline_btn(rmb_in_frame, "填入总价", "#eff6ff", "#dbeafe", "#1d4ed8", self.fill_rmb_from_total).pack(side=tk.LEFT, padx=(6, 0))
        self._make_inline_btn(rmb_in_frame, "复制", "#ecfdf5", "#d1fae5", "#047857", lambda: self._copy_from_widget(self.ent_rmb_in, whole=True)).pack(side=tk.LEFT, padx=(4, 0))
        self._make_inline_btn(rmb_in_frame, "粘贴", "#e0f2fe", "#bae6fd", "#0369a1", lambda: self._paste_to_widget(self.ent_rmb_in, replace_all=True)).pack(side=tk.LEFT, padx=(4, 0))

        add_row_label(5, "￥", "大写结果", is_rmb=True)
        rmb_out_frame = ttk.Frame(input_frame, style="Card.TFrame")
        rmb_out_frame.grid(row=5, column=1, pady=(9, 14), padx=(0, 12), sticky="ew")
        self.ent_rmb_out = ttk.Entry(
            rmb_out_frame, textvariable=self.var_RMB_out, font=self.font_input, width=20, foreground="#c0392b"
        )
        self.ent_rmb_out.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.ent_rmb_out.config(state="readonly")
        self._make_inline_btn(rmb_out_frame, "复制", "#ecfdf5", "#d1fae5", "#047857", lambda: self._copy_from_widget(self.ent_rmb_out, whole=True)).pack(side=tk.LEFT, padx=(6, 0))

        input_frame.columnconfigure(1, weight=1)

        # ==================== 中间：数字小键盘（含复制/粘贴按钮） ====================
        keypad_outer_frame = ttk.LabelFrame(top_frame, text=" 快捷小键盘 ", style="Card.TLabelframe")
        keypad_outer_frame.pack(side=tk.LEFT, fill=tk.BOTH, padx=(0, 12))

        inner_pad = tk.Frame(keypad_outer_frame, bg=self.COLORS["pad_bg"], padx=2, pady=2)
        inner_pad.pack(padx=14, pady=16, fill=tk.BOTH, expand=True)

        keys = [
            ("7", 0, 0), ("8", 0, 1), ("9", 0, 2),
            ("4", 1, 0), ("5", 1, 1), ("6", 1, 2),
            ("1", 2, 0), ("2", 2, 1), ("3", 2, 2),
            (".", 3, 0), ("0", 3, 1), ("←", 3, 2),
            (",", 4, 0), ("复制", 4, 1), ("粘贴", 4, 2),
        ]

        for text, r, c in keys:
            if text == "复制":
                bg_c, hover_c, fg_c = self.COLORS["copy"], self.COLORS["copy_hover"], "#ffffff"
                font_k = self.font_keypad_action
                cmd = self.copy_active_widget
            elif text == "粘贴":
                bg_c, hover_c, fg_c = self.COLORS["paste"], self.COLORS["paste_hover"], "#ffffff"
                font_k = self.font_keypad_action
                cmd = self.paste_active_widget
            elif text == "←":
                bg_c, hover_c, fg_c = "#e2e8f0", "#cbd5e1", "#1e293b"
                font_k = self.font_keypad
                cmd = lambda t=text: self.on_keypad_press(t)
            else:
                bg_c, hover_c, fg_c = self.COLORS["pad_key"], self.COLORS["pad_key_hover"], "#1e293b"
                font_k = self.font_keypad
                cmd = lambda t=text: self.on_keypad_press(t)

            btn = tk.Button(
                inner_pad,
                text=text,
                font=font_k,
                takefocus=False,
                width=4,
                height=1,
                relief="flat",
                cursor="hand2",
                bg=bg_c,
                activebackground=hover_c,
                activeforeground=fg_c,
                bd=0,
                fg=fg_c,
                command=cmd,
            )
            btn.grid(row=r, column=c, padx=1, pady=1, sticky="nsew", ipadx=6, ipady=8)
            btn.bind("<Enter>", lambda e, b=btn, hc=hover_c: b.config(bg=hc))
            btn.bind("<Leave>", lambda e, b=btn, bc=bg_c: b.config(bg=bc))

        for i in range(5):
            inner_pad.rowconfigure(i, weight=1)
        for i in range(3):
            inner_pad.columnconfigure(i, weight=1)

        # ==================== 右侧：控制面板区 ====================
        ctrl_frame = ttk.LabelFrame(top_frame, text=" 控制面板 ", style="Card.TLabelframe")
        ctrl_frame.pack(side=tk.RIGHT, fill=tk.Y)

        ttk.Label(ctrl_frame, text="保留小数位数:", style="Card.TLabel").pack(pady=(16, 6), padx=18)
        dec_stepper = ttk.Frame(ctrl_frame, style="Card.TFrame")
        dec_stepper.pack(padx=18)
        self._make_stepper_btn(dec_stepper, "−", lambda: self.step_decimals(-1)).pack(side=tk.LEFT)
        self.spin_dec = ttk.Entry(
            dec_stepper, textvariable=self.var_decimals, font=self.font_input, width=4, justify="center"
        )
        self.spin_dec.pack(side=tk.LEFT, padx=4)
        self._make_stepper_btn(dec_stepper, "+", lambda: self.step_decimals(1)).pack(side=tk.LEFT)

        btn_clear = tk.Button(
            ctrl_frame,
            text="清空并重置",
            bg=self.COLORS["danger"],
            fg="white",
            activebackground=self.COLORS["danger_hover"],
            activeforeground="white",
            font=("Microsoft YaHei", 11, "bold"),
            relief="flat",
            cursor="hand2",
            takefocus=False,
            command=self.clear_all,
        )
        btn_clear.pack(pady=(32, 10), padx=18, fill=tk.X, ipady=7)
        btn_clear.bind("<Enter>", lambda e: btn_clear.config(bg=self.COLORS["danger_hover"]))
        btn_clear.bind("<Leave>", lambda e: btn_clear.config(bg=self.COLORS["danger"]))

        btn_calc = tk.Button(
            ctrl_frame,
            text="内置简易计算器",
            bg=self.COLORS["primary"],
            fg="white",
            activebackground=self.COLORS["primary_hover"],
            activeforeground="white",
            font=("Microsoft YaHei", 11, "bold"),
            relief="flat",
            cursor="hand2",
            takefocus=False,
            command=self.open_builtin_calc,
        )
        btn_calc.pack(pady=(0, 12), padx=18, fill=tk.X, ipady=7)
        btn_calc.bind("<Enter>", lambda e: btn_calc.config(bg=self.COLORS["primary_hover"]))
        btn_calc.bind("<Leave>", lambda e: btn_calc.config(bg=self.COLORS["primary"]))

        tip_lbl = tk.Label(
            ctrl_frame,
            text="提示：\n点击任意框后\n可直接点小键盘\n“复制 / 粘贴”",
            font=self.font_small,
            bg=self.COLORS["card"],
            fg=self.COLORS["muted"],
            justify="center",
        )
        tip_lbl.pack(side=tk.BOTTOM, pady=(0, 16), padx=14)

        # ==================== 底部：业务逻辑解析区 ====================
        explain_frame = ttk.LabelFrame(self, text=" 业务逻辑与动态解析 ", style="Card.TLabelframe")
        explain_frame.pack(fill=tk.BOTH, expand=True)

        formula_header = ttk.Frame(explain_frame, style="Card.TFrame")
        formula_header.pack(fill=tk.X, pady=(6, 4), padx=14)

        self.ent_static_formula = tk.Entry(
            formula_header,
            font=self.font_main,
            fg=self.COLORS["text"],
            bg=self.COLORS["card"],
            readonlybackground=self.COLORS["card"],
            relief="flat",
            bd=0,
            highlightthickness=0,
            cursor="xterm",
        )
        self.ent_static_formula.insert(0, "【基础公式】：价款 + 税款 = 总价    |    税款 ÷ 价款 = 税率")
        self.ent_static_formula.config(state="readonly")
        self.ent_static_formula.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self._make_inline_btn(
            formula_header,
            "复制推导",
            "#ecfdf5",
            "#d1fae5",
            "#047857",
            lambda: self._copy_from_widget(self.txt_dynamic, whole=True),
        ).pack(side=tk.RIGHT, padx=(8, 0))

        dyn_frame = ttk.Frame(explain_frame, style="Card.TFrame")
        dyn_frame.pack(fill=tk.BOTH, expand=True, padx=14, pady=(2, 10))

        self.txt_dynamic = tk.Text(
            dyn_frame,
            height=3,
            wrap="none",
            font=self.font_formula,
            fg="#1e40af",
            bg=self.COLORS["formula_bg"],
            relief="solid",
            borderwidth=1,
            highlightthickness=0,
            padx=10,
            pady=8,
            cursor="xterm",
        )
        self.txt_dynamic.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        # 保持可鼠标拖选与 Ctrl+C 复制，同时禁止用户输入修改
        self.txt_dynamic.bind("<Key>", self._readonly_text_key_guard)

        scroll_x = ttk.Scrollbar(dyn_frame, orient="horizontal", command=self.txt_dynamic.xview)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        self.txt_dynamic.configure(xscrollcommand=scroll_x.set)

        # ==================== 事件绑定 ====================
        self.setup_context_menu()

        for widget in [self.ent_p, self.ent_t, self.ent_total, self.spin_r, self.ent_rmb_in]:
            widget.bind("<FocusIn>", self.on_focus_in)
            widget.bind("<FocusOut>", self.on_focus_out)

        # 大写结果框也支持点击后直接用小键盘“复制”按钮复制
        self.ent_rmb_out.bind("<FocusIn>", self.on_focus_in)

    # ==================== 剪贴板与右键菜单（核心修复） ====================
    def setup_context_menu(self):
        self.context_menu = tk.Menu(self, tearoff=0, font=self.font_main)
        self.context_menu.add_command(label="复制", command=self.ctx_copy)
        self.context_menu.add_command(label="粘贴", command=self.ctx_paste)
        self.context_menu.add_command(label="剪切", command=self.ctx_cut)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="全选", command=self.ctx_select_all)
        self.context_menu.add_command(label="清空此栏", command=self.ctx_clear_field)

        for widget in [
            self.ent_p,
            self.ent_t,
            self.ent_total,
            self.spin_r,
            self.spin_dec,
            self.ent_rmb_in,
            self.ent_rmb_out,
            self.ent_static_formula,
            self.txt_dynamic,
        ]:
            widget.bind("<Button-3>", self.show_context_menu)

    def show_context_menu(self, event):
        self._context_widget = event.widget
        if event.widget is not self.txt_dynamic:
            self.active_widget = event.widget
        try:
            event.widget.focus_set()
            self.context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.context_menu.grab_release()

    def _make_stepper_btn(self, parent, text, cmd):
        btn = tk.Button(
            parent,
            text=text,
            font=("Microsoft YaHei", 11, "bold"),
            bg="#e2e8f0",
            fg="#1e293b",
            activebackground="#cbd5e1",
            activeforeground="#0f172a",
            relief="flat",
            bd=0,
            cursor="hand2",
            takefocus=False,
            width=2,
            pady=2,
            command=cmd,
        )
        btn.bind("<Enter>", lambda e: btn.config(bg="#cbd5e1"))
        btn.bind("<Leave>", lambda e: btn.config(bg="#e2e8f0"))
        return btn

    def _readonly_text_key_guard(self, event):
        # 允许 Ctrl+C / Ctrl+A 和方向键选择，拦截一切编辑按键
        ctrl_pressed = (event.state & 0x4) != 0
        if ctrl_pressed and event.keysym.lower() in ("c", "a"):
            return None
        if event.keysym in ("Left", "Right", "Up", "Down", "Home", "End", "Prior", "Next", "Shift_L", "Shift_R", "Control_L", "Control_R"):
            return None
        return "break"

    def step_rate(self, delta: int):
        raw = self.var_R.get().strip().replace(",", "")
        try:
            curr = Decimal(raw) if raw else Decimal("0")
        except InvalidOperation:
            curr = Decimal("0")
        nxt = max(Decimal("0"), min(Decimal("100"), curr + Decimal(delta)))
        self.set_quick_rate(format_decimal_clean(nxt, max_decimals=2))

    def step_decimals(self, delta: int):
        try:
            curr = int(self.var_decimals.get().strip())
        except ValueError:
            curr = 2
        nxt = max(0, min(6, curr + delta))
        self.var_decimals.set(str(nxt))

    def _make_inline_btn(self, parent, text, bg, hover_bg, fg, cmd):
        btn = tk.Button(
            parent,
            text=text,
            font=("Microsoft YaHei", 9, "bold"),
            bg=bg,
            fg=fg,
            activebackground=hover_bg,
            activeforeground=fg,
            relief="flat",
            bd=0,
            cursor="hand2",
            takefocus=False,
            padx=8,
            pady=4,
            command=cmd,
        )
        btn.bind("<Enter>", lambda e: btn.config(bg=hover_bg))
        btn.bind("<Leave>", lambda e: btn.config(bg=bg))
        return btn

    def _copy_from_widget(self, widget, whole=False):
        if widget is None:
            return
        text = ""
        try:
            if isinstance(widget, tk.Text):
                try:
                    text = widget.get("sel.first", "sel.last") if not whole else widget.get("1.0", "end-1c")
                except tk.TclError:
                    text = widget.get("1.0", "end-1c")
            else:
                if not whole and widget.selection_present():
                    text = widget.selection_get()
                else:
                    text = widget.get()
        except tk.TclError:
            return

        if not text:
            self.set_status("当前输入框为空，无内容可复制", color="#f59e0b")
            return

        self.clipboard_clear()
        self.clipboard_append(text)
        self.update_idletasks()
        preview = text if len(text) <= 24 else text[:24] + "..."
        self.set_status(f"✓ 已复制：{preview}", color=self.COLORS["copy"])

    def _paste_to_widget(self, widget, replace_all=False):
        if widget is None:
            return
        if isinstance(widget, tk.Text) or str(widget.cget("state")) in ("readonly", "disabled"):
            self.set_status("当前栏为只读，无法粘贴", color="#f59e0b")
            return
        try:
            raw = self.clipboard_get()
        except tk.TclError:
            self.set_status("剪贴板为空或不是文本", color="#f59e0b")
            return

        cleaned = clean_pasted_number(raw)
        if not cleaned:
            self.set_status("剪贴板内容为空", color="#f59e0b")
            return

        try:
            if replace_all:
                widget.delete(0, tk.END)
                widget.insert(0, cleaned)
            else:
                if widget.selection_present():
                    widget.delete("sel.first", "sel.last")
                widget.insert(tk.INSERT, cleaned)
            widget.focus_set()
            self.active_widget = widget
            preview = cleaned if len(cleaned) <= 24 else cleaned[:24] + "..."
            self.set_status(f"✓ 已粘贴：{preview}", color=self.COLORS["paste"])
        except tk.TclError:
            pass

    def copy_active_widget(self):
        target = self.active_widget or self.ent_p
        self._copy_from_widget(target)

    def paste_active_widget(self):
        target = self.active_widget or self.ent_p
        self._paste_to_widget(target)

    def ctx_copy(self):
        self._copy_from_widget(self._context_widget or self.active_widget)

    def ctx_paste(self):
        self._paste_to_widget(self._context_widget or self.active_widget)

    def ctx_cut(self):
        w = self._context_widget or self.active_widget
        if w is None or isinstance(w, tk.Text) or str(w.cget("state")) in ("readonly", "disabled"):
            return
        try:
            if w.selection_present():
                text = w.selection_get()
                self.clipboard_clear()
                self.clipboard_append(text)
                w.delete("sel.first", "sel.last")
                self.update_idletasks()
                self.set_status("✓ 已剪切", color=self.COLORS["copy"])
        except tk.TclError:
            pass

    def ctx_select_all(self):
        w = self._context_widget or self.active_widget
        if w is None:
            return
        if isinstance(w, tk.Text):
            w.tag_add("sel", "1.0", "end-1c")
        elif hasattr(w, "select_range"):
            w.select_range(0, tk.END)
            w.icursor(tk.END)

    def ctx_clear_field(self):
        w = self._context_widget or self.active_widget
        if w is None or isinstance(w, tk.Text) or str(w.cget("state")) in ("readonly", "disabled"):
            return
        w.delete(0, tk.END)

    # ==================== 交互与计算逻辑 ====================
    def fill_rmb_from_total(self):
        total_val = self.var_Total.get().strip()
        if not total_val:
            self.set_status("总价为空，请先计算或输入总价", color="#f59e0b")
            return
        self.var_RMB_in.set(total_val)
        self.ent_rmb_in.focus_set()
        self.active_widget = self.ent_rmb_in
        self.set_status(f"✓ 已将总价 {total_val} 填入大写转换", color=self.COLORS["primary"])

    def open_builtin_calc(self):
        if self._calc_window is not None and self._calc_window.winfo_exists():
            self._calc_window.lift()
            self._calc_window.focus_force()
            return
        self._calc_window = BuiltInCalculator(self)

    def on_focus_in(self, event):
        self.active_widget = event.widget

    def on_focus_out(self, event):
        if self._calc_timer:
            self.after_cancel(self._calc_timer)
            self._calc_timer = None
        self.calculate(force_format=True)

        if event.widget is self.ent_rmb_in:
            raw_str = self.var_RMB_in.get().strip()
            if raw_str:
                try:
                    val = Decimal(raw_str.replace(",", "")).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
                    formatted = f"{val:,.3f}".rstrip("0").rstrip(".")
                    if formatted in ("", "-0"):
                        formatted = "0"
                    self.var_RMB_in.set(formatted)
                except (InvalidOperation, ValueError):
                    pass

    def on_keypad_press(self, char):
        if not self.active_widget or self.active_widget is self.ent_rmb_out:
            self.active_widget = self.ent_p
            self.ent_p.focus_set()

        if char == "←":
            try:
                if self.active_widget.selection_present():
                    self.active_widget.delete("sel.first", "sel.last")
                else:
                    idx = self.active_widget.index(tk.INSERT)
                    if idx > 0:
                        self.active_widget.delete(idx - 1)
            except tk.TclError:
                pass
        else:
            try:
                if self.active_widget.selection_present():
                    self.active_widget.delete("sel.first", "sel.last")
                self.active_widget.insert(tk.INSERT, char)
            except tk.TclError:
                pass

    def set_quick_rate(self, rate_str):
        self.var_R.set(rate_str)
        self.spin_r.focus_set()
        self.active_widget = self.spin_r

        if self._calc_timer:
            self.after_cancel(self._calc_timer)
            self._calc_timer = None
        self.calculate(force_format=True)

    def setup_traces(self):
        self.var_P.trace_add("write", lambda *args: self.on_edit("P"))
        self.var_T.trace_add("write", lambda *args: self.on_edit("T"))
        self.var_Total.trace_add("write", lambda *args: self.on_edit("Total"))
        self.var_R.trace_add("write", lambda *args: self.on_edit("R"))
        self.var_decimals.trace_add("write", lambda *args: self.on_decimal_change())
        self.var_RMB_in.trace_add("write", lambda *args: self.convert_rmb_upper())

    def convert_rmb_upper(self):
        upper_str = decimal_to_rmb_upper(self.var_RMB_in.get())
        self.ent_rmb_out.config(state="normal")
        self.var_RMB_out.set(upper_str)
        self.ent_rmb_out.config(state="readonly")

    def clear_all(self):
        if self._calc_timer:
            self.after_cancel(self._calc_timer)
            self._calc_timer = None

        self.is_updating = True
        self.var_P.set("")
        self.var_T.set("")
        self.var_Total.set("")
        self.var_R.set("6")
        self.var_decimals.set("2")
        self.var_RMB_in.set("")
        self.is_updating = False

        self.edit_history = ["R"]
        self.update_dynamic_formula(None, None, None, None, None)

        self.ent_p.focus_set()
        self.active_widget = self.ent_p
        self.set_status("✓ 已清空并重置", color=self.COLORS["primary"])

    def on_decimal_change(self):
        if self.is_updating:
            return
        if self._calc_timer:
            self.after_cancel(self._calc_timer)
            self._calc_timer = None
        self.calculate(force_format=True)

    def on_edit(self, field_name):
        if self.is_updating:
            return
        if field_name in self.edit_history:
            self.edit_history.remove(field_name)
        self.edit_history.insert(0, field_name)

        if self._calc_timer:
            self.after_cancel(self._calc_timer)
        self._calc_timer = self.after(50, self.calculate)

    def _fmt_money(self, val: Decimal, decimals: int) -> str:
        q = Decimal(10) ** (-decimals) if decimals > 0 else Decimal("1")
        rounded = val.quantize(q, rounding=ROUND_HALF_UP)
        return f"{rounded:,.{decimals}f}"

    def _fmt_rate(self, val: Decimal, decimals: int) -> str:
        return format_decimal_clean(val, max_decimals=max(decimals, 2))

    def update_dynamic_formula(self, p, t, total, r, decimals):
        self.txt_dynamic.delete("1.0", tk.END)

        if p is None or t is None or total is None or r is None:
            self.txt_dynamic.insert(tk.END, "▶ 实时推导：等待输入数据...")
        else:
            p_str = self._fmt_money(p, decimals)
            t_str = self._fmt_money(t, decimals)
            total_str = self._fmt_money(total, decimals)
            r_str = self._fmt_rate(r, decimals)

            text = (
                f"▶ 推导1：[价款: {p_str}]  +  [税款: {t_str}]  =  [总价: {total_str}]\n"
                f"▶ 推导2：[税款: {t_str}]  ÷  [价款: {p_str}]  =  [税率: {r_str}%]"
            )
            self.txt_dynamic.insert(tk.END, text)

    def calculate(self, force_format=False):
        vals = {}
        for k, var in [("P", self.var_P), ("T", self.var_T), ("Total", self.var_Total), ("R", self.var_R)]:
            raw_str = var.get().strip().replace(",", "")
            try:
                vals[k] = Decimal(raw_str) if raw_str else None
            except InvalidOperation:
                vals[k] = None

        latest_edit = None
        for k in self.edit_history:
            if vals[k] is not None:
                latest_edit = k
                break

        if not latest_edit:
            self.update_dynamic_formula(None, None, None, None, None)
            return

        active_fields = [latest_edit]
        if latest_edit in ("P", "T", "Total"):
            if vals["R"] is not None:
                active_fields.append("R")
            else:
                for k in self.edit_history:
                    if k != latest_edit and vals[k] is not None:
                        active_fields.append(k)
                        break
        elif latest_edit == "R":
            for k in self.edit_history:
                if k != "R" and vals[k] is not None:
                    active_fields.append(k)
                    break

        if len(active_fields) < 2:
            self.update_dynamic_formula(None, None, None, None, None)
            return

        p, t, total, r = vals["P"], vals["T"], vals["Total"], vals["R"]
        combo = set(active_fields)
        hundred = Decimal("100")

        try:
            if combo == {"P", "R"}:
                t = p * (r / hundred)
                total = p + t
            elif combo == {"Total", "R"}:
                denom = Decimal("1") + (r / hundred)
                if denom == 0:
                    return
                p = total / denom
                t = total - p
            elif combo == {"P", "Total"}:
                t = total - p
                r = (t / p) * hundred if p != 0 else Decimal("0")
            elif combo == {"T", "R"}:
                p = t / (r / hundred) if r != 0 else Decimal("0")
                total = p + t
            elif combo == {"P", "T"}:
                total = p + t
                r = (t / p) * hundred if p != 0 else Decimal("0")
            elif combo == {"Total", "T"}:
                p = total - t
                r = (t / p) * hundred if p != 0 else Decimal("0")

            self.is_updating = True
            try:
                decimals = max(0, min(6, int(self.var_decimals.get())))
            except ValueError:
                decimals = 2

            if "P" not in combo or force_format:
                self.var_P.set(self._fmt_money(p, decimals))
            if "T" not in combo or force_format:
                self.var_T.set(self._fmt_money(t, decimals))
            if "Total" not in combo or force_format:
                self.var_Total.set(self._fmt_money(total, decimals))
            if "R" not in combo or force_format:
                self.var_R.set(self._fmt_rate(r, decimals))

            self.update_dynamic_formula(p, t, total, r, decimals)
        except ZeroDivisionError:
            pass
        finally:
            self.is_updating = False


if __name__ == "__main__":
    app = TaxCalculator()
    app.mainloop()
