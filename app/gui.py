# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Abdul Rauf
import os
import shutil
import sys
import queue
import threading
import subprocess
import re
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk
from PIL import Image
from marker_engine import marker_setup_error
from branding import APP_NAME, APP_VERSION, PUBLISHER, COPYRIGHT, TAGLINE, ASSETS


from app_paths import (
    APP_HOME, CODE_DIR, DATA_DIR, INPUT_DIR, MAIN_PYTHON,
    PACKAGED, ensure_data_dirs, runtime_environment
)

# Writable project data, separate from immutable installation files.
BASE_DIR = DATA_DIR

OUTPUT_DIRS = {
    "PyMuPDF": BASE_DIR / "output_pymupdf",
    "Marker": BASE_DIR / "output_marker"
}

ensure_data_dirs()


# Application appearance
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


# Calm, neutral light-mode palette. Only the light entries of the existing
# CustomTkinter theme are changed; the original dark entries are retained.
LIGHT_PALETTE = {
    "window": "#F8F9F7",
    "page": "#FAFBF9",
    "sidebar": "#EFF1EF",
    "surface": "#FFFFFF",
    "raised": "#F2F5F2",
    "border": "#DFE4DF",
    "text": "#252C28",
    "muted": "#5B665F",
    "control": "#E7EBE7",
    "hover": "#DCE3DD",
    "accent": "#2C6B57",
    "accent_hover": "#245645",
    "selected": "#DDECE3",
    "selected_text": "#23513E",
    "success": "#22734D",
    "error": "#B42335",
    "info": "#31668C",
}

# Keep the blue theme's dark defaults while changing the light colors.
def apply_light_palette(theme):
    p = LIGHT_PALETTE
    changes = {
        "CTk": {"fg_color": p["window"]},
        "CTkToplevel": {"fg_color": p["window"]},
        "CTkFrame": {
            "fg_color": p["surface"], "top_fg_color": p["raised"],
            "border_color": p["border"]
        },
        "CTkLabel": {"text_color": p["text"]},
        "CTkButton": {
            "fg_color": p["control"], "hover_color": p["hover"],
            "border_color": p["border"], "text_color": p["text"],
            "text_color_disabled": "#77817A"
        },
        "CTkOptionMenu": {
            "fg_color": p["control"], "button_color": "#DCE3DD",
            "button_hover_color": "#CCD7CE", "text_color": p["text"],
            "text_color_disabled": "#77817A"
        },
        "DropdownMenu": {
            "fg_color": p["surface"], "hover_color": p["raised"],
            "text_color": p["text"]
        },
        "CTkTextbox": {
            "fg_color": "#FCFDFC", "border_color": p["border"],
            "text_color": p["text"], "scrollbar_button_color": "#AEB9B0",
            "scrollbar_button_hover_color": "#89998D"
        },
        "CTkProgressBar": {
            "fg_color": "#E5EAE5", "progress_color": p["accent"],
            "border_color": p["border"]
        },
        "CTkScrollbar": {
            "button_color": "#AEB9B0", "button_hover_color": "#89998D"
        },
    }
    for component, properties in changes.items():
        target = theme.get(component, {})
        for key, color in properties.items():
            original = target.get(key)
            if isinstance(original, (list, tuple)) and len(original) == 2:
                target[key] = [color, original[1]]


# The standard CTk theme stores each adaptive color as [light, dark].
_theme_manager = getattr(ctk, "ThemeManager", None)
_theme = getattr(_theme_manager, "theme", {})
apply_light_palette(_theme)


def light_color(component, key, light, fallback_dark):
    """Use a custom light color and the original theme's dark color."""
    original = _theme.get(component, {}).get(key)
    dark = original[1] if isinstance(original, (list, tuple)) and len(original) == 2 else fallback_dark
    return (light, dark)



class RunMetrics:
    """Read the existing main.py console output without changing the backend."""

    def __init__(self, output_mode="research", expected=0):
        self.output_mode = output_mode
        self.expected = expected
        self.records = []
        self.failed = 0
        self.success_total = None
        self.failure_total = None
        self.engine = ""
        self.pending = {"warnings": []}

    @staticmethod
    def number(value):
        return int(value.replace(",", ""))

    def feed(self, line):
        """Return True when the dashboard should be refreshed."""
        line = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", line).strip()
        if line.startswith("Processing with engine:"):
            self.engine = line.split(":", 1)[1].strip().lower()
            self.pending = {"warnings": []}
        elif line.startswith("WARNING:"):
            self.pending["warnings"].append(line.split(":", 1)[1].strip())
        elif line.startswith("Research tokens:"):
            value = re.fullmatch(r"Research tokens:\s*([\d,]+)", line)
            if value:
                self.pending["research"] = self.number(value.group(1))
        elif line.startswith("Converted:"):
            self.pending["name"] = line.split(":", 1)[1].strip()
            self.pending["engine"] = self.engine
        elif line.startswith("Engine:"):
            self.pending["engine"] = line.split(":", 1)[1].strip().lower()
        elif line.startswith("Failed:"):
            self.failed += 1
            self.pending = {"warnings": []}
            return True
        else:
            for label, key in (
                ("Raw tokens", "raw"),
                ("Cleaned tokens", "cleaned"),
                ("PDF pages", "pages"),
            ):
                match = re.fullmatch(label + r":\s*([\d,]+)", line)
                if match:
                    self.pending[key] = self.number(match.group(1))
                    return False
            match = re.fullmatch(r"Time:\s*([\d.]+)\s*seconds", line)
            if match and "name" in self.pending:
                self.pending["seconds"] = float(match.group(1))
                self.records.append(self.pending)
                self.pending = {"warnings": []}
                return True
            match = re.fullmatch(r"Successful conversions:\s*([\d,]+)", line)
            if match:
                self.success_total = self.number(match.group(1))
                return True
            match = re.fullmatch(r"Failed conversions:\s*([\d,]+)", line)
            if match:
                self.failure_total = self.number(match.group(1))
                return True
        return False

    @property
    def success_count(self):
        return len(self.records) if self.success_total is None else self.success_total

    @property
    def failure_count(self):
        return self.failed if self.failure_total is None else self.failure_total

    @property
    def target_key(self):
        return "cleaned" if self.output_mode == "full" else "research"

    @staticmethod
    def total(records, key):
        if not records or any(key not in r for r in records):
            return None
        return sum(r[key] for r in records)

    def totals(self, records=None):
        records = self.records if records is None else records
        raw = self.total(records, "raw")
        cleaned = self.total(records, "cleaned")
        research = self.total(records, "research")
        target = self.total(records, self.target_key)
        saved = None if raw is None or target is None else raw - target
        percent = None if saved is None or not raw else 100 * saved / raw
        return {
            "raw": raw,
            "cleaned": cleaned,
            "research": research,
            "target": target,
            "saved": saved,
            "percent": percent,
            "seconds": self.total(records, "seconds"),
            "pages": self.total(records, "pages"),
            "warnings": sum(len(r["warnings"]) for r in records),
        }


def chart_series(metrics):
    """Return chart data for successful conversions only; None means unavailable."""
    labels = {"pymupdf": "PyMuPDF", "marker": "Marker"}
    grouped = {}
    for record in metrics.records:
        grouped.setdefault(record.get("engine", ""), []).append(record)
    tokens, timing, reductions, warnings = [], [], [], []
    for engine, records in grouped.items():
        name = labels.get(engine, engine or "Unknown")
        data = metrics.totals(records)
        for key, title, color in [
            ("raw", "raw", "#64748b"),
            ("cleaned", "cleaned", "#3b82f6"),
            ("research", "research", "#169b73"),
        ]:
            tokens.append((f"{name} · {title}", data[key], color))
        color = "#3b82f6" if engine == "pymupdf" else "#8b5cf6"
        timing.append((name, data["seconds"], color))
        reductions.append((name, data["percent"],
                           "#dc5961" if data["percent"] is not None and data["percent"] < 0
                           else "#169b73"))
        warnings.append((name, data["warnings"], "#d97706" if data["warnings"] else "#169b73"))
    return tokens, timing, reductions, warnings


class PDFConverterApp(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.is_converting = False
        self.log_queue = queue.Queue()
        self.run_metrics = RunMetrics()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        # Window configuration
        self.title(APP_NAME)
        self.apply_brand_icon(self)
        self.geometry("1000x750")
        self.minsize(800, 600)

        # Header frame
        self.header_frame = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )
        # Original product mark with a transparent background.
        logo = Image.open(ASSETS / "scholarmd_logo.png").convert("RGBA")
        self.brand_image = ctk.CTkImage(light_image=logo, dark_image=logo, size=(48, 48))
        self.brand_label = ctk.CTkLabel(self.header_frame, image=self.brand_image, text="")
        self.brand_label.grid(row=0, column=0, rowspan=2, padx=(0, 12), sticky="w")
        # Application title
        self.title_label = ctk.CTkLabel(
            self.header_frame,
            text=APP_NAME,
            font=ctk.CTkFont(size=28, weight="bold")
        )
        self.header_frame.grid_columnconfigure(1, weight=1)

        self.title_label.grid(
            row=0,
            column=1,
            sticky="w"
        )

        self.subtitle_label = ctk.CTkLabel(
            self.header_frame,
            text=f"{TAGLINE} | {APP_VERSION}",
            text_color=(LIGHT_PALETTE["muted"], "gray"),
            font=ctk.CTkFont(size=14)
        )
        self.subtitle_label.grid(
            row=1,
            column=1,
            sticky="w"
        )

        # Appearance menu
        self.appearance_menu = ctk.CTkOptionMenu(
            self.header_frame,
            values=["Dark", "Light", "System"],
            command=self.change_appearance,
            width=120
        )
        self.appearance_menu.set("Dark")
        self.appearance_menu.grid(
            row=0,
            column=2,
            rowspan=2,
            sticky="e",
            padx=(15, 0)
        )
        self.header_frame.pack(
            fill="x",
            padx=25,
            pady=(12, 12)
        )

        # Status bar
        self.status_label = ctk.CTkLabel(
            self,
            text="Application ready",
            text_color=(LIGHT_PALETTE["success"], "#22c55e"),
            font=ctk.CTkFont(size=13)
        )
        self.status_label.pack(
            side="bottom",
            anchor="w",
            padx=25,
            pady=(0, 10)
        )

        # Persistent navigation and separate scrollable workspaces.
        self.workspace = ctk.CTkFrame(self, fg_color="transparent")
        self.workspace.pack(fill="both", expand=True, padx=18, pady=(0, 10))

        self.sidebar = ctk.CTkFrame(
            self.workspace, width=153, corner_radius=10,
            fg_color=light_color("CTkFrame", "fg_color", LIGHT_PALETTE["sidebar"], "#2b2b2b")
        )
        self.sidebar.pack(side="left", fill="y", padx=(0, 10))
        self.sidebar.pack_propagate(False)

        ctk.CTkLabel(
            self.sidebar, text="Workspace",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=(LIGHT_PALETTE["muted"], "gray70")
        ).pack(anchor="w", padx=14, pady=(16, 10))

        self.page_host = ctk.CTkFrame(self.workspace, fg_color="transparent")
        self.page_host.pack(side="left", fill="both", expand=True)

        self.page_holders = {}
        self.pages = {}
        self.nav_buttons = {}
        self.current_page = None
        for name in ("Converter", "Dashboard", "Output Files"):
            button = ctk.CTkButton(
                self.sidebar, text=name, height=42, width=125,
                anchor="w", corner_radius=7,
                font=ctk.CTkFont(size=14, weight="bold"),
                fg_color="transparent", text_color=(LIGHT_PALETTE["text"], "gray90"),
                hover_color=(LIGHT_PALETTE["hover"], "gray27"),
                command=lambda page=name: self.show_page(page)
            )
            button.pack(fill="x", padx=9, pady=3)
            self.nav_buttons[name] = button

            holder = ctk.CTkFrame(self.page_host, fg_color="transparent")
            self.page_holders[name] = holder
            page = ctk.CTkScrollableFrame(
                holder, corner_radius=10, orientation="vertical",
                fg_color=light_color("CTkFrame", "fg_color", LIGHT_PALETTE["page"], "#2b2b2b"),
                scrollbar_fg_color=("#EEF1EE", "gray20"),
                scrollbar_button_color=("#ADB9AF", "gray50"),
                scrollbar_button_hover_color=("#84988A", "gray65")
            )
            page.pack(fill="both", expand=True)
            self.pages[name] = page

        self.sidebar_input_button = ctk.CTkButton(
            self.sidebar, text="Input Folder", height=35, width=125,
            command=self.open_input_folder,
            fg_color=(LIGHT_PALETTE["control"], "gray25"),
            text_color=(LIGHT_PALETTE["text"], "gray90"),
            hover_color=(LIGHT_PALETTE["hover"], "gray35")
        )
        self.sidebar_input_button.pack(side="bottom", fill="x", padx=9, pady=(4, 14))

        self.about_button = ctk.CTkButton(
            self.sidebar, text="About", height=32, width=125,
            fg_color="transparent",
            text_color=(LIGHT_PALETTE["muted"], "gray75"),
            hover_color=(LIGHT_PALETTE["hover"], "gray27"),
            command=self.show_about
        )
        self.about_button.pack(side="bottom", fill="x", padx=9, pady=(4, 2))

        self.main_frame = self.pages["Converter"]

        # Input section heading
        self.input_label = ctk.CTkLabel(
            self.main_frame,
            text="Input PDF Files",
            font=ctk.CTkFont(size=20, weight="bold")
        )
        self.input_label.pack(
            anchor="w",
            padx=20,
            pady=(20, 5)
        )

        # File counter
        self.file_count_label = ctk.CTkLabel(
            self.main_frame,
            text="0 PDF files",
            text_color=(LIGHT_PALETTE["muted"], "gray")
        )
        self.file_count_label.pack(
            anchor="w",
            padx=20
        )

        # Button frame
        self.button_frame = ctk.CTkFrame(
            self.main_frame,
            fg_color="transparent"
        )
        self.button_frame.pack(
            fill="x",
            padx=20,
            pady=15
        )

        # Add PDF button
        self.add_button = ctk.CTkButton(
            self.button_frame,
            text="+ Add PDF Files",
            width=115,
            command=self.add_pdf_files,
            height=38
        )
        self.add_button.pack(side="left", padx=(0, 10))

        # Open folder button
        self.folder_button = ctk.CTkButton(
            self.button_frame,
            text="Open Input Folder",
            width=115,
            command=self.open_input_folder,
            height=38
        )
        self.folder_button.pack(side="left", padx=5)

        # Refresh button
        self.refresh_button = ctk.CTkButton(
            self.button_frame,
            text="Refresh List",
            width=115,
            command=self.refresh_file_list,
            height=38
        )
        self.refresh_button.pack(side="left", padx=5)

        # Content-based PDF file list
        self.file_list_frame = ctk.CTkFrame(
            self.main_frame,
            corner_radius=8
        )
        self.file_list_frame.pack(
            fill="x",
            padx=20,
            pady=(0, 12)
        )

        # Conversion settings frame
        self.settings_frame = ctk.CTkFrame(
            self.main_frame,
            corner_radius=10
        )
        self.settings_frame.pack(
            fill="x",
            padx=20,
            pady=(0, 20)
        )

        self.settings_frame.grid_columnconfigure(0, weight=1, uniform="settings")
        self.settings_frame.grid_columnconfigure(1, weight=1, uniform="settings")

        # Settings heading
        self.settings_label = ctk.CTkLabel(
            self.settings_frame,
            text="Conversion Settings",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        self.settings_label.grid(
            row=0,
            column=0,
            columnspan=2,
            sticky="w",
            padx=20,
            pady=(15, 10)
        )

        # Conversion engine label
        self.engine_label = ctk.CTkLabel(
            self.settings_frame,
            text="Conversion Engine",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.engine_label.grid(
            row=1,
            column=0,
            sticky="w",
            padx=20,
            pady=5
        )

        # Engine selection variable
        self.engine_var = ctk.StringVar(
            value="PyMuPDF"
        )

        # Engine selection menu
        self.engine_menu = ctk.CTkOptionMenu(
            self.settings_frame,
            values=["PyMuPDF", "Marker", "Both"],
            variable=self.engine_var,
            height=38
        )
        self.engine_menu.grid(
            row=2,
            column=0,
            sticky="ew",
            padx=20,
            pady=(0, 20)
        )

        # Output mode label
        self.output_label = ctk.CTkLabel(
            self.settings_frame,
            text="Markdown Output",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.output_label.grid(
            row=1,
            column=1,
            sticky="w",
            padx=20,
            pady=5
        )

        # Output selection variable
        self.output_var = ctk.StringVar(
            value="Research Only"
        )

        # Output selection menu
        self.output_menu = ctk.CTkOptionMenu(
            self.settings_frame,
            values=[
                "Full Markdown",
                "Research Only",
                "Full + Research"
            ],
            variable=self.output_var,
            height=38
        )
        self.output_menu.grid(
            row=2,
            column=1,
            sticky="ew",
            padx=20,
            pady=(0, 20)
        )

        # Conversion controls
        self.conversion_frame = ctk.CTkFrame(
            self.main_frame,
            corner_radius=10
        )
        self.conversion_frame.pack(
            fill="x",
            padx=20,
            pady=(0, 15)
        )

        self.start_button = ctk.CTkButton(
            self.conversion_frame,
            text="Start Conversion",
            command=self.start_conversion,
            fg_color=light_color("CTkButton", "fg_color", LIGHT_PALETTE["accent"], "#1f538d"),
            hover_color=light_color("CTkButton", "hover_color", LIGHT_PALETTE["accent_hover"], "#14375e"),
            text_color=light_color("CTkButton", "text_color", "#FFFFFF", "#FFFFFF"),
            text_color_disabled=("#D7E9DF", "gray60"),
            height=45,
            font=ctk.CTkFont(size=16, weight="bold")
        )
        self.start_button.pack(fill="x", padx=20, pady=(15, 10))

        self.progress_bar = ctk.CTkProgressBar(
            self.conversion_frame,
            mode="determinate"
        )
        self.progress_bar.pack(fill="x", padx=20, pady=(5, 15))
        self.progress_bar.set(0)

        # Quick access to the actual Markdown files
        self.output_shortcuts = ctk.CTkFrame(
            self.pages["Output Files"],
            fg_color="transparent"
        )
        self.output_shortcuts.pack(fill="x", padx=15, pady=(15, 8))
        self.output_shortcuts.grid_columnconfigure(0, weight=1)
        self.output_shortcuts.grid_columnconfigure(1, weight=1)

        self.pymupdf_folder_button = ctk.CTkButton(
            self.output_shortcuts,
            text="Open PyMuPDF Output",
            command=lambda: self.open_output_folder("PyMuPDF"),
            height=36
        )
        self.pymupdf_folder_button.grid(
            row=0, column=0, sticky="ew", padx=(0, 5)
        )

        self.marker_folder_button = ctk.CTkButton(
            self.output_shortcuts,
            text="Open Marker Output",
            command=lambda: self.open_output_folder("Marker"),
            height=36
        )
        self.marker_folder_button.grid(
            row=0, column=1, sticky="ew", padx=(5, 0)
        )

        # Latest-run performance dashboard
        self.build_dashboard()

        # Live conversion log
        self.log_frame = ctk.CTkFrame(self.main_frame, corner_radius=10)
        self.log_frame.pack(fill="x", padx=20, pady=(0, 15))

        self.log_label = ctk.CTkLabel(
            self.log_frame,
            text="Conversion Log",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        self.log_label.pack(anchor="w", padx=15, pady=(15, 5))

        self.log_textbox = ctk.CTkTextbox(
            self.log_frame,
            height=230,
            font=ctk.CTkFont(family="Consolas", size=13),
            wrap="word"
        )
        self.log_textbox.pack(fill="x", padx=15, pady=(5, 15))
        self.log_textbox.insert("end", "Ready for conversion...\n")
        self.log_textbox.configure(state="disabled")

        # Saved Markdown browser
        self.output_frame = ctk.CTkFrame(self.pages["Output Files"], corner_radius=10)
        self.output_frame.pack(fill="x", padx=20, pady=(0, 15))

        self.output_header = ctk.CTkFrame(
            self.output_frame, fg_color="transparent"
        )
        self.output_header.pack(fill="x", padx=15, pady=(15, 5))
        self.output_header.grid_columnconfigure(0, weight=1)

        self.output_label = ctk.CTkLabel(
            self.output_header,
            text="Saved Markdown Files",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        self.output_label.grid(row=0, column=0, sticky="w")

        self.output_filter_var = ctk.StringVar(value="All engines")
        self.output_filter = ctk.CTkOptionMenu(
            self.output_header,
            values=["All engines", "PyMuPDF", "Marker"],
            variable=self.output_filter_var,
            command=lambda _: self.refresh_output_files(),
            width=125
        )
        self.output_filter.grid(row=0, column=1, padx=5)

        self.output_refresh_button = ctk.CTkButton(
            self.output_header,
            text="Refresh",
            command=self.refresh_output_files,
            width=85
        )
        self.output_refresh_button.grid(row=0, column=2, padx=(5, 0))

        self.output_count = ctk.CTkLabel(
            self.output_frame, text="", text_color=(LIGHT_PALETTE["muted"], "gray")
        )
        self.output_count.pack(anchor="w", padx=15, pady=(0, 5))

        self.output_list_frame = ctk.CTkFrame(
            self.output_frame, fg_color="transparent"
        )
        self.output_list_frame.pack(fill="x", padx=15, pady=(0, 15))

        # Load existing PDF files and previously saved Markdown files.
        self.refresh_file_list()
        self.refresh_output_files()
        self.show_page("Converter")

    def show_page(self, name):
        if name == self.current_page:
            return
        if self.current_page is not None:
            self.page_holders[self.current_page].pack_forget()
        self.page_holders[name].pack(fill="both", expand=True)
        self.current_page = name
        for key, button in self.nav_buttons.items():
            active = key == name
            button.configure(
                fg_color=(LIGHT_PALETTE["selected"], "#2459a6") if active else "transparent",
                text_color=(LIGHT_PALETTE["selected_text"], "white") if active else (LIGHT_PALETTE["text"], "gray90"),
                hover_color=("#D1E4D8", "#1e4b91") if active else (LIGHT_PALETTE["hover"], "gray27")
            )

    @staticmethod
    def apply_brand_icon(window):
        if sys.platform == "win32":
            try:
                window.iconbitmap(str(ASSETS / "scholarmd.ico"))
            except Exception:
                # A title-bar icon failure must not affect conversion.
                pass

    def show_about(self):
        existing = getattr(self, "_about_window", None)
        if existing is not None and existing.winfo_exists():
            existing.lift()
            existing.focus_set()
            return

        dialog = ctk.CTkToplevel(self)
        self._about_window = dialog
        dialog.title(f"About {APP_NAME}")
        dialog.geometry("610x535")
        dialog.minsize(490, 420)
        dialog.transient(self)
        self.apply_brand_icon(dialog)

        body = ctk.CTkScrollableFrame(dialog, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=16, pady=(12, 0))
        logo = Image.open(ASSETS / "scholarmd_logo.png").convert("RGBA")
        dialog.brand_image = ctk.CTkImage(light_image=logo, dark_image=logo, size=(78, 78))
        ctk.CTkLabel(body, text="", image=dialog.brand_image).pack(pady=(8, 4))
        ctk.CTkLabel(body, text=APP_NAME, font=ctk.CTkFont(size=26, weight="bold")).pack()
        ctk.CTkLabel(body, text=f"{APP_VERSION}  ·  Windows x64", text_color=(LIGHT_PALETTE["muted"], "gray70")).pack()
        ctk.CTkLabel(body, text=TAGLINE, font=ctk.CTkFont(size=14)).pack(pady=(8, 14))

        card = ctk.CTkFrame(body, corner_radius=10)
        card.pack(fill="x", padx=8, pady=4)
        for heading, value in (
            ("Developer", PUBLISHER),
            ("Conversion engines", "PyMuPDF / Marker"),
            ("Processing", "Local PDF conversion and OCR"),
            ("Release status", "Source beta · Optional Marker setup"),
        ):
            row = ctk.CTkFrame(card, fg_color="transparent")
            row.pack(fill="x", padx=14, pady=5)
            ctk.CTkLabel(row, text=heading, font=ctk.CTkFont(size=13, weight="bold")).pack(anchor="w")
            ctk.CTkLabel(row, text=value, wraplength=410, justify="left").pack(anchor="w")

        ctk.CTkLabel(body, text=COPYRIGHT, wraplength=430,
                     text_color=(LIGHT_PALETTE["muted"], "gray70")).pack(pady=(10, 4))

        buttons = ctk.CTkFrame(dialog, fg_color="transparent")
        buttons.pack(side="bottom", fill="x", padx=24, pady=14)
        ctk.CTkButton(buttons, text="Third-party notices", command=self.open_brand_notices).pack(side="left")
        ctk.CTkButton(buttons, text="Close", command=dialog.destroy).pack(side="right")
        dialog.lift()

    def open_brand_notices(self):
        try:
            os.startfile(str(ASSETS / "THIRD_PARTY_NOTICES.txt"))
        except OSError as error:
            messagebox.showerror("Unable to open notices", str(error), parent=self)

    def change_appearance(self, mode):
        ctk.set_appearance_mode(mode.lower())

    def add_pdf_files(self):

        selected_files = filedialog.askopenfilenames(
            title="Select PDF Files",
            filetypes=[("PDF Files", "*.pdf")]
        )

        if not selected_files:
            return

        added = 0
        skipped = 0
        failed = 0

        for file in selected_files:

            source = Path(file)
            destination = INPUT_DIR / source.name

            if destination.exists():
                skipped += 1
                continue

            try:
                shutil.copy2(source, destination)
                added += 1

            except OSError as error:
                failed += 1

                messagebox.showerror(
                    "File Copy Error",
                    f"Could not copy {source.name}\n\n{error}"
                )

        self.refresh_file_list()

        self.status_label.configure(
            text=(
                f"Added: {added} | "
                f"Skipped: {skipped} | "
                f"Failed: {failed}"
            ),
            text_color=(LIGHT_PALETTE["error"], "#ef4444") if failed else (LIGHT_PALETTE["success"], "#22c55e")
        )

    def open_input_folder(self):

        try:
            os.startfile(str(INPUT_DIR))

        except OSError as error:
            messagebox.showerror(
                "Folder Error",
                str(error)
            )

    def refresh_file_list(self):

        # Remove old file rows
        for widget in self.file_list_frame.winfo_children():
            widget.destroy()

        # Find PDF files
        pdf_files = sorted(
            INPUT_DIR.glob("*.pdf"),
            key=lambda path: path.name.lower()
        )

        # Update counter
        self.file_count_label.configure(
            text=f"{len(pdf_files)} PDF files available"
        )

        # Empty input directory
        if not pdf_files:

            empty_label = ctk.CTkLabel(
                self.file_list_frame,
                text="No PDF files found.",
                text_color=(LIGHT_PALETTE["muted"], "gray")
            )
            empty_label.pack(pady=30)

            self.status_label.configure(
                text="Ready. Please add PDF files.",
                text_color=(LIGHT_PALETTE["muted"], "gray")
            )

            return

        # Display each PDF
        for index, pdf_file in enumerate(pdf_files, start=1):

            file_frame = ctk.CTkFrame(
                self.file_list_frame
            )
            file_frame.pack(
                fill="x",
                padx=5,
                pady=4
            )

            file_frame.grid_columnconfigure(1, weight=1)

            # File number
            number_label = ctk.CTkLabel(
                file_frame,
                text=str(index),
                width=35
            )
            number_label.grid(
                row=0,
                column=0,
                padx=8,
                pady=12
            )

            # PDF filename
            name_label = ctk.CTkLabel(
                file_frame,
                text=pdf_file.name,
                anchor="w",
                justify="left",
                wraplength=300
            )
            name_label.grid(
                row=0,
                column=1,
                sticky="ew",
                padx=5,
                pady=12
            )

            # File size
            file_size = self.format_file_size(
                pdf_file.stat().st_size
            )

            size_label = ctk.CTkLabel(
                file_frame,
                text=file_size,
                text_color=(LIGHT_PALETTE["muted"], "gray"),
                width=90
            )
            size_label.grid(
                row=0,
                column=2,
                padx=10,
                pady=12
            )

        self.status_label.configure(
            text=f"Ready. {len(pdf_files)} PDF files available.",
            text_color=(LIGHT_PALETTE["success"], "#22c55e")
        )

    def get_conversion_options(self):

        engine_mapping = {
            "PyMuPDF": "pymupdf",
            "Marker": "marker",
            "Both": "both"
        }

        output_mapping = {
            "Full Markdown": "full",
            "Research Only": "research",
            "Full + Research": "both"
        }

        engine = engine_mapping[self.engine_var.get()]
        output_mode = output_mapping[self.output_var.get()]

        return engine, output_mode

    def start_conversion(self):

        if self.is_converting:
            return

        pdf_files = list(INPUT_DIR.glob("*.pdf"))
        if not pdf_files:
            messagebox.showwarning(
                "No PDF Files",
                "Please add at least one PDF file.",
                parent=self
            )
            return

        main_script = CODE_DIR / "main.py"
        if not main_script.is_file() or not MAIN_PYTHON.is_file():
            messagebox.showerror(
                "Backend Not Found",
                "The conversion backend or bundled Python runtime could not be found." ,
                parent=self
            )
            return

        engine, output_mode = self.get_conversion_options()
        if engine in ("marker", "both"):
            setup_error = marker_setup_error()
            if setup_error:
                messagebox.showwarning("Optional Marker setup", setup_error, parent=self)
                return

        # The backend processes every PDF in input_pdfs. Warn before
        # overwriting any output files that this run would generate.
        engines = ("pymupdf", "marker") if engine == "both" else (engine,)
        suffixes = ["_raw.md"]
        if output_mode in ("full", "both"):
            suffixes.append(".md")
        if output_mode in ("research", "both"):
            suffixes.append("_research.md")

        if any(
            (BASE_DIR / f"output_{name}" / (pdf.stem + suffix)).exists()
            for name in engines
            for pdf in pdf_files
            for suffix in suffixes
        ):
            proceed = messagebox.askyesno(
                "Existing Markdown Files",
                "Matching output files already exist.\n"
                "This conversion may overwrite them. Continue?",
                parent=self
            )
            if not proceed:
                return

        command = [
            str(MAIN_PYTHON),
            "-u",
            str(main_script),
            "--engine",
            engine,
            "--output",
            output_mode
        ]

        self.run_metrics = RunMetrics(
            output_mode=output_mode,
            expected=len(pdf_files) * len(engines)
        )
        self.is_converting = True
        self.update_dashboard()
        self.set_conversion_controls(False)
        self.start_button.configure(text="Converting...")

        self.log_textbox.configure(state="normal")
        self.log_textbox.delete("1.0", "end")
        self.log_textbox.configure(state="disabled")

        self.append_log("Starting PDF conversion...\n")
        self.append_log(f"PDF files: {len(pdf_files)}\n")
        self.append_log(f"Engine: {engine}\n")
        self.append_log(f"Output mode: {output_mode}\n")
        self.append_log("-" * 60 + "\n")

        self.progress_bar.configure(mode="indeterminate")
        self.progress_bar.start()

        self.status_label.configure(
            text="Conversion in progress...",
            text_color=(LIGHT_PALETTE["info"], "#3b82f6")
        )

        worker = threading.Thread(
            target=self.run_conversion,
            args=(command,),
            daemon=True
        )
        try:
            worker.start()
        except Exception as error:
            self.append_log(f"\nERROR: {error}\n")
            self.finish_conversion(1)
            return

        self.after(100, self.process_log_queue)

    def set_conversion_controls(self, enabled):
        state = "normal" if enabled else "disabled"
        for control in (
            self.start_button,
            self.add_button,
            self.folder_button,
            self.sidebar_input_button,
            self.refresh_button,
            self.engine_menu,
            self.output_menu
        ):
            control.configure(state=state)

    def run_conversion(self, command):
        # Background thread: communicate through the queue only.
        try:
            env = runtime_environment(command[0])
            # Frozen Windows GUI bootloaders can alter DLL search paths.
            # Reset before launching the independent bundled Python worker.
            if PACKAGED and getattr(sys, "frozen", False) and os.name == "nt":
                import ctypes
                ctypes.windll.kernel32.SetDllDirectoryW(None)

            with subprocess.Popen(
                command,
                cwd=str(BASE_DIR),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                env=env,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
            ) as process:
                for line in process.stdout:
                    self.log_queue.put(("log", line))

                return_code = process.wait()

            self.log_queue.put(("finished", return_code))

        except Exception as error:
            self.log_queue.put(("log", f"\nERROR: {error}\n"))
            self.log_queue.put(("finished", 1))

    def process_log_queue(self):
        # Main GUI thread: limit the work per update to stay responsive.
        for _ in range(200):
            try:
                message_type, message = self.log_queue.get_nowait()
            except queue.Empty:
                break

            if message_type == "log":
                self.append_log(message)
                if self.run_metrics.feed(message):
                    self.update_dashboard()
            elif message_type == "finished":
                self.finish_conversion(message)
                return

        if self.is_converting:
            self.after(100, self.process_log_queue)

    def append_log(self, message):
        message = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", message)
        self.log_textbox.configure(state="normal")
        self.log_textbox.insert("end", message)
        self.log_textbox.see("end")
        self.log_textbox.configure(state="disabled")

    def finish_conversion(self, return_code):
        self.is_converting = False
        self.progress_bar.stop()
        self.progress_bar.configure(mode="determinate")

        self.set_conversion_controls(True)
        self.start_button.configure(text="Start Conversion")

        self.append_log("\n" + "=" * 60 + "\n")

        if return_code == 0:
            self.progress_bar.set(1)
            self.status_label.configure(
                text="Conversion completed successfully.",
                text_color=(LIGHT_PALETTE["success"], "#22c55e")
            )
            self.append_log("Conversion completed successfully.\n")
        else:
            self.progress_bar.set(0)
            self.status_label.configure(
                text="Conversion finished with errors.",
                text_color=(LIGHT_PALETTE["error"], "#ef4444")
            )
            self.append_log(
                f"Conversion finished with errors. Exit code: {return_code}\n"
            )

        self.update_dashboard(finished=True, return_code=return_code)
        self.refresh_output_files()

    def build_dashboard(self):
        self.dashboard_frame = ctk.CTkFrame(self.pages["Dashboard"], corner_radius=10)
        self.dashboard_frame.pack(fill="x", padx=20, pady=(0, 15))

        ctk.CTkLabel(
            self.dashboard_frame,
            text="Performance Dashboard",
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(anchor="w", padx=15, pady=(15, 0))

        self.dashboard_status = ctk.CTkLabel(
            self.dashboard_frame, text="", text_color=(LIGHT_PALETTE["muted"], "gray"),
            anchor="w", justify="left", wraplength=440
        )
        self.dashboard_status.pack(fill="x", padx=15, pady=(0, 8))

        cards = ctk.CTkFrame(self.dashboard_frame, fg_color="transparent")
        cards.pack(fill="x", padx=10, pady=(0, 8))
        for column in range(3):
            cards.grid_columnconfigure(column, weight=1, uniform="metrics")

        self.dashboard_values = {}
        self.dashboard_names = {}
        metrics = [
            ("raw", "Raw tokens"),
            ("cleaned", "Cleaned tokens"),
            ("research", "Research tokens"),
            ("saved", "Tokens saved"),
            ("seconds", "Processing time"),
            ("warnings", "Warning messages"),
        ]
        for index, (key, label) in enumerate(metrics):
            card = ctk.CTkFrame(cards, corner_radius=8)
            card.grid(row=index // 3, column=index % 3,
                      sticky="nsew", padx=5, pady=5)
            heading = ctk.CTkLabel(card, text=label, text_color=(LIGHT_PALETTE["muted"], "gray70"))
            heading.pack(anchor="w", padx=10, pady=(10, 0))
            value = ctk.CTkLabel(
                card, text="—", anchor="w", justify="left",
                font=ctk.CTkFont(size=22, weight="bold")
            )
            value.pack(fill="x", padx=10, pady=(2, 10))
            self.dashboard_names[key] = heading
            self.dashboard_values[key] = value

        # One row per engine: totals are per output, not unique PDFs.
        self.engine_summary = ctk.CTkFrame(
            self.dashboard_frame, fg_color="transparent"
        )
        self.engine_summary.pack(fill="x", padx=15, pady=(0, 5))

        # Compact on-demand per-file and warning details.
        self.details_button = ctk.CTkButton(
            self.dashboard_frame, text="View Conversion Details",
            command=self.show_conversion_details, height=32
        )
        self.details_button.pack(anchor="w", padx=15, pady=(3, 15))

        self.chart_area = ctk.CTkFrame(
            self.pages["Dashboard"], fg_color="transparent"
        )
        self.chart_area.pack(fill="x", padx=20, pady=(0, 15))
        self.update_dashboard()

    @staticmethod
    def display_number(value):
        return "—" if value is None else f"{value:,}"

    def update_dashboard(self, finished=False, return_code=None):
        metrics = self.run_metrics
        totals = metrics.totals()
        basis = "cleaned" if metrics.target_key == "cleaned" else "research"
        self.dashboard_names["saved"].configure(text=f"Tokens saved ({basis})")

        if not metrics.expected:
            status = "Start a conversion to see results."
        else:
            status = (
                f"{metrics.success_count} successful | "
                f"{metrics.failure_count} failed | "
                f"{metrics.expected} planned engine conversions"
            )
            if finished:
                status += " | Finished" if return_code == 0 else " | Finished with errors"
            else:
                status += " | Running"
            if metrics.success_total is not None and metrics.success_total != len(metrics.records):
                status += " | Some conversion metrics were unavailable."
            if metrics.records:
                status += f" | {basis.capitalize()} savings vs raw Markdown"

        self.dashboard_status.configure(text=status)
        for key in ("raw", "cleaned", "research"):
            self.dashboard_values[key].configure(
                text=self.display_number(totals[key])
            )

        savings = self.display_number(totals["saved"])
        if totals["percent"] is not None:
            savings += f"\n{totals['percent']:.2f}%"
        self.dashboard_values["saved"].configure(
            text=savings,
            text_color=(LIGHT_PALETTE["success"], "#4ade80") if
            totals["saved"] is not None and totals["saved"] > 0
            else (LIGHT_PALETTE["text"], "gray90")
        )
        seconds = totals["seconds"]
        self.dashboard_values["seconds"].configure(
            text="—" if seconds is None else f"{seconds:.2f} s"
        )
        self.dashboard_values["warnings"].configure(
            text=self.display_number(totals["warnings"]) if metrics.records else "—",
            text_color=("#b45309", "#fbbf24") if totals["warnings"] else (LIGHT_PALETTE["text"], "gray90")
        )
        self.details_button.configure(state="normal" if metrics.records else "disabled")

        self.update_charts()

        for widget in self.engine_summary.winfo_children():
            widget.destroy()
        if not metrics.records:
            return

        columns = ["Engine", "Runs", "Raw", "Cleaned", "Research", "Time (s)"]
        for index, header in enumerate(columns):
            self.engine_summary.grid_columnconfigure(index, weight=1)
            ctk.CTkLabel(
                self.engine_summary, text=header,
                font=ctk.CTkFont(size=12, weight="bold")
            ).grid(row=0, column=index, sticky="ew", padx=2, pady=4)

        labels = {"pymupdf": "PyMuPDF", "marker": "Marker"}
        engines = dict.fromkeys(r.get("engine", "") for r in metrics.records)
        for row, engine in enumerate(engines, start=1):
            records = [r for r in metrics.records if r.get("engine", "") == engine]
            data = metrics.totals(records)
            seconds = data["seconds"]
            values = [
                labels.get(engine, engine or "Unknown"),
                str(len(records)),
                self.display_number(data["raw"]),
                self.display_number(data["cleaned"]),
                self.display_number(data["research"]),
                "—" if seconds is None else f"{seconds:.2f}",
            ]
            for column, value in enumerate(values):
                ctk.CTkLabel(self.engine_summary, text=value).grid(
                    row=row, column=column, sticky="ew", padx=2, pady=4
                )

    def update_charts(self):
        for widget in self.chart_area.winfo_children():
            widget.destroy()

        metrics = self.run_metrics
        if not metrics.records:
            panel = ctk.CTkFrame(self.chart_area, corner_radius=10)
            panel.pack(fill="x")
            ctk.CTkLabel(
                panel, text="Charts appear when a conversion finishes.",
                text_color=(LIGHT_PALETTE["muted"], "gray70")
            ).pack(padx=15, pady=20)
            return

        tokens, timing, reductions, warnings = chart_series(metrics)
        self.draw_bar_chart(
            "Token comparison", "Estimated tokens by engine and output type",
            tokens, lambda value: f"{int(value):,}"
        )
        self.draw_bar_chart(
            "Processing time", "Sum of reported conversion times by engine",
            timing, lambda value: f"{value:.2f} s"
        )
        basis = "cleaned" if metrics.target_key == "cleaned" else "research"
        self.draw_bar_chart(
            "Token reduction", f"Raw Markdown to {basis} Markdown; red indicates an increase",
            reductions, lambda value: f"{value:+.2f}%",
            percent=True
        )
        self.draw_bar_chart(
            "Quality warning messages",
            "Counts of warning messages, not individual detected issues",
            warnings, lambda value: str(int(value))
        )

    def draw_bar_chart(self, title, description, rows, formatter, percent=False):
        panel = ctk.CTkFrame(self.chart_area, corner_radius=10)
        panel.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(
            panel, text=title, font=ctk.CTkFont(size=17, weight="bold")
        ).pack(anchor="w", padx=15, pady=(12, 0))
        ctk.CTkLabel(
            panel, text=description, text_color=(LIGHT_PALETTE["muted"], "gray70"),
            wraplength=440, justify="left", anchor="w"
        ).pack(fill="x", padx=15, pady=(0, 8))

        body = ctk.CTkFrame(panel, fg_color="transparent")
        body.pack(fill="x", padx=15, pady=(0, 12))
        body.grid_columnconfigure(1, weight=1)

        available = [abs(value) for _, value, _ in rows if value is not None]
        scale = max(available, default=0)
        if percent:
            scale = max(100, scale)
        scale = scale or 1

        for i, (label, value, color) in enumerate(rows):
            ctk.CTkLabel(
                body, text=label, anchor="w", width=125
            ).grid(row=i, column=0, sticky="w", padx=(0, 8), pady=4)

            bar = ctk.CTkProgressBar(
                body, width=50, height=12, corner_radius=4,
                mode="determinate",
                fg_color=("#E5EAE5", "gray25"),
                progress_color=(
                    {
                        "#64748b": "#647568", "#3b82f6": "#4C7F9C",
                        "#169b73": "#3C8065", "#8b5cf6": "#8575AA",
                        "#dc5961": "#B94C55", "#d97706": "#AF762D"
                    }.get(color, color), color
                )
            )
            bar.grid(row=i, column=1, sticky="ew", pady=4)
            bar.set(0 if value is None else min(1, abs(value) / scale))

            ctk.CTkLabel(
                body, text="—" if value is None else formatter(value),
                anchor="e", width=82,
                font=ctk.CTkFont(size=13, weight="bold")
            ).grid(row=i, column=2, sticky="e", padx=(8, 0), pady=4)

    def show_conversion_details(self):
        if not self.run_metrics.records:
            return

        window = ctk.CTkToplevel(self)
        window.title("Conversion Performance Details")
        window.geometry("800x550")
        window.minsize(480, 350)
        window.transient(self)

        ctk.CTkLabel(
            window, text="Latest Run — Per-file Results",
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(anchor="w", padx=15, pady=10)

        textbox = ctk.CTkTextbox(window, wrap="word", font=ctk.CTkFont(size=13))
        textbox.pack(fill="both", expand=True, padx=15, pady=(0, 10))
        labels = {"pymupdf": "PyMuPDF", "marker": "Marker"}

        for record in self.run_metrics.records:
            engine = labels.get(record.get("engine"), record.get("engine") or "Unknown")
            totals = self.run_metrics.totals([record])
            lines = [
                f"{record['name']}  |  {engine}",
                f"Pages: {self.display_number(record.get('pages'))}",
                f"Raw tokens: {self.display_number(totals['raw'])}",
                f"Cleaned tokens: {self.display_number(totals['cleaned'])}",
                f"Research tokens: {self.display_number(totals['research'])}",
                f"Tokens saved: {self.display_number(totals['saved'])}",
            ]
            if totals["percent"] is not None:
                lines.append(f"Token reduction: {totals['percent']:.2f}%")
            if totals["seconds"] is not None:
                lines.append(f"Conversion time: {totals['seconds']:.2f} s")
            lines.append(f"Quality warning messages: {len(record['warnings'])}")
            lines.extend("  - " + warning for warning in record["warnings"])
            textbox.insert("end", "\n".join(lines) + "\n" + "-" * 50 + "\n\n")
        textbox.configure(state="disabled")
        ctk.CTkButton(window, text="Close", command=window.destroy).pack(
            anchor="e", padx=15, pady=(0, 10)
        )
        window.lift()

    def open_output_folder(self, engine):
        folder = OUTPUT_DIRS[engine]
        try:
            folder.mkdir(exist_ok=True)
            os.startfile(str(folder))
        except OSError as error:
            messagebox.showerror("Output Folder Error", str(error), parent=self)

    def list_output_files(self, selection):
        engines = OUTPUT_DIRS if selection == "All engines" else {
            selection: OUTPUT_DIRS[selection]
        }
        files = []
        for engine, folder in engines.items():
            for path in sorted(folder.glob("*.md"), key=lambda p: p.name.lower()):
                if path.is_file():
                    files.append((engine, path))
        return files

    def refresh_output_files(self):
        for widget in self.output_list_frame.winfo_children():
            widget.destroy()

        try:
            files = self.list_output_files(self.output_filter_var.get())
        except OSError as error:
            self.output_count.configure(text=f"Cannot read output folders: {error}")
            return

        self.output_count.configure(text=f"{len(files)} saved Markdown files")

        if not files:
            ctk.CTkLabel(
                self.output_list_frame,
                text="No Markdown files available for this selection.",
                text_color=(LIGHT_PALETTE["muted"], "gray")
            ).pack(pady=12)
            return

        for engine, path in files:
            row = ctk.CTkFrame(self.output_list_frame)
            row.pack(fill="x", pady=4)
            row.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(
                row,
                text=path.name,
                anchor="w",
                justify="left",
                wraplength=280
            ).grid(row=0, column=0, sticky="ew", padx=10, pady=(8, 0))

            try:
                size = self.format_file_size(path.stat().st_size)
            except OSError:
                size = "Size unavailable"

            ctk.CTkLabel(
                row,
                text=f"{engine} | {size}",
                text_color=(LIGHT_PALETTE["muted"], "gray"),
                anchor="w"
            ).grid(row=1, column=0, sticky="w", padx=10, pady=(0, 8))

            ctk.CTkButton(
                row,
                text="View",
                width=65,
                command=lambda file=path: self.preview_markdown(file)
            ).grid(row=0, column=1, rowspan=2, padx=5, pady=8)

            ctk.CTkButton(
                row,
                text="Copy Text",
                width=90,
                command=lambda file=path: self.copy_markdown(file)
            ).grid(row=0, column=2, rowspan=2, padx=(5, 10), pady=8)

    def read_output_markdown(self, path):
        if self.is_converting:
            messagebox.showinfo(
                "Conversion in Progress",
                "Please wait for conversion to finish before reading output files.",
                parent=self
            )
            return None

        try:
            return path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError) as error:
            messagebox.showerror("Markdown Read Error", str(error), parent=self)
            return None

    def copy_markdown(self, path):
        text = self.read_output_markdown(path)
        if text is not None:
            self.clipboard_clear()
            self.clipboard_append(text)
            self.status_label.configure(
                text="Markdown content copied to clipboard.",
                text_color=(LIGHT_PALETTE["success"], "#22c55e")
            )

    def preview_markdown(self, path):
        text = self.read_output_markdown(path)
        if text is None:
            return

        preview = ctk.CTkToplevel(self)
        preview.title("Markdown Preview - " + path.name)
        preview.geometry("900x650")
        preview.minsize(500, 350)
        preview.transient(self)

        ctk.CTkLabel(
            preview,
            text=path.name,
            font=ctk.CTkFont(size=16, weight="bold"),
            wraplength=650,
            justify="left"
        ).pack(anchor="w", padx=15, pady=10)

        buttons = ctk.CTkFrame(preview, fg_color="transparent")
        buttons.pack(side="bottom", fill="x", padx=15, pady=(5, 15))

        ctk.CTkButton(
            buttons,
            text="Copy Text",
            command=lambda: self.copy_markdown(path)
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            buttons,
            text="Close",
            command=preview.destroy
        ).pack(side="right")

        textbox = ctk.CTkTextbox(
            preview,
            font=ctk.CTkFont(family="Consolas", size=13),
            wrap="word"
        )
        textbox.pack(fill="both", expand=True, padx=15, pady=5)
        textbox.insert("1.0", text)
        textbox.configure(state="disabled")
        preview.lift()

    def on_close(self):
        if self.is_converting:
            messagebox.showwarning(
                "Conversion in Progress",
                "Please wait until the current conversion "
                "is completed before closing the application.",
                parent=self
            )
            return

        self.destroy()

    @staticmethod
    def format_file_size(size_bytes):

        if size_bytes < 1024:
            return f"{size_bytes} B"

        if size_bytes < 1024 ** 2:
            return f"{size_bytes / 1024:.2f} KB"

        return f"{size_bytes / (1024 ** 2):.2f} MB"


if __name__ == "__main__":
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("AbdulRauf.ScholarMDStudio")
        except Exception:
            pass
    app = PDFConverterApp()
    app.mainloop()
