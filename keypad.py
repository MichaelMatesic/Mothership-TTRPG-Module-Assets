import random

import matplotlib.pyplot as plt
from matplotlib.widgets import Button

# Theme colors
BG_PURPLE = "#4d3f71"
AREA_BLUE = "#1b97dc"
LED_BG = "#ab97dc"
TEXT_WHITE = "white"
SUCCESS_GREEN = "#00ff7f"
ERROR_RED = "#ff4d4d"

# Config
MAX_DIGITS = 10
GRID_CONTROL_CODE = "7137098256"  # Toggle laser grid on/off
LOCKDOWN_CODE = "6451830927"  # Emergency lockdown sequence


class KeypadUI:
    def __init__(self):
        plt.style.use("dark_background")

        # --- Pixel-perfect layout constants ---
        DPI = 100
        MARG_L = 20
        MARG_R = 20
        MARG_T = 20
        MARG_B = 20
        GAP_H = 12
        GAP_V = 12
        BTN = 80  # square button size in px
        LED_H_PX = 90

        # Keypad geometry
        KEYPAD_W_PX = 3 * BTN + 2 * GAP_H
        # Terminal width should be double keypad row width (including gaps)
        TERM_W_PX = 2 * KEYPAD_W_PX
        # Rows from bottom
        row4_y = MARG_B
        row3_y = row4_y + BTN + GAP_V
        row2_y = row3_y + BTN + GAP_V
        row1_y = row2_y + BTN + GAP_V
        led_y = row1_y + BTN + GAP_V

        col1_x = MARG_L
        col2_x = col1_x + BTN + GAP_H
        col3_x = col2_x + BTN + GAP_H

        # Content size (include terminal so figure crops to content)
        content_w = MARG_L + KEYPAD_W_PX + GAP_H + TERM_W_PX + MARG_R
        content_h = MARG_B + (led_y + LED_H_PX) + MARG_T

        # Create figure sized to content in inches
        self.fig = plt.figure(figsize=(content_w / DPI, content_h / DPI), dpi=DPI)
        self.fig.patch.set_facecolor(BG_PURPLE)
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_axis_off()

        # Store geometry on instance for use in other methods
        self._W = content_w
        self._H = content_h
        self.col1_x, self.col2_x, self.col3_x = col1_x, col2_x, col3_x
        self.row1_y, self.row2_y, self.row3_y, self.row4_y = row1_y, row2_y, row3_y, row4_y
        self.btn_px = BTN
        self.led_y = led_y
        self.led_h_px = LED_H_PX
        self.keypad_w_px = KEYPAD_W_PX

        # Display readout panel (LED)
        self.display_ax = self.fig.add_axes(self._nr(col1_x, led_y, KEYPAD_W_PX, LED_H_PX), facecolor=LED_BG)
        self.display_ax.patch.set_facecolor(LED_BG)
        self.display_ax.patch.set_edgecolor(TEXT_WHITE)
        self.display_ax.patch.set_linewidth(3)
        self.display_ax.set_xlim(0, 1)
        self.display_ax.set_ylim(0, 1)
        self.display_ax.set_xticks([])
        self.display_ax.set_yticks([])
        for spine in self.display_ax.spines.values():
            spine.set_visible(True)
            spine.set_edgecolor(TEXT_WHITE)
            spine.set_linewidth(3)
        self.display_text = self.display_ax.text(
            0.5,
            0.5,
            "",
            ha="center",
            va="center",
            fontsize=24,
            fontweight="bold",
            fontfamily="Courier New",
            color=TEXT_WHITE,
            transform=self.display_ax.transAxes,
        )
        self.cursor_visible = True

        # Terminal-style status output on the right (kept, but focus is left-side)
        term_x = col1_x + KEYPAD_W_PX + GAP_H
        term_y = row4_y
        term_h = (led_y + LED_H_PX) - row4_y
        term_w = TERM_W_PX
        self.term_w_px = term_w
        self.term_h_px = term_h
        self.terminal_ax = self.fig.add_axes(self._nr(term_x, term_y, term_w, term_h), facecolor=LED_BG)
        self.terminal_ax.set_xlim(0, 1)
        self.terminal_ax.set_ylim(0, 1)
        self.terminal_ax.set_xticks([])
        self.terminal_ax.set_yticks([])
        for spine in self.terminal_ax.spines.values():
            spine.set_visible(True)
            spine.set_edgecolor(TEXT_WHITE)
            spine.set_linewidth(3)
        # Terminal status (top line) and output log area below
        self.terminal_status = self.terminal_ax.text(0.02, 0.98, "", ha="left", va="top",
            fontsize=12, color=TEXT_WHITE, fontfamily="Courier New",
            transform=self.terminal_ax.transAxes)
        self.terminal_text = self.terminal_ax.text(0.02, 0.94, "", ha="left", va="top",
            fontsize=12, color=TEXT_WHITE, fontfamily="Courier New",
            transform=self.terminal_ax.transAxes, wrap=True)
        self.terminal_lines = []
        self.lockout_secs = 0
        self.lockout_tick_timer = None
        self.validating = False
        self.validation_timer = None
        self.spinner_timer = None
        self.spinner_idx = 0
        self.spinner_line_idx = None
        self.lockout_line_idx = None
        self.lockdown_timer = None
        self.lockdown_secs = 0

        # Buttons
        self.buttons = []
        self.code = ""
        self.locked = False
        self.grid_online = True

        self._build_keypad()
        self._wire()

    def _nr(self, x, y, w, h):
        """Convert pixel rect to normalized figure coordinates."""
        return [x / self._W, y / self._H, w / self._W, h / self._H]

    def _build_keypad(self):
        # Build numeric keypad with pixel-perfect layout (standard numpad: 789, 456, 123, 0)
        positions = {
            "7": (self.col1_x, self.row1_y), "8": (self.col2_x, self.row1_y), "9": (self.col3_x, self.row1_y),
            "4": (self.col1_x, self.row2_y), "5": (self.col2_x, self.row2_y), "6": (self.col3_x, self.row2_y),
            "1": (self.col1_x, self.row3_y), "2": (self.col2_x, self.row3_y), "3": (self.col3_x, self.row3_y),
            "0": (self.col2_x, self.row4_y),
        }
        size = (self.btn_px, self.btn_px)
        for digit, (x, y) in positions.items():
            axb = self.fig.add_axes(self._nr(x, y, size[0], size[1]), facecolor=LED_BG)
            axb.set_xlim(0, 1)
            axb.set_ylim(0, 1)
            axb.set_xticks([])
            axb.set_yticks([])
            for spine in axb.spines.values():
                spine.set_visible(True)
                spine.set_edgecolor(TEXT_WHITE)
                spine.set_linewidth(3)
            btn = Button(axb, digit, color=LED_BG, hovercolor="#bfa7ec")
            btn.label.set_color(TEXT_WHITE)
            btn.label.set_fontfamily("Courier New")
            btn.label.set_fontsize(24)
            btn.label.set_fontweight("bold")
            self.buttons.append((digit, btn))

        # Delete and Submit with symbols, aligned with bottom row
        ax_del = self.fig.add_axes(self._nr(self.col1_x, self.row4_y, self.btn_px, self.btn_px), facecolor=LED_BG)
        ax_del.set_xlim(0, 1)
        ax_del.set_ylim(0, 1)
        ax_del.set_xticks([])
        ax_del.set_yticks([])
        for spine in ax_del.spines.values():
            spine.set_visible(True)
            spine.set_edgecolor(TEXT_WHITE)
            spine.set_linewidth(3)

        ax_sub = self.fig.add_axes(self._nr(self.col3_x, self.row4_y, self.btn_px, self.btn_px), facecolor=LED_BG)
        ax_sub.set_xlim(0, 1)
        ax_sub.set_ylim(0, 1)
        ax_sub.set_xticks([])
        ax_sub.set_yticks([])
        for spine in ax_sub.spines.values():
            spine.set_visible(True)
            spine.set_edgecolor(TEXT_WHITE)
            spine.set_linewidth(3)

        self.btn_delete = Button(ax_del, "←", color=LED_BG, hovercolor="#bfa7ec")
        self.btn_submit = Button(ax_sub, "↵", color=LED_BG, hovercolor="#bfa7ec")
        self.btn_delete.label.set_color(TEXT_WHITE)
        self.btn_delete.label.set_fontsize(22)
        self.btn_delete.label.set_fontweight("bold")
        self.btn_submit.label.set_color(TEXT_WHITE)
        self.btn_submit.label.set_fontsize(22)
        self.btn_submit.label.set_fontweight("bold")

    def _wire(self):
        for digit, btn in self.buttons:
            btn.on_clicked(lambda event, d=digit: self._on_digit(d))
        self.btn_delete.on_clicked(self._on_delete)
        self.btn_submit.on_clicked(self._on_submit)

    def _update_display(self):
        self.display_text.set_text(self.code)
        self.fig.canvas.draw_idle()

    def _toggle_cursor(self):
        self.cursor_visible = not self.cursor_visible

    def _log_to_terminal(self, message):
        """Add a message to the terminal output"""
        # Word wrap long lines to fit terminal width based on pixel width and font size
        # Approx monospace char width at fontsize 12 ~7 px
        max_chars_per_line = max(20, int(self.term_w_px / 7.2))
        wrapped_lines = []
        for line in [message]:
            while len(line) > max_chars_per_line:
                wrapped_lines.append(line[:max_chars_per_line])
                line = line[max_chars_per_line:]
            wrapped_lines.append(line)
        
        self.terminal_lines.extend(wrapped_lines)
        # Keep only the lines that fit terminal height (status occupies top 6%)
        usable_height_px = self.term_h_px * 0.88
        line_height_px = 14  # fontsize 12 with small leading
        max_lines = max(4, int(usable_height_px / line_height_px) - 2)
        if len(self.terminal_lines) > max_lines:
            self.terminal_lines = self.terminal_lines[-max_lines:]
        self.terminal_text.set_text("\n".join(self.terminal_lines))
        self.fig.canvas.draw_idle()

    def _set_spinner_line(self, text):
        """Insert or update the spinner line inside the terminal log."""
        # Word wrap but keep as single logical line; truncate if needed
        max_chars_per_line = max(20, int(self.term_w_px / 7.2))
        line = text[:max_chars_per_line]
        if self.spinner_line_idx is None:
            self.terminal_lines.append(line)
            self.spinner_line_idx = len(self.terminal_lines) - 1
        else:
            self.terminal_lines[self.spinner_line_idx] = line
        # Keep within line limits
        usable_height_px = self.term_h_px * 0.88
        line_height_px = 14
        max_lines = max(4, int(usable_height_px / line_height_px) - 2)
        if len(self.terminal_lines) > max_lines:
            self.terminal_lines = self.terminal_lines[-max_lines:]
            # Adjust spinner index if trimmed
            self.spinner_line_idx = len(self.terminal_lines) - 1
        self.terminal_text.set_text("\n".join(self.terminal_lines))
        self.fig.canvas.draw_idle()

    def _clear_spinner_line(self):
        if self.spinner_line_idx is None:
            return
        if 0 <= self.spinner_line_idx < len(self.terminal_lines):
            self.terminal_lines.pop(self.spinner_line_idx)
        self.spinner_line_idx = None
        self.terminal_text.set_text("\n".join(self.terminal_lines))
        self.fig.canvas.draw_idle()

    def _set_lockout_line(self, text):
        max_chars_per_line = max(20, int(self.term_w_px / 7.2))
        line = text[:max_chars_per_line]
        if self.lockout_line_idx is None:
            self.terminal_lines.append(line)
            self.lockout_line_idx = len(self.terminal_lines) - 1
        else:
            self.terminal_lines[self.lockout_line_idx] = line
        usable_height_px = self.term_h_px * 0.88
        line_height_px = 14
        max_lines = max(4, int(usable_height_px / line_height_px) - 2)
        if len(self.terminal_lines) > max_lines:
            self.terminal_lines = self.terminal_lines[-max_lines:]
            self.lockout_line_idx = len(self.terminal_lines) - 1
        self.terminal_text.set_text("\n".join(self.terminal_lines))
        self.fig.canvas.draw_idle()

    def _clear_lockout_line(self):
        if self.lockout_line_idx is None:
            return
        if 0 <= self.lockout_line_idx < len(self.terminal_lines):
            self.terminal_lines.pop(self.lockout_line_idx)
        self.lockout_line_idx = None
        self.terminal_text.set_text("\n".join(self.terminal_lines))
        self.fig.canvas.draw_idle()

    def _start_lockout(self, duration_secs=600):
        # Cancel existing lockout timer if present
        if self.lockout_tick_timer is not None:
            self.lockout_tick_timer.stop()
            self.lockout_tick_timer = None
        self.locked = True
        self._disable_buttons()
        self.lockout_secs = duration_secs
        self._update_lockout_status()
        # Tick every second
        self.lockout_tick_timer = self.fig.canvas.new_timer(interval=1000)
        def _tick():
            if self.lockout_secs > 0:
                self.lockout_secs -= 1
                self._update_lockout_status()
                if self.lockout_secs == 0:
                    # Unlock and stop
                    self.lockout_tick_timer.stop()
                    self.lockout_tick_timer = None
                    self.locked = False
                    self._enable_buttons()
                    self._clear_lockout_line()
                    self._log_to_terminal("[SYSTEM] Lockout expired")
            self.fig.canvas.draw_idle()
        self.lockout_tick_timer.add_callback(_tick)
        self.lockout_tick_timer.start()

    def _update_lockout_status(self):
        mins = self.lockout_secs // 60
        secs = self.lockout_secs % 60
        self._set_lockout_line(f"[LOCKOUT] {mins:02d}:{secs:02d} remaining")

    def _disable_buttons(self):
        for _, btn in self.buttons:
            btn.eventson = False
        self.btn_delete.eventson = False
        self.btn_submit.eventson = False

    def _enable_buttons(self):
        if self.locked:
            return
        for _, btn in self.buttons:
            btn.eventson = True
        self.btn_delete.eventson = True
        self.btn_submit.eventson = True

    def _on_digit(self, d):
        if self.locked:
            return
        if len(self.code) >= MAX_DIGITS:
            self._log_to_terminal(f"[ERROR] Maximum character limit reached: {len(self.code)}/{MAX_DIGITS}")
            return
        self.code += d
        self._update_display()
        self._log_to_terminal(f"[INPUT] Character entered: {len(self.code)}/{MAX_DIGITS}")

    def _on_delete(self, event):
        if self.locked:
            return
        if self.code:
            self.code = self.code[:-1]
            self._update_display()
            self._log_to_terminal(f"[DELETE] Character removed: {len(self.code)}/{MAX_DIGITS}")
        else:
            self._log_to_terminal(f"[INFO] No characters detected: {len(self.code)}/{MAX_DIGITS}")

    def _on_submit(self, event):
        if self.locked or self.validating:
            return
        if len(self.code) < MAX_DIGITS:
            self._log_to_terminal(f"[ERROR] Insufficient number of characters: {len(self.code)}/{MAX_DIGITS}")
            return
        # Determine action based on code
        if self.code == GRID_CONTROL_CODE:
            self._begin_validation("grid_toggle")
        elif self.code == LOCKDOWN_CODE:
            self._begin_validation("lockdown")
        else:
            self._begin_validation("invalid")

    def _begin_validation(self, action):
        # Stop any existing validation timers
        if self.validation_timer is not None:
            self.validation_timer.stop()
            self.validation_timer = None
        if self.spinner_timer is not None:
            self.spinner_timer.stop()
            self.spinner_timer = None

        self.validating = True
        self._disable_buttons()
        self.validation_action = action

        # Clear any existing spinner line
        self._clear_spinner_line()

        # Spinner sequence
        dots_seq = [".", "..", "..."]
        self.spinner_idx = 0

        def _spin():
            self._set_spinner_line(f"[SYSTEM] Verifying security code {dots_seq[self.spinner_idx]}")
            self.spinner_idx = (self.spinner_idx + 1) % len(dots_seq)
            self.fig.canvas.draw_idle()

        # Start spinner timer (repeat)
        self.spinner_timer = self.fig.canvas.new_timer(interval=500)
        self.spinner_timer.add_callback(_spin)
        self.spinner_timer.start()
        _spin()  # update immediately

        # Random uniform duration 10-20 seconds
        duration_ms = int(random.uniform(10, 20) * 1000)

        def _finish():
            self._finish_validation(self.validation_action)

        self.validation_timer = self.fig.canvas.new_timer(interval=duration_ms)
        self.validation_timer.single_shot = True
        self.validation_timer.add_callback(_finish)
        self.validation_timer.start()

    def _finish_validation(self, action):
        # Stop spinner
        if self.spinner_timer is not None:
            self.spinner_timer.stop()
            self.spinner_timer = None
        # Leave the verifying line in the log and mark it complete
        self._set_spinner_line("[SYSTEM] Verifying security code ... complete")

        self.validating = False

        # Complete validation outcome based on action
        if action == "grid_toggle":
            self.grid_online = not self.grid_online
            state = "offline" if not self.grid_online else "online"
            self._log_to_terminal(f"[SUCCESS] Laser grid now {state.upper()}")
            self.code = ""
            self._update_display()
            self._enable_buttons()
        elif action == "lockdown":
            self._log_to_terminal("[CRITICAL] Emergency lockdown code detected")
            self._log_to_terminal("[SYSTEM] Initiating system lockdown sequence")
            self._begin_lockdown()
        else:  # invalid
            self._log_to_terminal("[CRITICAL] Invalid code detected")
            self._log_to_terminal("[SYSTEM] Security lockout initiated")
            # Start 10-minute lockout with countdown
            self._start_lockout(duration_secs=600)

    def _begin_lockdown(self):
        # Permanent lockdown - no unlock
        self.locked = True
        self._disable_buttons()
        self.lockdown_secs = 10
        self.code = ""
        self._update_display()
        
        # Update countdown line
        self._set_lockout_line(f"[LOCKDOWN] System terminating in {self.lockdown_secs} seconds")
        
        # Tick every second
        self.lockdown_timer = self.fig.canvas.new_timer(interval=1000)
        def _tick():
            if self.lockdown_secs > 0:
                self.lockdown_secs -= 1
                if self.lockdown_secs > 0:
                    self._set_lockout_line(f"[LOCKDOWN] System terminating in {self.lockdown_secs} seconds")
                else:
                    self._set_lockout_line("[LOCKDOWN] System offline")
                    # Black out LED and terminal after a brief moment
                    blackout_timer = self.fig.canvas.new_timer(interval=500)
                    def _blackout():
                        self.display_ax.set_facecolor("black")
                        self.display_text.set_visible(False)
                        self.terminal_ax.set_facecolor("black")
                        self.terminal_text.set_visible(False)
                        self.terminal_status.set_visible(False)
                        # Blackout all buttons and disable hover
                        for _, btn in self.buttons:
                            btn.ax.set_facecolor("black")
                            btn.label.set_visible(False)
                            btn.color = "black"
                            btn.hovercolor = "black"
                        self.btn_delete.ax.set_facecolor("black")
                        self.btn_delete.label.set_visible(False)
                        self.btn_delete.color = "black"
                        self.btn_delete.hovercolor = "black"
                        self.btn_submit.ax.set_facecolor("black")
                        self.btn_submit.label.set_visible(False)
                        self.btn_submit.color = "black"
                        self.btn_submit.hovercolor = "black"
                        self.fig.canvas.draw_idle()
                        self.lockdown_timer.stop()
                    blackout_timer.single_shot = True
                    blackout_timer.add_callback(_blackout)
                    blackout_timer.start()
            self.fig.canvas.draw_idle()
        self.lockdown_timer.add_callback(_tick)
        self.lockdown_timer.start()

    def run(self):
        plt.show()


if __name__ == "__main__":
    KeypadUI().run()
