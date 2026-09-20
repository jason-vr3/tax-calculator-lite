import tkinter as tk
from tkinter import ttk

# ==================== 内置简易计算器类 (全键盘复制粘贴优化版) ====================
class BuiltInCalculator(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("简易计算器")
        self.geometry("320x460") 
        self.resizable(False, False)
        self.configure(bg="#f0f4f8")
        
        x = master.winfo_x() + (master.winfo_width() // 2) - 160
        y = master.winfo_y() + (master.winfo_height() // 2) - 230
        self.geometry(f"+{x}+{y}")
        
        self.attributes('-topmost', True)
        
        self.expr_var = tk.StringVar()    
        self.history_var = tk.StringVar() 
        self.calculated = False           
        
        self.setup_ui()
        self.setup_context_menu()
        
    def setup_ui(self):
        disp_frame = tk.Frame(self, bg="#ffffff", highlightthickness=1, highlightcolor="#3498db", highlightbackground="#bdc3c7")
        disp_frame.pack(fill=tk.X, padx=15, pady=(20, 15))
        
        self.history_display = tk.Entry(disp_frame, textvariable=self.history_var, font=('Consolas', 11), 
                                        bg="#ffffff", fg="#95a5a6", justify="right", bd=0, readonlybackground="#ffffff")
        self.history_display.pack(fill=tk.X, padx=10, pady=(5, 0))
        self.history_display.config(state='readonly')
        
        self.display = tk.Entry(disp_frame, textvariable=self.expr_var, font=('Consolas', 22, 'bold'), 
                           bg="#ffffff", fg="#333333", justify="right", bd=0)
        self.display.pack(fill=tk.X, padx=10, pady=(0, 10))
        self.display.bind('<Return>', self.calculate_result)
        
        btn_frame = tk.Frame(self, bg="#f0f4f8")
        btn_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=(0, 20))
        
        buttons = [
            ('C', 0, 0, "#e74c3c", "#ffffff"), ('(', 0, 1, "#d6e8fa", "#333333"), (')', 0, 2, "#d6e8fa", "#333333"), ('÷', 0, 3, "#f39c12", "#ffffff"),
            ('7', 1, 0, "#ffffff", "#333333"), ('8', 1, 1, "#ffffff", "#333333"), ('9', 1, 2, "#ffffff", "#333333"), ('×', 1, 3, "#f39c12", "#ffffff"),
            ('4', 2, 0, "#ffffff", "#333333"), ('5', 2, 1, "#ffffff", "#333333"), ('6', 2, 2, "#ffffff", "#333333"), ('-', 2, 3, "#f39c12", "#ffffff"),
            ('1', 3, 0, "#ffffff", "#333333"), ('2', 3, 1, "#ffffff", "#333333"), ('3', 3, 2, "#ffffff", "#333333"), ('+', 3, 3, "#f39c12", "#ffffff"),
            ('0', 4, 0, "#ffffff", "#333333"), ('.', 4, 1, "#ffffff", "#333333"), ('DEL', 4, 2, "#bdc3c7", "#333333"), ('=', 4, 3, "#27ae60", "#ffffff")
        ]
        
        for (text, r, c, bg_color, fg_color) in buttons:
            btn = tk.Button(btn_frame, text=text, font=('Microsoft YaHei', 14, 'bold'), 
                            bg=bg_color, fg=fg_color, relief="flat", cursor="hand2", bd=0, activebackground="#bdc3c7")
            btn.grid(row=r, column=c, padx=3, pady=3, sticky='nsew')
            
            if text == '=':
                btn.config(command=self.calculate_result)
            elif text == 'C':
                btn.config(command=self.clear_all)
            elif text == 'DEL':
                btn.config(command=self.backspace)
            else:
                actual_char = '/' if text == '÷' else ('*' if text == '×' else text)
                btn.config(command=lambda t=actual_char, d_text=text: self.append_expr(t))
                
        for i in range(5): btn_frame.rowconfigure(i, weight=1)
        for i in range(4): btn_frame.columnconfigure(i, weight=1)

    def setup_context_menu(self):
        self.context_menu = tk.Menu(self, tearoff=0, font=('Microsoft YaHei', 10))
        self.context_menu.add_command(label="复制", command=lambda: self.focus_get().event_generate("<<Copy>>"))
        self.context_menu.add_command(label="粘贴", command=lambda: self.focus_get().event_generate("<<Paste>>"))
        self.context_menu.add_command(label="剪切", command=lambda: self.focus_get().event_generate("<<Cut>>"))
        self.context_menu.add_separator()
        self.context_menu.add_command(label="全选", command=self.select_all_text)
        
        self.display.bind("<Button-3>", self.show_context_menu)
        self.history_display.bind("<Button-3>", self.show_context_menu)

    def select_all_text(self):
        widget = self.focus_get()
        if hasattr(widget, 'select_range'):
            widget.select_range(0, tk.END)

    def show_context_menu(self, event):
        try:
            event.widget.focus()
            self.context_menu.tk_popup(event.x_root, event.y_root)
        except Exception:
            pass
        
    def append_expr(self, char):
        if self.calculated:
            if char.isdigit() or char == '(' or char == '.':
                self.expr_var.set("")
                self.history_var.set("")
            self.calculated = False
            
        current = self.expr_var.get()
        if current == "错误": current = ""
        self.expr_var.set(current + char)
        
    def calculate_result(self, event=None):
        try:
            expr = self.expr_var.get()
            if not expr: return
            
            clean_expr = expr.replace(',', '')
            
            result = eval(clean_expr)
            if isinstance(result, float) and result.is_integer():
                result = int(result)
            
            display_expr = expr.replace('*', '×').replace('/', '÷')
            
            self.history_display.config(state='normal')
            self.history_var.set(display_expr + " =")
            self.history_display.config(state='readonly')
            
            self.expr_var.set(str(result))
            self.calculated = True
            
            self.display.icursor(tk.END)
        except Exception:
            self.expr_var.set("错误")
            self.history_display.config(state='normal')
            self.history_var.set("")
            self.history_display.config(state='readonly')
            self.calculated = True
            
    def clear_all(self):
        self.expr_var.set('')
        self.history_display.config(state='normal')
        self.history_var.set('')
        self.history_display.config(state='readonly')
        self.calculated = False
        
    def backspace(self):
        if self.calculated:
            self.history_display.config(state='normal')
            self.history_var.set("")
            self.history_display.config(state='readonly')
            self.calculated = False
        self.expr_var.set(self.expr_var.get()[:-1])


# ==================== 主程序计算器 ====================
class TaxCalculator(tk.Tk):
    def __init__(self):
        super().__init__()
        
        self.title("税费及价款计算工具 - By jason-vr3")
        self.geometry("960x630")
        self.configure(padx=15, pady=10) 
        self.resizable(False, False)
        
        self.font_small = ('Microsoft YaHei', 9)
        self.font_main = ('Microsoft YaHei', 10)
        self.font_input = ('Microsoft YaHei', 11)
        self.font_keypad = ('Microsoft YaHei', 14, 'bold') 
        self.font_formula = ('Consolas', 11) 
        
        self.var_P = tk.StringVar()       
        self.var_T = tk.StringVar()       
        self.var_Total = tk.StringVar()   
        self.var_R = tk.StringVar(value="6")  
        self.var_decimals = tk.StringVar(value="2") 
        
        self.var_RMB_in = tk.StringVar()
        self.var_RMB_out = tk.StringVar()
        
        self.is_updating = False
        self.edit_history = ['R']
        self.active_widget = None 
        
        # 新增计算计时器：用于防抖处理底层粘贴事件冲突
        self._calc_timer = None
        
        self.setup_header()
        self.setup_ui()
        self.setup_traces()
        self.update_dynamic_formula(None, None, None, None, None) 
        
        self.ent_p.focus()
        self.active_widget = self.ent_p

    def setup_header(self):
        header_frame = tk.Frame(self)
        header_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.lbl_about = tk.Label(header_frame, text="ℹ️ 关于作者与使用说明", fg="#0055aa", cursor="hand2", font=self.font_main)
        self.lbl_about.pack(side=tk.LEFT)
        
        self.lbl_about.bind("<Button-1>", self.show_about_dialog)
        self.lbl_about.bind("<Enter>", lambda e: self.lbl_about.config(font=('Microsoft YaHei', 10, 'underline')))
        self.lbl_about.bind("<Leave>", lambda e: self.lbl_about.config(font=('Microsoft YaHei', 10)))

    def show_about_dialog(self, event=None):
        about_win = tk.Toplevel(self)
        about_win.title("关于本工具")
        about_win.geometry("420x320")
        about_win.resizable(False, False)
        
        x = self.winfo_x() + (self.winfo_width() // 2) - 210
        y = self.winfo_y() + (self.winfo_height() // 2) - 160
        about_win.geometry(f"+{x}+{y}")
        
        tk.Label(about_win, text="税费及价款实时计算器", font=('Microsoft YaHei', 16, 'bold'), fg="#333333").pack(pady=(25, 5))
        tk.Label(about_win, text="Version 1.2", font=self.font_small, fg="#888888").pack(pady=(0, 15))
        
        desc = ("【使用说明】\n"
                "1. 锚定计算：默认保持【税率】不变，修改任意金额自动反推。\n"
                "   (若需反算税率，请先清空税率框，再输入金额)\n"
                "2. 强制千分位：输入输出全局统一千分位，自动排版对齐。\n"
                "3. 纯净无毒：自带原生计算器模块，并支持轨迹记录。\n"
                "4. 大写转换：财务中文大写自动转换，支持右键复制。")
        
        tk.Label(about_win, text=desc, font=self.font_main, justify="left", fg="#555555").pack(padx=20, anchor='w')
        
        tk.Label(about_win, text="Author: jason-vr3", font=('Consolas', 11, 'bold')).pack(side=tk.BOTTOM, pady=(0, 15))
        tk.Label(about_win, text="版权所有 © 2026 保留所有权利", font=self.font_small, fg="#666666").pack(side=tk.BOTTOM, pady=(0, 5))
        
        about_win.transient(self)
        about_win.grab_set()

    def setup_ui(self):
        top_frame = ttk.Frame(self)
        top_frame.pack(fill=tk.X, pady=(0, 10))
        
        # ==================== 左侧：数据录入区 ====================
        input_frame = ttk.LabelFrame(top_frame, text=" 数据录入 ")
        input_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        ttk.Label(input_frame, text="① 税率 (%):", font=self.font_main).grid(row=0, column=0, sticky='e', pady=15, padx=10)
        rate_frame = ttk.Frame(input_frame)
        rate_frame.grid(row=0, column=1, sticky='w', pady=15)
        
        self.spin_r = ttk.Spinbox(rate_frame, from_=0, to=100, increment=1, textvariable=self.var_R, font=self.font_input, width=6)
        self.spin_r.pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(rate_frame, text="6%", width=4, command=lambda: self.set_quick_rate("6")).pack(side=tk.LEFT, padx=2)
        ttk.Button(rate_frame, text="9%", width=4, command=lambda: self.set_quick_rate("9")).pack(side=tk.LEFT, padx=2)
        ttk.Button(rate_frame, text="13%", width=5, command=lambda: self.set_quick_rate("13")).pack(side=tk.LEFT, padx=2)

        ttk.Label(input_frame, text="② 价款 (不含税):", font=self.font_main).grid(row=1, column=0, sticky='e', pady=15, padx=10)
        self.ent_p = ttk.Entry(input_frame, textvariable=self.var_P, font=self.font_input, width=35)
        self.ent_p.grid(row=1, column=1, pady=15, sticky='w')
        
        ttk.Label(input_frame, text="③ 税款 (税额):", font=self.font_main).grid(row=2, column=0, sticky='e', pady=15, padx=10)
        self.ent_t = ttk.Entry(input_frame, textvariable=self.var_T, font=self.font_input, width=35)
        self.ent_t.grid(row=2, column=1, pady=15, sticky='w')
        
        ttk.Label(input_frame, text="④ 总价 (含税):", font=self.font_main).grid(row=3, column=0, sticky='e', pady=15, padx=10)
        self.ent_total = ttk.Entry(input_frame, textvariable=self.var_Total, font=self.font_input, width=35)
        self.ent_total.grid(row=3, column=1, pady=15, sticky='w')
        
        ttk.Label(input_frame, text="⑤ 转换数值:", font=self.font_main).grid(row=4, column=0, sticky='e', pady=15, padx=10)
        self.ent_rmb_in = ttk.Entry(input_frame, textvariable=self.var_RMB_in, font=self.font_input, width=35)
        self.ent_rmb_in.grid(row=4, column=1, pady=15, sticky='w')
        
        ttk.Label(input_frame, text="大写结果:", font=self.font_main, foreground="#c0392b").grid(row=5, column=0, sticky='e', pady=15, padx=10)
        self.ent_rmb_out = ttk.Entry(input_frame, textvariable=self.var_RMB_out, font=self.font_input, width=35, foreground="#c0392b")
        self.ent_rmb_out.grid(row=5, column=1, pady=15, sticky='w')
        self.ent_rmb_out.config(state='readonly')
        
        # ==================== 中间：数字小键盘 ====================
        keypad_outer_frame = ttk.LabelFrame(top_frame, text=" 小键盘 ")
        keypad_outer_frame.pack(side=tk.LEFT, fill=tk.BOTH, padx=(0, 10))
        
        inner_pad = tk.Frame(keypad_outer_frame, bg="#c1d9f0") 
        inner_pad.pack(padx=15, pady=20, fill=tk.BOTH, expand=True)
        
        keys = [
            ('7', 0, 0), ('8', 0, 1), ('9', 0, 2),
            ('4', 1, 0), ('5', 1, 1), ('6', 1, 2),
            ('1', 2, 0), ('2', 2, 1), ('3', 2, 2),
            ('.', 3, 0), ('0', 3, 1), ('←', 3, 2),
            (',', 4, 0)
        ]
        
        for item in keys:
            text, r, c = item[0], item[1], item[2]
            
            btn = tk.Button(inner_pad, text=text, font=self.font_keypad, takefocus=False,
                            width=3, height=1, relief="flat", cursor="hand2", 
                            bg="#eaf2fc", activebackground="#d6e8fa", bd=0, fg="#333333")
            
            btn.grid(row=r, column=c, padx=1, pady=1, sticky='nsew', ipadx=6, ipady=5)
            btn.bind("<Enter>", lambda e, b=btn: b.config(bg="#d6e8fa"))
            btn.bind("<Leave>", lambda e, b=btn: b.config(bg="#eaf2fc"))
            btn.config(command=lambda t=text: self.on_keypad_press(t))
            
        for i in range(5): inner_pad.rowconfigure(i, weight=1)
        for i in range(3): inner_pad.columnconfigure(i, weight=1)

        # ==================== 右侧：控制面板区 ====================
        ctrl_frame = ttk.LabelFrame(top_frame, text=" 控制面板 ")
        ctrl_frame.pack(side=tk.RIGHT, fill=tk.Y, expand=True)
        
        ttk.Label(ctrl_frame, text="保留小数位数:", font=self.font_main).pack(pady=(15, 5), padx=15)
        self.spin_dec = ttk.Spinbox(ctrl_frame, from_=0, to=6, increment=1, textvariable=self.var_decimals, font=self.font_input, width=6)
        self.spin_dec.pack(padx=15)
        
        btn_clear = tk.Button(ctrl_frame, text="清空并重置", 
                              bg="#e74c3c", fg="white", activebackground="#c0392b", activeforeground="white",
                              font=('Microsoft YaHei', 12, 'bold'), relief="flat", cursor="hand2", takefocus=False,
                              command=self.clear_all)
        btn_clear.pack(pady=(35, 10), padx=20, fill=tk.X, ipady=6)
        btn_clear.bind("<Enter>", lambda e: btn_clear.config(bg="#e04030"))
        btn_clear.bind("<Leave>", lambda e: btn_clear.config(bg="#e74c3c"))

        btn_calc = tk.Button(ctrl_frame, text="内置简易计算器", 
                              bg="#3498db", fg="white", activebackground="#2980b9", activeforeground="white",
                              font=('Microsoft YaHei', 11, 'bold'), relief="flat", cursor="hand2", takefocus=False,
                              command=self.open_builtin_calc)
        btn_calc.pack(pady=(0, 10), padx=20, fill=tk.X, ipady=6)
        btn_calc.bind("<Enter>", lambda e: btn_calc.config(bg="#4aa3df"))
        btn_calc.bind("<Leave>", lambda e: btn_calc.config(bg="#3498db"))
        
        # ==================== 底部：业务逻辑解析区 ====================
        explain_frame = ttk.LabelFrame(self, text=" 业务逻辑与动态解析 ")
        explain_frame.pack(fill=tk.X, padx=15, pady=(0, 15))
        
        static_text = "【基础公式】：价款 + 税款 = 总价  |  税款 ÷ 价款 = 税率"
        ttk.Label(explain_frame, text=static_text, font=self.font_main, foreground="#444444").pack(pady=(8, 4), anchor='w', padx=15)
        
        dyn_frame = ttk.Frame(explain_frame)
        dyn_frame.pack(fill=tk.X, padx=15, pady=(5, 10))
        
        self.txt_dynamic = tk.Text(dyn_frame, height=3, wrap="none", font=self.font_formula, 
                                   fg="#0055aa", bg="#f0f4f8", relief="groove", borderwidth=1, padx=8, pady=8)
        self.txt_dynamic.pack(side=tk.TOP, fill=tk.X)
        
        scroll_x = ttk.Scrollbar(dyn_frame, orient="horizontal", command=self.txt_dynamic.xview)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        self.txt_dynamic.configure(xscrollcommand=scroll_x.set)
        
        # ==================== 事件绑定 ====================
        self.setup_context_menu()
        
        for widget in [self.ent_p, self.ent_t, self.ent_total, self.spin_r, self.ent_rmb_in]:
            widget.bind("<FocusIn>", self.on_focus_in)
            widget.bind("<FocusOut>", self.on_focus_out)

    def get_rmb_upper(self, value_str):
        value_str = value_str.replace(',', '').strip()
        if not value_str: return ""
        try:
            val = round(float(value_str), 3)
            if val == 0: return "零圆整"
        except ValueError:
            return "数据格式异常"
            
        num_dict = ["零", "壹", "贰", "叁", "肆", "伍", "陆", "柒", "捌", "玖"]
        unit_dict = ["", "拾", "佰", "仟", "万", "拾", "佰", "仟", "亿", "拾", "佰", "仟", "兆", "拾", "佰", "仟", "京", "拾", "佰", "仟"]
        dec_dict = ["角", "分", "厘"]

        val_str = f"{val:.3f}"
        int_part, dec_part = val_str.split('.')
        
        res_dec = ""
        for i, d in enumerate(dec_part):
            if d != '0':
                res_dec += num_dict[int(d)] + dec_dict[i]
                
        res_int = ""
        if int_part != "0":
            int_part = int_part[::-1]
            zero_flag = False
            has_non_zero = False
            for i, d in enumerate(int_part):
                if i >= len(unit_dict): break 
                if d == '0':
                    if has_non_zero:
                        zero_flag = True
                    if i % 4 == 0: 
                        if i == 0 or int_part[i:i+4] != "0000":
                            res_int += unit_dict[i]
                            zero_flag = False
                else:
                    has_non_zero = True
                    if zero_flag:
                        res_int += "零"
                        zero_flag = False
                    res_int += unit_dict[i] + num_dict[int(d)]
            res_int = res_int[::-1]
            res_int += "圆"
            
        if not res_dec:
            res_dec = "整"
        elif int_part != "0" and dec_part[0] == '0':
            res_dec = "零" + res_dec
            
        return res_int + res_dec

    def open_builtin_calc(self):
        BuiltInCalculator(self)

    def on_focus_in(self, event):
        self.active_widget = event.widget
        
    def on_focus_out(self, event):
        # 失去焦点时：取消悬停的防抖，强制格式化
        if self._calc_timer:
            self.after_cancel(self._calc_timer)
        self.calculate(force_format=True)
        
        raw_str = self.var_RMB_in.get().strip()
        if raw_str:
            try:
                val = round(float(raw_str.replace(',', '')), 3)
                self.var_RMB_in.set(f"{val:,.3f}".rstrip('0').rstrip('.')) 
            except ValueError:
                pass

    def on_keypad_press(self, char):
        if not self.active_widget:
            self.active_widget = self.ent_p
            self.ent_p.focus()
            
        if char == '←':
            try:
                idx = self.active_widget.index(tk.INSERT)
                if idx > 0:
                    self.active_widget.delete(idx - 1)
            except tk.TclError:
                pass
        else:
            try:
                self.active_widget.insert(tk.INSERT, char)
            except tk.TclError:
                pass

    def set_quick_rate(self, rate_str):
        self.var_R.set(rate_str)
        self.spin_r.focus()
        self.active_widget = self.spin_r
        
        if self._calc_timer:
            self.after_cancel(self._calc_timer)
        self.calculate(force_format=True)

    def setup_context_menu(self):
        self.context_menu = tk.Menu(self, tearoff=0, font=self.font_main)
        self.context_menu.add_command(label="复制", command=lambda: self.event_generate("<<Copy>>"))
        self.context_menu.add_command(label="粘贴", command=lambda: self.event_generate("<<Paste>>"))
        self.context_menu.add_command(label="剪切", command=lambda: self.event_generate("<<Cut>>"))
        self.context_menu.add_separator()
        self.context_menu.add_command(label="全选", command=self.select_all_text)
        
        self.bind_class("TEntry", "<Button-3>", self.show_context_menu)
        self.bind_class("TSpinbox", "<Button-3>", self.show_context_menu)
        self.txt_dynamic.bind("<Button-3>", self.show_context_menu)
        self.ent_rmb_out.bind("<Button-3>", self.show_context_menu)

    def select_all_text(self):
        widget = self.focus_get()
        if isinstance(widget, tk.Text):
            widget.tag_add("sel", "1.0", "end-1c")
        elif hasattr(widget, 'select_range'):
            widget.select_range(0, tk.END)

    def show_context_menu(self, event):
        try:
            event.widget.focus()
            self.context_menu.tk_popup(event.x_root, event.y_root)
        except Exception:
            pass

    def setup_traces(self):
        self.var_P.trace_add('write', lambda *args: self.on_edit('P'))
        self.var_T.trace_add('write', lambda *args: self.on_edit('T'))
        self.var_Total.trace_add('write', lambda *args: self.on_edit('Total'))
        self.var_R.trace_add('write', lambda *args: self.on_edit('R'))
        self.var_decimals.trace_add('write', lambda *args: self.on_decimal_change())
        
        self.var_RMB_in.trace_add('write', lambda *args: self.convert_rmb_upper())

    def convert_rmb_upper(self):
        val_str = self.var_RMB_in.get()
        upper_str = self.get_rmb_upper(val_str)
        
        self.ent_rmb_out.config(state='normal')
        self.var_RMB_out.set(upper_str)
        self.ent_rmb_out.config(state='readonly')

    def clear_all(self):
        if self._calc_timer:
            self.after_cancel(self._calc_timer)
            
        self.is_updating = True
        self.var_P.set('')
        self.var_T.set('')
        self.var_Total.set('')
        self.var_R.set('6')  
        self.var_decimals.set('2') 
        self.var_RMB_in.set('') 
        self.is_updating = False
        
        self.edit_history = ['R']
        self.update_dynamic_formula(None, None, None, None, None)
        
        self.ent_p.focus()
        self.active_widget = self.ent_p

    def on_decimal_change(self):
        if self.is_updating: return
        if self._calc_timer:
            self.after_cancel(self._calc_timer)
        self.calculate(force_format=True)

    def on_edit(self, field_name):
        if self.is_updating: return
        if field_name in self.edit_history:
            self.edit_history.remove(field_name)
        self.edit_history.insert(0, field_name)
        
        # 核心修复：防抖(Debounce)。给予50ms的延迟，确保Windows原生的复制/粘贴(删除+填入)两步动作彻底跑完后再计算
        if getattr(self, '_calc_timer', None):
            self.after_cancel(self._calc_timer)
        self._calc_timer = self.after(50, self.calculate)

    def update_dynamic_formula(self, p, t, total, r, decimals):
        self.txt_dynamic.config(state='normal')
        self.txt_dynamic.delete("1.0", tk.END)
        
        if p is None or t is None or total is None or r is None:
            self.txt_dynamic.insert(tk.END, "▶ 实时推导：等待输入数据...")
        else:
            fmt = f"{{:,.{decimals}f}}"
                
            p_str = fmt.format(p)
            t_str = fmt.format(t)
            total_str = fmt.format(total)
            r_str = f"{r:.{decimals}f}" 
            
            text =  f"▶ 推导1：[价款: {p_str}]  +  [税款: {t_str}]  =  [总价: {total_str}]\n"
            text += f"▶ 推导2：[税款: {t_str}]  ÷  [价款: {p_str}]  =  [税率: {r_str}%]"
            
            self.txt_dynamic.insert(tk.END, text)
            
        self.txt_dynamic.config(state='disabled')

    def calculate(self, force_format=False):
        vals = {}
        for k, var in [('P', self.var_P), ('T', self.var_T), ('Total', self.var_Total), ('R', self.var_R)]:
            raw_str = var.get().strip()
            try:
                vals[k] = float(raw_str.replace(',', '')) if raw_str else None
            except ValueError:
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

        if latest_edit in ('P', 'T', 'Total'):
            if vals['R'] is not None:
                active_fields.append('R')
            else:
                for k in self.edit_history:
                    if k != latest_edit and vals[k] is not None:
                        active_fields.append(k)
                        break
        elif latest_edit == 'R':
            for k in self.edit_history:
                if k != 'R' and vals[k] is not None:
                    active_fields.append(k)
                    break

        if len(active_fields) < 2:
            self.update_dynamic_formula(None, None, None, None, None)
            return
            
        p, t, total, r = vals['P'], vals['T'], vals['Total'], vals['R']
        combo = set(active_fields)
        
        try:
            if combo == {'P', 'R'}:
                t = p * (r / 100)
                total = p + t
            elif combo == {'Total', 'R'}:
                p = total / (1 + r / 100)
                t = total - p
            elif combo == {'P', 'Total'}:
                t = total - p
                r = (t / p) * 100 if p != 0 else 0
            elif combo == {'T', 'R'}:
                p = t / (r / 100) if r != 0 else 0
                total = p + t
            elif combo == {'P', 'T'}:
                total = p + t
                r = (t / p) * 100 if p != 0 else 0
            elif combo == {'Total', 'T'}:
                p = total - t
                r = (t / p) * 100 if p != 0 else 0

            self.is_updating = True 
            
            try:
                decimals = int(self.var_decimals.get())
            except ValueError:
                decimals = 2
                
            fmt = f"{{:,.{decimals}f}}"
            
            if 'P' not in combo or force_format: self.var_P.set(fmt.format(p))
            if 'T' not in combo or force_format: self.var_T.set(fmt.format(t))
            if 'Total' not in combo or force_format: self.var_Total.set(fmt.format(total))
            
            if 'R' not in combo or force_format: self.var_R.set(f"{r:.{decimals}f}")
            
            self.update_dynamic_formula(p, t, total, r, decimals)

        except ZeroDivisionError:
            pass
        finally:
            self.is_updating = False

if __name__ == "__main__":
    app = TaxCalculator()
    app.mainloop()