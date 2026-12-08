"""Main GUI module for the Study Helper desktop application."""

from __future__ import annotations

import os
from tkinter import filedialog
from typing import Any

import customtkinter as ctk
from PIL import Image, ImageOps

import data
import logic

# Unified theme & typography constants
FONT_FAMILY = "Microsoft JhengHei UI"
NO_SUBJECT_PLACEHOLDER = "No subjects"

COLOR_BG = "#F1F5F9"
COLOR_CARD = "#FFFFFF"
COLOR_SUBCARD = "#F8FAFC"
COLOR_BORDER = "#E2E8F0"
COLOR_TEXT = "#0F172A"
COLOR_MUTED = "#64748B"
COLOR_PRIMARY = "#2563EB"
COLOR_PRIMARY_HOVER = "#1D4ED8"
COLOR_SECONDARY = "#475569"
COLOR_SECONDARY_HOVER = "#334155"
COLOR_DANGER = "#DC2626"
COLOR_DANGER_HOVER = "#B91C1C"
COLOR_SUCCESS_TEXT = "#15803D"
COLOR_ERROR_TEXT = "#DC2626"
COLOR_SELECTED_BG = "#DBEAFE"
COLOR_SELECTED_TEXT = "#1E40AF"


class StudyHelperApp(ctk.CTk):
    """Main application window for Study Helper."""

    def __init__(self) -> None:
        super().__init__()

        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        self.title("Study Helper")
        self.geometry("1120x760")
        self.minsize(960, 680)
        self.configure(fg_color=COLOR_BG)

        # Core state
        self.study_data: dict[str, Any] = data.load_data()
        self.remaining_seconds: int = logic.POMODORO_DEFAULT_SECONDS
        self.timer_state: str = "idle"  # idle | running | paused | finished
        self.timer_after_id: str | None = None
        self.active_pomodoro_subject: str | None = None

        self.selected_note_subject: str | None = None
        self.selected_note_title: str | None = None
        self._note_ctk_images: list[ctk.CTkImage] = []

        self._build_layout()
        self.refresh_all_views()

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ------------------------------------------------------------------
    # Fonts & Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _font(size: int, weight: str = "normal") -> ctk.CTkFont:
        return ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight)

    @staticmethod
    def _set_status(label: ctk.CTkLabel, message: str, is_success: bool) -> None:
        color = COLOR_SUCCESS_TEXT if is_success else COLOR_ERROR_TEXT
        label.configure(text=message, text_color=color)

    def _save_and_report(self, status_label: ctk.CTkLabel, ok: bool, msg: str) -> bool:
        if not ok:
            self._set_status(status_label, msg, is_success=False)
            return False
        if not data.save_data(self.study_data):
            self._set_status(status_label, "Could not save data. Check file permissions.", is_success=False)
            return False
        self._set_status(status_label, msg, is_success=True)
        return True

    # ------------------------------------------------------------------
    # Top-level Layout (F1)
    # ------------------------------------------------------------------
    def _build_layout(self) -> None:
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(16, 4))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="Study Helper",
            font=self._font(26, "bold"),
            text_color=COLOR_TEXT,
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            header,
            text="Manage subjects, focus sessions, notes, images, and study progress",
            font=self._font(13),
            text_color=COLOR_MUTED,
            anchor="w",
        ).grid(row=1, column=0, sticky="w")

        self.tabview = ctk.CTkTabview(
            self,
            corner_radius=14,
            fg_color=COLOR_CARD,
            segmented_button_fg_color="#E2E8F0",
            segmented_button_selected_color=COLOR_PRIMARY,
            segmented_button_selected_hover_color=COLOR_PRIMARY_HOVER,
            segmented_button_unselected_color="#E2E8F0",
            segmented_button_unselected_hover_color="#CBD5E1",
            text_color=COLOR_TEXT,
            command=self._on_tab_change,
        )
        self.tabview.grid(row=1, column=0, sticky="nsew", padx=24, pady=(6, 20))
        self.tabview._segmented_button.configure(font=self._font(14, "bold"))

        self.tab_subjects = self.tabview.add("Subjects")
        self.tab_pomodoro = self.tabview.add("Pomodoro")
        self.tab_notes = self.tabview.add("Notes")
        self.tab_stats = self.tabview.add("Statistics")

        self._build_subjects_tab()
        self._build_pomodoro_tab()
        self._build_notes_tab()
        self._build_stats_tab()

    def _on_tab_change(self) -> None:
        current_tab = self.tabview.get()
        if current_tab == "Statistics":
            self.refresh_stats_tab()
        elif current_tab == "Subjects":
            self.refresh_subjects_tab()
        elif current_tab == "Pomodoro":
            self.refresh_pomodoro_subjects()
        elif current_tab == "Notes":
            self.refresh_notes_subjects()

    def refresh_all_views(self) -> None:
        self.refresh_subjects_tab()
        self.refresh_pomodoro_subjects()
        self.refresh_notes_subjects()
        self.refresh_stats_tab()

    # ------------------------------------------------------------------
    # Tab 1: Subjects
    # ------------------------------------------------------------------
    def _build_subjects_tab(self) -> None:
        tab = self.tab_subjects
        tab.grid_rowconfigure(2, weight=1)
        tab.grid_columnconfigure(0, weight=1)

        controls_card = ctk.CTkFrame(
            tab,
            fg_color=COLOR_SUBCARD,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        controls_card.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 8))
        controls_card.grid_columnconfigure(1, weight=1)
        controls_card.grid_columnconfigure(4, weight=1)

        # Add subject row
        ctk.CTkLabel(
            controls_card,
            text="Add Subject",
            font=self._font(14, "bold"),
            text_color=COLOR_TEXT,
        ).grid(row=0, column=0, padx=(16, 10), pady=14, sticky="w")

        self.subject_entry = ctk.CTkEntry(
            controls_card,
            placeholder_text="Enter a subject name (for example: Calculus)",
            height=38,
            corner_radius=8,
            font=self._font(13),
        )
        self.subject_entry.grid(row=0, column=1, padx=(0, 8), pady=14, sticky="ew")
        self.subject_entry.bind("<Return>", lambda _e: self._handle_add_subject())

        ctk.CTkButton(
            controls_card,
            text="Add",
            width=110,
            height=38,
            corner_radius=8,
            font=self._font(13, "bold"),
            fg_color=COLOR_PRIMARY,
            hover_color=COLOR_PRIMARY_HOVER,
            command=self._handle_add_subject,
        ).grid(row=0, column=2, padx=(0, 20), pady=14)

        # Delete subject row
        ctk.CTkLabel(
            controls_card,
            text="Delete Subject",
            font=self._font(14, "bold"),
            text_color=COLOR_TEXT,
        ).grid(row=0, column=3, padx=(8, 10), pady=14, sticky="w")

        self.delete_subject_menu = ctk.CTkOptionMenu(
            controls_card,
            values=[NO_SUBJECT_PLACEHOLDER],
            height=38,
            corner_radius=8,
            font=self._font(13),
            dropdown_font=self._font(13),
            fg_color="#FFFFFF",
            button_color="#CBD5E1",
            button_hover_color="#94A3B8",
            text_color=COLOR_TEXT,
        )
        self.delete_subject_menu.grid(row=0, column=4, padx=(0, 8), pady=14, sticky="ew")

        ctk.CTkButton(
            controls_card,
            text="Delete",
            width=110,
            height=38,
            corner_radius=8,
            font=self._font(13, "bold"),
            fg_color=COLOR_DANGER,
            hover_color=COLOR_DANGER_HOVER,
            command=self._handle_delete_subject,
        ).grid(row=0, column=5, padx=(0, 16), pady=14)

        self.subject_status_label = ctk.CTkLabel(
            tab,
            text="",
            font=self._font(13, "bold"),
            anchor="w",
        )
        self.subject_status_label.grid(row=1, column=0, sticky="ew", padx=20, pady=(2, 6))

        list_container = ctk.CTkFrame(
            tab,
            fg_color=COLOR_SUBCARD,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        list_container.grid(row=2, column=0, sticky="nsew", padx=16, pady=(0, 14))
        list_container.grid_rowconfigure(1, weight=1)
        list_container.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            list_container,
            text="All Subjects",
            font=self._font(15, "bold"),
            text_color=COLOR_TEXT,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 6))

        self.subject_list_frame = ctk.CTkScrollableFrame(
            list_container,
            fg_color="transparent",
            corner_radius=8,
        )
        self.subject_list_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        self.subject_list_frame.grid_columnconfigure(0, weight=1)

    def _handle_add_subject(self) -> None:
        name = self.subject_entry.get()
        ok, msg = logic.add_subject(self.study_data, name)
        if self._save_and_report(self.subject_status_label, ok, msg):
            self.subject_entry.delete(0, "end")
            self.refresh_all_views()

    def _handle_delete_subject(self) -> None:
        selected = self.delete_subject_menu.get()
        if selected == NO_SUBJECT_PLACEHOLDER:
            self._set_status(self.subject_status_label, "There are no subjects to delete.", is_success=False)
            return

        ok, msg = logic.delete_subject(self.study_data, selected)
        if self._save_and_report(self.subject_status_label, ok, msg):
            # If the deleted subject was active in Pomodoro, reset the timer safely
            if self.active_pomodoro_subject == selected:
                self._cancel_timer_callback()
                self.timer_state = "idle"
                self.active_pomodoro_subject = None
                self.remaining_seconds = logic.POMODORO_DEFAULT_SECONDS
                self._update_pomodoro_display()
                self._set_status(
                    self.pomodoro_status_label,
                    f'Subject "{selected}" was deleted and the timer was reset.',
                    is_success=False,
                )

            if self.selected_note_subject == selected:
                self.selected_note_subject = None
                self.selected_note_title = None

            self.refresh_all_views()

    def refresh_subjects_tab(self) -> None:
        names = logic.get_subject_names(self.study_data)
        if names:
            current_del = self.delete_subject_menu.get()
            self.delete_subject_menu.configure(values=names, state="normal")
            if current_del in names:
                self.delete_subject_menu.set(current_del)
            else:
                self.delete_subject_menu.set(names[0])
        else:
            self.delete_subject_menu.configure(values=[NO_SUBJECT_PLACEHOLDER], state="disabled")
            self.delete_subject_menu.set(NO_SUBJECT_PLACEHOLDER)

        for widget in self.subject_list_frame.winfo_children():
            widget.destroy()

        items = logic.get_subject_list_with_counts(self.study_data)
        if not items:
            ctk.CTkLabel(
                self.subject_list_frame,
                text="No subjects yet. Enter a subject name above to begin.",
                font=self._font(14),
                text_color=COLOR_MUTED,
            ).grid(row=0, column=0, pady=40)
            return

        for idx, item in enumerate(items):
            row_card = ctk.CTkFrame(
                self.subject_list_frame,
                fg_color=COLOR_CARD,
                corner_radius=10,
                border_width=1,
                border_color=COLOR_BORDER,
            )
            row_card.grid(row=idx, column=0, sticky="ew", padx=6, pady=5)
            row_card.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(
                row_card,
                text=item["subject"],
                font=self._font(15, "bold"),
                text_color=COLOR_TEXT,
                anchor="w",
            ).grid(row=0, column=0, padx=16, pady=12, sticky="w")

            info_text = f"Notes: {item['note_count']}    |    Total: {item['minutes']} minutes ({item['pomodoros']} pomodoros)"
            ctk.CTkLabel(
                row_card,
                text=info_text,
                font=self._font(13),
                text_color=COLOR_MUTED,
                anchor="e",
            ).grid(row=0, column=1, padx=16, pady=12, sticky="e")

    # ------------------------------------------------------------------
    # Tab 2: Pomodoro
    # ------------------------------------------------------------------
    def _build_pomodoro_tab(self) -> None:
        tab = self.tab_pomodoro
        tab.grid_rowconfigure(0, weight=1)
        tab.grid_columnconfigure(0, weight=1)

        center_card = ctk.CTkFrame(
            tab,
            fg_color=COLOR_SUBCARD,
            corner_radius=16,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        center_card.grid(row=0, column=0, sticky="nsew", padx=60, pady=24)
        center_card.grid_columnconfigure(0, weight=1)
        center_card.grid_rowconfigure(2, weight=1)

        # Subject selector row
        top_row = ctk.CTkFrame(center_card, fg_color="transparent")
        top_row.grid(row=0, column=0, pady=(26, 8))

        ctk.CTkLabel(
            top_row,
            text="Focus subject:",
            font=self._font(15, "bold"),
            text_color=COLOR_TEXT,
        ).pack(side="left", padx=(0, 10))

        self.pomodoro_subject_menu = ctk.CTkOptionMenu(
            top_row,
            values=[NO_SUBJECT_PLACEHOLDER],
            width=240,
            height=38,
            corner_radius=8,
            font=self._font(14),
            dropdown_font=self._font(13),
            fg_color="#FFFFFF",
            button_color="#CBD5E1",
            button_hover_color="#94A3B8",
            text_color=COLOR_TEXT,
        )
        self.pomodoro_subject_menu.pack(side="left")

        self.pomodoro_badge_label = ctk.CTkLabel(
            center_card,
            text="Ready for a 25-minute focus session",
            font=self._font(14, "bold"),
            text_color=COLOR_MUTED,
        )
        self.pomodoro_badge_label.grid(row=1, column=0, pady=(8, 0))

        # Extra-large countdown display
        self.timer_label = ctk.CTkLabel(
            center_card,
            text=logic.format_countdown(self.remaining_seconds),
            font=self._font(88, "bold"),
            text_color=COLOR_TEXT,
        )
        self.timer_label.grid(row=2, column=0, pady=16)

        # Control buttons
        btn_row = ctk.CTkFrame(center_card, fg_color="transparent")
        btn_row.grid(row=3, column=0, pady=(8, 14))

        self.btn_start = ctk.CTkButton(
            btn_row,
            text="Start",
            width=110,
            height=42,
            corner_radius=10,
            font=self._font(15, "bold"),
            fg_color=COLOR_PRIMARY,
            hover_color=COLOR_PRIMARY_HOVER,
            command=self._handle_pomodoro_start,
        )
        self.btn_start.pack(side="left", padx=8)

        self.btn_pause = ctk.CTkButton(
            btn_row,
            text="Pause",
            width=110,
            height=42,
            corner_radius=10,
            font=self._font(15, "bold"),
            fg_color=COLOR_SECONDARY,
            hover_color=COLOR_SECONDARY_HOVER,
            command=self._handle_pomodoro_pause,
        )
        self.btn_pause.pack(side="left", padx=8)

        self.btn_resume = ctk.CTkButton(
            btn_row,
            text="Resume",
            width=110,
            height=42,
            corner_radius=10,
            font=self._font(15, "bold"),
            fg_color=COLOR_PRIMARY,
            hover_color=COLOR_PRIMARY_HOVER,
            command=self._handle_pomodoro_resume,
        )
        self.btn_resume.pack(side="left", padx=8)

        self.btn_reset = ctk.CTkButton(
            btn_row,
            text="Reset",
            width=110,
            height=42,
            corner_radius=10,
            font=self._font(15, "bold"),
            fg_color=COLOR_DANGER,
            hover_color=COLOR_DANGER_HOVER,
            command=self._handle_pomodoro_reset,
        )
        self.btn_reset.pack(side="left", padx=8)

        self.pomodoro_status_label = ctk.CTkLabel(
            center_card,
            text="",
            font=self._font(14, "bold"),
        )
        self.pomodoro_status_label.grid(row=4, column=0, pady=(6, 28))

        self._update_pomodoro_display()

    def refresh_pomodoro_subjects(self) -> None:
        names = logic.get_subject_names(self.study_data)
        if names:
            current = self.pomodoro_subject_menu.get()
            self.pomodoro_subject_menu.configure(values=names)
            if self.active_pomodoro_subject and self.active_pomodoro_subject in names:
                self.pomodoro_subject_menu.set(self.active_pomodoro_subject)
            elif current in names:
                self.pomodoro_subject_menu.set(current)
            else:
                self.pomodoro_subject_menu.set(names[0])
        else:
            self.pomodoro_subject_menu.configure(values=[NO_SUBJECT_PLACEHOLDER])
            self.pomodoro_subject_menu.set(NO_SUBJECT_PLACEHOLDER)

        self._sync_pomodoro_controls()

    def _sync_pomodoro_controls(self) -> None:
        has_subjects = bool(logic.get_subject_names(self.study_data))
        if self.timer_state == "running":
            self.pomodoro_subject_menu.configure(state="disabled")
            self.btn_start.configure(state="disabled")
            self.btn_pause.configure(state="normal")
            self.btn_resume.configure(state="disabled")
            self.btn_reset.configure(state="normal")
        elif self.timer_state == "paused":
            self.pomodoro_subject_menu.configure(state="disabled")
            self.btn_start.configure(state="disabled")
            self.btn_pause.configure(state="disabled")
            self.btn_resume.configure(state="normal")
            self.btn_reset.configure(state="normal")
        else:
            self.pomodoro_subject_menu.configure(state="normal" if has_subjects else "disabled")
            self.btn_start.configure(state="normal")
            self.btn_pause.configure(state="disabled")
            self.btn_resume.configure(state="disabled")
            self.btn_reset.configure(
                state="normal"
                if self.remaining_seconds != logic.POMODORO_DEFAULT_SECONDS or self.timer_state == "finished"
                else "disabled"
            )

    def _update_pomodoro_display(self) -> None:
        self.timer_label.configure(text=logic.format_countdown(self.remaining_seconds))
        if self.timer_state == "running":
            self.pomodoro_badge_label.configure(
                text=f"Focusing on: {self.active_pomodoro_subject}",
                text_color=COLOR_PRIMARY,
            )
        elif self.timer_state == "paused":
            self.pomodoro_badge_label.configure(
                text=f"Paused: {self.active_pomodoro_subject}",
                text_color=COLOR_SECONDARY,
            )
        elif self.timer_state == "finished":
            self.pomodoro_badge_label.configure(
                text="Pomodoro completed!",
                text_color=COLOR_SUCCESS_TEXT,
            )
        else:
            self.pomodoro_badge_label.configure(
                text="Ready for a 25-minute focus session",
                text_color=COLOR_MUTED,
            )
        self._sync_pomodoro_controls()

    def _cancel_timer_callback(self) -> None:
        if self.timer_after_id is not None:
            try:
                self.after_cancel(self.timer_after_id)
            except Exception:
                pass
            self.timer_after_id = None

    def _handle_pomodoro_start(self) -> None:
        names = logic.get_subject_names(self.study_data)
        selected = self.pomodoro_subject_menu.get()
        if not names or selected == NO_SUBJECT_PLACEHOLDER or selected not in names:
            self._set_status(
                self.pomodoro_status_label,
                'No subject is available. Add one in the "Subjects" tab first.',
                is_success=False,
            )
            return

        self._cancel_timer_callback()
        self.active_pomodoro_subject = selected
        self.remaining_seconds = logic.POMODORO_DEFAULT_SECONDS
        self.timer_state = "running"
        self._set_status(self.pomodoro_status_label, f'Started a 25-minute session for "{selected}".', is_success=True)
        self._update_pomodoro_display()
        self.timer_after_id = self.after(1000, self._tick_pomodoro)

    def _handle_pomodoro_pause(self) -> None:
        if self.timer_state != "running":
            return
        self._cancel_timer_callback()
        self.timer_state = "paused"
        self._set_status(self.pomodoro_status_label, "Timer paused.", is_success=True)
        self._update_pomodoro_display()

    def _handle_pomodoro_resume(self) -> None:
        if self.timer_state != "paused":
            return
        if not self.active_pomodoro_subject or self.active_pomodoro_subject not in logic.get_subject_names(self.study_data):
            self._handle_pomodoro_reset()
            self._set_status(self.pomodoro_status_label, "The subject no longer exists. Timer reset.", is_success=False)
            return
        self.timer_state = "running"
        self._set_status(
            self.pomodoro_status_label,
            f'Resumed the session for "{self.active_pomodoro_subject}".',
            is_success=True,
        )
        self._update_pomodoro_display()
        self.timer_after_id = self.after(1000, self._tick_pomodoro)

    def _handle_pomodoro_reset(self) -> None:
        self._cancel_timer_callback()
        self.timer_state = "idle"
        self.active_pomodoro_subject = None
        self.remaining_seconds = logic.POMODORO_DEFAULT_SECONDS
        self._set_status(self.pomodoro_status_label, "Timer reset to 25:00.", is_success=True)
        self._update_pomodoro_display()

    def _tick_pomodoro(self) -> None:
        if self.timer_state != "running":
            self.timer_after_id = None
            return

        if self.remaining_seconds > 1:
            self.remaining_seconds -= 1
            self._update_pomodoro_display()
            self.timer_after_id = self.after(1000, self._tick_pomodoro)
            return

        # Reached 00:00 -> complete pomodoro
        self.remaining_seconds = 0
        self.timer_after_id = None
        subject = self.active_pomodoro_subject or ""
        self.timer_state = "finished"
        self._finish_pomodoro(subject)

    def _finish_pomodoro(self, subject_name: str) -> None:
        ok, msg = logic.complete_pomodoro(self.study_data, subject_name, logic.POMODORO_DEFAULT_MINUTES)
        self._save_and_report(self.pomodoro_status_label, ok, msg)
        self.active_pomodoro_subject = None
        self._update_pomodoro_display()
        self.refresh_subjects_tab()
        self.refresh_stats_tab()

    # ------------------------------------------------------------------
    # Tab 3: Notes
    # ------------------------------------------------------------------
    def _build_notes_tab(self) -> None:
        tab = self.tab_notes
        tab.grid_rowconfigure(0, weight=1)
        tab.grid_columnconfigure(0, weight=1, minsize=290)
        tab.grid_columnconfigure(1, weight=2, minsize=460)

        # Left Panel: Subject + Note Title List + Add/Delete
        left_panel = ctk.CTkFrame(
            tab,
            fg_color=COLOR_SUBCARD,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        left_panel.grid(row=0, column=0, sticky="nsew", padx=(14, 8), pady=14)
        left_panel.grid_rowconfigure(4, weight=1)
        left_panel.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            left_panel,
            text="Select Subject",
            font=self._font(14, "bold"),
            text_color=COLOR_TEXT,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 4))

        self.notes_subject_menu = ctk.CTkOptionMenu(
            left_panel,
            values=[NO_SUBJECT_PLACEHOLDER],
            height=36,
            corner_radius=8,
            font=self._font(13),
            dropdown_font=self._font(13),
            fg_color="#FFFFFF",
            button_color="#CBD5E1",
            button_hover_color="#94A3B8",
            text_color=COLOR_TEXT,
            command=self._on_notes_subject_selected,
        )
        self.notes_subject_menu.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 12))

        add_note_row = ctk.CTkFrame(left_panel, fg_color="transparent")
        add_note_row.grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 8))
        add_note_row.grid_columnconfigure(0, weight=1)

        self.note_title_entry = ctk.CTkEntry(
            add_note_row,
            placeholder_text="New note title",
            height=36,
            corner_radius=8,
            font=self._font(13),
        )
        self.note_title_entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.note_title_entry.bind("<Return>", lambda _e: self._handle_add_note())

        ctk.CTkButton(
            add_note_row,
            text="Add",
            width=68,
            height=36,
            corner_radius=8,
            font=self._font(13, "bold"),
            fg_color=COLOR_PRIMARY,
            hover_color=COLOR_PRIMARY_HOVER,
            command=self._handle_add_note,
        ).grid(row=0, column=1)

        ctk.CTkLabel(
            left_panel,
            text="Note List",
            font=self._font(13, "bold"),
            text_color=COLOR_MUTED,
            anchor="w",
        ).grid(row=3, column=0, sticky="ew", padx=14, pady=(4, 4))

        self.notes_list_frame = ctk.CTkScrollableFrame(
            left_panel,
            fg_color=COLOR_CARD,
            corner_radius=8,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        self.notes_list_frame.grid(row=4, column=0, sticky="nsew", padx=14, pady=(0, 10))
        self.notes_list_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkButton(
            left_panel,
            text="Delete Selected Note",
            height=36,
            corner_radius=8,
            font=self._font(13, "bold"),
            fg_color=COLOR_DANGER,
            hover_color=COLOR_DANGER_HOVER,
            command=self._handle_delete_note,
        ).grid(row=5, column=0, sticky="ew", padx=14, pady=(0, 14))

        # Right Panel: Editor + Save + Insert Image + Image Gallery
        right_panel = ctk.CTkFrame(
            tab,
            fg_color=COLOR_SUBCARD,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        right_panel.grid(row=0, column=1, sticky="nsew", padx=(8, 14), pady=14)
        right_panel.grid_rowconfigure(2, weight=3)
        right_panel.grid_rowconfigure(4, weight=2)
        right_panel.grid_columnconfigure(0, weight=1)

        editor_header = ctk.CTkFrame(right_panel, fg_color="transparent")
        editor_header.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 4))
        editor_header.grid_columnconfigure(0, weight=1)

        self.note_editor_title = ctk.CTkLabel(
            editor_header,
            text="No note selected",
            font=self._font(18, "bold"),
            text_color=COLOR_TEXT,
            anchor="w",
        )
        self.note_editor_title.grid(row=0, column=0, sticky="w")

        self.btn_insert_image = ctk.CTkButton(
            editor_header,
            text="Insert Image",
            width=100,
            height=36,
            corner_radius=8,
            font=self._font(13, "bold"),
            fg_color=COLOR_SECONDARY,
            hover_color=COLOR_SECONDARY_HOVER,
            command=self._handle_insert_image,
        )
        self.btn_insert_image.grid(row=0, column=1, padx=(8, 8))

        self.btn_save_note = ctk.CTkButton(
            editor_header,
            text="Save Note",
            width=100,
            height=36,
            corner_radius=8,
            font=self._font(13, "bold"),
            fg_color=COLOR_PRIMARY,
            hover_color=COLOR_PRIMARY_HOVER,
            command=self._handle_save_note,
        )
        self.btn_save_note.grid(row=0, column=2)

        self.notes_status_label = ctk.CTkLabel(
            right_panel,
            text="",
            font=self._font(13, "bold"),
            anchor="w",
        )
        self.notes_status_label.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 6))

        self.note_content_box = ctk.CTkTextbox(
            right_panel,
            corner_radius=8,
            border_width=1,
            border_color=COLOR_BORDER,
            font=self._font(14),
            fg_color=COLOR_CARD,
            text_color=COLOR_TEXT,
            wrap="word",
        )
        self.note_content_box.grid(row=2, column=0, sticky="nsew", padx=16, pady=(0, 10))

        ctk.CTkLabel(
            right_panel,
            text="Note Images",
            font=self._font(13, "bold"),
            text_color=COLOR_MUTED,
            anchor="w",
        ).grid(row=3, column=0, sticky="ew", padx=16, pady=(0, 4))

        self.note_images_frame = ctk.CTkScrollableFrame(
            right_panel,
            fg_color=COLOR_CARD,
            corner_radius=8,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        self.note_images_frame.grid(row=4, column=0, sticky="nsew", padx=16, pady=(0, 14))
        self.note_images_frame.grid_columnconfigure(0, weight=1)

    def refresh_notes_subjects(self) -> None:
        names = logic.get_subject_names(self.study_data)
        if names:
            self.notes_subject_menu.configure(values=names, state="normal")
            if self.selected_note_subject not in names:
                self.selected_note_subject = names[0]
                self.selected_note_title = None
            self.notes_subject_menu.set(self.selected_note_subject)
        else:
            self.selected_note_subject = None
            self.selected_note_title = None
            self.notes_subject_menu.configure(values=[NO_SUBJECT_PLACEHOLDER], state="disabled")
            self.notes_subject_menu.set(NO_SUBJECT_PLACEHOLDER)

        self._refresh_notes_list()
        self._load_selected_note_editor()

    def _on_notes_subject_selected(self, chosen: str) -> None:
        if chosen == NO_SUBJECT_PLACEHOLDER:
            self.selected_note_subject = None
        else:
            self.selected_note_subject = chosen
        self.selected_note_title = None
        self.notes_status_label.configure(text="")
        self._refresh_notes_list()
        self._load_selected_note_editor()

    def _refresh_notes_list(self) -> None:
        for widget in self.notes_list_frame.winfo_children():
            widget.destroy()

        if not self.selected_note_subject:
            ctk.CTkLabel(
                self.notes_list_frame,
                text='Please add a subject in the "Subjects" tab first.',
                font=self._font(13),
                text_color=COLOR_MUTED,
            ).grid(row=0, column=0, pady=24, padx=8)
            return

        notes = logic.get_notes_for_subject(self.study_data, self.selected_note_subject)
        if not notes:
            self.selected_note_title = None
            ctk.CTkLabel(
                self.notes_list_frame,
                text="This subject has no notes.",
                font=self._font(13),
                text_color=COLOR_MUTED,
            ).grid(row=0, column=0, pady=24, padx=8)
            return

        titles = [n["title"] for n in notes]
        if self.selected_note_title not in titles:
            self.selected_note_title = titles[0]

        for idx, note in enumerate(notes):
            title = note["title"]
            is_selected = title == self.selected_note_title
            btn = ctk.CTkButton(
                self.notes_list_frame,
                text=title,
                anchor="w",
                height=36,
                corner_radius=8,
                font=self._font(13, "bold" if is_selected else "normal"),
                fg_color=COLOR_SELECTED_BG if is_selected else "transparent",
                hover_color="#E2E8F0" if not is_selected else COLOR_SELECTED_BG,
                text_color=COLOR_SELECTED_TEXT if is_selected else COLOR_TEXT,
                command=lambda t=title: self._select_note(t),
            )
            btn.grid(row=idx, column=0, sticky="ew", padx=4, pady=3)

    def _select_note(self, title: str) -> None:
        self.selected_note_title = title
        self.notes_status_label.configure(text="")
        self._refresh_notes_list()
        self._load_selected_note_editor()

    def _load_selected_note_editor(self) -> None:
        note = None
        if self.selected_note_subject and self.selected_note_title:
            note = logic.get_note(self.study_data, self.selected_note_subject, self.selected_note_title)

        self.note_content_box.configure(state="normal")
        self.note_content_box.delete("1.0", "end")

        if note is None:
            self.note_editor_title.configure(text="No note selected")
            self.note_content_box.configure(state="disabled")
            self._render_note_images([])
            return

        self.note_editor_title.configure(text=note["title"])
        self.note_content_box.insert("1.0", note.get("content", ""))
        self._render_note_images(note.get("images", []))

    def _render_note_images(self, image_paths: list[str]) -> None:
        for widget in self.note_images_frame.winfo_children():
            widget.destroy()
        self._note_ctk_images.clear()

        if not image_paths:
            ctk.CTkLabel(
                self.note_images_frame,
                text='No images added. Use "Insert Image" to choose a PNG or JPG.',
                font=self._font(12),
                text_color=COLOR_MUTED,
            ).grid(row=0, column=0, pady=18, padx=8)
            return

        for idx, rel_path in enumerate(image_paths):
            abs_path = data.resolve_image_path(rel_path)
            item_frame = ctk.CTkFrame(
                self.note_images_frame,
                fg_color=COLOR_SUBCARD,
                corner_radius=8,
                border_width=1,
                border_color=COLOR_BORDER,
            )
            item_frame.grid(row=idx, column=0, sticky="ew", padx=6, pady=6)
            item_frame.grid_columnconfigure(0, weight=1)

            try:
                with Image.open(abs_path) as img:
                    oriented = ImageOps.exif_transpose(img)
                    orig_w, orig_h = oriented.size
                    max_w, max_h = 460, 260
                    scale = min(max_w / max(orig_w, 1), max_h / max(orig_h, 1), 1.0)
                    disp_size = (max(1, int(orig_w * scale)), max(1, int(orig_h * scale)))
                    copy_img = oriented.copy()

                ctk_img = ctk.CTkImage(light_image=copy_img, dark_image=copy_img, size=disp_size)
                self._note_ctk_images.append(ctk_img)

                ctk.CTkLabel(
                    item_frame,
                    text="",
                    image=ctk_img,
                ).grid(row=0, column=0, padx=10, pady=(10, 4))

                ctk.CTkLabel(
                    item_frame,
                    text=os.path.basename(rel_path),
                    font=self._font(11),
                    text_color=COLOR_MUTED,
                ).grid(row=1, column=0, padx=10, pady=(0, 8))
            except Exception:
                ctk.CTkLabel(
                    item_frame,
                    text=f"Could not load image: {rel_path}",
                    font=self._font(12),
                    text_color=COLOR_ERROR_TEXT,
                ).grid(row=0, column=0, padx=10, pady=12)

    def _handle_add_note(self) -> None:
        if not self.selected_note_subject:
            self._set_status(self.notes_status_label, "Please add and select a subject.", is_success=False)
            return

        title = self.note_title_entry.get()
        ok, msg = logic.add_note(self.study_data, self.selected_note_subject, title)
        if self._save_and_report(self.notes_status_label, ok, msg):
            self.selected_note_title = title.strip()
            self.note_title_entry.delete(0, "end")
            self._refresh_notes_list()
            self._load_selected_note_editor()
            self.refresh_subjects_tab()
            self.refresh_stats_tab()

    def _handle_delete_note(self) -> None:
        if not self.selected_note_subject:
            self._set_status(self.notes_status_label, "Please select a subject.", is_success=False)
            return
        if not self.selected_note_title:
            self._set_status(self.notes_status_label, "Please select a note to delete.", is_success=False)
            return

        ok, msg = logic.delete_note(self.study_data, self.selected_note_subject, self.selected_note_title)
        if self._save_and_report(self.notes_status_label, ok, msg):
            self.selected_note_title = None
            self._refresh_notes_list()
            self._load_selected_note_editor()
            self.refresh_subjects_tab()
            self.refresh_stats_tab()

    def _handle_save_note(self) -> None:
        if not self.selected_note_subject or not self.selected_note_title:
            self._set_status(self.notes_status_label, "Please select a note to save.", is_success=False)
            return

        content = self.note_content_box.get("1.0", "end-1c")
        ok, msg = logic.update_note(
            self.study_data,
            self.selected_note_subject,
            self.selected_note_title,
            content,
        )
        self._save_and_report(self.notes_status_label, ok, msg)

    def _handle_insert_image(self) -> None:
        if not self.selected_note_subject or not self.selected_note_title:
            self._set_status(self.notes_status_label, "Please select a note before inserting an image.", is_success=False)
            return

        file_path = filedialog.askopenfilename(
            title="Choose a note image",
            filetypes=[("Image files", "*.png *.jpg *.jpeg"), ("PNG images", "*.png"), ("JPG images", "*.jpg *.jpeg")],
        )
        if not file_path:
            return

        # Preserve any unsaved text edits in the editor before refreshing
        current_content = self.note_content_box.get("1.0", "end-1c")
        logic.update_note(
            self.study_data,
            self.selected_note_subject,
            self.selected_note_title,
            current_content,
        )

        try:
            rel_path = data.save_image(file_path)
        except (ValueError, OSError) as exc:
            self._set_status(self.notes_status_label, f"Could not insert image: {exc}", is_success=False)
            return

        ok, msg = logic.add_note_image(
            self.study_data,
            self.selected_note_subject,
            self.selected_note_title,
            rel_path,
        )
        if self._save_and_report(self.notes_status_label, ok, msg):
            note = logic.get_note(self.study_data, self.selected_note_subject, self.selected_note_title)
            self._render_note_images(note.get("images", []) if note else [])

    # ------------------------------------------------------------------
    # Tab 4: Statistics
    # ------------------------------------------------------------------
    def _build_stats_tab(self) -> None:
        tab = self.tab_stats
        tab.grid_rowconfigure(1, weight=1)
        tab.grid_columnconfigure(0, weight=1)

        summary_row = ctk.CTkFrame(tab, fg_color="transparent")
        summary_row.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 10))
        summary_row.grid_columnconfigure((0, 1, 2), weight=1)

        self.stat_total_time_val = self._create_stat_card(summary_row, 0, "Total Study Time", "0 minutes")
        self.stat_total_pomo_val = self._create_stat_card(summary_row, 1, "Completed Pomodoros", "0")
        self.stat_total_subj_val = self._create_stat_card(summary_row, 2, "Subjects", "0")

        ranking_card = ctk.CTkFrame(
            tab,
            fg_color=COLOR_SUBCARD,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        ranking_card.grid(row=1, column=0, sticky="nsew", padx=16, pady=(0, 14))
        ranking_card.grid_rowconfigure(1, weight=1)
        ranking_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            ranking_card,
            text="Subject Study-Time Ranking",
            font=self._font(16, "bold"),
            text_color=COLOR_TEXT,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 8))

        self.ranking_list_frame = ctk.CTkScrollableFrame(
            ranking_card,
            fg_color="transparent",
            corner_radius=8,
        )
        self.ranking_list_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        self.ranking_list_frame.grid_columnconfigure(0, weight=1)

    def _create_stat_card(
        self,
        parent: ctk.CTkFrame,
        col: int,
        title: str,
        initial_val: str,
    ) -> ctk.CTkLabel:
        card = ctk.CTkFrame(
            parent,
            fg_color=COLOR_SUBCARD,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        card.grid(row=0, column=col, sticky="ew", padx=6)
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card,
            text=title,
            font=self._font(13, "bold"),
            text_color=COLOR_MUTED,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 2))

        val_label = ctk.CTkLabel(
            card,
            text=initial_val,
            font=self._font(24, "bold"),
            text_color=COLOR_TEXT,
            anchor="w",
        )
        val_label.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 14))
        return val_label

    def refresh_stats_tab(self) -> None:
        total_mins = logic.get_total_minutes(self.study_data)
        total_pomos = logic.get_total_pomodoros(self.study_data)
        ranking = logic.get_ranking(self.study_data)

        hours, rem_mins = divmod(total_mins, 60)
        if hours > 0:
            time_text = f"{total_mins} minutes ({hours} hr {rem_mins} min)"
        else:
            time_text = f"{total_mins} minutes"

        self.stat_total_time_val.configure(text=time_text)
        self.stat_total_pomo_val.configure(text=f"{total_pomos}")
        self.stat_total_subj_val.configure(text=f"{len(ranking)}")

        for widget in self.ranking_list_frame.winfo_children():
            widget.destroy()

        if not ranking:
            ctk.CTkLabel(
                self.ranking_list_frame,
                text="No study statistics yet. Add a subject and start a Pomodoro.",
                font=self._font(14),
                text_color=COLOR_MUTED,
            ).grid(row=0, column=0, pady=40)
            return

        for idx, item in enumerate(ranking, start=1):
            row_card = ctk.CTkFrame(
                self.ranking_list_frame,
                fg_color=COLOR_CARD,
                corner_radius=10,
                border_width=1,
                border_color=COLOR_BORDER,
            )
            row_card.grid(row=idx - 1, column=0, sticky="ew", padx=6, pady=5)
            row_card.grid_columnconfigure(1, weight=1)

            rank_color = COLOR_PRIMARY if idx == 1 and item["minutes"] > 0 else COLOR_MUTED
            ctk.CTkLabel(
                row_card,
                text=f"#{idx}",
                width=44,
                font=self._font(16, "bold"),
                text_color=rank_color,
            ).grid(row=0, column=0, padx=(14, 6), pady=12)

            ctk.CTkLabel(
                row_card,
                text=item["subject"],
                font=self._font(15, "bold"),
                text_color=COLOR_TEXT,
                anchor="w",
            ).grid(row=0, column=1, padx=6, pady=12, sticky="w")

            metrics = (
                f"Study time: {item['minutes']} minutes    |    "
                f"Pomodoros: {item['pomodoros']}    |    "
                f"Notes: {item['note_count']}"
            )
            ctk.CTkLabel(
                row_card,
                text=metrics,
                font=self._font(13),
                text_color=COLOR_MUTED,
                anchor="e",
            ).grid(row=0, column=2, padx=16, pady=12, sticky="e")

    # ------------------------------------------------------------------
    # Window Cleanup
    # ------------------------------------------------------------------
    def _on_close(self) -> None:
        self._cancel_timer_callback()
        data.save_data(self.study_data)
        self.destroy()


def main() -> None:
    """Launch the Study Helper desktop application."""
    app = StudyHelperApp()
    app.mainloop()


if __name__ == "__main__":
    main()
