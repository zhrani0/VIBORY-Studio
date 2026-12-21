"""
NOVA Studio
Gameplay + facecam clip enhancer for TikTok / Instagram / YouTube.
"""
from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from PySide6.QtCore import (Qt, QThread, Signal, QTimer, QRectF, QPointF, QUrl, QSize,
                            QStandardPaths, QPropertyAnimation, Property, QEasingCurve)
from PySide6.QtGui import (QPainter, QPixmap, QColor, QPen, QFont, QIcon, QBrush,
                           QPainterPath, QDesktopServices, QLinearGradient, QRadialGradient,
                           QFontMetrics)
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QSlider, QComboBox, QListWidget, QListWidgetItem, QFileDialog, QFrame, QScrollArea,
    QDoubleSpinBox, QMessageBox, QDialog, QDialogButtonBox, QInputDialog, QLineEdit,
    QGridLayout, QSplitter, QStackedWidget, QAbstractButton, QStyledItemDelegate, QStyle,
    QGraphicsDropShadowEffect, QButtonGroup, QListView, QAbstractItemView, QCheckBox,
)
from PySide6.QtGui import QShortcut, QKeySequence, QFontDatabase, QImage, QFontMetricsF
from PySide6.QtWidgets import (QPlainTextEdit, QTextEdit, QColorDialog, QToolButton, QTableWidget,
                               QTableWidgetItem, QHeaderView, QMenu)
from PySide6.QtGui import QCursor
from PySide6.QtGui import QTextLayout, QTextOption
import re
from PySide6.QtCore import QPoint
import hashlib

import engine as E
import facecam as FC
import captions as CAP
import highlights as HL
import downloader as DL
import uploader as UP
import intro as IN
import urllib.request
import webbrowser

try:
    from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
    from PySide6.QtMultimediaWidgets import QVideoWidget
    HAVE_MM = True
except Exception:  # noqa
    HAVE_MM = False

APP_NAME = "NOVA Studio"
APP_LATIN = "NOVA Studio"
DATA_NAME = "Saql Studio"   # keeps your saved settings/presets from older versions
VERSION = "2.3"
GITHUB_REPO = "zhrani0/VIBORY-Studio"
VIDEO_EXT = {".mp4", ".mkv", ".mov", ".avi", ".webm", ".flv", ".m4v", ".ts"}

LUT_NAMES = {
    "WZ_Punch_TealOrange.cube": "سينمائي حاد — Teal & Orange",
    "WZ_Vivid_Clean.cube": "زاهي ونظيف",
    "WZ_Tactical_Cold.cube": "بارد تكتيكي",
    "WZ_Night_Neon.cube": "ليلي نيون",
    "FaceCam_Warm_Skin.cube": "فيس كام — بشرة دافية",
    "Vivid.cube": "حيوي — Vivid",
    "SuperSat_ShadowSeer.cube": "مشبّع قوي — SuperSat",
    "Cinematic.cube": "سينمائي ناعم — Cinematic",
    "Emerald_ShadowSeer.cube": "زمردي — Emerald",
    "Neutral_ShadowSeer.cube": "محايد نظيف — Neutral",
    "Vibrant_Anime.cube": "أنمي زاهي — Vibrant",
}
COLOR_KEYS = ["lut", "lut_strength", "contrast", "brightness", "saturation", "gamma",
              "vibrance", "realism", "denoise", "sharpen"]

# --------------------------------------------------------------------------
# Theme
# --------------------------------------------------------------------------
ACCENT = "#38BDF8"      # ice blue
ACCENT2 = "#9BE3FF"     # frost
ICE_DEEP = "#0EA5E9"
NAVY = "#0B3A66"
INK = "#03111F"         # dark text on ice buttons
RING = "#101A2B"
GOOD = "#34D399"
BAD = "#FB7185"
QSS = f"""
* {{ color: #E8F0FA; font-size: 13px; }}
QMainWindow, QDialog {{ background: #050A14; }}
QFrame#Panel {{ background: rgba(10, 19, 34, 0.72); border: 1px solid rgba(155,227,255,0.13);
               border-radius: 24px; }}
QFrame#Pill {{ background: rgba(10, 19, 34, 0.70); border: 1px solid rgba(155,227,255,0.16); border-radius: 21px; }}
QToolButton#PillBtn {{ background: transparent; border: none; border-radius: 16px; color: #A9BBD3;
    font-size: 13px; font-weight: 600; padding: 0 11px; }}
QToolButton#PillBtn:hover {{ background: rgba(155,227,255,0.08); color: #FFFFFF; }}
QToolButton#PillBtn:checked {{ background: #E0F6FF; color: {INK}; font-weight: 800; }}
QToolButton#IconBtn {{ background: transparent; border: none; border-radius: 13px; }}
QFrame#Dock {{ background: rgba(3,17,31,0.55); border: 1px solid rgba(125,211,252,0.12); border-radius: 16px; }}
QFrame#DockSep {{ background: rgba(155,227,255,0.12); margin: 8px 4px; }}
QToolButton#ToolTile, QToolButton#ToolTileA {{ border-radius: 12px; color: #CFE4F5; font-size: 12px; font-weight: 700;
    padding: 6px 4px; background: rgba(255,255,255,0.03); border: 1px solid rgba(125,211,252,0.08); }}
QToolButton#ToolTile:hover {{ background: rgba(56,189,248,0.12); border-color: rgba(125,211,252,0.35); color: #FFFFFF; }}
QToolButton#ToolTile:checked {{ background: rgba(56,189,248,0.26); border: 1px solid {ACCENT}; color: #FFFFFF; }}
QToolButton#ToolTileA {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 {ACCENT2}, stop:1 {ACCENT}); color: {INK}; border: none; }}
QToolButton#ToolTileA:hover {{ background: #E0F6FF; }}
QFrame#HomeCard, QFrame#HomeCardHot {{ border-radius: 22px; border: 1px solid rgba(125,211,252,0.14);
    background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 rgba(56,189,248,0.10), stop:1 rgba(11,58,102,0.18)); }}
QFrame#HomeCard:hover {{ border-color: rgba(125,211,252,0.5); background: rgba(56,189,248,0.14); }}
QFrame#HomeCardHot {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #7DD3FC, stop:1 {ICE_DEEP}); border: none; }}
QFrame#HomeCardHot QLabel {{ color: {INK}; }}
QFrame#HomeCardHot:hover {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #BAE6FD, stop:1 {ACCENT}); }}
QLabel#HomeIcon {{ background: rgba(155,227,255,0.10); border-radius: 16px; }}
QFrame#HomeCardHot QLabel#HomeIcon {{ background: rgba(3,17,31,0.12); }}
QLabel#HomeTitle {{ font-size: 19px; font-weight: 800; }}
QLabel#HomeHello {{ font-size: 30px; font-weight: 800; color: #FFFFFF; }}
QLabel#HomeSection {{ font-size: 15px; font-weight: 800; color: #DCEBFA; }}
QFrame#Recent {{ border-radius: 14px; background: rgba(255,255,255,0.035); border: 1px solid rgba(125,211,252,0.08); }}
QFrame#Recent:hover {{ border-color: rgba(125,211,252,0.4); background: rgba(56,189,248,0.08); }}
QToolButton#IconBtn:hover {{ background: rgba(155,227,255,0.10); }}
QFrame#Card {{ background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 rgba(56,189,248,0.055), stop:1 rgba(56,189,248,0.015));
              border: 1px solid rgba(125,211,252,0.10); border-radius: 16px; }}
QFrame#Card:hover {{ border-color: rgba(125,211,252,0.22); }}
QLabel#CardTitle {{ font-size: 14px; font-weight: 800; color: #FFFFFF; }}
QLabel#CardIcon {{ font-size: 15px; border-radius: 10px; border: 1px solid rgba(125,211,252,0.25);
                  background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 rgba(56,189,248,0.28), stop:1 rgba(11,58,102,0.35));
                  min-width: 32px; max-width: 32px; min-height: 32px; max-height: 32px; }}
QLabel#Muted {{ color: #8496B0; font-size: 12px; }}
QLabel#Value {{ color: {ACCENT2}; font-weight: 700; min-width: 46px; }}
QLabel#Badge {{ border-radius: 11px; padding: 5px 12px; font-weight: 700; font-size: 12px; }}
QLabel#Hint {{ color: #B9CCE3; font-size: 12px; background: rgba(56,189,248,0.07);
              border: 1px solid rgba(125,211,252,0.18); border-radius: 10px; padding: 8px 10px; }}
QScrollArea {{ background: transparent; border: none; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 4px 1px; }}
QScrollBar::handle:vertical {{ background: rgba(125,211,252,0.16); border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: rgba(56,189,248,0.6); }}
QScrollBar:horizontal {{ background: transparent; height: 8px; margin: 1px 4px; }}
QScrollBar::handle:horizontal {{ background: rgba(125,211,252,0.16); border-radius: 4px; min-width: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
QPushButton {{ background: rgba(125,211,252,0.06); border: 1px solid rgba(125,211,252,0.13);
              border-radius: 11px; padding: 8px 14px; font-weight: 700; }}
QPushButton:hover {{ background: rgba(56,189,248,0.16); border-color: {ACCENT}; }}
QPushButton:pressed {{ background: rgba(56,189,248,0.28); }}
QPushButton:disabled {{ color: #4D5E78; background: rgba(255,255,255,0.02); border-color: rgba(255,255,255,0.04); }}
QPushButton#Primary {{ border: none; color: {INK}; font-size: 15px; font-weight: 900;
    padding: 13px 30px; border-radius: 14px;
    background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #E0F6FF, stop:0.45 {ACCENT}, stop:1 {ICE_DEEP}); }}
QPushButton#Primary:hover {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #FFFFFF, stop:0.45 #6FD0FF, stop:1 #38BDF8); }}
QPushButton#Primary:disabled {{ background: #111B2E; color: #58698A; }}
QPushButton#Accent {{ background: rgba(56,189,248,0.16); border: 1px solid rgba(56,189,248,0.55); color: #DFF5FF; }}
QPushButton#Accent:hover {{ background: rgba(56,189,248,0.30); }}
QPushButton#Danger {{ background: rgba(251,113,133,0.12); border-color: rgba(251,113,133,0.45); color: {BAD}; }}
QPushButton#Step {{ background: rgba(125,211,252,0.04); border: 1px solid rgba(125,211,252,0.10);
    border-radius: 14px; padding: 10px 22px; font-size: 14px; font-weight: 800; color: #8496B0; }}
QPushButton#Step:hover {{ color: #FFFFFF; border-color: {ACCENT}; }}
QPushButton#Step:checked {{ color: #FFFFFF; border: 1px solid {ACCENT};
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #0B4F86, stop:1 #1683C9); }}
QListWidget#Library::item {{ border-radius: 10px; padding: 4px; color: #CCD8E8; }}
QListWidget#Library::item:selected {{ background: rgba(56,189,248,0.20); border: 1px solid {ACCENT}; }}
QListWidget#Library::item:hover {{ background: rgba(125,211,252,0.06); }}
QFrame#Bubble {{ background: #0D1626; border: 1px solid {ACCENT}; border-radius: 16px; }}
QLabel#BubbleTitle {{ font-size: 16px; font-weight: 800; color: #FFFFFF; }}
QLabel#BubbleBody {{ font-size: 13px; color: #CCD8E8; }}
QFrame#Sidebar {{ border: 1px solid rgba(125,211,252,0.12); border-radius: 22px;
    background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 rgba(14,30,56,0.95), stop:1 rgba(6,12,24,0.95)); }}
QToolButton#Nav {{ background: transparent; border: 1px solid transparent; border-radius: 16px; color: #8496B0;
                   font-size: 12px; font-weight: 800; padding: 8px 4px; }}
QToolButton#Nav:hover {{ background: rgba(125,211,252,0.07); color: #FFFFFF; }}
QToolButton#Nav:checked {{ color: #FFFFFF; border: 1px solid rgba(125,211,252,0.55);
    background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 rgba(56,189,248,0.42), stop:1 rgba(11,58,102,0.55)); }}
QLabel#PageTitle {{ font-size: 24px; font-weight: 900; color: #FFFFFF; }}
QLabel#PageSub {{ font-size: 12px; color: #8496B0; }}
QLabel#CardArrow {{ color: #8496B0; font-size: 13px; }}
QTableWidget {{ background: rgba(0,0,0,0.25); border: 1px solid rgba(125,211,252,0.10); border-radius: 10px;
               gridline-color: rgba(125,211,252,0.06); }}
QTableWidget::item {{ padding: 6px; }}
QTableWidget::item:selected {{ background: rgba(56,189,248,0.28); }}
QHeaderView {{ background: transparent; }}
QTableCornerButton::section {{ background: transparent; border: none; }}
QHeaderView::section {{ background: rgba(125,211,252,0.05); color: #8496B0; border: none; padding: 6px;
                       font-weight: 800; }}
QPushButton#Chip {{ padding: 5px 11px; font-size: 12px; border-radius: 9px; }}
QPushButton#Chip:checked {{ background: rgba(56,189,248,0.25); border-color: {ACCENT}; color: #FFFFFF; }}
QToolButton#Reset {{ background: transparent; border: none; color: {ACCENT}; font-size: 15px;
    font-weight: 700; padding: 0 2px; min-width: 18px; }}
QToolButton#Reset:hover {{ color: #FFFFFF; }}
QToolButton#Reset:disabled {{ color: #22324B; }}
QToolButton#CardReset {{ background: rgba(125,211,252,0.05); border: 1px solid #1C2B44; border-radius: 8px;
    color: #B2C2D8; font-size: 11px; padding: 3px 8px; }}
QToolButton#CardReset:hover {{ border-color: {ACCENT}; color: #FFFFFF; background: rgba(56,189,248,0.15); }}
QToolButton#Emoji {{ background: rgba(125,211,252,0.04); border: 1px solid transparent; border-radius: 9px;
    font-size: 18px; padding: 0; }}
QToolButton#Emoji:hover {{ background: rgba(56,189,248,0.18); border-color: rgba(125,211,252,0.4); }}
QPushButton#Seg {{ background: transparent; border: none; border-radius: 10px; padding: 8px 16px;
                  color: #8496B0; font-weight: 800; }}
QPushButton#Seg:hover {{ color: #FFFFFF; }}
QPushButton#Seg:checked {{ color: #FFFFFF; background: rgba(56,189,248,0.26); }}
QComboBox, QLineEdit, QDoubleSpinBox, QPlainTextEdit {{ background: rgba(2,8,18,0.55); border: 1px solid rgba(125,211,252,0.12);
    border-radius: 10px; padding: 7px 10px; min-height: 20px; selection-background-color: {ICE_DEEP}; }}
QComboBox:hover, QLineEdit:hover, QDoubleSpinBox:hover, QLineEdit:focus, QPlainTextEdit:focus {{ border-color: {ACCENT}; }}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox QAbstractItemView {{ background: #0C1524; border: 1px solid #1C2B44;
    selection-background-color: {ICE_DEEP}; selection-color: #FFFFFF; outline: none; padding: 4px; }}
QSlider::groove:horizontal {{ height: 6px; background: rgba(125,211,252,0.10); border-radius: 3px; }}
QSlider::sub-page:horizontal {{ border-radius: 3px;
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {ICE_DEEP}, stop:1 {ACCENT2}); }}
QSlider::add-page:horizontal {{ background: rgba(125,211,252,0.10); border-radius: 3px; }}
QSlider::handle:horizontal {{ background: #FFFFFF; width: 16px; height: 16px; margin: -6px 0;
    border-radius: 8px; border: 3px solid {ACCENT}; }}
QSlider::handle:horizontal:hover {{ border-color: {ACCENT2}; }}
QProgressBar {{ background: rgba(125,211,252,0.08); border: none; border-radius: 6px; height: 10px; text-align: center;
    color: transparent; }}
QProgressBar::chunk {{ border-radius: 6px; background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {ICE_DEEP}, stop:1 {ACCENT2}); }}
QListWidget {{ background: transparent; border: none; outline: none; }}
QToolTip {{ background: #0D1626; color: #E8F0FA; border: 1px solid #0B3A66; padding: 7px; border-radius: 6px; }}
QSplitter::handle {{ background: transparent; }}
QCheckBox {{ spacing: 8px; }}
QListView::indicator {{ width: 18px; height: 18px; border-radius: 6px; border: 2px solid rgba(125,211,252,0.45);
    background: rgba(2,8,18,0.6); }}
QListView::indicator:checked {{ background: {ACCENT}; border-color: {ACCENT2}; }}
"""


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def data_dir() -> Path:
    p = Path(QStandardPaths.writableLocation(QStandardPaths.AppDataLocation) or
             (Path.home() / ".saql_studio"))
    p.mkdir(parents=True, exist_ok=True)
    return p


def fmt_time(sec: float) -> str:
    sec = max(0, sec)
    m, s = divmod(sec, 60)
    return f"{int(m)}:{s:04.1f}"


def pct(v):
    return f"{int(round(v * 100))}%"


def signed(v):
    return f"{v:+.2f}"


def glow(widget, color=ACCENT, radius=34, alpha=150):
    e = QGraphicsDropShadowEffect(widget)
    c = QColor(color)
    c.setAlpha(alpha)
    e.setColor(c)
    e.setBlurRadius(radius)
    e.setOffset(0, 4)
    widget.setGraphicsEffect(e)


# --------------------------------------------------------------------------
# Line icons (drawn, not emoji) — 24x24 stroke paths
# --------------------------------------------------------------------------
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtCore import QByteArray

ICON_PATHS = {
    "range": '<path d="M4 6v12M20 6v12"/><rect x="7" y="8" width="10" height="8" rx="1.5"/>',
    "glitch": '<path d="M3 7h9M14 7h7M3 12h5M10 12h11M3 17h12M17 17h4"/>',
    "rgb": '<circle cx="9" cy="10" r="5"/><circle cx="15" cy="10" r="5"/><circle cx="12" cy="15" r="5"/>',
    "bw": '<circle cx="12" cy="12" r="8"/><path d="M12 4a8 8 0 0 1 0 16z" fill="currentColor"/>',
    "blur": '<circle cx="12" cy="12" r="3"/><circle cx="12" cy="12" r="6" opacity=".5"/><circle cx="12" cy="12" r="9" opacity=".25"/>',
    "zoomout": '<circle cx="11" cy="11" r="6"/><path d="M20 20l-4.5-4.5M8 11h6"/>',
    "gamepad": '<path d="M7 9h10a4 4 0 0 1 4 4v1a3 3 0 0 1-5.2 2L14 14h-4l-1.8 2A3 3 0 0 1 3 14v-1a4 4 0 0 1 4-4z"/><path d="M8 11v3M6.5 12.5h3"/><circle cx="15.5" cy="12" r=".6" fill="currentColor"/><circle cx="17.5" cy="13.5" r=".6" fill="currentColor"/>',
    "home": '<path d="M4 11l8-7 8 7"/><path d="M6 10v9h12v-9"/><path d="M10 19v-5h4v5"/>',
    "slow": '<circle cx="12" cy="13" r="7"/><path d="M12 9v4l2.5 2"/><path d="M10 3h4"/>',
    "zoom": '<circle cx="11" cy="11" r="6"/><path d="M20 20l-4.5-4.5M11 8v6M8 11h6"/>',
    "shake": '<rect x="8" y="5" width="8" height="14" rx="2"/><path d="M4 9v6M20 9v6M2 11v2M22 11v2"/>',
    "flash": '<path d="M13 3L5 14h6l-1 7 8-11h-6z"/>',
    "split": '<path d="M12 3v18"/><path d="M4 7h5v10H4zM15 7h5v10h-5z"/>',
    "trash": '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "target": '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3"/>',
    "markin": '<path d="M7 4v16"/><path d="M11 8l5 4-5 4z"/>',
    "markout": '<path d="M17 4v16"/><path d="M13 8l-5 4 5 4z"/>',
    "trans": '<rect x="3" y="6" width="8" height="12" rx="2"/><rect x="13" y="6" width="8" height="12" rx="2" opacity="0.5"/><path d="M9 12h6"/>',
    "stream": '<rect x="3" y="5" width="18" height="12" rx="2"/><path d="M8 21h8M12 17v4"/><path d="M10 9l4 2-4 2z"/>',
    "tiktok": '<path d="M14 4v10a4 4 0 1 1-4-4"/><path d="M14 4c0 2.5 2 4.5 5 4.5"/>',
    "send": '<path d="M21 3L10 14"/><path d="M21 3l-7 18-4-7-7-4z"/>',
    "download": '<path d="M12 4v10m0 0l-4-4m4 4l4-4"/><path d="M5 16v2a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-2"/>',
    "montage": '<rect x="3" y="6" width="18" height="12" rx="3"/><path d="M9 6v12M15 6v12"/>',
    "style": '<circle cx="12" cy="12" r="8"/><path d="M12 4a8 8 0 0 0 0 16z" fill="currentColor" stroke="none" opacity="0.4"/>',
    "text": '<path d="M5 7V5h14v2M12 5v14M9 19h6"/>',
    "sound": '<path d="M4 10v4M8 7v10M12 4v16M16 8v8M20 11v2"/>',
    "export": '<path d="M12 15V4m0 0l-4 4m4-4l4 4"/><path d="M5 14v4a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-4"/>',
    "publish": '<path d="M21 3L10 14"/><path d="M21 3l-7 18-4-7-7-4z"/>',
    "save": '<path d="M5 4h11l3 3v12a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1z"/><path d="M8 4v5h7V4M8 20v-6h8v6"/>',
    "open": '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    "help": '<circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.6v.6M12 17h.01"/>',
    "cut": '<circle cx="6" cy="7" r="3"/><circle cx="6" cy="17" r="3"/><path d="M8.5 8.5L20 19M8.5 15.5L20 5"/>',
    "bolt": '<path d="M13 3L5 14h6l-1 7 8-11h-6z"/>',
    "camera": '<rect x="3" y="7" width="13" height="10" rx="2"/><path d="M16 11l5-3v8l-5-3"/>',
    "palette": '<path d="M12 3a9 9 0 1 0 0 18c1 0 1.5-.8 1.5-1.5 0-1-.8-1.4-.8-2.3 0-.9.7-1.7 1.7-1.7H17a4 4 0 0 0 4-4c0-4.7-4-8.5-9-8.5z"/><circle cx="7.5" cy="11" r="1"/><circle cx="10" cy="7" r="1"/><circle cx="15" cy="7.5" r="1"/>',
    "music": '<path d="M9 18V6l11-2v12"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="16" r="2.5"/>',
    "sparkle": '<path d="M12 3c.6 4.6 2.4 6.4 7 7-4.6.6-6.4 2.4-7 7-.6-4.6-2.4-6.4-7-7 4.6-.6 6.4-2.4 7-7z"/>',
    "search": '<circle cx="11" cy="11" r="6"/><path d="M20 20l-4.5-4.5"/>',
    "layout": '<rect x="7" y="3" width="10" height="18" rx="2"/><path d="M7 9h10"/>',
    "package": '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z"/><path d="M4 7.5l8 4.5 8-4.5M12 12v9"/>',
    "film": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 9h18M3 15h18M8 5v4M16 5v4M8 15v4M16 15v4"/>',
    "keyboard": '<rect x="2" y="6" width="20" height="12" rx="2"/><path d="M6 10h.01M10 10h.01M14 10h.01M18 10h.01M7 14h10"/>',
    "mic": '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/>',
    "lines": '<path d="M4 6h16M4 12h16M4 18h10"/>',
    "chat": '<path d="M4 5h16v11H9l-5 4z"/>',
    "phone": '<rect x="7" y="2" width="10" height="20" rx="2"/><path d="M11 18h2"/>',
    "halfmoon": '<circle cx="12" cy="12" r="8"/><path d="M12 4v16" /><path d="M12 4a8 8 0 0 1 0 16z" fill="currentColor" stroke="none" opacity="0.4"/>',
    "lock": '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
    "gear": '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1"/>',
    "chart": '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
    "dot": '<circle cx="12" cy="12" r="5" fill="currentColor"/>',
    "play": '<path d="M8 5v14l11-7z" fill="currentColor"/>',
    "image": '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="2"/><path d="M21 16l-5-5-9 9"/>',
    "undo": '<path d="M9 14L4 9l5-5"/><path d="M4 9h11a5 5 0 0 1 0 10h-3"/>',
    "redo": '<path d="M15 14l5-5-5-5"/><path d="M20 9H9a5 5 0 0 0 0 10h3"/>',
    "intro": '<path d="M4 5h16v14H4z"/><path d="M10 9l5 3-5 3z" fill="currentColor"/>',
}
EMOJI_ICON = {
    "🎮": "gamepad",
    "✂️": "cut", "⚡": "bolt", "🎨": "palette", "🎥": "camera", "🌈": "style", "🔊": "sound", "🎵": "music",
    "✨": "sparkle", "🔎": "search", "📐": "layout", "🚀": "export", "📦": "package", "🎬": "film",
    "⌨️": "keyboard", "✍️": "text", "🎙️": "mic", "📝": "lines", "💬": "chat", "📱": "phone",
    "🌗": "halfmoon", "🎞️": "film", "🔐": "lock", "💾": "save", "⚙️": "gear", "📊": "chart", "🖼️": "image", "🎬": "intro",
}
_ICON_CACHE: dict = {}


def line_icon(name: str, size: int = 22, color: str = "#9BE3FF", width: float = 1.7) -> QPixmap:
    key = (name, size, color, width)
    if key in _ICON_CACHE:
        return _ICON_CACHE[key]
    body = ICON_PATHS.get(name, ICON_PATHS["dot"])
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" '
           f'stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" color="{color}">'
           f'{body.replace("currentColor", color)}</svg>')
    r = QSvgRenderer(QByteArray(svg.encode()))
    dpr = 2
    pm = QPixmap(size * dpr, size * dpr)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    r.render(p)
    p.end()
    pm.setDevicePixelRatio(dpr)
    _ICON_CACHE[key] = pm
    return pm


def nav_icon(name: str, size: int = 20) -> QIcon:
    ic = QIcon()
    ic.addPixmap(line_icon(name, size, "#9FB2CC"), QIcon.Normal, QIcon.Off)
    ic.addPixmap(line_icon(name, size, "#03111F", 1.9), QIcon.Normal, QIcon.On)
    ic.addPixmap(line_icon(name, size, "#E8F0FA"), QIcon.Active, QIcon.Off)
    ic.addPixmap(line_icon(name, size, "#03111F", 1.9), QIcon.Active, QIcon.On)
    return ic


def set_card_icon(label: QLabel, emoji: str, size: int = 18):
    name = EMOJI_ICON.get(emoji)
    if name:
        label.setText("")
        label.setPixmap(line_icon(name, size, "#9BE3FF"))
    else:
        label.setText(emoji)


def card(icon: str, title: str, subtitle: str = "", open_: bool = True) -> tuple[QFrame, QVBoxLayout]:
    """Card with a clickable header that folds/unfolds its content."""
    f = QFrame(objectName="Card")
    outer = QVBoxLayout(f)
    outer.setContentsMargins(14, 12, 14, 14)
    outer.setSpacing(10)
    head = QWidget()
    head.setCursor(Qt.PointingHandCursor)
    hl = QHBoxLayout(head)
    hl.setContentsMargins(0, 0, 0, 0)
    hl.setSpacing(10)
    ic = QLabel("", objectName="CardIcon")
    ic.setAlignment(Qt.AlignCenter)
    set_card_icon(ic, icon)
    hl.addWidget(ic)
    col = QVBoxLayout()
    col.setSpacing(0)
    col.addWidget(QLabel(title, objectName="CardTitle"))
    if subtitle:
        sl = QLabel(subtitle, objectName="Muted")
        sl.setWordWrap(True)
        col.addWidget(sl)
    hl.addLayout(col, 1)
    f.head_lay = hl
    arrow = QLabel("▾" if open_ else "◂", objectName="CardArrow")
    hl.addWidget(arrow)
    body = QWidget()
    lay = QVBoxLayout(body)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(10)
    outer.addWidget(head)
    outer.addWidget(body)
    body.setVisible(open_)

    def toggle(_e=None):
        body.setVisible(not body.isVisible())
        arrow.setText("▾" if body.isVisible() else "◂")
    head.mousePressEvent = toggle
    f.body = body
    return f, lay


def add_card_reset(f, fn, tip="رجّع كل إعدادات هذي البطاقة للأساسي"):
    """Small ↺ button in a card header that restores its defaults."""
    b = QToolButton(objectName="CardReset")
    b.setText("↺  ريست")
    b.setCursor(Qt.PointingHandCursor)
    b.setToolTip(tip)
    b.clicked.connect(fn)
    f.head_lay.insertWidget(f.head_lay.count() - 1, b)
    return b


def reset_sliders(widget):
    for sl in widget.findChildren(LabeledSlider):
        sl.reset()


def card_of(w):
    while w is not None and w.objectName() != "Card":
        w = w.parentWidget()
    return w


def emoji_icon(ch: str, size: int = 26) -> QIcon:
    pm = QPixmap(size * 2, size * 2)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    f = QFont()
    f.setPixelSize(int(size * 1.35))
    p.setFont(f)
    p.drawText(QRectF(0, 0, size * 2, size * 2), Qt.AlignCenter, ch)
    p.end()
    return QIcon(pm)


# --------------------------------------------------------------------------
# Fonts & text layers (rendered with Qt -> perfect Arabic shaping in any font)
# --------------------------------------------------------------------------
FONT_DIR = E.base_dir() / "fonts"
STICKER_DIR = E.base_dir() / "stickers"
BUNDLED_FONTS: list = []
LATIN_FONTS: list = []     # display fonts without Arabic glyphs (English titles)
UI_FONT = "Readex Pro"
SYSTEM_AR_FONTS: list = []


def load_fonts():
    fams = []
    if FONT_DIR.exists():
        for f in sorted(list(FONT_DIR.glob("*.ttf")) + list(FONT_DIR.glob("*.otf"))):
            fid = QFontDatabase.addApplicationFont(str(f))
            for fam in QFontDatabase.applicationFontFamilies(fid):
                if fam not in fams:
                    fams.append(fam)
    latin = []
    for fam in fams:
        try:
            ws = QFontDatabase.writingSystems(fam)
        except Exception:  # noqa
            ws = []
        if ws and QFontDatabase.WritingSystem.Arabic not in ws:
            latin.append(fam)
    LATIN_FONTS[:] = latin
    BUNDLED_FONTS[:] = [f for f in fams if f not in latin] + latin
    try:
        sysar = QFontDatabase.families(QFontDatabase.WritingSystem.Arabic)
    except Exception:  # noqa
        sysar = []
    SYSTEM_AR_FONTS[:] = [f for f in sysar if f not in fams and not f.startswith("@")]


EMOJI_SETS = [
    ("🎮", "قيمنق", "🎮 🕹️ 🎯 🔫 💣 🧨 🪖 🛡️ ⚔️ 🗡️ 🏹 🚁 ✈️ 🚀 🛸 💀 ☠️ 👾 🤖 🧟 👑 🏆 🥇 🎖️ 🏅 📦 💰 💎 🔋 ⚡"),
    ("🔥", "حماس", "🔥 💥 ⚡ 🚨 ‼️ ❗ ⁉️ 💯 🆙 🔝 🆕 🎉 🎊 ✨ 🌟 ⭐ 💫 ☄️ 🌪️ 🌊 🧊 ❄️ 🌋 🎇 🎆 📈 🏁 🥶 🥵 😤"),
    ("😂", "وجوه", "😂 🤣 😭 😱 😳 🤯 😈 👿 😎 🥸 🤡 🫡 🫠 🤫 🤐 🙄 😏 😬 🤬 😡 🥲 😅 🤔 🧐 😴 💤 👀 🫣 🤝 👏"),
    ("✌️", "أيدي", "👊 ✊ 🤜 🤛 ✌️ 🤞 🤟 🤘 👌 🤌 👍 👎 🙏 💪 🫵 👆 👇 👈 👉 ☝️ 🖐️ ✋ 👋 🫶 🙌 👐 🤲 ✍️ 💅 🦾"),
    ("❤️", "قلوب", "❤️ 🩵 💙 🖤 🤍 💜 💚 💛 🧡 ❤️‍🔥 💔 💕 💞 💓 💗 💖 💘 💝 ♥️ 💌 🫀 😍 🥰 😘 🤩 😇 🌹 🌸 🦋 🕊️"),
    ("➡️", "رموز", "➡️ ⬅️ ⬆️ ⬇️ ↗️ ↘️ 🔄 🔁 ▶️ ⏸️ ⏩ ⏪ 🔴 🟢 🔵 ⚪ ⚫ ✅ ❌ ⭕ ❓ ⚠️ 🚫 🔞 📍 🎵 🎶 🔊 📢 🎬"),
]

TEXT_PRESETS = {
    "plain": dict(text="نص جديد", font="Cairo", size=72, bold=True, y=0.5),
    "handle": dict(text="@username", font="Cairo", size=56, bold=True, y=0.11, shadow=True),
    "title": dict(text="لقطة أسطورية 🔥", font="Lalezar", size=110, bold=False, outline=True,
                  outline_w=8, y=0.13),
    "caption": dict(text="اكتب الكابشن هنا", font="Tajawal", size=54, bold=True, box=True,
                    box_color="#000000", box_opacity=0.6, y=0.84, shadow=False),
}


def fill_font_combo(cb: QComboBox):
    """Arabic fonts first (sample in Arabic), then English display fonts (sample in Latin)."""
    cb.clear()
    for fam in BUNDLED_FONTS + SYSTEM_AR_FONTS:
        en = fam in LATIN_FONTS
        cb.addItem(f"{'NOVA 2026' if en else 'أبجد هوز'}  —  {fam}{'   (EN)' if en else ''}", fam)
        cb.setItemData(cb.count() - 1, QFont(fam, 13), Qt.FontRole)


def new_text_layer(kind="plain"):
    L = dict(type="text", text="", font="Cairo", size=72, bold=True, color="#FFFFFF",
             outline=False, outline_color="#000000", outline_w=6, shadow=True,
             box=False, box_color="#38BDF8", box_opacity=0.85, icon="", icon_side="right",
             x=0.5, y=0.5, start=0.0, end=0.0, image="", opacity=1.0,
             glow=False, glow_color="#38BDF8", glow_size=18, gradient=False, color2="#38BDF8",
             anim_in="fade", anim_out="none", anim_dur=0.4)
    L.update(TEXT_PRESETS.get(kind, {}))
    return L


def _layer_active(L, t):
    a, b = float(L.get("start") or 0), float(L.get("end") or 0)
    if b > a:
        return a <= t <= b
    return t >= a


def render_layer(L: dict, W: int, H: int) -> QImage:
    img = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
    img.fill(0)
    k = min(W, H) / 1080.0
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    p.setRenderHint(QPainter.TextAntialiasing)
    cx, cy = float(L.get("x", 0.5)) * W, float(L.get("y", 0.5)) * H
    if L.get("type") == "image":
        src = QImage(str(STICKER_DIR / L.get("image", ""))) if L.get("image") else QImage()
        if not src.isNull():
            h = float(L.get("size", 160)) * k
            w = h * src.width() / max(1, src.height())
            p.setOpacity(float(L.get("opacity", 1.0)))
            p.drawImage(QRectF(cx - w / 2, cy - h / 2, w, h), src)
        p.end()
        return img
    px = max(6, int(float(L.get("size", 72)) * k))
    font = QFont(L.get("font") or "Cairo")
    font.setPixelSize(px)
    font.setBold(bool(L.get("bold")))
    fm = QFontMetricsF(font)
    lines = (L.get("text") or "").split("\n")
    widths = [fm.horizontalAdvance(x) for x in lines]
    lh = fm.height() * 1.05
    tw, th = (max(widths) if widths else 0), lh * len(lines)
    icon = QImage(str(STICKER_DIR / L["icon"])) if L.get("icon") else QImage()
    ih = fm.height() * 0.95 if not icon.isNull() else 0
    iw = ih * icon.width() / max(1, icon.height()) if not icon.isNull() else 0
    gap = px * 0.3 if iw else 0
    bw, bh = tw + iw + gap, max(th, ih)
    bx, by = cx - bw / 2, cy - bh / 2
    if L.get("icon_side", "right") == "right":
        tx, ix = bx, bx + tw + gap
    else:
        ix, tx = bx, bx + iw + gap
    if L.get("box"):
        pad = px * 0.35
        c = QColor(L.get("box_color", "#000000"))
        c.setAlphaF(max(0.0, min(1.0, float(L.get("box_opacity", 0.8)))))
        p.setPen(Qt.NoPen)
        p.setBrush(c)
        p.drawRoundedRect(QRectF(bx - pad, by - pad * 0.6, bw + 2 * pad, bh + 1.2 * pad), pad * 0.8, pad * 0.8)
    top = by + (bh - th) / 2

    def draw_lines(painter, color, dx=0.0, dy=0.0):
        painter.setFont(font)
        painter.setPen(QColor(color))
        for i, line in enumerate(lines):
            painter.drawText(QRectF(tx + dx - px, top + i * lh + dy, tw + 2 * px, lh),
                             Qt.AlignHCenter | Qt.AlignVCenter, line)

    def silhouette(offsets, color):
        """Text shape (emoji included) filled with one colour/brush, drawn at several offsets."""
        m = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
        m.fill(0)
        mp = QPainter(m)
        mp.setRenderHint(QPainter.Antialiasing)
        mp.setRenderHint(QPainter.TextAntialiasing)
        for dx, dy in offsets:
            draw_lines(mp, "#FFFFFF", dx, dy)
        mp.setCompositionMode(QPainter.CompositionMode_SourceIn)
        mp.fillRect(m.rect(), color if isinstance(color, (QBrush, QLinearGradient)) else QColor(color))
        mp.end()
        return m

    if L.get("shadow"):
        sh = silhouette([(px * 0.04, px * 0.07)], QColor(0, 0, 0, 210))
        small = sh.scaled(max(1, W // 6), max(1, H // 6), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        p.drawImage(QRectF(0, 0, W, H), small)
    if L.get("glow"):
        gs = max(2.0, float(L.get("glow_size", 18)) * k)
        gl = silhouette([(0, 0)], L.get("glow_color", "#38BDF8"))
        f_ = max(2, int(gs / 2))
        small = gl.scaled(max(1, W // f_), max(1, H // f_), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        for _ in range(2):
            p.drawImage(QRectF(0, 0, W, H), small)
    if L.get("outline") and float(L.get("outline_w", 0)) > 0:
        import math
        r = float(L["outline_w"]) * k
        offs = []
        for rad in (r, r * 0.5):
            for a in range(0, 360, 20):
                offs.append((rad * math.cos(math.radians(a)), rad * math.sin(math.radians(a))))
        p.drawImage(0, 0, silhouette(offs, L.get("outline_color", "#000000")))
    if L.get("gradient"):
        g = QLinearGradient(0, top, 0, top + th)
        c1, c2 = QColor(L.get("color", "#FFFFFF")), QColor(L.get("color2", "#38BDF8"))
        g.setColorAt(0.0, c1)
        g.setColorAt(0.42, c1.lighter(125))
        g.setColorAt(0.5, QColor(255, 255, 255))      # the shine line
        g.setColorAt(0.58, c2.lighter(115))
        g.setColorAt(1.0, c2)
        p.drawImage(0, 0, silhouette([(0, 0)], QBrush(g)))
    else:
        draw_lines(p, L.get("color", "#FFFFFF"))
    if not icon.isNull():
        p.drawImage(QRectF(ix, cy - ih / 2, iw, ih), icon)
    p.end()
    return img


def render_texts(layers, W, H, tmp, at=None) -> list:
    """-> [[png, start, end], ...]. With at=<seconds> only the layers visible then (whole clip)."""
    out = []
    for L in layers or []:
        if L.get("type") == "text" and not (L.get("text") or "").strip():
            continue
        if L.get("type") == "image" and not L.get("image"):
            continue
        if at is not None and not _layer_active(L, at):
            continue
        key = hashlib.sha1((json.dumps(L, sort_keys=True, ensure_ascii=False) + f"{W}x{H}").encode()).hexdigest()[:16]
        png = os.path.join(tmp, f"txt_{key}.png")
        if not os.path.exists(png):
            render_layer(L, W, H).save(png)
        if at is not None:
            out.append([png, 0, 0])
        else:
            out.append([png, float(L.get("start") or 0), float(L.get("end") or 0),
                        L.get("anim_in", "none"), L.get("anim_out", "none"), float(L.get("anim_dur", 0.4))])
    return out


def import_sticker(src: str) -> str:
    import re as _re
    import shutil as _sh
    pth = Path(src)
    STICKER_DIR.mkdir(parents=True, exist_ok=True)
    stem = _re.sub(r"[^A-Za-z0-9_\-]+", "_", pth.stem).strip("_") or "Sticker"
    name = f"{stem}{pth.suffix.lower() or '.png'}"
    i = 2
    while (STICKER_DIR / name).exists() and (STICKER_DIR / name).stat().st_size != pth.stat().st_size:
        name = f"{stem}_{i}{pth.suffix.lower()}"
        i += 1
    if not (STICKER_DIR / name).exists():
        _sh.copyfile(pth, STICKER_DIR / name)
    return name


# --------------------------------------------------------------------------
# Auto-caption drawing (Qt: perfect Arabic order + shaping, emoji in colour)
# --------------------------------------------------------------------------
AR_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]")
CAP_DEFAULT = dict(font="Cairo", size=84, bold=True, color="#FFFFFF", hl="#38BDF8", mode="word",
                   anim="pop", stroke=True, stroke_w=7, stroke_color="#000000", glow=False,
                   glow_color="#38BDF8", box=False, box_color="#000000", y=0.74, words=4, upper=False,
                   lang="ar", quality="fast", track=-1)


def _cursor_x(line, pos):
    r = line.cursorToX(pos)
    return r[0] if isinstance(r, (tuple, list)) else r


def render_caption(words, active, st, W, BH, k, scale=1.0, alpha=1.0) -> QImage:
    mode = st.get("mode", "word")
    if mode == "single" and 0 <= active < len(words):
        words, active = [words[active]], 0
    texts = [(w["w"].upper() if st.get("upper") else w["w"]) for w in words]
    text = " ".join(texts)
    rtl = bool(AR_RE.search(text))
    font = QFont(st.get("font") or "Cairo")
    font.setPixelSize(max(8, int(float(st.get("size", 84)) * k * scale)))
    font.setBold(bool(st.get("bold", True)))
    width = W * 0.86
    lay = QTextLayout(text, font)
    opt = QTextOption(Qt.AlignHCenter)
    opt.setTextDirection(Qt.RightToLeft if rtl else Qt.LeftToRight)
    opt.setWrapMode(QTextOption.WordWrap)
    lay.setTextOption(opt)
    lay.beginLayout()
    lines, y = [], 0.0
    while True:
        ln = lay.createLine()
        if not ln.isValid():
            break
        ln.setLineWidth(width)
        ln.setPosition(QPointF(0, y))
        y += ln.height()
        lines.append(ln)
    lay.endLayout()
    pos = QPointF((W - width) / 2, (BH - y) / 2)
    ranges, i = [], 0
    for tx in texts:
        ranges.append((i, i + len(tx)))
        i += len(tx) + 1

    def word_rects(idx):
        out = []
        if not (0 <= idx < len(ranges)):
            return out
        a, b = ranges[idx]
        for ln in lines:
            ls, le = ln.textStart(), ln.textStart() + ln.textLength()
            if b <= ls or a >= le:
                continue
            x1, x2 = _cursor_x(ln, max(a, ls)), _cursor_x(ln, min(b, le))
            out.append(QRectF(pos.x() + min(x1, x2), pos.y() + ln.y(), abs(x2 - x1), ln.height()))
        return out

    img = QImage(W, BH, QImage.Format_ARGB32_Premultiplied)
    img.fill(0)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.TextAntialiasing)
    px = font.pixelSize()

    def sil(offsets, color):
        m = QImage(W, BH, QImage.Format_ARGB32_Premultiplied)
        m.fill(0)
        mp = QPainter(m)
        mp.setRenderHint(QPainter.Antialiasing)
        mp.setPen(QColor("white"))
        for dx, dy in offsets:
            lay.draw(mp, pos + QPointF(dx, dy))
        mp.setCompositionMode(QPainter.CompositionMode_SourceIn)
        mp.fillRect(m.rect(), QColor(color))
        mp.end()
        return m

    if st.get("box"):
        r = QRectF()
        for ln in lines:
            nr = ln.naturalTextRect()
            r = r.united(QRectF(pos.x() + nr.x(), pos.y() + nr.y(), nr.width(), nr.height()))
        c = QColor(st.get("box_color", "#000000"))
        c.setAlpha(170)
        p.setPen(Qt.NoPen)
        p.setBrush(c)
        p.drawRoundedRect(r.adjusted(-px * 0.35, -px * 0.12, px * 0.35, px * 0.12), px * 0.3, px * 0.3)
    if mode == "box":
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(st.get("hl", "#38BDF8")))
        for r in word_rects(active):
            p.drawRoundedRect(r.adjusted(-px * 0.14, px * 0.02, px * 0.14, -px * 0.02), px * 0.2, px * 0.2)
    if st.get("glow"):
        g = sil([(0, 0)], st.get("glow_color", "#38BDF8"))
        f_ = max(2, int(px / 10))
        small = g.scaled(max(1, W // f_), max(1, BH // f_), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        p.drawImage(QRectF(0, 0, W, BH), small)
        p.drawImage(QRectF(0, 0, W, BH), small)
    if st.get("stroke", True) and float(st.get("stroke_w", 7)) > 0:
        import math
        r0 = float(st.get("stroke_w", 7)) * k * scale
        offs = [(rr * math.cos(math.radians(a)), rr * math.sin(math.radians(a)))
                for rr in (r0, r0 * 0.5) for a in range(0, 360, 20)]
        p.drawImage(0, 0, sil(offs, st.get("stroke_color", "#000000")))
    else:
        p.drawImage(0, 0, sil([(px * 0.03, px * 0.06)], QColor(0, 0, 0, 160)))
    p.setPen(QColor(st.get("color", "#FFFFFF")))
    lay.draw(p, pos)
    if mode == "word" and active >= 0:
        p.save()
        path = QPainterPath()
        for r in word_rects(active):
            path.addRect(r.adjusted(-2, -2, 2, 2))
        p.setClipPath(path)
        p.setPen(QColor(st.get("hl", "#38BDF8")))
        lay.draw(p, pos)
        p.restore()
    p.end()
    if alpha < 0.999:
        out = QImage(W, BH, QImage.Format_ARGB32_Premultiplied)
        out.fill(0)
        q = QPainter(out)
        q.setOpacity(alpha)
        q.drawImage(0, 0, img)
        q.end()
        return out
    return img


def _cap_band(st, W, H):
    BH = int(H * (0.30 if H > W else 0.36))
    Y = int(min(H - BH, max(0, float(st.get("y", 0.74)) * H - BH / 2)))
    return BH, Y


def _cap_states(ln, mode):
    ws = ln["words"]
    if mode == "line":
        return [(-1, ln["s"], ln["e"])]
    out = []
    for i, w in enumerate(ws):
        a = ln["s"] if (i == 0 and mode != "single") else w["s"]
        b = ws[i + 1]["s"] if i + 1 < len(ws) else ln["e"]
        out.append((i, a, max(b, a + 0.08)))
    return out


def caption_still(lines, st, W, H, t, tmp):
    """Full-frame PNG of the caption visible at output time t (or None)."""
    for ln in lines:
        if ln["s"] - 0.01 <= t <= ln["e"]:
            act = -1
            for i, a, b in _cap_states(ln, st.get("mode", "word")):
                if a <= t < b:
                    act = i
            if act < 0 and st.get("mode") in ("single",):
                act = 0
            BH, Y = _cap_band(st, W, H)
            k = min(W, H) / 1080.0
            band = render_caption(ln["words"], act, st, W, BH, k)
            full = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
            full.fill(0)
            q = QPainter(full)
            q.drawImage(0, Y, band)
            q.end()
            key = hashlib.sha1((json.dumps([ln, act, st], sort_keys=True, ensure_ascii=False)
                                + f"{W}x{H}").encode()).hexdigest()[:16]
            png = os.path.join(tmp, f"capstill_{key}.png")
            full.save(png)
            return png
    return None


def build_caption_stream(lines, st, W, H, total, tmp, key, progress=None):
    """Draw every caption state (+ a few pop/fade frames) and write an ffconcat list.
    -> [ffconcat_path, band_y] for engine.caption_chain."""
    if not lines:
        return []
    BH, Y = _cap_band(st, W, H)
    k = min(W, H) / 1080.0
    d = os.path.join(tmp, f"cap_{key}")
    os.makedirs(d, exist_ok=True)
    cache = {}

    def get(words, act, sc=1.0, al=1.0):
        ck = (tuple(w["w"] for w in words), act, round(sc, 2), round(al, 2))
        if ck not in cache:
            path = os.path.join(d, f"c{len(cache):05d}.png")
            render_caption(words, act, st, W, BH, k, sc, al).save(path)
            cache[ck] = path
        return cache[ck]

    blank = os.path.join(d, "blank.png")
    bi = QImage(W, BH, QImage.Format_ARGB32_Premultiplied)
    bi.fill(0)
    bi.save(blank)
    entries, t = [], 0.0
    step = 1 / 30
    mode, anim = st.get("mode", "word"), st.get("anim", "pop")
    for n, ln in enumerate(lines):
        if progress:
            progress(n / max(1, len(lines)))
        for si, (act, a, b) in enumerate(_cap_states(ln, mode)):
            a = max(a, t)
            if b <= a + 0.01:
                continue
            if a > t + 0.001:
                entries.append((blank, a - t))
                t = a
            first = si == 0 or mode == "single"
            frames = []
            if first and anim == "pop":
                frames = [(0.72, 1.0), (0.9, 1.0), (1.07, 1.0), (1.03, 1.0)]
            elif first and anim == "fade":
                frames = [(1.0, 0.3), (1.0, 0.6), (1.0, 0.85)]
            elif anim == "pop" and mode in ("word", "box"):
                frames = [(1.04, 1.0)]
            for sc, al in frames:
                if t + step >= b - 0.02:
                    break
                entries.append((get(ln["words"], act, sc, al), step))
                t += step
            entries.append((get(ln["words"], act), b - t))
            t = b
    if total > t:
        entries.append((blank, total - t))
    lst = os.path.join(d, "list.ffconcat")
    with open(lst, "w", encoding="utf-8") as fh:
        fh.write("ffconcat version 1.0\n")
        for path, dur in entries:
            pp = Path(path).as_posix().replace("'", "'\\''")
            fh.write(f"file '{pp}'\nduration {max(0.001, dur):.4f}\n")
        pp = Path(entries[-1][0]).as_posix().replace("'", "'\\''")
        fh.write(f"file '{pp}'\n")
    return [lst, Y]


# --------------------------------------------------------------------------
# Guided tour
# --------------------------------------------------------------------------
class TourOverlay(QWidget):
    def __init__(self, win, steps):
        super().__init__(win)
        self.win, self.steps, self.i = win, steps, 0
        self.hole = None
        self.setGeometry(win.rect())
        self.setFocusPolicy(Qt.StrongFocus)
        self.bubble = QFrame(self, objectName="Bubble")
        self.bubble.setFixedWidth(360)
        bl = QVBoxLayout(self.bubble)
        bl.setContentsMargins(18, 16, 18, 14)
        bl.setSpacing(8)
        top = QHBoxLayout()
        self.b_title = QLabel(objectName="BubbleTitle")
        self.b_count = QLabel(objectName="Muted")
        top.addWidget(self.b_title, 1)
        top.addWidget(self.b_count)
        bl.addLayout(top)
        self.b_body = QLabel(objectName="BubbleBody")
        self.b_body.setWordWrap(True)
        bl.addWidget(self.b_body)
        row = QHBoxLayout()
        self.b_skip = QPushButton("إنهاء الشرح", objectName="Chip")
        self.b_prev = QPushButton("→ السابق", objectName="Chip")
        self.b_next = QPushButton("التالي ←", objectName="Primary")
        self.b_next.setStyleSheet("padding:8px 18px;font-size:13px;")
        self.b_skip.clicked.connect(self.finish)
        self.b_prev.clicked.connect(lambda: self.go(self.i - 1))
        self.b_next.clicked.connect(lambda: self.go(self.i + 1))
        row.addWidget(self.b_next)
        row.addWidget(self.b_prev)
        row.addStretch(1)
        row.addWidget(self.b_skip)
        bl.addLayout(row)
        win.installEventFilter(self)
        self.show()
        self.raise_()
        self.setFocus()
        self.go(0)

    def eventFilter(self, obj, ev):
        if obj is self.win and ev.type() == ev.Type.Resize:
            self.setGeometry(self.win.rect())
            QTimer.singleShot(0, self._place)
        return False

    def go(self, i):
        if i >= len(self.steps):
            return self.finish()
        self.i = max(0, i)
        st = self.steps[self.i]
        if "page" in st:
            self.win.set_page(st["page"])
        w = st["w"]()
        if w is not None:
            par = w.parentWidget()
            while par is not None:
                if isinstance(par, QScrollArea):
                    par.ensureWidgetVisible(w, 0, 30)
                    break
                par = par.parentWidget()
        self.b_title.setText(st["title"])
        self.b_body.setText(st["text"])
        self.b_count.setText(f"{self.i + 1} / {len(self.steps)}")
        self.b_prev.setEnabled(self.i > 0)
        self.b_next.setText("يلا نبدأ! ✓" if self.i == len(self.steps) - 1 else "التالي ←")
        QTimer.singleShot(80, self._place)

    def _place(self):
        st = self.steps[self.i]
        w = st["w"]()
        self.bubble.adjustSize()
        bw, bh = self.bubble.width(), self.bubble.height()
        W, H = self.width(), self.height()
        if w is None or not w.isVisible():
            self.hole = None
            self.bubble.move(int((W - bw) / 2), int((H - bh) / 2))
        else:
            tl = w.mapTo(self.win, QPoint(0, 0))
            r = QRectF(tl.x(), tl.y(), w.width(), w.height()).adjusted(-6, -6, 6, 6)
            self.hole = r
            if r.bottom() + bh + 16 < H:
                y = r.bottom() + 14
            elif r.top() - bh - 16 > 0:
                y = r.top() - bh - 14
            else:
                y = r.center().y() - bh / 2
            x = r.center().x() - bw / 2
            if r.height() > H * 0.55:  # tall target: put the bubble beside it
                y = r.center().y() - bh / 2
                x = r.left() - bw - 16 if r.left() - bw - 16 > 0 else r.right() + 16
            self.bubble.move(int(min(max(12, x), W - bw - 12)), int(min(max(12, y), H - bh - 12)))
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        full = QPainterPath()
        full.addRect(QRectF(self.rect()))
        if self.hole:
            hp = QPainterPath()
            hp.addRoundedRect(self.hole, 12, 12)
            full = full.subtracted(hp)
        p.fillPath(full, QColor(0, 0, 0, 175))
        if self.hole:
            for i, a in ((6, 40), (3, 90), (0, 255)):
                c = QColor(ACCENT)
                c.setAlpha(a)
                p.setPen(QPen(c, 2 + i))
                p.setBrush(Qt.NoBrush)
                p.drawRoundedRect(self.hole.adjusted(-i / 2, -i / 2, i / 2, i / 2), 12, 12)

    def mousePressEvent(self, e):
        e.accept()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.finish()
        elif e.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.go(self.i + 1)

    def finish(self):
        self.win.removeEventFilter(self)
        self.hide()
        self.deleteLater()
        self.win.tour = None


class Backdrop(QWidget):
    """Night-sky window background: navy gradient, ice glows and a faint star field."""

    def __init__(self, *a):
        super().__init__(*a)
        import random
        rnd = random.Random(7)
        self.stars = [(rnd.random(), rnd.random(), rnd.choice((0.8, 1.0, 1.3, 1.8)), rnd.randint(25, 110))
                      for _ in range(150)]

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        bg = QLinearGradient(0, 0, 0, h)
        bg.setColorAt(0, QColor("#071226"))
        bg.setColorAt(1, QColor("#03070F"))
        p.fillRect(self.rect(), QBrush(bg))
        p.setPen(Qt.NoPen)
        for (x, y, r, a) in self.stars:
            c = QColor(200, 235, 255, a)
            p.setBrush(c)
            p.drawEllipse(QPointF(x * w, y * h), r, r)
        for (cx, cy, r, col, a) in ((0.12 * w, -0.1 * h, 0.55 * w, ACCENT, 52),
                                    (0.95 * w, 1.05 * h, 0.5 * w, ICE_DEEP, 40),
                                    (0.55 * w, 0.45 * h, 0.40 * w, NAVY, 70)):
            g = QRadialGradient(QPointF(cx, cy), r)
            c = QColor(col)
            c.setAlpha(a)
            g.setColorAt(0, c)
            c2 = QColor(col)
            c2.setAlpha(0)
            g.setColorAt(1, c2)
            p.fillRect(self.rect(), QBrush(g))


class GradientTitle(QWidget):
    def __init__(self, text, size=23):
        super().__init__()
        self.text = text
        self.f = QFont(QApplication.font())
        self.f.setPointSize(size)
        self.f.setBold(True)
        fm = QFontMetrics(self.f)
        self.setFixedSize(fm.horizontalAdvance(text) + 8, fm.height() + 4)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        g = QLinearGradient(0, 0, self.width(), 0)
        g.setColorAt(0, QColor("#FFFFFF"))
        g.setColorAt(0.55, QColor("#BDEBFF"))
        g.setColorAt(1, QColor(ACCENT))
        path = QPainterPath()
        fm = QFontMetrics(self.f)
        path.addText(QPointF(4, fm.ascent() + 2), self.f, self.text)
        p.fillPath(path, QBrush(g))


class Toggle(QAbstractButton):
    """Animated on/off switch."""

    def __init__(self, text=""):
        super().__init__()
        self.setCheckable(True)
        self.setText(text)
        self._t = 0.0
        self.setCursor(Qt.PointingHandCursor)
        self.anim = QPropertyAnimation(self, b"knob", self)
        self.anim.setDuration(170)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)
        self.toggled.connect(self._animate)

    def _animate(self, on):
        self.anim.stop()
        self.anim.setStartValue(self._t)
        self.anim.setEndValue(1.0 if on else 0.0)
        self.anim.start()

    def set_now(self, on: bool):
        self.blockSignals(True)
        self.setChecked(on)
        self.blockSignals(False)
        self._t = 1.0 if on else 0.0
        self.update()

    def _get(self):
        return self._t

    def _set(self, v):
        self._t = v
        self.update()

    knob = Property(float, _get, _set)

    def sizeHint(self):
        fm = self.fontMetrics()
        return QSize(56 + fm.horizontalAdvance(self.text()), max(28, fm.height() + 8))

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rtl = self.layoutDirection() == Qt.RightToLeft
        tw, th = 42, 22
        y = (self.height() - th) / 2
        x = self.width() - tw - 2 if rtl else 2
        track = QRectF(x, y, tw, th)
        off, on = QColor(255, 255, 255, 30), QColor(ACCENT)
        c = QColor(int(off.red() + (on.red() - off.red()) * self._t),
                   int(off.green() + (on.green() - off.green()) * self._t),
                   int(off.blue() + (on.blue() - off.blue()) * self._t),
                   int(off.alpha() + (255 - off.alpha()) * self._t))
        p.setPen(Qt.NoPen)
        p.setBrush(c)
        p.drawRoundedRect(track, th / 2, th / 2)
        kx = x + 3 + (tw - th) * (self._t if not rtl else 1 - self._t)
        p.setBrush(QColor("white"))
        p.drawEllipse(QRectF(kx, y + 3, th - 6, th - 6))
        p.setPen(QColor("#E8F0FA") if self.isEnabled() else QColor("#4D5E78"))
        tr = QRectF(0, 0, self.width() - tw - 12, self.height()) if rtl else \
            QRectF(tw + 12, 0, self.width() - tw - 12, self.height())
        p.drawText(tr, (Qt.AlignRight if rtl else Qt.AlignLeft) | Qt.AlignVCenter, self.text())


class LabeledSlider(QWidget):
    changed = Signal()

    def __init__(self, title, vmin, vmax, default, scale=100, fmt=None, tip=""):
        super().__init__()
        self.scale, self.default = scale, default
        self.fmt = fmt or (lambda v: f"{v:.2f}")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(3)
        top = QHBoxLayout()
        self.title = QLabel(title)
        self.val = QLabel(objectName="Value")
        self.val.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        top.addWidget(self.title)
        top.addStretch(1)
        top.addWidget(self.val)
        self.rst = QToolButton(objectName="Reset")
        self.rst.setText("↺")
        self.rst.setCursor(Qt.PointingHandCursor)
        self.rst.setToolTip("رجّع القيمة الأساسية")
        self.rst.clicked.connect(self.reset)
        top.addWidget(self.rst)
        lay.addLayout(top)
        self.s = QSlider(Qt.Horizontal)
        self.s.setLayoutDirection(Qt.LeftToRight)
        self.s.setRange(int(round(vmin * scale)), int(round(vmax * scale)))
        self.s.valueChanged.connect(self._on)
        lay.addWidget(self.s)
        self.setToolTip((tip + "\n" if tip else "") + "دبل كليك يرجع القيمة الافتراضية")
        self.setValue(default)

    def _on(self, _):
        self.val.setText(self.fmt(self.value()))
        self._dirty()
        self.changed.emit()

    def _dirty(self):
        if hasattr(self, "rst"):
            self.rst.setEnabled(self.s.value() != int(round(float(self.default) * self.scale)))

    def reset(self):
        self.setValue(self.default)

    def value(self) -> float:
        return self.s.value() / self.scale

    def setValue(self, v: float, silent=False):
        if silent:
            self.s.blockSignals(True)
        self.s.setValue(int(round(float(v) * self.scale)))
        self.val.setText(self.fmt(self.value()))
        self._dirty()
        if silent:
            self.s.blockSignals(False)

    def mouseDoubleClickEvent(self, e):
        self.reset()


# --------------------------------------------------------------------------
# Preview widgets
# --------------------------------------------------------------------------
class CompareView(QWidget):
    """Before / after with a draggable divider."""

    def __init__(self):
        super().__init__()
        self.before: QPixmap | None = None
        self.after: QPixmap | None = None
        self.ratio = 0.5
        self.busy = False
        self.guard = None          # normalized facecam rect to outline (protected area)
        self.compare = True
        self.title = "اسحب مقاطعك هنا"
        self.sub = "أو اضغط «إضافة مقاطع» — MP4, MKV, MOV"
        self.setMinimumSize(420, 280)
        self.setMouseTracking(True)
        self.setLayoutDirection(Qt.LeftToRight)

    def set_images(self, before, after):
        self.before, self.after = before, after
        self.update()

    def _target(self) -> QRectF:
        pm = self.after or self.before
        r = QRectF(self.rect()).adjusted(10, 10, -10, -10)
        if not pm or pm.isNull():
            return r
        a = pm.width() / pm.height()
        if r.width() / r.height() > a:
            w = r.height() * a
            return QRectF(r.center().x() - w / 2, r.top(), w, r.height())
        h = r.width() / a
        return QRectF(r.left(), r.center().y() - h / 2, r.width(), h)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        t = self._target()
        if not self.after:
            self._empty(p, t)
            return
        # soft shadow
        p.setPen(Qt.NoPen)
        for i in range(8, 0, -2):
            c = QColor(0, 0, 0, 14)
            p.setBrush(c)
            p.drawRoundedRect(t.adjusted(-i, -i + 4, i, i + 4), 16 + i, 16 + i)
        path = QPainterPath()
        path.addRoundedRect(t, 14, 14)
        p.save()
        p.setClipPath(path)
        p.drawPixmap(t, self.after, QRectF(self.after.rect()))
        x = t.left() + t.width() * self.ratio
        show_cmp = self.compare and self.before and not self.before.isNull()
        if show_cmp:
            p.save()
            p.setClipRect(QRectF(t.left(), t.top(), x - t.left(), t.height()), Qt.IntersectClip)
            p.drawPixmap(t, self.before, QRectF(self.before.rect()))
            p.restore()
        if self.guard:
            gx, gy, gw, gh = self.guard
            gr = QRectF(t.left() + gx * t.width(), t.top() + gy * t.height(),
                        gw * t.width(), gh * t.height())
            pen = QPen(QColor(GOOD), 2, Qt.DashLine)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(gr, 6, 6)
            self._tag(p, QPointF(gr.center().x(), gr.bottom() - 32), "🔒 الفيس كام محمي", "#064E3BDD",
                      center=True)
        p.restore()
        if show_cmp:
            p.setPen(QPen(QColor("white"), 2))
            p.drawLine(QPointF(x, t.top()), QPointF(x, t.bottom()))
            g = QLinearGradient(x - 16, 0, x + 16, 0)
            g.setColorAt(0, QColor(ACCENT))
            g.setColorAt(1, QColor(ACCENT2))
            p.setBrush(QBrush(g))
            p.setPen(QPen(QColor("white"), 2))
            p.drawEllipse(QPointF(x, t.center().y()), 17, 17)
            p.setPen(QColor("white"))
            f = p.font()
            f.setPointSize(11)
            f.setBold(True)
            p.setFont(f)
            p.drawText(QRectF(x - 17, t.center().y() - 17, 34, 34), Qt.AlignCenter, "⇆")
            self._tag(p, QPointF(t.left() + 12, t.top() + 12), "قبل", "#000000B0")
            self._tag(p, QPointF(t.right() - 12, t.top() + 12), "بعد ✨", ACCENT + "E6", right=True)
        if self.busy:
            self._tag(p, QPointF(t.center().x(), t.bottom() - 42), "⚡ جاري التحديث…", "#000000B0",
                      center=True)

    def _empty(self, p, t):
        r = t.adjusted(14, 14, -14, -14)
        p.setPen(QPen(QColor(255, 255, 255, 40), 2, Qt.DashLine))
        p.setBrush(QColor(255, 255, 255, 6))
        p.drawRoundedRect(r, 20, 20)
        c = r.center()
        g = QLinearGradient(c.x() - 40, c.y() - 80, c.x() + 40, c.y())
        g.setColorAt(0, QColor(ACCENT))
        g.setColorAt(1, QColor(ACCENT2))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(g))
        p.drawRoundedRect(QRectF(c.x() - 36, c.y() - 92, 72, 72), 22, 22)
        p.setPen(QColor("white"))
        f = p.font()
        f.setPointSize(26)
        p.setFont(f)
        p.drawText(QRectF(c.x() - 36, c.y() - 92, 72, 72), Qt.AlignCenter, "🎬")
        f.setPointSize(15)
        f.setBold(True)
        p.setFont(f)
        p.drawText(QRectF(r.left(), c.y() - 6, r.width(), 30), Qt.AlignCenter, self.title)
        f.setPointSize(11)
        f.setBold(False)
        p.setFont(f)
        p.setPen(QColor("#8496B0"))
        p.drawText(QRectF(r.left(), c.y() + 26, r.width(), 24), Qt.AlignCenter, self.sub)

    def _tag(self, p, pt, text, bg, right=False, center=False):
        f = p.font()
        f.setBold(True)
        f.setPointSize(10)
        p.setFont(f)
        w = p.fontMetrics().horizontalAdvance(text) + 22
        x = pt.x() - w if right else (pt.x() - w / 2 if center else pt.x())
        r = QRectF(x, pt.y(), w, 28)
        p.setPen(Qt.NoPen)
        c = QColor(bg[:7])
        if len(bg) > 7:
            c.setAlpha(int(bg[7:], 16))
        p.setBrush(c)
        p.drawRoundedRect(r, 9, 9)
        p.setPen(QColor("white"))
        p.drawText(r, Qt.AlignCenter, text)

    def _drag(self, e):
        t = self._target()
        if t.width() > 0:
            self.ratio = min(1, max(0, (e.position().x() - t.left()) / t.width()))
            self.update()

    def mousePressEvent(self, e):
        if self.compare:
            self._drag(e)

    def mouseMoveEvent(self, e):
        if self.compare and e.buttons() & Qt.LeftButton:
            self._drag(e)


class RectPicker(QWidget):
    def __init__(self, pm: QPixmap, rect):
        super().__init__()
        self.pm = pm
        self.r = list(rect)
        self.start = None
        self.setMinimumSize(800, 450)
        self.setCursor(Qt.CrossCursor)
        self.setLayoutDirection(Qt.LeftToRight)

    def _target(self):
        r = QRectF(self.rect())
        a = self.pm.width() / max(1, self.pm.height())
        if r.width() / r.height() > a:
            w = r.height() * a
            return QRectF(r.center().x() - w / 2, 0, w, r.height())
        h = r.width() / a
        return QRectF(0, r.center().y() - h / 2, r.width(), h)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setRenderHint(QPainter.Antialiasing)
        t = self._target()
        p.drawPixmap(t, self.pm, QRectF(self.pm.rect()))
        sel = QRectF(t.left() + self.r[0] * t.width(), t.top() + self.r[1] * t.height(),
                     self.r[2] * t.width(), self.r[3] * t.height())
        dim = QPainterPath()
        dim.addRect(t)
        hole = QPainterPath()
        hole.addRect(sel)
        p.fillPath(dim.subtracted(hole), QColor(0, 0, 0, 150))
        p.setPen(QPen(QColor(ACCENT2), 3))
        p.setBrush(Qt.NoBrush)
        p.drawRect(sel)
        p.setPen(QColor("white"))
        p.drawText(sel.adjusted(6, 4, 0, 0), Qt.AlignLeft | Qt.AlignTop, "🎥 الفيس كام")

    def _norm(self, pos):
        t = self._target()
        return (min(1, max(0, (pos.x() - t.left()) / t.width())),
                min(1, max(0, (pos.y() - t.top()) / t.height())))

    def mousePressEvent(self, e):
        self.start = self._norm(e.position())

    def mouseMoveEvent(self, e):
        if self.start:
            x2, y2 = self._norm(e.position())
            x1, y1 = self.start
            self.r = [min(x1, x2), min(y1, y2), max(0.02, abs(x2 - x1)), max(0.02, abs(y2 - y1))]
            self.update()

    def mouseReleaseEvent(self, e):
        self.start = None


class SpeedCurveEditor(QWidget):
    """Draw / drag a speed ramp. x = time across the slow-mo window, y = speed (log scale)."""
    changed = Signal()
    LO, HI = 0.08, 2.5

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(520, 230)
        self.setMouseTracking(True)
        self.pts = [(0.0, 1.0), (0.4, 0.3), (1.0, 1.0)]
        self.fn = None          # callable(u) -> speed, for presets drawn exactly
        self.drag = -1
        self.hover = -1
        self.kill_u = 0.4

    def set_curve(self, pts, fn=None):
        self.pts = sorted((float(a), float(b)) for a, b in pts)
        self.fn = fn
        self.update()

    def _r(self):
        return QRectF(44, 14, self.width() - 58, self.height() - 40)

    def _y(self, sp):
        r = self._r()
        k = (math.log(max(self.LO, min(self.HI, sp))) - math.log(self.LO)) / (math.log(self.HI) - math.log(self.LO))
        return r.bottom() - k * r.height()

    def _sp(self, y):
        r = self._r()
        k = min(1.0, max(0.0, (r.bottom() - y) / r.height()))
        return math.exp(math.log(self.LO) + k * (math.log(self.HI) - math.log(self.LO)))

    def _xy(self, u, sp):
        r = self._r()
        return QPointF(r.left() + u * r.width(), self._y(sp))

    def speed(self, u):
        return self.fn(u) if self.fn else E.curve_speed("custom", u, 0.5, self.pts)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = self._r()
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 8))
        p.drawRoundedRect(r.adjusted(-6, -6, 6, 6), 12, 12)
        f = p.font()
        f.setPointSizeF(8.5)
        p.setFont(f)
        for sp, lab in ((2.0, "×2"), (1.0, "عادي"), (0.5, "50%"), (0.25, "25%"), (0.1, "10%")):
            y = self._y(sp)
            p.setPen(QPen(QColor(255, 255, 255, 60 if sp == 1.0 else 22), 1, Qt.SolidLine if sp == 1.0 else Qt.DashLine))
            p.drawLine(QPointF(r.left(), y), QPointF(r.right(), y))
            p.setPen(QColor(255, 255, 255, 120))
            p.drawText(QRectF(0, y - 8, 40, 16), Qt.AlignRight | Qt.AlignVCenter, lab)
        kx = r.left() + self.kill_u * r.width()
        p.setPen(QPen(QColor(BAD), 1.4, Qt.DashLine))
        p.drawLine(QPointF(kx, r.top()), QPointF(kx, r.bottom()))
        p.setPen(QColor(BAD))
        p.drawText(QRectF(kx - 40, r.bottom() + 4, 80, 16), Qt.AlignCenter, "💥 لحظة الكل")
        path = QPainterPath()
        N = 120
        for j in range(N + 1):
            u = j / N
            pt = self._xy(u, self.speed(u))
            path.moveTo(pt) if j == 0 else path.lineTo(pt)
        fill = QPainterPath(path)
        fill.lineTo(QPointF(r.right(), r.bottom()))
        fill.lineTo(QPointF(r.left(), r.bottom()))
        fill.closeSubpath()
        g = QLinearGradient(0, r.top(), 0, r.bottom())
        g.setColorAt(0, QColor(56, 189, 248, 70))
        g.setColorAt(1, QColor(56, 189, 248, 0))
        p.fillPath(fill, g)
        p.setPen(QPen(QColor(ACCENT2), 2.6))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        for i, (u, sp) in enumerate(self.pts):
            c = self._xy(u, sp)
            on = i in (self.drag, self.hover)
            p.setPen(QPen(QColor(INK), 2))
            p.setBrush(QColor(ACCENT if not on else "#FFFFFF"))
            p.drawEllipse(c, 7 if on else 6, 7 if on else 6)
        p.setPen(QColor(255, 255, 255, 110))
        p.drawText(QRectF(r.left(), r.bottom() + 4, 120, 16), Qt.AlignLeft, "بداية السلو")
        p.drawText(QRectF(r.right() - 120, r.bottom() + 4, 120, 16), Qt.AlignRight, "نهاية السلو")

    def _hit(self, pos):
        for i, (u, sp) in enumerate(self.pts):
            if (self._xy(u, sp) - QPointF(pos)).manhattanLength() < 14:
                return i
        return -1

    def _to_custom(self):
        if self.fn:
            self.fn = None

    def mousePressEvent(self, e):
        i = self._hit(e.position())
        if e.button() == Qt.RightButton:
            if 0 < i < len(self.pts) - 1:
                self._to_custom()
                self.pts.pop(i)
                self.changed.emit()
                self.update()
            return
        if i < 0:
            r = self._r()
            u = min(0.99, max(0.01, (e.position().x() - r.left()) / r.width()))
            self._to_custom()
            self.pts.append((u, self._sp(e.position().y())))
            self.pts.sort()
            i = self._hit(e.position())
        self.drag = i
        self.changed.emit()
        self.update()

    def mouseMoveEvent(self, e):
        if self.drag < 0:
            h = self._hit(e.position())
            if h != self.hover:
                self.hover = h
                self.setCursor(Qt.PointingHandCursor if h >= 0 else Qt.CrossCursor)
                self.update()
            return
        r = self._r()
        self._to_custom()
        u = (e.position().x() - r.left()) / r.width()
        i = self.drag
        if i == 0:
            u = 0.0
        elif i == len(self.pts) - 1:
            u = 1.0
        else:
            u = min(self.pts[i + 1][0] - 0.02, max(self.pts[i - 1][0] + 0.02, u))
        self.pts[i] = (u, round(self._sp(e.position().y()), 3))
        self.changed.emit()
        self.update()

    def mouseReleaseEvent(self, _):
        self.drag = -1
        self.update()


class SlowMoDialog(QDialog):
    """Speed-ramp slow motion: pick a curve or draw your own, how slow, how long, how smooth."""

    def __init__(self, parent, seg: dict):
        super().__init__(parent)
        self.setWindowTitle("السلو موشن — كيرف السرعة")
        self.seg = {k: v for k, v in seg.items() if k in ("start", "end")}
        self.fx = dict(seg.get("fx") or {})
        lay = QVBoxLayout(self)
        lay.setSpacing(12)
        head = QLabel("🐢 اختر كيرف جاهز أو ارسم كيرفك: اسحب النقاط • كليك يضيف نقطة • كليك يمين يحذفها",
                      objectName="Hint")
        head.setWordWrap(True)
        lay.addWidget(head)
        grid = QGridLayout()
        grid.setSpacing(6)
        self.curve_btns = {}
        bg = QButtonGroup(self)
        bg.setExclusive(True)
        for n, (k, lab) in enumerate(E.SPEED_CURVES):
            b = QPushButton(lab, objectName="Chip")
            b.setCheckable(True)
            b.setMinimumHeight(34)
            b.clicked.connect(lambda _=False, k=k: self._pick(k))
            bg.addButton(b)
            self.curve_btns[k] = b
            grid.addWidget(b, n // 4, n % 4)
        lay.addLayout(grid)
        self.ed = SpeedCurveEditor()
        self.ed.changed.connect(self._edited)
        lay.addWidget(self.ed, 1)
        form = QGridLayout()
        form.setHorizontalSpacing(12)
        self.speed_sl = QSlider(Qt.Horizontal)
        self.speed_sl.setRange(10, 90)
        self.speed_sl.setValue(int(round(E.slow_speed(self.fx) * 100)))
        self.speed_lbl = QLabel()
        self.len_sl = QSlider(Qt.Horizontal)
        self.len_sl.setRange(4, 40)
        self.len_sl.setValue(int(round(float(self.fx.get("slow_len") or 1.1) * 10)))
        self.len_lbl = QLabel()
        form.addWidget(QLabel("أبطأ سرعة"), 0, 0)
        form.addWidget(self.speed_sl, 0, 1)
        form.addWidget(self.speed_lbl, 0, 2)
        form.addWidget(QLabel("طول السلو"), 1, 0)
        form.addWidget(self.len_sl, 1, 1)
        form.addWidget(self.len_lbl, 1, 2)
        form.addWidget(QLabel("النعومة"), 2, 0)
        sm_row = QHBoxLayout()
        self.sm_group = QButtonGroup(self)
        for j, (k, lab, tip) in enumerate((
                ("flow", "فلو ناعم (Optical Flow)", "يخترع فريمات بين الفريمات — أنعم شي بس أبطأ بالتصدير"),
                ("blend", "دمج فريمات", "يمزج الفريمات — سريع ونعومته متوسطة"),
                ("none", "بدون", "يكرر الفريمات — شكل ستب موشن"))):
            b = QPushButton(lab, objectName="Chip")
            b.setCheckable(True)
            b.setToolTip(tip)
            b.setChecked(k == self.fx.get("slow_smooth", "flow"))
            self.sm_group.addButton(b, j)
            sm_row.addWidget(b)
        self._sm_keys = ["flow", "blend", "none"]
        form.addLayout(sm_row, 2, 1, 1, 2)
        lay.addLayout(form)
        self.info = QLabel(objectName="Muted")
        lay.addWidget(self.info)
        btns = QHBoxLayout()
        self.all_cb = QCheckBox("طبّق نفس السلو على كل اللقطات")
        btns.addWidget(self.all_cb)
        btns.addStretch(1)
        off = QPushButton("شيل السلو", objectName="Danger")
        off.clicked.connect(self._off)
        ok = QPushButton("تم ✓", objectName="Primary")
        ok.clicked.connect(self._ok)
        cancel = QPushButton("إلغاء")
        cancel.clicked.connect(self.reject)
        for b in (off, cancel, ok):
            btns.addWidget(b)
        lay.addLayout(btns)
        self.speed_sl.valueChanged.connect(self._sliders)
        self.len_sl.valueChanged.connect(self._sliders)
        self.removed = False
        cur = self.fx.get("slow_curve") or "smooth"
        if cur == "custom" and self.fx.get("slow_points"):
            self.curve_btns["custom"].setChecked(True)
            self.curve = "custom"
            self.ed.set_curve(self.fx["slow_points"])
        else:
            self._pick(cur if cur in self.curve_btns else "smooth")
        self._sliders()
        self.resize(720, 640)

    def _s(self):
        return self.speed_sl.value() / 100

    def _pick(self, k):
        self.curve = k
        self.curve_btns[k].setChecked(True)
        s = self._s()
        if k == "custom":
            if not self.fx.get("slow_points"):
                self.ed.set_curve(E.curve_points("hero", s))
            else:
                self.ed.set_curve(self.fx["slow_points"])
        else:
            self.ed.set_curve(E.curve_points(k, s), lambda u, k=k: E.curve_speed(k, u, self._s()))
        self._refresh()

    def _edited(self):
        self.ed.fn = None
        if self.curve != "custom":
            self.curve = "custom"
            self.curve_btns["custom"].setChecked(True)
        self._refresh()

    def _sliders(self):
        self.speed_lbl.setText(f"{self.speed_sl.value()}%")
        self.len_lbl.setText(f"{self.len_sl.value() / 10:.1f} ث")
        if self.curve != "custom":
            self.ed.set_curve(E.curve_points(self.curve, self._s()), self.ed.fn)
        self._refresh()

    def result_fx(self):
        fx = dict(self.fx)
        fx.update(slow=True, slow_curve=self.curve, slow_speed=self._s(), slow_len=self.len_sl.value() / 10,
                  slow_smooth=self._sm_keys[max(0, self.sm_group.checkedId())])
        if self.curve == "custom":
            fx["slow_points"] = [(round(u, 3), round(v, 3)) for u, v in self.ed.pts]
        return fx

    def _refresh(self):
        seg = dict(self.seg, fx=self.result_fx())
        d = max(0.2, float(seg["end"]) - float(seg["start"]))
        t0, A, B, extra = E.seg_timing(seg)
        self.ed.kill_u = (t0 - A) / (B - A) if B - A > 0.05 else 0.4
        self.ed.update()
        self.info.setText(f"السلو ياخذ {B - A:.1f} ث من اللقطة ويطلع {B - A + extra:.1f} ث • "
                          f"اللقطة كلها تصير {d + extra:.1f} ث")

    def _off(self):
        self.removed = True
        self.accept()

    def _ok(self):
        self.accept()



class LayoutCanvas(QWidget):
    """Custom layout designer: drag / resize the gameplay box and the facecam on a 9:16 frame."""
    changed = Signal()
    SNAP = 0.018

    def __init__(self):
        super().__init__()
        self.setMinimumSize(300, 420)
        self.setMouseTracking(True)
        self.setLayoutDirection(Qt.LeftToRight)
        self.src = None            # QImage of the clip frame
        self.bg = None
        self.face = [0.7, 0.05, 0.28, 0.28]
        self.ov = None             # QImage of the streamer's frame (PNG/WEBM)
        self.hole = [0, 0, 1, 1]
        self.zoom, self.center = 1.0, 0.5
        self.game = [0.0, 0.34, 1.0, 0.42]
        self.cam = [0.5, 0.06, 0.5]     # centre x, top y, width (fractions of the frame)
        self.cam_on = True
        self.sel = "cam"
        self.drag = None
        self.guides = []

    # ---- data
    def set_source(self, img, face, ov=None, hole=None, zoom=1.0, center=0.5):
        self.src = img if img is not None and not img.isNull() else None
        self.face = list(face or self.face)
        self.ov = ov if ov is not None and not ov.isNull() else None
        self.hole = list(hole) if hole and len(hole) == 4 else [0, 0, 1, 1]
        self.zoom, self.center = zoom, center
        self.bg = None
        if self.src is not None:
            small = self.src.scaled(27, 48, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            self.bg = small.scaled(540, 960, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        self.update()

    def cam_aspect(self):
        """height / width of the cam box (frame units are 1080 x 1920)."""
        if self.ov is not None:
            return self.ov.height() / max(1, self.ov.width())
        if self.src is not None:
            fw, fh = self.face[2] * self.src.width(), self.face[3] * self.src.height()
            return fh / max(1.0, fw)
        return 0.75

    def _cam_rect_n(self):
        cx, top, w = self.cam
        h = w * self.cam_aspect() * 1080 / 1920
        x = min(1 - w, max(0.0, cx - w / 2))
        y = min(1 - h, max(0.0, top))
        return [x, y, w, h]

    # ---- geometry
    def _frame(self):
        H = self.height() - 16
        W = H * 9 / 16
        if W > self.width() - 16:
            W = self.width() - 16
            H = W * 16 / 9
        return QRectF((self.width() - W) / 2, (self.height() - H) / 2, W, H)

    def _to_px(self, n):
        f = self._frame()
        return QRectF(f.left() + n[0] * f.width(), f.top() + n[1] * f.height(), n[2] * f.width(), n[3] * f.height())

    def _src_crop(self, aspect_wh):
        """Rect of the source to show in a box of aspect w/h (same math as the engine)."""
        iw, ih = self.src.width(), self.src.height()
        cw = min(iw, ih * aspect_wh) / max(1.0, self.zoom)
        ch = cw / aspect_wh
        if ch > ih:
            ch, cw = ih, ih * aspect_wh
        cx = (iw - cw) * min(1, max(0, self.center))
        return QRectF(cx, (ih - ch) / 2, cw, ch)

    # ---- painting
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        f = self._frame()
        clip = QPainterPath()
        clip.addRoundedRect(f, 14, 14)
        p.save()
        p.setClipPath(clip)
        if self.bg is not None:
            p.drawImage(f, self.bg)
            p.fillRect(f, QColor(0, 0, 0, 70))
        else:
            p.fillRect(f, QColor("#0B1C2E"))
        g = self._to_px(self.game)
        if self.src is not None:
            p.drawImage(g, self.src, self._src_crop((self.game[2] * 1080) / max(1, self.game[3] * 1920)))
        else:
            p.fillRect(g, QColor(56, 189, 248, 60))
        if self.cam_on:
            c = self._to_px(self._cam_rect_n())
            if self.src is not None:
                fr = QRectF(self.face[0] * self.src.width(), self.face[1] * self.src.height(),
                            self.face[2] * self.src.width(), self.face[3] * self.src.height())
                if self.ov is not None:
                    hx, hy, hw, hh = self.hole
                    hr = QRectF(c.left() + c.width() * hx, c.top() + c.height() * hy, c.width() * hw, c.height() * hh)
                    # cover-crop the face into the hole
                    a = hr.width() / max(1, hr.height())
                    if fr.width() / max(1, fr.height()) > a:
                        nw = fr.height() * a
                        fr = QRectF(fr.center().x() - nw / 2, fr.top(), nw, fr.height())
                    else:
                        nh = fr.width() / a
                        fr = QRectF(fr.left(), fr.center().y() - nh / 2, fr.width(), nh)
                    p.drawImage(hr, self.src, fr)
                    p.drawImage(c, self.ov)
                else:
                    p.drawImage(c, self.src, fr)
            else:
                p.fillRect(c, QColor(155, 227, 255, 80))
        p.restore()
        # guides
        p.setPen(QPen(QColor(BAD), 1, Qt.DashLine))
        for kind, v in self.guides:
            if kind == "x":
                x = f.left() + v * f.width()
                p.drawLine(QPointF(x, f.top()), QPointF(x, f.bottom()))
            else:
                y = f.top() + v * f.height()
                p.drawLine(QPointF(f.left(), y), QPointF(f.right(), y))
        # outlines + handles
        items = [("game", g, "اللعب")] + ([("cam", self._to_px(self._cam_rect_n()), "الكام")] if self.cam_on else [])
        for key, r, lab in items:
            on = key == self.sel
            p.setPen(QPen(QColor(ACCENT2 if on else "#FFFFFF"), 2 if on else 1, Qt.SolidLine if on else Qt.DashLine))
            p.setBrush(Qt.NoBrush)
            p.drawRect(r)
            tag = QRectF(r.left() + 6, r.top() + 6, 54, 20)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(ACCENT if on else "#1E3A55"))
            p.drawRoundedRect(tag, 6, 6)
            p.setPen(QColor(INK if on else "#FFFFFF"))
            p.drawText(tag, Qt.AlignCenter, lab)
            if on:
                for pt in (r.topLeft(), r.topRight(), r.bottomLeft(), r.bottomRight()):
                    p.setPen(QPen(QColor(INK), 1.5))
                    p.setBrush(QColor("#FFFFFF"))
                    p.drawEllipse(pt, 6.5, 6.5)
        p.setPen(QPen(QColor(255, 255, 255, 60), 1))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(f, 14, 14)

    # ---- interaction
    def _rects(self):
        out = []
        if self.cam_on:
            out.append(("cam", self._to_px(self._cam_rect_n())))
        out.append(("game", self._to_px(self.game)))
        return out

    def _hit(self, pos):
        for key, r in sorted(self._rects(), key=lambda kr: kr[0] != self.sel):
            for corner, pt in (("tl", r.topLeft()), ("tr", r.topRight()), ("bl", r.bottomLeft()), ("br", r.bottomRight())):
                if (pt - pos).manhattanLength() < 14:
                    return key, corner
        for key, r in self._rects():
            if r.contains(pos):
                return key, "move"
        return None, None

    def mousePressEvent(self, e):
        key, mode = self._hit(e.position())
        if not key:
            return
        self.sel = key
        f = self._frame()
        self.drag = (key, mode, (e.position().x() - f.left()) / f.width(), (e.position().y() - f.top()) / f.height(),
                     list(self.game), list(self.cam), self._cam_rect_n())
        self.update()

    def _snap(self, v, targets):
        for t in targets:
            if abs(v - t) < self.SNAP:
                return t, True
        return v, False

    def mouseMoveEvent(self, e):
        if not self.drag:
            key, mode = self._hit(e.position())
            cur = {None: Qt.ArrowCursor, "move": Qt.SizeAllCursor, "tl": Qt.SizeFDiagCursor, "br": Qt.SizeFDiagCursor,
                   "tr": Qt.SizeBDiagCursor, "bl": Qt.SizeBDiagCursor}[mode]
            self.setCursor(cur)
            return
        key, mode, mx0, my0, g0, c0, cr0 = self.drag
        f = self._frame()
        mx, my = (e.position().x() - f.left()) / f.width(), (e.position().y() - f.top()) / f.height()
        dx, dy = mx - mx0, my - my0
        self.guides = []
        if key == "game":
            x, y, w, h = g0
            if mode == "move":
                x, y = min(1 - w, max(0.0, x + dx)), min(1 - h, max(0.0, y + dy))
                cx, sx = self._snap(x + w / 2, [0.5])
                if sx:
                    x = cx - w / 2
                    self.guides.append(("x", 0.5))
                cy, sy = self._snap(y + h / 2, [0.5])
                if sy:
                    y = cy - h / 2
                    self.guides.append(("y", 0.5))
            else:
                l, t, r, b = x, y, x + w, y + h
                if "l" in mode:
                    l = min(r - 0.1, max(0.0, l + dx))
                if "r" in mode:
                    r = max(l + 0.1, min(1.0, r + dx))
                if "t" in mode:
                    t = min(b - 0.06, max(0.0, t + dy))
                if "b" in mode:
                    b = max(t + 0.06, min(1.0, b + dy))
                l, _ = self._snap(l, [0.0])
                r, _ = self._snap(r, [1.0])
                x, y, w, h = l, t, r - l, b - t
            self.game = [round(v, 4) for v in (x, y, w, h)]
        else:
            x, y, w, h = cr0
            asp = h / max(1e-6, w)
            if mode == "move":
                x, y = min(1 - w, max(0.0, x + dx)), min(1 - h, max(0.0, y + dy))
                cx, sx = self._snap(x + w / 2, [0.5])
                if sx:
                    x = cx - w / 2
                    self.guides.append(("x", 0.5))
            else:
                sign = 1 if "r" in mode else -1
                nw = min(1.0, max(0.15, w + sign * dx))
                nh = nw * asp
                if "l" in mode:
                    x = x + w - nw
                if "t" in mode:
                    y = y + h - nh
                w, h = nw, nh
                x, y = min(1 - w, max(0.0, x)), min(1 - h, max(0.0, y))
            self.cam = [round(x + w / 2, 4), round(y, 4), round(w, 4)]
        self.changed.emit()
        self.update()

    def mouseReleaseEvent(self, _):
        self.drag = None
        self.guides = []
        self.update()


class FacecamDialog(QDialog):
    def __init__(self, parent, pm: QPixmap, rect):
        super().__init__(parent)
        self.setWindowTitle("حدد مكان الفيس كام")
        lay = QVBoxLayout(self)
        tip = QLabel("ارسم مستطيل حول الفيس كام بالماوس، أو اختر زاوية جاهزة:", objectName="Hint")
        lay.addWidget(tip)
        row = QHBoxLayout()
        corners = {"يمين فوق": [0.73, 0.03, 0.25, 0.25], "يسار فوق": [0.02, 0.03, 0.25, 0.25],
                   "يمين تحت": [0.73, 0.72, 0.25, 0.25], "يسار تحت": [0.02, 0.72, 0.25, 0.25],
                   "شريط فوق (عمودي)": [0.0, 0.0, 1.0, 0.35]}
        self.picker = RectPicker(pm, rect)
        for name, r in corners.items():
            b = QPushButton(name, objectName="Chip")
            b.clicked.connect(lambda _=False, r=r: self._set(r))
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)
        lay.addWidget(self.picker, 1)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText("تم")
        bb.button(QDialogButtonBox.Cancel).setText("إلغاء")
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.resize(1100, 740)

    def _set(self, r):
        self.picker.r = list(r)
        self.picker.update()

    def rect(self):
        return [round(v, 4) for v in self.picker.r]


class Timeline(QWidget):
    """Fast scrub bar: thumbnails strip + playhead + green cut range. Seconds-based."""
    scrubbed = Signal(float)
    released = Signal()

    def __init__(self):
        super().__init__()
        self.duration = 1.0
        self.pos = 0.0
        self.mark_in = None
        self.mark_out = None
        self.strip: QPixmap | None = None
        self.blocks: list = []      # sequence mode: [(t0, t1, QPixmap|None)]
        self.markers: list = []     # action moments (seconds) found by the highlight finder
        self.hover = None
        self._drag = False
        self.setMinimumHeight(74)
        self.setMouseTracking(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setLayoutDirection(Qt.LeftToRight)

    def set_duration(self, d):
        self.duration = max(0.1, float(d))
        self.update()

    def set_pos(self, sec):
        self.pos = min(self.duration, max(0.0, float(sec)))
        self.update()

    def set_strip(self, pm):
        self.strip = pm
        self.update()

    def _area(self):
        return QRectF(8, 14, self.width() - 16, self.height() - 22)

    def _x(self, sec):
        a = self._area()
        return a.left() + a.width() * (sec / self.duration)

    def _sec(self, x):
        a = self._area()
        return min(self.duration, max(0.0, (x - a.left()) / a.width() * self.duration))

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        a = self._area()
        path = QPainterPath()
        path.addRoundedRect(a, 9, 9)
        p.save()
        p.setClipPath(path)
        p.fillRect(a, QColor(255, 255, 255, 12))
        if self.strip and not self.strip.isNull():
            p.drawPixmap(a, self.strip, QRectF(self.strip.rect()))
        for i, (b0, b1, pm) in enumerate(self.blocks):
            r = QRectF(self._x(b0), a.top(), self._x(b1) - self._x(b0), a.height())
            if pm and not pm.isNull():
                src = QRectF(pm.rect())
                ar = r.width() / max(1.0, r.height())
                if src.width() / src.height() > ar:
                    w = src.height() * ar
                    src = QRectF(src.center().x() - w / 2, 0, w, src.height())
                else:
                    h = src.width() / max(0.01, ar)
                    src = QRectF(0, src.center().y() - h / 2, src.width(), h)
                p.drawPixmap(r, pm, src)
            else:
                p.fillRect(r, QColor(255, 255, 255, 20 if i % 2 else 10))
            p.fillRect(QRectF(r.left(), r.top(), r.width(), 16), QColor(0, 0, 0, 150))
            p.setPen(QColor("white"))
            f = p.font()
            f.setPointSize(8)
            f.setBold(True)
            p.setFont(f)
            p.drawText(QRectF(r.left() + 4, r.top(), r.width() - 8, 16), Qt.AlignLeft | Qt.AlignVCenter,
                       str(i + 1))
            p.fillRect(QRectF(r.right() - 1.5, a.top(), 3, a.height()), QColor(ACCENT))
        # dim outside the cut
        if self.mark_in is not None or self.mark_out is not None:
            x1 = self._x(self.mark_in or 0.0)
            x2 = self._x(self.mark_out if self.mark_out is not None else self.duration)
            dim = QColor(0, 0, 0, 150)
            p.fillRect(QRectF(a.left(), a.top(), x1 - a.left(), a.height()), dim)
            p.fillRect(QRectF(x2, a.top(), a.right() - x2, a.height()), dim)
            p.fillRect(QRectF(x1, a.top(), x2 - x1, a.height()), QColor(52, 211, 153, 40))
        p.restore()
        p.setPen(QPen(QColor(255, 255, 255, 30), 1))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(a, 9, 9)
        # cut handles
        if self.mark_in is not None or self.mark_out is not None:
            x1 = self._x(self.mark_in or 0.0)
            x2 = self._x(self.mark_out if self.mark_out is not None else self.duration)
            p.setPen(QPen(QColor(GOOD), 2))
            p.drawLine(QPointF(x1, a.top()), QPointF(x2, a.top()))
            p.drawLine(QPointF(x1, a.bottom()), QPointF(x2, a.bottom()))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(GOOD))
            if self.mark_in is not None:
                p.drawRoundedRect(QRectF(x1 - 4, a.top() - 2, 8, a.height() + 4), 3, 3)
            if self.mark_out is not None:
                p.drawRoundedRect(QRectF(x2 - 4, a.top() - 2, 8, a.height() + 4), 3, 3)
        # action markers
        for m in self.markers:
            mx = self._x(m)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(ACCENT))
            tri = QPainterPath()
            tri.moveTo(mx - 6, a.bottom() + 7)
            tri.lineTo(mx + 6, a.bottom() + 7)
            tri.lineTo(mx, a.bottom() - 2)
            tri.closeSubpath()
            p.drawPath(tri)
        # hover line
        if self.hover is not None and not self._drag:
            hx = self._x(self.hover)
            p.setPen(QPen(QColor(255, 255, 255, 90), 1, Qt.DashLine))
            p.drawLine(QPointF(hx, a.top()), QPointF(hx, a.bottom()))
        # playhead
        x = self._x(self.pos)
        p.setPen(QPen(QColor("white"), 2.5))
        p.drawLine(QPointF(x, a.top() - 4), QPointF(x, a.bottom() + 2))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("white"))
        tri = QPainterPath()
        tri.moveTo(x - 7, 2)
        tri.lineTo(x + 7, 2)
        tri.lineTo(x, 12)
        tri.closeSubpath()
        p.drawPath(tri)
        if self.hover is not None:
            f = p.font()
            f.setPointSize(8)
            f.setBold(True)
            p.setFont(f)
            txt = fmt_time(self.hover)
            w = p.fontMetrics().horizontalAdvance(txt) + 12
            hx = min(max(self._x(self.hover) - w / 2, a.left()), a.right() - w)
            r = QRectF(hx, a.bottom() - 20, w, 16)
            p.setBrush(QColor(0, 0, 0, 190))
            p.drawRoundedRect(r, 5, 5)
            p.setPen(QColor("white"))
            p.drawText(r, Qt.AlignCenter, txt)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._drag = True
            self.set_pos(self._sec(e.position().x()))
            self.scrubbed.emit(self.pos)

    def mouseMoveEvent(self, e):
        self.hover = self._sec(e.position().x())
        if self._drag:
            self.set_pos(self.hover)
            self.scrubbed.emit(self.pos)
        else:
            self.update()

    def mouseReleaseEvent(self, e):
        if self._drag:
            self._drag = False
            self.released.emit()
            self.update()

    def leaveEvent(self, e):
        self.hover = None
        self.update()


FX_LABELS = [("slow", "سلو"), ("zoom", "زووم"), ("shake", "هزة"), ("flash", "فلاش"), ("glitch", "قلتش"),
             ("rgb", "RGB"), ("bw", "أبيض وأسود"), ("blur", "بلر"), ("zoomout", "زووم آوت")]


class LayerTimeline(QWidget):
    """Layered montage timeline: intro / video / texts / captions / music lanes."""
    segClicked = Signal(int)
    segMoved = Signal(int, int)
    scrubbed = Signal(float)
    rangeChanged = Signal(int, float, float)
    rangeDone = Signal()
    LANES = [("intro", "انترو", "intro"), ("video", "فيديو", "film"), ("text", "نصوص", "text"),
             ("cap", "كابشن", "chat"), ("music", "موسيقى", "music")]
    LANE_H, HEAD = 24, 78
    VIDEO_H = 44

    def __init__(self):
        super().__init__()
        self.data = {}
        self.pos = 0.0
        self.sel = -1
        self.drag_from = -1
        self.drag_x = None
        self.range_edit = False
        self.rdrag = None          # (seg index, "a"|"b")
        self.setMinimumHeight(self._lane_y(len(self.LANES)) + 4)
        self.setMouseTracking(True)
        self.setLayoutDirection(Qt.LeftToRight)

    def set_data(self, d):
        self.data = d
        self.update()

    def _lane_y(self, li):
        y = 22
        for k in range(li):
            y += self.VIDEO_H if self.LANES[k][0] == "video" else self.LANE_H
        return y

    def _lane_h(self, li):
        return self.VIDEO_H if self.LANES[li][0] == "video" else self.LANE_H

    def _lane_at(self, y):
        for li in range(len(self.LANES)):
            if self._lane_y(li) <= y < self._lane_y(li) + self._lane_h(li):
                return li
        return -1

    def total(self):
        return max(0.5, float(self.data.get("total") or 0.5))

    def _x(self, t):
        w = self.width() - self.HEAD - 10
        return self.HEAD + w * t / self.total()

    def _t(self, x):
        w = self.width() - self.HEAD - 10
        return min(self.total(), max(0.0, (x - self.HEAD) / max(1, w) * self.total()))

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        f = p.font()
        f.setPointSizeF(8.5)
        p.setFont(f)
        T = self.total()
        # ruler
        step = next(x for x in (1, 2, 5, 10, 15, 30, 60, 120, 300) if T / x < 14)
        p.setPen(QColor(255, 255, 255, 70))
        t = 0.0
        while t <= T + 0.01:
            x = self._x(t)
            p.drawLine(QPointF(x, 16), QPointF(x, 20))
            p.drawText(QRectF(x - 20, 0, 40, 14), Qt.AlignCenter, fmt_time(t))
            t += step
        colors = {"intro": "#A78BFA", "video": ACCENT, "text": "#FBBF24", "cap": "#34D399", "music": "#F472B6"}
        for li, (key, name, icon) in enumerate(self.LANES):
            y = self._lane_y(li)
            LH = self._lane_h(li)
            r = QRectF(self.HEAD, y + 2, self.width() - self.HEAD - 10, LH - 4)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 7))
            p.drawRoundedRect(r, 6, 6)
            p.drawPixmap(QPointF(6, y + (LH - 15) / 2), line_icon(icon, 15, "#9FB2CC"))
            p.setPen(QColor("#9FB2CC"))
            p.drawText(QRectF(24, y, self.HEAD - 26, LH), Qt.AlignVCenter | Qt.AlignLeft, name)
            col = QColor(colors[key])
            for k, it in enumerate(self.data.get(key, [])):
                a, b = it["a"], it["b"]
                br = QRectF(self._x(a) + 1, y + 3, max(4.0, self._x(b) - self._x(a) - 2), LH - 6)
                if key == "video" and k == self.drag_from and self.drag_x is not None:
                    br.translate(self.drag_x - self._x(a) - br.width() / 2, 0)
                th = it.get("thumb")
                if th is not None and not th.isNull():
                    p.save()
                    clip = QPainterPath()
                    clip.addRoundedRect(br, 5, 5)
                    p.setClipPath(clip)
                    tw = int(br.height() * th.width() / max(1, th.height()))
                    sm = th.scaledToHeight(int(br.height()), Qt.SmoothTransformation)
                    xx = br.left()
                    while xx < br.right():
                        p.drawPixmap(QPointF(xx, br.top()), sm)
                        xx += max(8, tw)
                    p.fillRect(br, QColor(3, 17, 31, 90))
                    p.restore()
                fill = QColor(col)
                fill.setAlpha(150 if key == "video" and k == self.sel else 70)
                p.setBrush(fill)
                p.setPen(QPen(col, 1.4 if key == "video" and k == self.sel else 0.8))
                p.drawRoundedRect(br, 5, 5)
                if it.get("slow"):
                    sa, sb = it["slow"]
                    sr = QRectF(self._x(sa), y + 3, max(3.0, self._x(sb) - self._x(sa)), LH - 6)
                    p.setBrush(QColor(155, 227, 255, 110))
                    p.setPen(Qt.NoPen)
                    p.drawRect(sr)
                    p.setPen(QColor(INK))
                    if sr.width() > 30:
                        p.drawText(sr.adjusted(0, sr.height() - 16, 0, 0), Qt.AlignCenter, "سلو")
                if it.get("range"):
                    ra, rb = it["range"]
                    rr = QRectF(self._x(ra), y + 1, max(4.0, self._x(rb) - self._x(ra)), LH - 2)
                    p.setBrush(QColor(251, 146, 60, 95))
                    p.setPen(QPen(QColor("#FB923C"), 2))
                    p.drawRoundedRect(rr, 4, 4)
                    if self.range_edit and k == self.sel:
                        for hx in (rr.left(), rr.right()):
                            p.setPen(Qt.NoPen)
                            p.setBrush(QColor("#FB923C"))
                            p.drawRoundedRect(QRectF(hx - 4, y - 1, 8, LH + 2), 3, 3)
                            p.setBrush(QColor(INK))
                            p.drawRect(QRectF(hx - 0.8, y + LH / 2 - 6, 1.6, 12))
                    nm = it.get("fxnames") or "اختر أنيميشن"
                    if rr.width() > 34:
                        p.setPen(QColor("#FFFFFF"))
                        p.drawText(rr.adjusted(4, 0, -4, 0), Qt.AlignCenter,
                                   QFontMetrics(p.font()).elidedText(nm, Qt.ElideRight, int(rr.width() - 8)))
                if it.get("kill") is not None:
                    kx = self._x(it["kill"])
                    p.setPen(QPen(QColor(BAD), 2))
                    p.drawLine(QPointF(kx, y + 3), QPointF(kx, y + LH - 3))
                lab = it.get("label", "")
                if lab and br.width() > 40 and (key != "video" or not it.get("slow")):
                    p.setPen(QColor("#E8F0FA"))
                    p.drawText(br.adjusted(6, 0, -4, 0), Qt.AlignVCenter | Qt.AlignLeft,
                               QFontMetrics(p.font()).elidedText(lab, Qt.ElideRight, int(br.width() - 10)))
        li = [k for k, _, _ in self.LANES].index("video")
        vy = self._lane_y(li) + self.VIDEO_H / 2
        vids = self.data.get("video", [])
        for k, it in enumerate(vids[:-1]):
            if it.get("tr"):           # transition marker between this shot and the next
                bx = (it["b"] + vids[k + 1]["a"]) / 2
                bx = self._x(bx)
                dm = QPainterPath()
                dm.moveTo(bx, vy - 8)
                dm.lineTo(bx + 8, vy)
                dm.lineTo(bx, vy + 8)
                dm.lineTo(bx - 8, vy)
                dm.closeSubpath()
                p.setPen(QPen(QColor(INK), 1.4))
                p.setBrush(QColor(ACCENT2))
                p.drawPath(dm)
        x = self._x(self.pos)
        p.setPen(QPen(QColor("#FFFFFF"), 1.6))
        p.drawLine(QPointF(x, 14), QPointF(x, self.height()))
        if not self.data.get("video"):
            p.setPen(QColor(255, 255, 255, 120))
            p.drawText(QRectF(self.HEAD, self._lane_y(1), self.width() - self.HEAD, self.VIDEO_H), Qt.AlignCenter,
                       "حط بداية ونهاية على اللقطة واضغط «أضف لقطة» — أو «لقط الأكشن» يسويها لك")

    def _vid_at(self, t):
        for k, it in enumerate(self.data.get("video", [])):
            if it["a"] <= t <= it["b"]:
                return k
        return -1

    def _range_handle(self, x, y):
        if not self.range_edit:
            return None
        vid = self.data.get("video", [])
        if not (0 <= self.sel < len(vid)) or not vid[self.sel].get("range"):
            return None
        li = [k for k, _, _ in self.LANES].index("video")
        if not (self._lane_y(li) - 4 <= y <= self._lane_y(li) + self.VIDEO_H + 4):
            return None
        ra, rb = vid[self.sel]["range"]
        if abs(x - self._x(ra)) < 9:
            return "a"
        if abs(x - self._x(rb)) < 9:
            return "b"
        return None

    def mousePressEvent(self, e):
        x, y = e.position().x(), e.position().y()
        h = self._range_handle(x, y)
        if h:
            self.rdrag = (self.sel, h)
            return
        lane = self._lane_at(y)
        t = self._t(x)
        if lane >= 0 and self.LANES[lane][0] == "video":
            k = self._vid_at(t)
            if k >= 0:
                self.sel = k
                self.drag_from = k
                self.press_x = x
                self.segClicked.emit(k)
                self.update()
                return
        self.pos = t
        self.scrubbed.emit(t)
        self.update()

    def mouseMoveEvent(self, e):
        if self.rdrag and e.buttons() & Qt.LeftButton:
            k, h = self.rdrag
            it = self.data["video"][k]
            t = min(it["b"], max(it["a"], self._t(e.position().x())))
            ra, rb = it["range"]
            if h == "a":
                ra = min(t, rb - 0.15)
            else:
                rb = max(t, ra + 0.15)
            it["range"] = (ra, rb)
            self.rangeChanged.emit(k, ra, rb)
            self.update()
            return
        if not e.buttons() & Qt.LeftButton:
            if self._range_handle(e.position().x(), e.position().y()):
                self.setCursor(Qt.SizeHorCursor)
                return
            lane = self._lane_at(e.position().y())
            self.setCursor(Qt.OpenHandCursor if lane >= 0 and self.LANES[lane][0] == "video"
                           and self._vid_at(self._t(e.position().x())) >= 0 else Qt.PointingHandCursor)
            return
        if self.drag_from >= 0:
            if abs(e.position().x() - self.press_x) > 6:
                self.drag_x = e.position().x()
                self.setCursor(Qt.ClosedHandCursor)
                self.update()
            return
        self.pos = self._t(e.position().x())
        self.scrubbed.emit(self.pos)
        self.update()

    def mouseReleaseEvent(self, e):
        if self.rdrag:
            self.rdrag = None
            self.rangeDone.emit()
            return
        if self.drag_from >= 0 and self.drag_x is not None:
            to = self._vid_at(self._t(self.drag_x))
            if to < 0:
                to = 0 if self.drag_x < self._x(0) + 20 else len(self.data.get("video", [])) - 1
            if to != self.drag_from:
                self.segMoved.emit(self.drag_from, to)
        self.drag_from = -1
        self.drag_x = None
        self.update()


class ToolTile(QToolButton):
    def __init__(self, icon, text, tip="", accent=False):
        super().__init__()
        self.setObjectName("ToolTileA" if accent else "ToolTile")
        self.setIcon(QIcon(line_icon(icon, 22, INK if accent else ACCENT2, 1.8)))
        self.setIconSize(QSize(22, 22))
        self.setText(text)
        self.setToolTip(tip or text)
        self.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumSize(72, 58)


class HomeCard(QFrame):
    clicked = Signal()

    def __init__(self, icon, title, sub, hot=False):
        super().__init__()
        self.setObjectName("HomeCardHot" if hot else "HomeCard")
        self.setCursor(Qt.PointingHandCursor)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 20, 22, 20)
        lay.setSpacing(8)
        ic = QLabel()
        ic.setObjectName("HomeIcon")
        ic.setFixedSize(54, 54)
        ic.setAlignment(Qt.AlignCenter)
        ic.setPixmap(line_icon(icon, 28, INK if hot else ACCENT2, 1.9))
        lay.addWidget(ic, 0, Qt.AlignRight)
        lay.addStretch(1)
        t = QLabel(title, objectName="HomeTitle")
        sbl = QLabel(sub, objectName="Muted")
        sbl.setWordWrap(True)
        lay.addWidget(t)
        lay.addWidget(sbl)
        self.setMinimumHeight(190)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit()



class SegDelegate(QStyledItemDelegate):
    W, H = 168, 104

    def sizeHint(self, option, index):
        return QSize(self.W, self.H)

    def paint(self, p: QPainter, option, index):
        d = index.data(Qt.UserRole)
        if not d:
            return
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        r = QRectF(option.rect).adjusted(4, 4, -4, -4)
        sel = option.state & QStyle.State_Selected
        p.setPen(QPen(QColor(ACCENT) if sel else QColor(255, 255, 255, 18), 1.5))
        p.setBrush(QColor(56, 189, 248, 40) if sel else QColor(255, 255, 255, 8))
        p.drawRoundedRect(r, 10, 10)
        th = QRectF(r.left() + 6, r.top() + 6, r.width() - 12, r.height() - 40)
        path = QPainterPath()
        path.addRoundedRect(th, 7, 7)
        p.save()
        p.setClipPath(path)
        pm = d.get("thumb")
        if pm and not pm.isNull():
            src = QRectF(pm.rect())
            a = th.width() / th.height()
            if src.width() / src.height() > a:
                w = src.height() * a
                src = QRectF(src.center().x() - w / 2, 0, w, src.height())
            else:
                h = src.width() / a
                src = QRectF(0, src.center().y() - h / 2, src.width(), h)
            p.drawPixmap(th, pm, src)
        else:
            p.fillRect(th, QColor(255, 255, 255, 14))
        p.restore()
        # order badge
        f = QFont(option.font)
        f.setBold(True)
        f.setPointSize(9)
        p.setFont(f)
        badge = QRectF(th.right() - 26, th.top() + 4, 22, 20)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(ACCENT))
        p.drawRoundedRect(badge, 6, 6)
        p.setPen(QColor("white"))
        p.drawText(badge, Qt.AlignCenter, str(index.row() + 1))
        dur = d["end"] - d["start"]
        tag = QRectF(th.left() + 4, th.bottom() - 22, 58, 18)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 170))
        p.drawRoundedRect(tag, 5, 5)
        p.setPen(QColor("white"))
        p.drawText(tag, Qt.AlignCenter, f"{dur:.1f}ث")
        fx = d.get("fx") or {}
        icons = "".join(ic for k, ic in (("zoom", "🔍"), ("shake", "📳"), ("flash", "⚡"), ("slow", "🐢"))
                        if fx.get(k))
        if icons:
            ir = QRectF(th.left() + 4, th.top() + 4, 16 * len(icons) / 2 + 22, 20)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(0, 0, 0, 170))
            p.drawRoundedRect(ir, 6, 6)
            p.setPen(QColor("white"))
            p.drawText(ir, Qt.AlignCenter, icons)
        f.setBold(False)
        p.setFont(f)
        p.setPen(QColor("#CCD8E8"))
        name = QFontMetrics(f).elidedText(Path(d["path"]).stem, Qt.ElideMiddle, int(r.width() - 12))
        p.drawText(QRectF(r.left() + 6, th.bottom() + 3, r.width() - 12, 16), Qt.AlignCenter, name)
        p.setPen(QColor("#8496B0"))
        p.setLayoutDirection(Qt.LeftToRight)
        p.drawText(QRectF(r.left() + 6, th.bottom() + 17, r.width() - 12, 14), Qt.AlignCenter,
                   f"{fmt_time(d['start'])} → {fmt_time(d['end'])}")
        p.restore()


# --------------------------------------------------------------------------
# Queue item delegate (thumbnail cards)
# --------------------------------------------------------------------------
class ClipDelegate(QStyledItemDelegate):
    H = 84

    def sizeHint(self, option, index):
        return QSize(option.rect.width(), self.H)

    def paint(self, p: QPainter, option, index):
        d = index.data(Qt.UserRole)
        if not d:
            return
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        r = QRectF(option.rect).adjusted(2, 4, -2, -4)
        sel = option.state & QStyle.State_Selected
        hov = option.state & QStyle.State_MouseOver
        p.setPen(QPen(QColor(ACCENT) if sel else QColor(255, 255, 255, 22 if hov else 12), 1.4))
        if sel:
            g = QLinearGradient(r.topLeft(), r.topRight())
            g.setColorAt(0, QColor(56, 189, 248, 38))
            g.setColorAt(1, QColor(125, 211, 252, 22))
            p.setBrush(QBrush(g))
        else:
            p.setBrush(QColor(255, 255, 255, 10 if hov else 6))
        p.drawRoundedRect(r, 12, 12)
        # thumbnail on the right (RTL)
        th = QRectF(r.right() - 10 - 88, r.top() + 10, 88, r.height() - 20)
        path = QPainterPath()
        path.addRoundedRect(th, 8, 8)
        p.save()
        p.setClipPath(path)
        pm = d.get("thumb")
        if pm and not pm.isNull():
            src = QRectF(pm.rect())
            a = th.width() / th.height()
            if src.width() / src.height() > a:
                w = src.height() * a
                src = QRectF(src.center().x() - w / 2, 0, w, src.height())
            else:
                h = src.width() / a
                src = QRectF(0, src.center().y() - h / 2, src.width(), h)
            p.drawPixmap(th, pm, src)
        else:
            p.fillRect(th, QColor(255, 255, 255, 14))
        p.restore()
        # text
        tx = QRectF(r.left() + 12, r.top() + 10, th.left() - r.left() - 22, 22)
        f = QFont(option.font)
        f.setBold(True)
        f.setPointSize(10)
        p.setFont(f)
        p.setPen(QColor("white"))
        name = Path(d["path"]).name
        name = QFontMetrics(f).elidedText(name, Qt.ElideMiddle, int(tx.width()))
        p.drawText(tx, Qt.AlignRight | Qt.AlignVCenter, name)
        info = d["info"]
        f.setBold(False)
        f.setPointSize(9)
        p.setFont(f)
        p.setPen(QColor("#8496B0"))
        meta = f"{info.width}x{info.height} • {info.fps:.0f}fps • {int(info.duration // 60)}:{int(info.duration % 60):02d}"
        if d["ts"] or d["te"]:
            meta += "  ✂"
        meta = QFontMetrics(f).elidedText(meta, Qt.ElideLeft, int(tx.width()))
        p.drawText(tx.translated(0, 22), Qt.AlignRight | Qt.AlignVCenter, meta)
        # status
        st = d.get("status", "")
        chip = {"ok": ("تم ✓", GOOD), "err": ("خطأ", BAD), "run": (pct(d.get("prog", 0)), ACCENT2),
                "wait": ("بالدور", "#8496B0")}.get(st)
        if chip:
            text, col = chip
            f.setBold(True)
            p.setFont(f)
            w = QFontMetrics(f).horizontalAdvance(text) + 16
            cr = QRectF(tx.right() - w, tx.top() + 46, w, 20)
            c = QColor(col)
            c.setAlpha(40)
            p.setPen(Qt.NoPen)
            p.setBrush(c)
            p.drawRoundedRect(cr, 7, 7)
            p.setPen(QColor(col))
            p.drawText(cr, Qt.AlignCenter, text)
            if st == "run":
                bar = QRectF(tx.left(), tx.top() + 54, tx.width() - w - 10, 5)
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(255, 255, 255, 20))
                p.drawRoundedRect(bar, 2.5, 2.5)
                fill = QRectF(bar.right() - bar.width() * d.get("prog", 0), bar.top(),
                              bar.width() * d.get("prog", 0), bar.height())
                g = QLinearGradient(fill.topLeft(), fill.topRight())
                g.setColorAt(0, QColor(ACCENT2))
                g.setColorAt(1, QColor(ACCENT))
                p.setBrush(QBrush(g))
                p.drawRoundedRect(fill, 2.5, 2.5)
        p.restore()


# --------------------------------------------------------------------------
# Workers
# --------------------------------------------------------------------------
class FuncWorker(QThread):
    result = Signal(object)

    def __init__(self, fn):
        super().__init__()
        self.fn = fn

    def run(self):
        try:
            self.result.emit(self.fn())
        except Exception as ex:  # noqa
            self.result.emit(ex)


class PreviewWorker(QThread):
    done = Signal(int, str, str, str, str)  # gen, before, enhanced, final, error

    def __init__(self, gen, src, t, s: E.Settings, info: E.MediaInfo, tmp: str, cache: dict):
        super().__init__()
        self.gen, self.src, self.t, self.s, self.info, self.tmp = gen, src, t, s, info, tmp
        self.cache = cache

    def run(self):
        g = self.gen
        key = (self.src, round(self.t, 1))
        before = self.cache.get(key)
        err = ""
        if not before or not os.path.exists(before):
            before = os.path.join(self.tmp, f"src_{abs(hash(key))}.png")
            ok, e1 = E.run_frame(E.frame_command(self.src, before, self.t, None, self.info))
            if not ok:
                self.done.emit(g, "", "", "", e1)
                return
            self.cache[key] = before
        enh = os.path.join(self.tmp, f"enh_{g}.png")
        final = os.path.join(self.tmp, f"final_{g}.png")
        cmp_s = E.Settings.from_dict(self.s.to_dict())
        cmp_s.resolution, cmp_s.fps = "source", "source"
        ok, e2 = E.run_frame(E.frame_command(before, enh, 0, cmp_s, self.info, "landscape"))
        if not ok:
            err = e2
        if self.s.layout == "landscape":
            final = enh
        else:
            ok, e3 = E.run_frame(E.frame_command(before, final, 0, self.s, self.info))
            if not ok:
                err = err or e3
        self.done.emit(g, before, enh, final, err)


class LiveWorker(QThread):
    done = Signal(int, str, str)  # gen, path, error

    def __init__(self, gen, src, t, dur, s, info, split, gpu, tmp):
        super().__init__()
        self.a = (gen, src, t, dur, s, info, split, gpu, tmp)

    def run(self):
        gen, src, t, dur, s, info, split, gpu, tmp = self.a
        dst = os.path.join(tmp, f"live_{gen}.mp4")
        cmd = E.live_clip_command(src, dst, t, dur, s, info, split, gpu)
        r = E.run_quiet(cmd, cwd=str(E.LUT_DIR), timeout=300)
        if r.returncode != 0 and gpu:
            cmd = E.live_clip_command(src, dst, t, dur, s, info, split, False)
            r = E.run_quiet(cmd, cwd=str(E.LUT_DIR), timeout=300)
        self.done.emit(gen, dst if r.returncode == 0 else "", (r.stderr or "")[-600:])


# --------------------------------------------------------------------------
# Intro (logo / name with an animation) before the video
# --------------------------------------------------------------------------
def intro_dir() -> Path:
    p = data_dir() / "intro"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _crop_alpha(img: QImage) -> QImage:
    import numpy as np
    img = img.convertToFormat(QImage.Format_ARGB32)
    w, h = img.width(), img.height()
    a = np.frombuffer(bytes(img.constBits()), np.uint8).reshape(h, img.bytesPerLine() // 4, 4)[:, :w, 3]
    ys, xs = np.nonzero(a > 8)
    if not len(xs):
        return img
    pad = int(min(w, h) * 0.02)
    x0, x1 = max(0, xs.min() - pad), min(w, xs.max() + pad)
    y0, y1 = max(0, ys.min() - pad), min(h, ys.max() + pad)
    return img.copy(int(x0), int(y0), int(x1 - x0), int(y1 - y0))


def intro_element(s: E.Settings, W: int, H: int) -> QImage:
    if s.intro_kind == "logo" and s.intro_logo and (intro_dir() / s.intro_logo).exists():
        return IN.fit_element(QImage(str(intro_dir() / s.intro_logo)), W, H, 0.7, 0.36)
    txt = (s.intro_text or "").strip() or APP_LATIN
    L = new_text_layer("plain")
    L.update(text=txt, font=s.intro_font or "Bebas Neue", size=190, bold=True, color=s.intro_color or "#FFFFFF",
             shadow=True, outline=False, glow=False, x=0.5, y=0.5, anim_in="none", anim_out="none")
    img = _crop_alpha(render_layer(L, W * 2, H))      # wide canvas so long names don't wrap
    return IN.fit_element(img, W, H, 0.86, 0.30)


def prepare_intro(s: E.Settings, info: E.MediaInfo, src: str, start: float, tmp: str,
                  progress=None, cancel=None, preview=False) -> str:
    """Render the intro for this export (cached). Sets s.intro_clip / s.intro_dur; returns the path."""
    if not s.intro_on:
        return ""
    if s.intro_kind == "video":
        if s.intro_video and os.path.exists(s.intro_video):
            s.intro_clip = s.intro_video
            s.intro_dur = E.probe(s.intro_video).duration or 2.0
            return s.intro_clip
        return ""
    W, H = E.out_dims(s, info)
    fps = E.out_fps(s, info)
    if preview:
        W, H, fps = W // 2 // 2 * 2, H // 2 // 2 * 2, 30
    key = hashlib.sha1(json.dumps([s.intro_kind, s.intro_text, s.intro_font, s.intro_color, s.intro_glow,
                                   s.intro_logo, s.intro_anim, s.intro_dur, s.intro_bg, s.intro_sfx,
                                   src, round(start, 2), W, H, fps], ensure_ascii=False).encode()).hexdigest()[:14]
    dst = os.path.join(tmp, f"intro_{key}.mp4")
    if os.path.exists(dst):
        s.intro_clip = dst
        return dst
    frame = None
    if s.intro_bg == "blur" and src:
        png = os.path.join(tmp, f"intro_bg_{key}.png")
        E.run_quiet([E.FFMPEG, "-y", "-v", "error", "-ss", f"{max(0.0, start) + 0.5:.2f}", "-i", src,
                     "-frames:v", "1", png])
        if os.path.exists(png):
            frame = QImage(png)
    bg = IN.make_background(s.intro_bg, W, H, frame)
    el = intro_element(s, W, H)
    ok = IN.render_intro(E.FFMPEG, dst, W, H, fps, float(s.intro_dur or 2.5), s.intro_anim, bg, el,
                         s.intro_glow or ACCENT, bool(s.intro_sfx), progress, cancel)
    if ok and os.path.exists(dst):
        s.intro_clip = dst
        return dst
    return ""


class ExportWorker(QThread):
    progress = Signal(int, float, str)
    item_done = Signal(int, bool, str)
    finished_all = Signal(int, int)

    def __init__(self, jobs, settings: E.Settings, use_gpu: bool):
        super().__init__()
        self.jobs = jobs
        self.s = settings
        self.use_gpu = use_gpu
        self._cancel = False
        self._proc: subprocess.Popen | None = None

    def cancel(self):
        self._cancel = True
        p = self._proc
        if p and p.poll() is None:
            try:
                p.stdin.write(b"q")
                p.stdin.flush()
            except Exception:  # noqa
                pass
            threading.Timer(2.0, lambda: p.poll() is None and p.kill()).start()

    def tmp_dir(self):
        d = os.path.join(tempfile.gettempdir(), "nova_intro")
        os.makedirs(d, exist_ok=True)
        return d

    def _run_one(self, row, src, info, s, use_gpu):
        dst = E.output_path(src, s)
        cmd, length = E.export_command(src, dst, s, info, use_gpu)
        return self._run_cmd(row, cmd, length, dst)

    def _run_cmd(self, row, cmd, length, dst):
        errf = tempfile.TemporaryFile()
        self._proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=errf, stdin=subprocess.PIPE,
                                      cwd=str(E.LUT_DIR), creationflags=E.NO_WINDOW)
        t0 = time.time()
        for raw in self._proc.stdout:
            line = raw.decode("utf-8", "replace").strip()
            if line.startswith("out_time_us=") or line.startswith("out_time_ms="):
                try:
                    us = int(line.split("=", 1)[1])
                except ValueError:
                    continue
                frac = min(1.0, (us / 1e6) / length) if length > 0 else 0.0
                el = time.time() - t0
                eta = ""
                if frac > 0.02:
                    rem = el / frac - el
                    eta = f"متبقي ~{int(rem // 60)}:{int(rem % 60):02d}"
                self.progress.emit(row, frac, eta)
        rc = self._proc.wait()
        errf.seek(0)
        err = errf.read().decode("utf-8", "replace")[-2500:]
        errf.close()
        if rc != 0 and os.path.exists(dst):
            try:
                os.remove(dst)
            except OSError:
                pass
        return rc == 0, dst, err

    def run(self):
        ok_count = 0
        for row, src, info, ts, te in self.jobs:
            if self._cancel:
                break
            s = E.Settings.from_dict(self.s.to_dict())
            s.trim_start, s.trim_end = ts, te
            s.text_pngs = getattr(self, "texts", {}).get(row, [])
            s.cap_stream = getattr(self, "caps", {}).get(row, [])
            if s.intro_on:
                self.progress.emit(row, 0.0, "أجهز الانترو…")
                prepare_intro(s, info, src, ts, self.tmp_dir(), cancel=lambda: self._cancel)
            ok, dst, err = self._run_one(row, src, info, s, self.use_gpu)
            if not ok and self.use_gpu and not self._cancel:
                self.progress.emit(row, 0.0, "كرت الشاشة ما زبط، أعيد بالمعالج…")
                ok, dst, err = self._run_one(row, src, info, s, False)
            if self._cancel:
                self.item_done.emit(row, False, "أُلغي")
                break
            ok_count += ok
            self.item_done.emit(row, ok, dst if ok else err)
        self.finished_all.emit(ok_count, len(self.jobs))


# --------------------------------------------------------------------------
# Main window
# --------------------------------------------------------------------------
class CaptionWorker(QThread):
    log = Signal(str)
    prog = Signal(float)
    done = Signal(object)

    def __init__(self, jobs, lang, quality, track, settings, tmp):
        super().__init__()
        self.jobs, self.lang, self.quality, self.track, self.s, self.tmp = jobs, lang, quality, track, settings, tmp

    def run(self):
        res = {}
        n = len(self.jobs)
        try:
            for k, (path, info) in enumerate(self.jobs):
                self.log.emit(f"🎙️ ({k + 1}/{n}) {Path(path).name}")
                res[path] = CAP.transcribe(path, info, self.lang, self.quality, self.track, self.s, self.tmp,
                                           log=self.log.emit,
                                           progress=lambda f, k=k: self.prog.emit((k + f) / n))
            self.done.emit(res)
        except Exception as ex:  # noqa
            self.done.emit(ex)


class UpdateWorker(QThread):
    progress = Signal(float)
    done = Signal(object)

    def __init__(self, url, dst):
        super().__init__()
        self.url, self.dst = url, dst

    def run(self):
        try:
            req = urllib.request.Request(self.url, headers={"User-Agent": "NOVA-Studio"})
            with urllib.request.urlopen(req, timeout=30) as r, open(self.dst, "wb") as f:
                total = int(r.headers.get("Content-Length") or 0)
                got = 0
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
                    got += len(chunk)
                    if total:
                        self.progress.emit(got / total)
            self.done.emit(self.dst)
        except Exception as ex:  # noqa
            self.done.emit(ex)


class MontageWorker(ExportWorker):
    """Renders all montage cuts into ONE video."""

    def __init__(self, segments, settings: E.Settings, use_gpu: bool):
        super().__init__([], settings, use_gpu)
        self.segments = segments

    def run(self):
        dst = E.montage_path(self.s, self.segments[0]["path"])
        if self.s.intro_on:
            self.progress.emit(-1, 0.0, "أجهز الانترو…")
            sg = self.segments[0]
            prepare_intro(self.s, sg["info"], sg["path"], sg["start"], self.tmp_dir(), cancel=lambda: self._cancel)
        cmd, length = E.montage_command(self.segments, self.s, dst, self.use_gpu)
        ok, dst, err = self._run_cmd(-1, cmd, length, dst)
        if not ok and self.use_gpu and not self._cancel:
            self.progress.emit(-1, 0.0, "كرت الشاشة ما زبط، أعيد بالمعالج…")
            cmd, length = E.montage_command(self.segments, self.s, dst, False)
            ok, dst, err = self._run_cmd(-1, cmd, length, dst)
        if self._cancel:
            self.item_done.emit(-1, False, "أُلغي")
        else:
            self.item_done.emit(-1, ok, dst if ok else err)
        self.finished_all.emit(int(ok), 1)


class DownloadWorker(QThread):
    """Downloads links one by one with yt-dlp, then (optionally) upscales / smooths them."""
    progress = Signal(int, float, str)       # row, 0..1, text
    item_done = Signal(int, bool, str)       # row, ok, path | error
    finished_all = Signal()

    def __init__(self, ytcmd, jobs, out_dir, quality, cookies, enh_h, enh_fps, use_gpu):
        super().__init__()
        self.ytcmd, self.jobs, self.out_dir = ytcmd, jobs, out_dir
        self.quality, self.cookies = quality, cookies
        self.enh_h, self.enh_fps, self.use_gpu = enh_h, enh_fps, use_gpu
        self._cancel = False
        self._proc = None

    def cancel(self):
        self._cancel = True
        try:
            if self._proc:
                self._proc.kill()
        except Exception:  # noqa
            pass

    def _download(self, row, url):
        cmd = DL.download_cmd(self.ytcmd, url, self.out_dir, self.quality, self.cookies)
        self._proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                      creationflags=E.NO_WINDOW)
        path, tail = "", []
        for raw in self._proc.stdout:
            line = raw.decode("utf-8", "replace")
            r = DL.parse_line(line)
            if r and r[0] == "progress":
                frac = r[1] * (0.6 if self._wants_enh() else 1.0)
                self.progress.emit(row, frac, f"⬇️ {int(r[1] * 100)}%  •  {r[2]}  •  متبقي {r[3]}")
            elif r and r[0] == "file":
                path = r[1]
            elif line.strip():
                tail.append(line.strip())
                tail = tail[-12:]
        rc = self._proc.wait()
        if rc != 0 or not path or not os.path.exists(path):
            return "", DL.friendly_error("\n".join(tail))
        return path, ""

    def _wants_enh(self):
        return bool(self.enh_h or self.enh_fps)

    def _enhance(self, row, path):
        info = E.probe(path)
        tag = []
        if self.enh_h and info.height and self.enh_h > info.height:
            tag.append({1440: "2K", 2160: "4K"}.get(self.enh_h, f"{self.enh_h}p"))
        if self.enh_fps and info.fps and self.enh_fps > info.fps + 1:
            tag.append(f"{self.enh_fps}fps")
        if not tag:
            return path
        dst = str(Path(path).with_name(Path(path).stem + "_NOVA_" + "_".join(tag) + ".mp4"))
        for gpu in ([True, False] if self.use_gpu else [False]):
            cmd, length = DL.enhance_command(path, dst, info, self.enh_h, self.enh_fps, gpu)
            self._proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                          creationflags=E.NO_WINDOW)
            for raw in self._proc.stdout:
                line = raw.decode("utf-8", "replace").strip()
                if line.startswith(("out_time_us=", "out_time_ms=")):
                    try:
                        frac = min(1.0, int(line.split("=", 1)[1]) / 1e6 / max(0.1, length))
                    except ValueError:
                        continue
                    self.progress.emit(row, 0.6 + 0.4 * frac, f"✨ أحسّن الجودة ({' • '.join(tag)})… {int(frac * 100)}%")
            if self._proc.wait() == 0 and os.path.exists(dst):
                return dst
            if self._cancel:
                break
        return path

    def run(self):
        for row, url in self.jobs:
            if self._cancel:
                break
            self.progress.emit(row, 0.0, "⏳ أبدأ…")
            try:
                path, err = self._download(row, url)
                if path and self._wants_enh() and not self._cancel:
                    path = self._enhance(row, path)
            except Exception as ex:  # noqa
                path, err = "", str(ex)
            if self._cancel:
                self.item_done.emit(row, False, "أُلغي")
                break
            self.item_done.emit(row, bool(path), path or err)
        self.finished_all.emit()


class CmdWorker(QThread):
    """Runs one ffmpeg command with -progress, reports 0..1."""
    progress = Signal(float)
    done = Signal(object)

    def __init__(self, cmd, length, dst):
        super().__init__()
        self.cmd, self.length, self.dst = cmd, length, dst

    def run(self):
        try:
            p = subprocess.Popen(self.cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                 creationflags=E.NO_WINDOW)
            for raw in p.stdout:
                line = raw.decode("utf-8", "replace").strip()
                if line.startswith(("out_time_us=", "out_time_ms=")):
                    try:
                        self.progress.emit(min(1.0, int(line.split("=", 1)[1]) / 1e6 / max(0.1, self.length)))
                    except ValueError:
                        pass
            ok = p.wait() == 0 and os.path.exists(self.dst)
            self.done.emit(self.dst if ok else RuntimeError("ما قدرت أجهز النسخة"))
        except Exception as ex:  # noqa
            self.done.emit(ex)


class ThumbWorker(QThread):
    got = Signal(int, bytes)

    def __init__(self, items):
        super().__init__()
        self.items = items

    def run(self):
        for row, url in self.items:
            if not url:
                continue
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=10) as r:
                    self.got.emit(row, r.read(4 << 20))
            except Exception:  # noqa
                pass


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME}  —  {APP_LATIN} {VERSION}")
        self.resize(1600, 960)
        self.setMinimumSize(1240, 780)
        self.setAcceptDrops(True)
        self.tmp = tempfile.mkdtemp(prefix="saql_")
        self.gen = 0
        self.live_gen = 0
        self.preview_running = False
        self.preview_pending = False
        self.live_running = False
        self.live_pending = False
        self.frame_cache: dict = {}
        self.export_worker: ExportWorker | None = None
        self.gpu_ok = False
        self._workers = []
        self._loading = False
        self.facecam_rect = [0.72, 0.05, 0.25, 0.25]
        self.cut_in = None
        self.cut_out = None
        self.cam_overlay = {"name": "", "size": [0, 0], "hole": [], "codec": ""}
        self.audio_vols: list = []
        self.text_layers: list = []
        self.transcripts: dict = self._load_json("transcripts.json", {})
        self.cap_style: dict = dict(CAP_DEFAULT)
        self.cap_worker = None
        self._txt_loading = False
        self.tour = None
        self.audio_rows: list = []
        self.user_presets: dict = self._load_json("presets.json", {})

        root = Backdrop()
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(18, 14, 18, 16)
        outer.setSpacing(14)
        body = QHBoxLayout()
        body.setSpacing(14)
        outer.addLayout(body, 1)
        main_col = QVBoxLayout()
        main_col.setSpacing(12)
        body.addLayout(main_col, 1)
        main_col.addLayout(self._header())

        self.page = 0
        split = QSplitter(Qt.Horizontal)
        split.setHandleWidth(12)
        self.left_stack = QStackedWidget()
        self.left_stack.addWidget(self._queue_panel())
        self.left_stack.addWidget(self._library_panel())
        self.left_stack.addWidget(self._caption_panel())
        self.left_stack.addWidget(self._summary_panel())
        split.addWidget(self.left_stack)
        mid = QSplitter(Qt.Vertical)
        mid.setHandleWidth(10)
        mid.addWidget(self._preview_panel())
        self.montage_panel_w = self._montage_panel()
        mid.addWidget(self.montage_panel_w)
        mid.setStretchFactor(0, 1)
        mid.setSizes([560, 330])
        split.addWidget(mid)
        self._settings_panel()
        self.right_stack = QStackedWidget()
        self.right_stack.addWidget(self._montage_side_panel())
        self.right_stack.addWidget(self.filters_panel)
        self.right_stack.addWidget(self.text_panel)
        self.right_stack.addWidget(self.audio_panel)
        self.right_stack.addWidget(self.export_panel)
        self.right_stack.addWidget(self.cam_panel)
        split.addWidget(self.right_stack)
        split.setStretchFactor(1, 1)
        self.right_stack.setMinimumWidth(420)
        split.setSizes([310, 790, 450])
        self.main_stack = QStackedWidget()
        self.main_stack.addWidget(split)
        self.main_stack.addWidget(self._download_page())
        self.main_stack.addWidget(self._publish_page())
        self.main_stack.addWidget(self._home_page())
        main_col.addWidget(self.main_stack, 1)
        outer.addWidget(self._bottom_bar())

        self.preview_timer = QTimer(self, singleShot=True, interval=120)
        self.preview_timer.timeout.connect(self.refresh_preview)
        self.live_timer = QTimer(self, singleShot=True, interval=650)
        self.live_timer.timeout.connect(self.refresh_live)

        self.apply_settings(E.Settings.from_dict(self._load_json("settings.json", {})))
        self.set_page(0)
        self.set_page(8)
        self._check_tools()
        self.project_path = ""
        self._update_url = f"https://github.com/{GITHUB_REPO}/releases/latest"
        QShortcut(QKeySequence("Ctrl+S"), self, activated=self.save_project)
        QShortcut(QKeySequence("Ctrl+Z"), self, activated=self.undo)
        QShortcut(QKeySequence("Ctrl+Y"), self, activated=self.redo)
        QShortcut(QKeySequence("Ctrl+Shift+Z"), self, activated=self.redo)
        self._hist, self._hist_i, self._hist_pending, self._hist_busy = [], -1, None, False
        self.hist_timer = QTimer(self, interval=450)
        self.hist_timer.timeout.connect(self._hist_tick)
        QTimer.singleShot(1500, self.hist_timer.start)
        QShortcut(QKeySequence("Ctrl+O"), self, activated=self.open_project)
        self.autosave_timer = QTimer(self, interval=60000)
        self.autosave_timer.timeout.connect(self._autosave)
        self.autosave_timer.start()
        self._check_update()
        ui = self._load_json("ui.json", {})
        if not ui.get("tour_offered"):
            QTimer.singleShot(1200, self._offer_tour)

    # =====================================================================
    # 🏠 Home — "وش نسوي اليوم؟"
    # =====================================================================
    def _home_page(self):
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.NoFrame)
        outer.addWidget(sc)
        body = QWidget()
        sc.setWidget(body)
        lay = QVBoxLayout(body)
        lay.setContentsMargins(40, 26, 40, 26)
        lay.setSpacing(18)
        self.home_hello = QLabel("", objectName="HomeHello")
        lay.addWidget(self.home_hello)
        lay.addWidget(QLabel("اختر وش تبي تسوي — والباقي علينا ✨", objectName="Muted"))
        grid = QGridLayout()
        grid.setSpacing(16)
        acts = [("montage", "مونتاج جديد", "قص لقطاتك، سلو موشن على الكلات، انتقالات وانترو", self._home_new, True),
                ("stream", "كلبات من ستريم", "حط ستريم طويل — نلقط لك أقوى اللحظات ونقصها تلقائي",
                 self._home_stream, False),
                ("tiktok", "حمّل من تيك توك", "تيك توك وإنستقرام بأعلى جودة وبدون علامة", lambda: self.set_page(5),
                 False),
                ("send", "انشر مقطع جاهز", "فحص الخوارزمية والكابشن والهاشتاقات وارفعه", self._home_publish, False)]
        for k, (ic, t, sub, fn, hot) in enumerate(acts):
            c = HomeCard(ic, t, sub, hot)
            c.clicked.connect(fn)
            grid.addWidget(c, 0, k)
        lay.addLayout(grid)
        row = QHBoxLayout()
        row.setSpacing(22)
        rc = QVBoxLayout()
        rc.setSpacing(10)
        rc.addWidget(QLabel("كمّل شغلك", objectName="HomeSection"))
        self.home_recent = QVBoxLayout()
        self.home_recent.setSpacing(8)
        rc.addLayout(self.home_recent)
        op = QPushButton("  فتح مشروع…", objectName="Chip")
        op.setIcon(QIcon(line_icon("open", 16)))
        op.clicked.connect(self.open_project)
        rc.addWidget(op, 0, Qt.AlignLeft)
        rc.addStretch(1)
        row.addLayout(rc, 3)
        rr = QVBoxLayout()
        rr.setSpacing(10)
        rr.addWidget(QLabel("وصفات جاهزة", objectName="HomeSection"))
        recipes = [("sparkle", "ستايل الستريم", "فلتر Vivid + واقعية + كابشن — للمقاطع العمودية", "stream"),
                   ("bolt", "مونتاج كلات", "زووم + فلاش + سلو بكيرف «بطل» على كل لقطة", "kills"),
                   ("film", "يوتيوب 4K", "عرضي بأعلى جودة وبدون كابشن", "yt")]
        for ic, t, sub, key in recipes:
            f = QFrame(objectName="Recent")
            f.setCursor(Qt.PointingHandCursor)
            h = QHBoxLayout(f)
            h.setContentsMargins(14, 10, 14, 10)
            il = QLabel()
            il.setPixmap(line_icon(ic, 22))
            h.addWidget(il)
            col = QVBoxLayout()
            col.setSpacing(2)
            col.addWidget(QLabel(t, objectName="CardTitle"))
            col.addWidget(QLabel(sub, objectName="Muted"))
            h.addLayout(col, 1)
            f.mouseReleaseEvent = lambda e, key=key: self._home_recipe(key)
            rr.addWidget(f)
        rr.addStretch(1)
        row.addLayout(rr, 2)
        lay.addLayout(row, 1)
        return page

    def _recent_list(self):
        ui = self._load_json("ui.json", {})
        return [p for p in ui.get("recent", []) if os.path.exists(p)]

    def _add_recent(self, path):
        ui = self._load_json("ui.json", {})
        rec = [p for p in ui.get("recent", []) if p != path]
        ui["recent"] = ([path] + rec)[:6]
        self._save_json("ui.json", ui)

    def _home_refresh(self):
        h = time.localtime().tm_hour
        greet = "صباح الخير" if 4 <= h < 12 else ("مساء الخير" if h < 18 else "مساء النور")
        self.home_hello.setText(f"{greet} 👋 وش نسوي اليوم؟")
        while self.home_recent.count():
            w = self.home_recent.takeAt(0).widget()
            if w:
                w.deleteLater()
        items = []
        auto = data_dir() / "autosave.vibory"
        if auto.exists() and not self.listw.count():
            try:
                d = json.loads(auto.read_text(encoding="utf-8"))
                n, m = len(d.get("clips", [])), len(d.get("segments", []))
                if n:
                    items.append(("آخر شغل (حفظ تلقائي)", f"{n} مقاطع" + (f" • {m} لقطات" if m else ""),
                                  str(auto), True, auto.stat().st_mtime))
            except Exception:  # noqa
                pass
        if self.listw.count():
            items.append(("المشروع المفتوح الحين", self.project_lbl.text(), "", None, time.time()))
        for p in self._recent_list():
            items.append((Path(p).stem, str(Path(p).parent), p, False, os.path.getmtime(p)))
        if not items:
            self.home_recent.addWidget(QLabel("لسا ما فيه مشاريع — ابدأ من فوق 👆", objectName="Muted"))
        for title, sub, path, is_auto, mt in items[:6]:
            f = QFrame(objectName="Recent")
            f.setCursor(Qt.PointingHandCursor)
            hl = QHBoxLayout(f)
            hl.setContentsMargins(14, 10, 14, 10)
            il = QLabel()
            il.setPixmap(line_icon("film" if path else "play", 22))
            hl.addWidget(il)
            col = QVBoxLayout()
            col.setSpacing(2)
            col.addWidget(QLabel(title, objectName="CardTitle"))
            sl = QLabel(sub, objectName="Muted")
            col.addWidget(sl)
            hl.addLayout(col, 1)
            hl.addWidget(QLabel(time.strftime("%d/%m %H:%M", time.localtime(mt)), objectName="Muted"))
            if path:
                f.mouseReleaseEvent = lambda e, p=path, a=is_auto: (self.load_project(p, is_autosave=a),
                                                                    self.set_page(0))
            else:
                f.mouseReleaseEvent = lambda e: self.set_page(0)
            self.home_recent.addWidget(f)

    def _home_new(self):
        self.set_page(0)
        if not self.listw.count():
            self.add_dialog()

    def _home_stream(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "اختر الستريم (أو أكثر من مقطع)", "", "Videos (*.mp4 *.mkv *.mov *.avi *.webm *.flv *.m4v *.ts)")
        if not files:
            return
        before = self.listw.count()
        self.add_files(files)
        if self.listw.count() == before:
            return
        self.listw.setCurrentRow(before)
        self.set_page(0)
        self.mont_toggle.setChecked(True) if hasattr(self, "mont_toggle") else None
        QTimer.singleShot(300, lambda: self._find_highlights(len(files) > 1))

    def _home_publish(self):
        self.set_page(6)
        if not getattr(self, "pub_path", ""):
            self._pub_pick()

    def _home_recipe(self, key):
        s = self.read_settings()
        if key == "stream":
            for k in range(self.lut.count()):
                if "vivid" in (self.lut.itemData(k) or "").lower():
                    self.lut.setCurrentIndex(k)
                    break
            self.status.setText("✨ تم: ستايل الستريم — أضف مقطعك")
            self.set_page(1)
        elif key == "kills":
            for i in range(self.seglist.count()):
                it = self.seglist.item(i)
                g = it.data(Qt.UserRole)
                fx = dict(g.get("fx") or {})
                fx.update(zoom=True, flash=True, slow=True, slow_curve="hero", slow_speed=0.3, slow_len=1.4,
                          slow_smooth="flow")
                g["fx"] = fx
                it.setData(Qt.UserRole, g)
            self._recipe_kills = True
            self._fx_load()
            self._rebuild_seq()
            self._update_montage_info()
            self.status.setText("💥 تم: مونتاج كلات — كل لقطة جديدة تاخذ زووم + فلاش + سلو «بطل»")
            self.set_page(0)
        elif key == "yt":
            if hasattr(self, "layout_cb"):
                for k in range(self.layout_cb.count()):
                    if self.layout_cb.itemData(k) == "landscape":
                        self.layout_cb.setCurrentIndex(k)
            self.status.setText("🎬 تم: يوتيوب — عرضي بأعلى جودة")
            self.set_page(4)

    # =====================================================================
    # ⬇️ Download page (TikTok / Instagram / YouTube Shorts)
    # =====================================================================
    def _dl_default_dir(self):
        base = QStandardPaths.writableLocation(QStandardPaths.MoviesLocation) or str(Path.home())
        return str(Path(base) / "NOVA Downloads")

    def _download_page(self):
        page = QWidget()
        outer = QHBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(14)

        main = QFrame(objectName="Panel")
        ml = QVBoxLayout(main)
        ml.setContentsMargins(22, 20, 22, 18)
        ml.setSpacing(12)
        hero = QLabel("جيب مقاطعك من تيك توك وإنستقرام بأعلى جودة", objectName="PageTitle")
        hero.setStyleSheet("font-size:21px;")
        hero.setWordWrap(True)
        ml.addWidget(hero)
        sub = QLabel("انسخ رابط المقطع (أو رابط حسابك) من التطبيق أو المتصفح — البرنامج يلقطه لحاله من الحافظة.",
                     objectName="Muted")
        sub.setWordWrap(True)
        ml.addWidget(sub)
        row = QHBoxLayout()
        row.setSpacing(8)
        self.dl_url = QLineEdit()
        self.dl_url.setPlaceholderText("https://www.tiktok.com/@…/video/…   أو   https://www.instagram.com/reel/…")
        self.dl_url.setLayoutDirection(Qt.LeftToRight)
        self.dl_url.setStyleSheet("font-size:15px;padding:12px 14px;border-radius:13px;")
        self.dl_url.returnPressed.connect(self._dl_probe)
        row.addWidget(self.dl_url, 1)
        paste = QPushButton("لصق")
        paste.clicked.connect(self._dl_paste)
        row.addWidget(paste)
        self.dl_probe_btn = QPushButton("جلب", objectName="Primary")
        self.dl_probe_btn.setStyleSheet("padding:11px 26px;font-size:14px;")
        self.dl_probe_btn.clicked.connect(self._dl_probe)
        row.addWidget(self.dl_probe_btn)
        ml.addLayout(row)
        chips = QHBoxLayout()
        chips.setSpacing(8)
        for t, u in (("🎵 افتح تيك توك", "https://www.tiktok.com/"),
                     ("📸 افتح إنستقرام", "https://www.instagram.com/"),
                     ("▶️ يوتيوب شورتس", "https://www.youtube.com/shorts")):
            b = QPushButton(t, objectName="Chip")
            b.setToolTip("يفتح في المتصفح — اختر المقطع وانسخ رابطه، والبرنامج يلقطه")
            b.clicked.connect(lambda _=False, u=u: webbrowser.open(u))
            chips.addWidget(b)
        chips.addStretch(1)
        self.dl_auto = Toggle("التقط الروابط من الحافظة تلقائيًا")
        self.dl_auto.set_now(True)
        chips.addWidget(self.dl_auto)
        ml.addLayout(chips)

        bar = QHBoxLayout()
        self.dl_count = QLabel("ما فيه مقاطع للحين", objectName="Muted")
        bar.addWidget(self.dl_count, 1)
        for t, fn in (("تحديد الكل", lambda: self._dl_check_all(True)),
                      ("إلغاء التحديد", lambda: self._dl_check_all(False))):
            b = QPushButton(t, objectName="Chip")
            b.clicked.connect(fn)
            bar.addWidget(b)
        ml.addLayout(bar)
        self.dl_list = QListWidget()
        self.dl_list.setIconSize(QSize(64, 112))
        self.dl_list.setSpacing(4)
        self.dl_list.setStyleSheet(
            "QListWidget{background:rgba(2,8,18,0.35);border:1px solid rgba(125,211,252,0.08);border-radius:14px;"
            "padding:6px;}QListWidget::item{padding:8px;border-radius:12px;margin:2px;color:#E8F0FA;}"
            "QListWidget::item:hover{background:rgba(125,211,252,0.06);}"
            "QListWidget::item:selected{background:rgba(56,189,248,0.16);}")
        self.dl_list.itemChanged.connect(lambda *_: self._dl_update_count())
        self.dl_list.itemDoubleClicked.connect(self._dl_open_item)
        ml.addWidget(self.dl_list, 1)
        self.dl_empty = QLabel("✨  الصق رابط فوق واضغط «جلب»\n\n"
                               "ينفع رابط مقطع واحد، أو رابط حساب كامل (تختار منه المقاطع اللي تبيها)",
                               objectName="Muted")
        self.dl_empty.setAlignment(Qt.AlignCenter)
        self.dl_empty.setStyleSheet("font-size:14px;")
        ml.addWidget(self.dl_empty)
        act = QHBoxLayout()
        self.dl_cancel_btn = QPushButton("إيقاف", objectName="Danger")
        self.dl_cancel_btn.hide()
        self.dl_cancel_btn.clicked.connect(self._dl_cancel)
        act.addWidget(self.dl_cancel_btn)
        od = QPushButton("فتح مجلد التحميلات")
        od.clicked.connect(lambda: self._reveal(self.dl_dir.text() or self._dl_default_dir()))
        act.addWidget(od)
        act.addStretch(1)
        self.dl_go = QPushButton("حمّل المحدد", objectName="Primary")
        self.dl_go.setEnabled(False)
        self.dl_go.clicked.connect(self._dl_start)
        glow(self.dl_go, ACCENT, 30, 140)
        act.addWidget(self.dl_go)
        ml.addLayout(act)
        outer.addWidget(main, 1)

        side = QFrame(objectName="Panel")
        side.setFixedWidth(380)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(14, 16, 14, 14)
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        inner = QWidget()
        lay = QVBoxLayout(inner)
        lay.setContentsMargins(0, 0, 4, 0)
        lay.setSpacing(12)
        sc.setWidget(inner)
        sl.addWidget(sc)

        f, c = card("🎞️", "الجودة", "يحمّل أعلى جودة ترفعها المنصة — بدون علامة مائية لما تتوفر")
        self.dl_quality = QComboBox()
        for t, v in (("أعلى جودة متوفرة (ننصح فيها)", "best"), ("لين 4K", "2160"), ("لين 2K", "1440"),
                     ("لين 1080p", "1080"), ("720p — حجم صغير", "720")):
            self.dl_quality.addItem(t, v)
        c.addWidget(self.dl_quality)
        lay.addWidget(f)

        f, c = card("✨", "تحسين بعد التحميل", "يكبّر الدقة ويزيد الفريمات للمقطع اللي نزل")
        c.addWidget(QLabel("الدقة"))
        self.dl_enh_h = QComboBox()
        for t, v in (("مثل ما هو", 0), ("2K (1440p)", 1440), ("4K (2160p)", 2160)):
            self.dl_enh_h.addItem(t, v)
        c.addWidget(self.dl_enh_h)
        c.addWidget(QLabel("الفريمات (السلاسة)"))
        self.dl_enh_fps = QComboBox()
        for t, v in (("مثل ما هي", 0), ("60 فريم", 60), ("120 فريم", 120)):
            self.dl_enh_fps.addItem(t, v)
        c.addWidget(self.dl_enh_fps)
        h = QLabel("💡 تيك توك وإنستقرام يضغطون المقاطع (غالبًا 1080p و30 فريم). التحسين يكبّر ويحدّد "
                   "ويولّد فريمات بين الفريمات عشان تطلع أنعم — بس ما يقدر يرجع تفاصيل ما كانت موجودة.\n"
                   "120 فريم و4K ياخذون وقت طويل.", objectName="Hint")
        h.setWordWrap(True)
        c.addWidget(h)
        lay.addWidget(f)

        f, c = card("🔐", "الحساب (للمقاطع اللي تبي تسجيل دخول)", "إنستقرام غالبًا يحتاجه")
        self.dl_cookies = QComboBox()
        for t, v in (("بدون", ""), ("Firefox", "firefox"), ("Chrome", "chrome"), ("Edge", "edge"),
                     ("Brave", "brave"), ("Opera", "opera"), ("ملف cookies.txt…", "__file__")):
            self.dl_cookies.addItem(t, v)
        self.dl_cookies.activated.connect(self._dl_cookie_pick)
        c.addWidget(self.dl_cookies)
        h = QLabel("اختر المتصفح اللي مسجل فيه دخول لحسابك. البرنامج يستخدمه بس عشان يوصل لمقاطعك "
                   "— ما يحفظ ولا يرسل شي. لو Chrome ما زبط، سكّره أو جرّب Firefox.", objectName="Muted")
        h.setWordWrap(True)
        c.addWidget(h)
        lay.addWidget(f)

        f, c = card("💾", "الحفظ")
        r2 = QHBoxLayout()
        self.dl_dir = QLineEdit(readOnly=True)
        self.dl_dir.setText(self._dl_default_dir())
        r2.addWidget(self.dl_dir, 1)
        b = QPushButton("…", objectName="Chip")
        b.clicked.connect(self._dl_choose_dir)
        r2.addWidget(b)
        c.addLayout(r2)
        self.dl_add = Toggle("أضف المقاطع للبرنامج بعد ما تنزل")
        self.dl_add.set_now(True)
        c.addWidget(self.dl_add)
        lay.addWidget(f)

        f, c = card("⚙️", "محرك التحميل", "yt-dlp — يتحدث عشان يلحق تغييرات المنصات")
        self.dl_engine_lbl = QLabel("", objectName="Muted")
        self.dl_engine_lbl.setWordWrap(True)
        c.addWidget(self.dl_engine_lbl)
        self.dl_engine_btn = QPushButton("حدّث محرك التحميل", objectName="Chip")
        self.dl_engine_btn.clicked.connect(self._dl_update_engine)
        c.addWidget(self.dl_engine_btn)
        lay.addWidget(f)
        note = QLabel("حمّل مقاطعك أنت أو مقاطع عندك إذن تستخدمها.", objectName="Muted")
        note.setWordWrap(True)
        lay.addWidget(note)
        lay.addStretch(1)
        outer.addWidget(side)

        self.dl_worker = None
        self.dl_items: list = []
        self._dl_refresh_engine()
        self._dl_update_count()
        QApplication.clipboard().dataChanged.connect(self._dl_clipboard)
        return page

    def _reveal(self, path):
        path = str(path)
        if os.name == "nt" and os.path.isfile(path):
            subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
            return
        folder = path if os.path.isdir(path) else str(Path(path).parent)
        Path(folder).mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))

    def _dl_refresh_engine(self):
        cmd = DL.base_cmd(data_dir())
        if cmd:
            self.dl_engine_lbl.setText("✓ جاهز")
            self.dl_engine_btn.setText("⬆️ حدّث محرك التحميل")
        else:
            self.dl_engine_lbl.setText("ينزل لحاله أول مرة تحمّل (حوالي 18 ميقا)")
            self.dl_engine_btn.setText("⬇️ نزّل محرك التحميل الحين")

    def _dl_engine(self, then):
        """Make sure yt-dlp is there, then call then(cmd)."""
        cmd = DL.base_cmd(data_dir())
        if cmd:
            then(cmd)
            return
        self.status.setText("أنزّل محرك التحميل (مرة وحدة بس)…")
        self.dl_engine_btn.setEnabled(False)
        w = FuncWorker(lambda: DL.install(data_dir()))

        def done(res):
            self.dl_engine_btn.setEnabled(True)
            self._dl_refresh_engine()
            if isinstance(res, Exception):
                QMessageBox.warning(self, APP_NAME, f"ما قدرت أنزّل محرك التحميل:\n{res}")
                return
            then(res)
        w.result.connect(done)
        self._workers.append(w)
        w.start()

    def _dl_update_engine(self):
        def go(cmd):
            self.dl_engine_lbl.setText("أحدّث…")
            w = FuncWorker(lambda: DL.self_update(cmd) or "✓ محدّث")
            w.result.connect(lambda r: self.dl_engine_lbl.setText(
                "✓ " + str(r)[-120:] if not isinstance(r, Exception) else f"ما زبط: {r}"))
            self._workers.append(w)
            w.start()
        self._dl_engine(go)

    def _dl_choose_dir(self):
        d = QFileDialog.getExistingDirectory(self, "مجلد التحميلات", self.dl_dir.text())
        if d:
            self.dl_dir.setText(d)

    def _dl_cookie_pick(self, i):
        if self.dl_cookies.itemData(i) == "__file__":
            f, _ = QFileDialog.getOpenFileName(self, "ملف الكوكيز", "", "cookies (*.txt)")
            if f:
                self.dl_cookies.setItemData(i, f)
                self.dl_cookies.setItemText(i, "📄 " + Path(f).name)
            else:
                self.dl_cookies.setCurrentIndex(0)

    def _dl_cookie_value(self):
        v = self.dl_cookies.currentData() or ""
        return "" if v == "__file__" else v

    def _dl_paste(self):
        t = QApplication.clipboard().text()
        self.dl_url.setText(DL.find_link(t) or t.strip())
        if self.dl_url.text():
            self._dl_probe()

    def _dl_clipboard(self):
        if not getattr(self, "dl_auto", None) or not self.dl_auto.isChecked():
            return
        link = DL.find_link(QApplication.clipboard().text())
        if not link or link == getattr(self, "_dl_last_clip", ""):
            return
        self._dl_last_clip = link
        self.dl_url.setText(link)
        site = {"tiktok": "تيك توك", "instagram": "إنستقرام", "youtube": "يوتيوب"}.get(DL.site_of(link), "")
        self.status.setText(f"📋 لقيت رابط {site} في الحافظة — روح «⬇️ التحميل» واضغط جلب")
        if self.page == 5:
            self._dl_probe()

    def _dl_probe(self):
        url = DL.find_link(self.dl_url.text()) or self.dl_url.text().strip()
        if not url.startswith("http"):
            QMessageBox.information(self, APP_NAME, "الصق رابط مقطع أو حساب من تيك توك أو إنستقرام.")
            return
        self.dl_probe_btn.setEnabled(False)
        self.dl_probe_btn.setText("أجلب…")
        cookies = self._dl_cookie_value()

        def go(cmd):
            w = FuncWorker(lambda: DL.probe(cmd, url, cookies))
            w.result.connect(self._dl_probed)
            self._workers.append(w)
            w.start()
        self._dl_engine(go)

    def _dl_probed(self, res):
        self.dl_probe_btn.setEnabled(True)
        self.dl_probe_btn.setText("جلب")
        if isinstance(res, Exception):
            QMessageBox.warning(self, APP_NAME, f"ما قدرت أجيب المقطع:\n\n{res}")
            return
        known = {it["url"] for it in self.dl_items}
        new = [it for it in res if it["url"] not in known]
        if not new:
            self.status.setText("المقاطع هذي موجودة في القائمة")
            return
        thumbs = []
        self.dl_list.blockSignals(True)
        for it in new:
            it["status"] = ""
            self.dl_items.append(it)
            li = QListWidgetItem()
            li.setFlags(li.flags() | Qt.ItemIsUserCheckable)
            li.setCheckState(Qt.Checked if len(res) == 1 else Qt.Unchecked)
            li.setIcon(self._dl_placeholder(it["site"]))
            li.setSizeHint(QSize(0, 128))
            self.dl_list.addItem(li)
            self._dl_item_text(self.dl_list.count() - 1)
            thumbs.append((self.dl_list.count() - 1, it.get("thumb", "")))
        self.dl_list.blockSignals(False)
        self._dl_update_count()
        tw = ThumbWorker(thumbs)
        tw.got.connect(self._dl_thumb)
        tw.finished.connect(lambda tw=tw: self._workers.remove(tw) if tw in self._workers else None)
        self._workers.append(tw)
        tw.start()
        if len(res) > 1:
            self.status.setText(f"لقيت {len(res)} مقطع — حدد اللي تبيه واضغط «حمّل المحدد»")

    def _dl_placeholder(self, site):
        pm = QPixmap(64, 112)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        g = QLinearGradient(0, 0, 0, 112)
        g.setColorAt(0, QColor("#0E2A4D"))
        g.setColorAt(1, QColor("#06101F"))
        p.setBrush(QBrush(g))
        p.setPen(QPen(QColor(56, 189, 248, 90), 1))
        p.drawRoundedRect(QRectF(0.5, 0.5, 63, 111), 10, 10)
        f = QFont()
        f.setPointSize(20)
        p.setFont(f)
        p.drawText(QRectF(0, 0, 64, 112), Qt.AlignCenter, {"tiktok": "🎵", "instagram": "📸", "youtube": "▶️"}.get(site, "🎞️"))
        p.end()
        return QIcon(pm)

    def _dl_thumb(self, row, data):
        img = QImage.fromData(data)
        if img.isNull() or row >= self.dl_list.count():
            return
        pm = QPixmap.fromImage(img).scaled(64, 112, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        pm = pm.copy((pm.width() - 64) // 2, (pm.height() - 112) // 2, 64, 112)
        out = QPixmap(64, 112)
        out.fill(Qt.transparent)
        p = QPainter(out)
        p.setRenderHint(QPainter.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, 64, 112), 10, 10)
        p.setClipPath(path)
        p.drawPixmap(0, 0, pm)
        p.end()
        self.dl_list.item(row).setIcon(QIcon(out))

    def _dl_item_text(self, row):
        it = self.dl_items[row]
        meta = [x for x in (it.get("uploader"), fmt_time(it["duration"]) if it.get("duration") else "",
                            f"{it['height']}p" if it.get("height") else "",
                            f"{int(it['fps'])} فريم" if it.get("fps") else "") if x]
        site = {"tiktok": "🎵 تيك توك", "instagram": "📸 إنستقرام", "youtube": "▶️ يوتيوب"}.get(it["site"], "🔗")
        lines = [it["title"], f"{site}   " + "  •  ".join(meta)]
        if it.get("status"):
            lines.append(it["status"])
        self.dl_list.blockSignals(True)
        self.dl_list.item(row).setText("\n".join(lines))
        self.dl_list.blockSignals(False)

    def _dl_checked(self):
        return [i for i in range(self.dl_list.count()) if self.dl_list.item(i).checkState() == Qt.Checked]

    def _dl_check_all(self, on):
        self.dl_list.blockSignals(True)
        for i in range(self.dl_list.count()):
            self.dl_list.item(i).setCheckState(Qt.Checked if on else Qt.Unchecked)
        self.dl_list.blockSignals(False)
        self._dl_update_count()

    def _dl_update_count(self):
        n, sel = self.dl_list.count(), len(self._dl_checked())
        self.dl_empty.setVisible(n == 0)
        self.dl_list.setVisible(n > 0)
        self.dl_count.setText(f"{n} مقطع  •  محدد {sel}" if n else "ما فيه مقاطع للحين")
        self.dl_go.setEnabled(sel > 0 and self.dl_worker is None)
        self.dl_go.setText(f"حمّل المحدد ({sel})" if sel else "حمّل المحدد")

    def _dl_open_item(self, li):
        row = self.dl_list.row(li)
        p = self.dl_items[row].get("path")
        if p and os.path.exists(p):
            self._reveal(p)
        else:
            webbrowser.open(self.dl_items[row]["url"])

    def _dl_start(self):
        rows = self._dl_checked()
        if not rows:
            return
        out = self.dl_dir.text() or self._dl_default_dir()
        Path(out).mkdir(parents=True, exist_ok=True)

        def go(cmd):
            jobs = [(r, self.dl_items[r]["url"]) for r in rows]
            self.dl_worker = DownloadWorker(cmd, jobs, out, self.dl_quality.currentData(),
                                            self._dl_cookie_value(), int(self.dl_enh_h.currentData() or 0),
                                            int(self.dl_enh_fps.currentData() or 0), self.gpu_ok)
            self.dl_worker.progress.connect(self._dl_progress)
            self.dl_worker.item_done.connect(self._dl_item_done)
            self.dl_worker.finished_all.connect(self._dl_all_done)
            self.dl_cancel_btn.show()
            self._dl_update_count()
            self._dl_done_paths = []
            self.dl_worker.start()
        self._dl_engine(go)

    def _dl_progress(self, row, frac, text):
        self.dl_items[row]["status"] = text
        self._dl_item_text(row)
        self.pbar.setValue(frac)
        self.status.setText(f"{self.dl_items[row]['title'][:40]} — {text}")

    def _dl_item_done(self, row, ok, msg):
        it = self.dl_items[row]
        if ok:
            it["path"] = msg
            info = E.probe(msg)
            it["status"] = f"✅ نزل  •  {info.width}×{info.height}  •  {int(round(info.fps))} فريم  —  دبل كليك يفتح مكانه"
            self._dl_done_paths.append(msg)
            self.dl_list.item(row).setCheckState(Qt.Unchecked)
        else:
            it["status"] = "❌ " + msg.splitlines()[0][:140]
            if msg and msg != "أُلغي":
                self._dl_last_err = msg
        self._dl_item_text(row)

    def _dl_all_done(self):
        self.dl_worker = None
        self.dl_cancel_btn.hide()
        self._dl_update_count()
        paths = getattr(self, "_dl_done_paths", [])
        if paths and self.dl_add.isChecked():
            self.add_files(paths)
        self.status.setText(f"✅ نزل {len(paths)} مقطع" + ("  •  انضافت للبرنامج" if paths and self.dl_add.isChecked() else "")
                            if paths else "ما نزل شي")
        err = getattr(self, "_dl_last_err", "")
        if not paths and err:
            QMessageBox.warning(self, APP_NAME, f"ما قدرت أحمّل:\n\n{err}")
        self._dl_last_err = ""

    def _dl_cancel(self):
        if self.dl_worker:
            self.dl_worker.cancel()

    # =====================================================================
    # 📤 Publish page: algorithm check + caption + semi-automatic upload
    # =====================================================================
    GAME_TAGS = {
        "Warzone": ["#warzone", "#callofduty", "#codwarzone", "#warzoneclips", "#gaming"],
        "Fortnite": ["#fortnite", "#fortniteclips", "#fortnitebr", "#epicgames", "#gaming"],
        "Valorant": ["#valorant", "#valorantclips", "#valorantace", "#riotgames", "#gaming"],
        "Apex Legends": ["#apexlegends", "#apex", "#apexclips", "#apexpredators", "#gaming"],
        "CS2": ["#cs2", "#counterstrike", "#csgo", "#cs2clips", "#gaming"],
        "GTA V": ["#gta5", "#gtaonline", "#gta", "#gtarp", "#gaming"],
        "EA FC": ["#eafc", "#fifa", "#fut", "#ultimateteam", "#gaming"],
        "Minecraft": ["#minecraft", "#minecraftclips", "#minecraftbuilds", "#mc", "#gaming"],
        "أي لعبة": ["#gaming", "#gamer", "#gamingclips", "#قيمنق", "#قيمر"],
    }

    def _publish_page(self):
        page = QWidget()
        outer = QHBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(14)

        # --- left: the video + algorithm check
        left = QFrame(objectName="Panel")
        left.setFixedWidth(430)
        ll = QVBoxLayout(left)
        ll.setContentsMargins(16, 16, 16, 16)
        ll.setSpacing(10)
        head = QHBoxLayout()
        ic = QLabel("", objectName="CardIcon")
        set_card_icon(ic, "🎬")
        ic.setAlignment(Qt.AlignCenter)
        head.addWidget(ic)
        head.addWidget(QLabel("المقطع اللي بتنشره", objectName="CardTitle"))
        head.addStretch(1)
        pick = QPushButton("اختر مقطع…", objectName="Chip")
        pick.clicked.connect(self._pub_pick)
        head.addWidget(pick)
        ll.addLayout(head)
        self.pub_thumb = QLabel()
        self.pub_thumb.setAlignment(Qt.AlignCenter)
        self.pub_thumb.setMinimumHeight(250)
        self.pub_thumb.setStyleSheet("background:rgba(2,8,18,0.5);border:1px dashed rgba(125,211,252,0.18);"
                                     "border-radius:14px;color:#8496B0;font-size:13px;")
        self.pub_thumb.setText("صدّر مقطعك من «🚀 التصدير»\nأو اضغط «اختر مقطع…»")
        ll.addWidget(self.pub_thumb, 1)
        self.pub_meta = QLabel("", objectName="Muted")
        self.pub_meta.setAlignment(Qt.AlignCenter)
        ll.addWidget(self.pub_meta)

        f, c = card("📊", "فحص الخوارزمية", "هل المقطع جاهز يوصل لناس أكثر؟")
        self.pub_score = QLabel("—")
        self.pub_score.setAlignment(Qt.AlignCenter)
        self.pub_score.setStyleSheet(f"font-size:30px;font-weight:900;color:{ACCENT};")
        c.addWidget(self.pub_score)
        self.pub_checks = QVBoxLayout()
        self.pub_checks.setSpacing(6)
        c.addLayout(self.pub_checks)
        ll.addWidget(f)
        outer.addWidget(left)

        # --- right: caption + publish
        right = QFrame(objectName="Panel")
        rl = QVBoxLayout(right)
        rl.setContentsMargins(20, 18, 20, 18)
        rl.setSpacing(12)
        t = QLabel("✍️ الكابشن والهاشتاقات", objectName="CardTitle")
        t.setStyleSheet("font-size:17px;")
        rl.addWidget(t)
        g = QHBoxLayout()
        g.addWidget(QLabel("اللعبة"))
        self.pub_game = QComboBox()
        for k in self.GAME_TAGS:
            self.pub_game.addItem(k, k)
        self.pub_game.currentIndexChanged.connect(self._pub_fill_tags)
        g.addWidget(self.pub_game, 1)
        rl.addLayout(g)
        self.pub_hook = QLineEdit()
        self.pub_hook.setPlaceholderText("أول جملة (الهوك) — مثال: ما توقعت أطلع منها حي 😳")
        self.pub_hook.textChanged.connect(self._pub_compose)
        rl.addWidget(self.pub_hook)
        self.pub_kw = QLineEdit()
        self.pub_kw.setPlaceholderText("كلمات يدوّر عليها الناس — مثال: وارزون كلات سولو، أفضل سلاح وارزون")
        self.pub_kw.textChanged.connect(self._pub_compose)
        rl.addWidget(self.pub_kw)
        rl.addWidget(QLabel("الهاشتاقات (اضغط عشان تضيف أو تشيل — الأفضل 3 إلى 5)"))
        self.pub_tags_w = QWidget()
        self.pub_tags_w.setLayoutDirection(Qt.LeftToRight)
        self.pub_tags = QHBoxLayout(self.pub_tags_w)
        self.pub_tags.setContentsMargins(0, 0, 0, 0)
        self.pub_tags.setSpacing(6)
        rl.addWidget(self.pub_tags_w)
        self.pub_caption = QPlainTextEdit()
        self.pub_caption.setPlaceholderText("الكابشن النهائي يطلع هنا وتقدر تعدّل عليه…")
        self.pub_caption.setMinimumHeight(120)
        self.pub_caption.textChanged.connect(self._pub_count)
        rl.addWidget(self.pub_caption, 1)
        self.pub_counter = QLabel("", objectName="Muted")
        rl.addWidget(self.pub_counter)
        tips = QLabel("💡 الخوارزمية تقيس كم ثانية يتفرجون، وهل يكملون المقطع، وكم مرة يرسلونه لغيرهم. "
                      "فخلّ أقوى لحظة في أول 3 ثواني، والمقطع قصير يخلص قبل ما يملون. "
                      "اكتب كلمات يدوّر عليها الناس في الكابشن (تيك توك صار محرك بحث). "
                      "وإنستقرام يسمح بـ 5 هاشتاقات بس.", objectName="Hint")
        tips.setWordWrap(True)
        rl.addWidget(tips)
        self.pub_hq = Toggle("جهّز نسخة بجودة مثالية لكل منصة قبل الرفع (ننصح فيها)")
        self.pub_hq.set_now(True)
        self.pub_hq.setToolTip("تيك توك: 1080×1920، H.264، 60 فريم لو المقطع 60، حوالي 16 ميقابت\n"
                               "إنستقرام: 1080×1920، H.264، 30 فريم، حوالي 11 ميقابت\n"
                               "فريمات ثابتة وصوت 48kHz — عشان ضغط المنصة ما يخرّب المقطع")
        rl.addWidget(self.pub_hq)
        pb = QHBoxLayout()
        pb.setSpacing(10)
        self.pub_tt = QPushButton("  ارفع على تيك توك", objectName="Primary")
        self.pub_tt.clicked.connect(lambda: self._pub_go("tiktok"))
        self.pub_ig = QPushButton("  ارفع على إنستقرام", objectName="Primary")
        self.pub_ig.clicked.connect(lambda: self._pub_go("instagram"))
        self.pub_yt = QPushButton("  يوتيوب شورتس")
        self.pub_yt.clicked.connect(lambda: self._pub_go("youtube"))
        for b, ic, col in ((self.pub_tt, "publish", INK), (self.pub_ig, "publish", INK), (self.pub_yt, "play", "#E8F0FA")):
            b.setIcon(QIcon(line_icon(ic, 18, col, 2.0)))
            b.setIconSize(QSize(18, 18))
            b.setEnabled(False)
            pb.addWidget(b)
        rl.addLayout(pb)
        self.pub_steps = QLabel("", objectName="Hint")
        self.pub_steps.setWordWrap(True)
        self.pub_steps.hide()
        rl.addWidget(self.pub_steps)
        outer.addWidget(right, 1)

        self.pub_path = ""
        self.pub_sel_tags: list = []
        self._pub_fill_tags()
        return page

    def _pub_fill_tags(self, *_):
        while self.pub_tags.count():
            it = self.pub_tags.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        tags = self.GAME_TAGS.get(self.pub_game.currentData(), [])
        self.pub_sel_tags = tags[:4]
        for tg in tags:
            b = QPushButton("\u200e" + tg, objectName="Chip")
            b.setCheckable(True)
            b.setChecked(tg in self.pub_sel_tags)
            b.toggled.connect(lambda on, tg=tg: self._pub_toggle_tag(tg, on))
            self.pub_tags.addWidget(b)
        self.pub_tags.addStretch(1)
        self._pub_compose()

    def _pub_toggle_tag(self, tg, on):
        if on and tg not in self.pub_sel_tags:
            self.pub_sel_tags.append(tg)
        elif not on and tg in self.pub_sel_tags:
            self.pub_sel_tags.remove(tg)
        self._pub_compose()

    def _pub_compose(self, *_):
        parts = []
        if self.pub_hook.text().strip():
            parts.append(self.pub_hook.text().strip())
        if self.pub_kw.text().strip():
            parts.append(self.pub_kw.text().strip())
        if self.pub_sel_tags:
            parts.append(" ".join(self.pub_sel_tags))
        self.pub_caption.setPlainText("\n\n".join(parts))

    def _pub_count(self):
        txt = self.pub_caption.toPlainText()
        n = len(txt)
        tags = len(re.findall(r"#\w+", txt))
        warn = "  ⚠️ إنستقرام يقبل 5 هاشتاقات بس" if tags > 5 else ""
        self.pub_counter.setText(f"{n} / 2200 حرف  •  {tags} هاشتاق{warn}")

    def _pub_pick(self):
        start = str(Path(self.last_out).parent) if getattr(self, "last_out", "") else ""
        f, _ = QFileDialog.getOpenFileName(self, "اختر المقطع", start, "Video (*.mp4 *.mov *.mkv *.webm)")
        if f:
            self._pub_set(f)

    def _pub_set(self, path):
        if not path or not os.path.exists(path):
            return
        self.pub_path = path
        for b in (self.pub_tt, self.pub_ig, self.pub_yt):
            b.setEnabled(True)
        info = E.probe(path)
        size = os.path.getsize(path) / (1 << 20)
        self.pub_meta.setText(f"{Path(path).name}\n{info.width}×{info.height}  •  {fmt_time(info.duration)}  •  "
                              f"{int(round(info.fps))} فريم  •  {size:.0f} ميقا")
        png = os.path.join(self.tmp, "pub_thumb.png")
        cmd = E.frame_command(path, png, min(1.0, info.duration / 3), None, info)
        ok, _e = E.run_frame(cmd)
        if ok and os.path.exists(png):
            pm = QPixmap(png).scaled(380, 250, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.pub_thumb.setPixmap(pm)
        self.pub_score.setText("…")
        self._pub_clear_checks()
        w = FuncWorker(lambda: self._pub_analyze(path, info))
        w.result.connect(self._pub_checks_ready)
        self._workers.append(w)
        w.start()

    def _pub_analyze(self, path, info):
        checks = []   # (ok: 2 good / 1 so-so / 0 bad, title, detail)
        ar = info.width / info.height if info.height else 1
        checks.append((2 if abs(ar - 9 / 16) < 0.03 else 0, "المقاس عمودي 9:16",
                       "مضبوط للتيك توك والريلز" if abs(ar - 9 / 16) < 0.03 else
                       "المقطع مو عمودي — حوّله من «الفلاتر ← الشكل» عشان يملا الشاشة"))
        short = min(info.width, info.height)
        checks.append((2 if short >= 1080 else 1 if short >= 720 else 0, "الدقة",
                       f"{short}p — " + ("ممتازة" if short >= 1080 else "مقبولة، 1080p أحسن" if short >= 720 else
                                         "قليلة — المنصات تقلل وصول المقاطع اللي دقتها ضعيفة")))
        d = info.duration
        checks.append((2 if d <= 60 else 1 if d <= 180 else 0, "المدة",
                       f"{fmt_time(d)} — " + ("قصير، أسهل الناس يكملونه للآخر" if d <= 60 else
                                              "تمام، بس كل ما قصر زادت نسبة الإكمال" if d <= 180 else
                                              "أطول من 3 دقايق — إنستقرام ما يوصله لناس ما يتابعونك")))
        checks.append((2 if info.fps >= 50 else 1 if info.fps >= 29 else 0, "السلاسة",
                       f"{int(round(info.fps))} فريم"))
        hook = None
        try:
            if info.has_audio and d > 4:
                x = HL._audio(path, info, -1, E.Settings())
                curve = HL.score_curve(x) if x is not None else None
                if curve is not None and len(curve) > 4:
                    import numpy as np
                    n3 = max(1, int(3.0 / HL.HOP))
                    first = float(np.mean(curve[:n3]))
                    top = float(np.percentile(curve, 90)) or 1.0
                    hook = max(0.0, min(1.0, first / top))
        except Exception:  # noqa
            hook = None
        if hook is not None:
            checks.append((2 if hook >= 0.6 else 1 if hook >= 0.35 else 0, "قوة الهوك (أول 3 ثواني)",
                           f"{int(hook * 100)}% — " + ("البداية قوية 🔥" if hook >= 0.6 else
                                                       "حط أقوى لقطة في البداية عشان ما يسحبون" if hook < 0.35 else
                                                       "لا بأس، بس لو تبدأ بالأكشن أحسن")))
        else:
            checks.append((1, "قوة الهوك (أول 3 ثواني)", "ما قدرت أحللها — تأكد إن أول 3 ثواني فيها أكشن"))
        checks.append((2 if info.has_audio else 0, "الصوت",
                       "فيه صوت" if info.has_audio else "المقطع بدون صوت — المنصات تقلل وصول المقاطع الصامتة"))
        cap = bool(self.cap_show.isChecked() and self.transcripts) or bool(self.text_layers)
        checks.append((2 if cap else 1, "نص أو كابشن على المقطع",
                       "موجود — يساعد اللي يتفرجون بدون صوت" if cap else
                       "كثير يتفرجون بدون صوت — جرّب «الكابشن التلقائي»"))
        return checks

    def _pub_clear_checks(self):
        while self.pub_checks.count():
            it = self.pub_checks.takeAt(0)
            if it.widget():
                it.widget().deleteLater()

    def _pub_checks_ready(self, res):
        self._pub_clear_checks()
        if isinstance(res, Exception):
            self.pub_score.setText("—")
            return
        total = sum(c[0] for c in res)
        score = int(round(100 * total / (2 * len(res))))
        self.pub_score.setText(f"{score}%")
        col = GOOD if score >= 80 else "#FBBF24" if score >= 55 else BAD
        self.pub_score.setStyleSheet(f"font-size:30px;font-weight:900;color:{col};")
        for ok, title, detail in res:
            ic = {2: "✅", 1: "🟡", 0: "⚠️"}[ok]
            l = QLabel(f"{ic}  <b>{title}</b><br><span style='color:#8496B0'>{detail}</span>")
            l.setWordWrap(True)
            l.setTextFormat(Qt.RichText)
            self.pub_checks.addWidget(l)

    def _pub_go(self, where):
        if not self.pub_path:
            return
        cap = self.pub_caption.toPlainText().strip()
        if where == "instagram" and len(re.findall(r"#\w+", cap)) > 5:
            QMessageBox.information(self, APP_NAME, "إنستقرام يقبل 5 هاشتاقات بس — شيل الزيادة أول.")
            return
        self._dl_last_clip = DL.find_link(cap)   # our own caption is not a link to download
        info = E.probe(self.pub_path)
        if self.pub_hq.isChecked() and not E.platform_ready(info, where):
            dst = str(Path(self.pub_path).with_name(Path(self.pub_path).stem + f"_NOVA_{where}.mp4"))
            if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(self.pub_path):
                self._pub_open(where, dst, cap)
                return
            cmd, length = E.platform_copy_command(self.pub_path, dst, where, info)
            name = {"tiktok": "تيك توك", "instagram": "إنستقرام", "youtube": "يوتيوب"}[where]
            for b in (self.pub_tt, self.pub_ig, self.pub_yt):
                b.setEnabled(False)
            self.status.setText(f"أجهز نسخة بجودة {name}…")
            w = CmdWorker(cmd, length, dst)
            w.progress.connect(lambda f, name=name: (self.pbar.setValue(f),
                                                      self.status.setText(f"أجهز نسخة بجودة {name}… {int(f * 100)}%")))
            w.done.connect(lambda res, where=where, cap=cap: self._pub_copy_done(where, res, cap))
            self._workers.append(w)
            w.start()
            return
        self._pub_open(where, self.pub_path, cap)

    def _pub_copy_done(self, where, res, cap):
        for b in (self.pub_tt, self.pub_ig, self.pub_yt):
            b.setEnabled(True)
        if isinstance(res, Exception):
            self.status.setText("ما قدرت أجهز النسخة — بأرفع المقطع مثل ما هو")
            res = self.pub_path
        else:
            self.pbar.setValue(1.0)
            self.status.setText("✅ النسخة جاهزة")
        self._pub_open(where, res, cap)

    def _pub_open(self, where, path, cap):
        name = {"tiktok": "تيك توك", "instagram": "إنستقرام", "youtube": "يوتيوب"}[where]
        if UP.available():
            win = UP.UploadPanel(data_dir(), where, path, cap)
            win.setWindowIcon(self.windowIcon())
            self._upwins = [w for w in getattr(self, "_upwins", []) if w.isVisible()] + [win]
            win.show()
            self.pub_steps.setText(f"✅ فتحت لك {name} في نافذة Chrome خاصة بالبرنامج: أول مرة سجّل دخولك، "
                                   "وبعدها البرنامج يرفع المقطع ويكتب الكابشن لحاله. أنت بس راجع واضغط Post.")
            if where == "instagram":
                self.pub_steps.setText(self.pub_steps.text() + "\nفي إنستقرام: لو طلع لك القص مربع، اختر «Original» عشان يبقى عمودي.")
            self.pub_steps.show()
            return
        # no built-in browser: old way (copy caption, open the page and the folder)
        QApplication.clipboard().setText(cap)
        webbrowser.open({"tiktok": "https://www.tiktok.com/tiktokstudio/upload",
                         "instagram": "https://www.instagram.com/",
                         "youtube": "https://www.youtube.com/upload"}[where])
        self._reveal(path)
        self.pub_steps.setText(f"✅ نسخت الكابشن، وفتحت لك {name} ومجلد المقطع.\n"
                               "اسحب المقطع لصفحة الرفع، والصق الكابشن (Ctrl+V)، وانشر.")
        self.pub_steps.show()

    # ---------------- persistence ----------------
    def _load_json(self, name, default):
        try:
            return json.loads((data_dir() / name).read_text(encoding="utf-8"))
        except Exception:  # noqa
            return default

    def _save_json(self, name, obj):
        try:
            (data_dir() / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2),
                                           encoding="utf-8")
        except OSError:
            pass

    # ---------------- header ----------------
    PAGES = [("✂️", "المونتاج", "قص لقطاتك من مقاطعك ورتبها"),
             ("🎨", "الفلاتر", "الألوان والواقعية والفيس كام والشكل"),
             ("✍️", "النصوص", "الكابشن التلقائي والنصوص والشعارات"),
             ("🔊", "الصوت", "تراكات OBS والموسيقى الخلفية"),
             ("🚀", "التصدير", "راجع وطلّع مقطعك"),
             ("⬇️", "التحميل", "جيب مقاطعك من تيك توك وإنستقرام بأعلى جودة"),
             ("📤", "النشر", "فحص الخوارزمية، الكابشن، وانشر على تيك توك وإنستقرام"),
             ("🎥", "الكام", "مكان الكام، إطارك من OBS، حجمها ولونها"),
             ("🏠", "الرئيسية", "وش نسوي اليوم؟"),
             ("✨", "الأنيميشن", "حدد جزء من اللقطة وحط عليه سلو، زووم، قلتش، وانتقالات")]
    NAV_ORDER = [8, 5, 0, 9, 1, 7, 2, 3, 4, 6]
    RIGHT_OF = {7: 5, 9: 0}

    NAV_ICONS = {0: "montage", 1: "style", 2: "text", 3: "sound", 4: "export", 5: "download", 6: "publish",
                 7: "camera", 8: "home", 9: "sparkle"}

    def _header(self):
        """Glass header: brand • floating stage pill • tools • export."""
        h = QHBoxLayout()
        h.setSpacing(10)
        brand = QHBoxLayout()
        brand.setSpacing(10)
        logo = QLabel()
        logo.setPixmap(make_logo(40))
        brand.addWidget(logo)
        bcol = QVBoxLayout()
        bcol.setSpacing(0)
        nm = QLabel("NOVA")
        nm.setStyleSheet("color:#FFFFFF;font-weight:800;font-size:16px;letter-spacing:4px;")
        nm.setLayoutDirection(Qt.LeftToRight)
        bcol.addWidget(nm)
        self.project_lbl = QLabel("مشروع جديد", objectName="Muted")
        bcol.addWidget(self.project_lbl)
        brand.addLayout(bcol)
        h.addLayout(brand)
        # hidden page title (kept for the tour / status)
        self.page_title = QLabel("", objectName="PageTitle")
        self.page_sub = QLabel("", objectName="Muted")
        self.page_title.hide()
        self.page_sub.hide()
        h.addStretch(1)
        pill = QFrame(objectName="Pill")
        pl = QHBoxLayout(pill)
        pl.setContentsMargins(6, 6, 6, 6)
        pl.setSpacing(4)
        self.page_group = QButtonGroup(self)
        for i in self.NAV_ORDER:
            _ic, txt, sub = self.PAGES[i]
            b = QToolButton(objectName="PillBtn")
            b.setText(txt)
            b.setIcon(nav_icon(self.NAV_ICONS[i], 18))
            b.setIconSize(QSize(18, 18))
            b.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setToolTip(sub)
            b.setFixedHeight(42)
            self.page_group.addButton(b, i)
            pl.addWidget(b)
        self.page_group.idClicked.connect(self.set_page)
        self.nav_pill = pill
        h.addWidget(pill)
        h.addStretch(1)
        tools = QFrame(objectName="Pill")
        tl = QHBoxLayout(tools)
        tl.setContentsMargins(5, 5, 5, 5)
        tl.setSpacing(2)
        for name, tip, fn in (("undo", "تراجع (Ctrl+Z)", lambda: self.undo()),
                              ("redo", "إعادة (Ctrl+Y)", lambda: self.redo()),
                              ("save", "حفظ المشروع (Ctrl+S)", self.save_project),
                              ("open", "فتح مشروع (Ctrl+O)", self.open_project),
                              ("help", "شرح البرنامج", self.start_tour)):
            b = QToolButton(objectName="IconBtn")
            b.setIcon(QIcon(line_icon(name, 18, "#9FB2CC")))
            b.setIconSize(QSize(18, 18))
            b.setToolTip(tip)
            b.setCursor(Qt.PointingHandCursor)
            b.setFixedSize(38, 38)
            b.clicked.connect(fn)
            tl.addWidget(b)
            if name == "help":
                self.help_btn = b
        self.status_dot = QToolButton(objectName="IconBtn")
        self.status_dot.setFixedSize(38, 38)
        self.status_dot.setIconSize(QSize(14, 14))
        self.status_dot.setCursor(Qt.WhatsThisCursor)
        tl.addWidget(self.status_dot)
        h.addWidget(tools)
        self.update_btn = QPushButton("", objectName="Accent")
        self.update_btn.setStyleSheet("padding:9px 14px;font-size:12px;border-radius:13px;")
        self.update_btn.hide()
        self.update_btn.clicked.connect(self._do_update)
        h.addWidget(self.update_btn)
        self.export_btn = QPushButton("  تصدير", objectName="Primary")
        self.export_btn.setIcon(QIcon(line_icon("export", 18, INK, 2.0)))
        self.export_btn.setIconSize(QSize(18, 18))
        self.export_btn.setStyleSheet("padding:11px 22px;font-size:14px;border-radius:14px;")
        self.export_btn.setCursor(Qt.PointingHandCursor)
        self.export_btn.clicked.connect(self.start_export)
        self.export_btn.setEnabled(False)
        glow(self.export_btn, ACCENT, 30, 150)
        h.addWidget(self.export_btn)
        # status badges are folded into one dot (details in its tooltip)
        self._badges = {}
        self.ff_badge = QLabel("FFmpeg …", objectName="Badge")
        self.gpu_badge = QLabel("فحص كرت الشاشة…", objectName="Badge")
        self.cv_badge = QLabel("", objectName="Badge")
        self.cap_badge = QLabel("", objectName="Badge")
        for b in (self.cap_badge, self.cv_badge, self.ff_badge, self.gpu_badge):
            b.hide()
        self._set_badge(self.cv_badge, "كشف الفيس كام ✓" if FC.HAVE_CV else "كشف الفيس كام ✕", FC.HAVE_CV)
        ok = CAP.available()
        self._set_badge(self.cap_badge, "الكابشن التلقائي ✓" if ok else "الكابشن غير مثبت", ok)
        return h

    def _sidebar(self):
        f = QFrame(objectName="Sidebar")
        f.setFixedWidth(108)
        v = QVBoxLayout(f)
        v.setContentsMargins(10, 14, 10, 14)
        v.setSpacing(8)
        logo = QLabel()
        logo.setPixmap(make_logo(58))
        logo.setAlignment(Qt.AlignCenter)
        glow(logo, ACCENT, 34, 170)
        v.addWidget(logo)
        name = QLabel("NOVA")
        name.setAlignment(Qt.AlignCenter)
        name.setStyleSheet("color:#FFFFFF;font-weight:900;font-size:17px;letter-spacing:4px;")
        v.addWidget(name)
        stu = QLabel("STUDIO")
        stu.setAlignment(Qt.AlignCenter)
        stu.setStyleSheet(f"color:{ACCENT};font-weight:800;font-size:9px;letter-spacing:4px;")
        v.addWidget(stu)
        v.addSpacing(14)
        self.page_group = QButtonGroup(self)
        for i in self.NAV_ORDER:
            ic, txt, _sub = self.PAGES[i]
            b = QToolButton(objectName="Nav")
            b.setText(f"{txt}")
            b.setIcon(emoji_icon(ic, 24))
            b.setIconSize(QSize(28, 28))
            b.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setFixedSize(86, 64)
            self.page_group.addButton(b, i)
            v.addWidget(b, 0, Qt.AlignHCenter)
        self.page_group.idClicked.connect(self.set_page)
        v.addStretch(1)
        for ic, txt, fn, tip in (("💾", "حفظ", self.save_project, "حفظ المشروع (Ctrl+S)"),
                                 ("📂", "فتح", self.open_project, "فتح مشروع (Ctrl+O)")):
            b = QToolButton(objectName="Nav")
            b.setText(txt)
            b.setIcon(emoji_icon(ic, 16))
            b.setIconSize(QSize(18, 18))
            b.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
            b.setFixedSize(86, 36)
            b.setToolTip(tip)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(fn)
            v.addWidget(b, 0, Qt.AlignHCenter)
        hb = QToolButton(objectName="Nav")
        hb.setText("شرح")
        hb.setIcon(emoji_icon("❔", 16))
        hb.setIconSize(QSize(18, 18))
        hb.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        hb.setFixedSize(86, 36)
        hb.setCursor(Qt.PointingHandCursor)
        hb.clicked.connect(self.start_tour)
        self.help_btn = hb
        v.addWidget(hb, 0, Qt.AlignHCenter)
        return f

    def _set_badge(self, b, text, good):
        b.setText(text)
        if hasattr(self, "_badges"):
            self._badges[id(b)] = (text, good)
            ff = self._badges.get(id(self.ff_badge))
            bad = [1] if (ff and not ff[1]) else []
            col = GOOD if not bad else "#FBBF24"
            self.status_dot.setIcon(QIcon(line_icon("dot", 14, col)))
            self.status_dot.setToolTip("حالة البرنامج:\n" + "\n".join(
                ("✓ " if g else "⚠ ") + t.replace(" ✓", "").replace(" ✕", "") for t, g in self._badges.values()))
        b.setStyleSheet("background:rgba(52,211,153,0.12);color:#34D399;border:1px solid rgba(52,211,153,0.3);"
                        if good else
                        "background:rgba(251,113,133,0.12);color:#FB7185;border:1px solid rgba(251,113,133,0.3);")

    def _check_tools(self):
        def check():
            ok = E.tools_ok()
            return ok, (E.gpu_available() if ok else False)
        w = FuncWorker(check)
        w.result.connect(self._tools_checked)
        self._workers.append(w)
        w.start()

    def _tools_checked(self, res):
        if isinstance(res, Exception):
            res = (False, False)
        ff, gpu = res
        self.gpu_ok = gpu
        self._set_badge(self.ff_badge, "FFmpeg ✓" if ff else "FFmpeg غير موجود", ff)
        self._set_badge(self.gpu_badge, "⚡ NVIDIA NVENC" if gpu else "التصدير بالمعالج (CPU)", gpu)
        if not gpu:
            self.gpu_chk.set_now(False)
            self.gpu_chk.setEnabled(False)
            self.gpu_chk.setToolTip("ما لقيت NVENC — حدّث تعريف كرت NVIDIA")
        if not ff:
            QMessageBox.warning(self, APP_NAME,
                                "ما لقيت FFmpeg.\nشغّل البرنامج من ملف Run.bat عشان ينزّله تلقائيًا.")

    # ---------------- queue ----------------
    def _queue_panel(self):
        p = QFrame(objectName="Panel")
        p.setMinimumWidth(290)
        lay = QVBoxLayout(p)
        lay.setContentsMargins(14, 16, 14, 14)
        lay.setSpacing(10)
        head = QHBoxLayout()
        ic = QLabel("", objectName="CardIcon")
        set_card_icon(ic, "🎞️")
        ic.setAlignment(Qt.AlignCenter)
        head.addWidget(ic)
        head.addWidget(QLabel("المقاطع", objectName="CardTitle"))
        head.addStretch(1)
        self.count_lbl = QLabel("0", objectName="Badge")
        self.count_lbl.setStyleSheet("background:rgba(56,189,248,0.18);color:#CBEFFF;")
        head.addWidget(self.count_lbl)
        lay.addLayout(head)
        add = QPushButton("＋  إضافة مقاطع", objectName="Accent")
        add.setCursor(Qt.PointingHandCursor)
        add.clicked.connect(self.add_dialog)
        lay.addWidget(add)
        self.listw = QListWidget()
        self.listw.setItemDelegate(ClipDelegate())
        self.listw.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.listw.setMouseTracking(True)
        self.listw.currentRowChanged.connect(self._on_select)
        lay.addWidget(self.listw, 1)
        row = QHBoxLayout()
        rm = QPushButton("حذف المحدد", objectName="Chip")
        rm.clicked.connect(self.remove_selected)
        clr = QPushButton("مسح الكل", objectName="Chip")
        clr.clicked.connect(self.clear_all)
        row.addWidget(rm)
        row.addWidget(clr)
        row.addStretch(1)
        lay.addLayout(row)

        f, c = card("✂️", "قص المقطع", "لهذا المقطع فقط")
        g = QGridLayout()
        g.setHorizontalSpacing(8)
        self.trim_s = QDoubleSpinBox(suffix=" ث", decimals=1, maximum=99999, singleStep=0.5)
        self.trim_e = QDoubleSpinBox(suffix=" ث", decimals=1, maximum=99999, singleStep=0.5)
        self.trim_e.setSpecialValueText("للنهاية")
        g.addWidget(QLabel("من"), 0, 0)
        g.addWidget(self.trim_s, 0, 1)
        b1 = QPushButton("الوقت الحالي", objectName="Chip")
        b1.clicked.connect(lambda: self.trim_s.setValue(self.cur_time()))
        g.addWidget(b1, 0, 2)
        g.addWidget(QLabel("إلى"), 1, 0)
        g.addWidget(self.trim_e, 1, 1)
        b2 = QPushButton("الوقت الحالي", objectName="Chip")
        b2.clicked.connect(lambda: self.trim_e.setValue(self.cur_time()))
        g.addWidget(b2, 1, 2)
        c.addLayout(g)
        self.trim_s.valueChanged.connect(self._trim_changed)
        self.trim_e.valueChanged.connect(self._trim_changed)
        lay.addWidget(f)
        return p

    def add_files(self, paths):
        added = 0
        for path in paths:
            if Path(path).suffix.lower() not in VIDEO_EXT:
                continue
            info = E.probe(path)
            d = {"path": str(Path(path).resolve()), "info": info, "ts": 0.0, "te": 0.0,
                 "status": "", "prog": 0.0, "thumb": None}
            it = QListWidgetItem()
            it.setData(Qt.UserRole, d)
            it.setToolTip(d["path"])
            self.listw.addItem(it)
            self._make_thumb(it, d)
            added += 1
        self.count_lbl.setText(str(self.listw.count()))
        if added:
            self._hl_fill_tracks()
        if added and self.listw.currentRow() < 0:
            self.listw.setCurrentRow(0)
        self._update_export_btn()

    def _make_thumb(self, it, d):
        png = os.path.join(self.tmp, f"thumb_{abs(hash(d['path']))}_{self.listw.count()}.png")

        def job():
            cmd = [E.FFMPEG, "-y", "-v", "error", "-ss", str(min(1.0, d["info"].duration / 3)),
                   "-i", d["path"], "-frames:v", "1", "-vf", "scale=240:-2", png]
            E.run_quiet(cmd, timeout=30)
            return png

        w = FuncWorker(job)

        def got(res, it=it):
            if isinstance(res, str) and os.path.exists(res):
                dd = it.data(Qt.UserRole)
                if dd is not None:
                    dd["thumb"] = QPixmap(res)
                    it.setData(Qt.UserRole, dd)
        w.result.connect(got)
        w.finished.connect(lambda w=w: self._workers.remove(w) if w in self._workers else None)
        self._workers.append(w)
        w.start()

    def add_dialog(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "اختر المقاطع", "", "Videos (*.mp4 *.mkv *.mov *.avi *.webm *.flv *.m4v *.ts)")
        self.add_files(files)

    def remove_selected(self):
        r = self.listw.currentRow()
        if r >= 0 and not self.export_worker:
            self.listw.takeItem(r)
            self.count_lbl.setText(str(self.listw.count()))
            if self.listw.count() == 0:
                self._clear_preview()
            self._update_export_btn()

    def clear_all(self):
        if self.export_worker:
            return
        self.listw.clear()
        self.count_lbl.setText("0")
        self._clear_preview()
        self._update_export_btn()

    def current(self):
        it = self.listw.currentItem()
        return it.data(Qt.UserRole) if it else None

    def _on_select(self, _row):
        d = self.current()
        if not d:
            return
        self.cut_in = self.cut_out = None
        self.tl.markers = d.get("hl", [])
        self._sync_marks()
        self._build_audio_ui(d)
        self._loading = True
        self.trim_s.setValue(d["ts"])
        self.trim_e.setValue(d["te"])
        dur = d["info"].duration
        self.tl.set_duration(dur)
        start = 0.0 if self._in_cut_view() else min(dur * 0.3, 10)
        self.tl.set_pos(start)
        self._loading = False
        self._tl_label()
        self._load_strip(d)
        if self.cut_player:
            self.cut_player.stop()
            self._pending_seek = start
            self.cut_player.setSource(QUrl.fromLocalFile(d["path"]))
        if self._in_cut_view():
            self.preview_stale = True
        else:
            self.refresh_preview()
            self.schedule_live()

    def _trim_changed(self):
        if self._loading:
            return
        it = self.listw.currentItem()
        if not it:
            return
        d = it.data(Qt.UserRole)
        d["ts"], d["te"] = self.trim_s.value(), self.trim_e.value()
        it.setData(Qt.UserRole, d)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        paths = []
        for u in e.mimeData().urls():
            p = Path(u.toLocalFile())
            if p.is_dir():
                paths += [str(x) for x in sorted(p.iterdir()) if x.suffix.lower() in VIDEO_EXT]
            else:
                paths.append(str(p))
        self.add_files(paths)

    # ---------------- preview ----------------
    def _preview_panel(self):
        p = QFrame(objectName="Panel")
        lay = QVBoxLayout(p)
        lay.setContentsMargins(14, 12, 14, 14)
        lay.setSpacing(10)

        top = QHBoxLayout()
        seg = QFrame()
        seg.setStyleSheet("QFrame{background:rgba(0,0,0,0.28);border-radius:12px;}")
        sl = QHBoxLayout(seg)
        sl.setContentsMargins(4, 4, 4, 4)
        sl.setSpacing(2)
        self.view_group = QButtonGroup(self)
        for i, t in [(3, "✂️  قص"), (4, "✋  صمّم"), (0, "قبل / بعد"), (1, "الشكل النهائي"), (2, "●  لايف")]:
            b = QPushButton(t, objectName="Seg")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            self.view_group.addButton(b, i)
            sl.addWidget(b)
        self.view_group.button(3).setChecked(True)
        self.view_group.idClicked.connect(self._set_view)
        top.addWidget(seg)
        top.addStretch(1)
        self.live_state = QLabel("", objectName="Badge")
        self.live_state.hide()
        top.addWidget(self.live_state)
        lay.addLayout(top)

        self.stack = QStackedWidget()
        self.compare = CompareView()
        self.final_view = CompareView()
        self.final_view.compare = False
        self.final_view.title = "الشكل النهائي يظهر هنا"
        self.final_view.sub = "أضف مقطع عشان تشوف النتيجة"
        self.stack.addWidget(self.compare)
        self.stack.addWidget(self.final_view)
        self.stack.addWidget(self._live_widget())
        self.stack.addWidget(self._cut_widget())
        self.stack.addWidget(self._design_widget())
        self.stack.setCurrentIndex(3)
        lay.addWidget(self.stack, 1)

        self.err_lbl = QLabel(objectName="Muted")
        self.err_lbl.setStyleSheet(f"color:{BAD};")
        self.err_lbl.setWordWrap(True)
        self.err_lbl.hide()
        lay.addWidget(self.err_lbl)

        tl = QHBoxLayout()
        tl.setSpacing(10)
        self.tl = Timeline()
        self.tl.scrubbed.connect(self._on_scrub)
        self.tl.released.connect(self._on_scrub_release)
        self.tl_lbl = QLabel("0:00.0", objectName="Value")
        self.tl_lbl.setMinimumWidth(64)
        self.seq_tl = Timeline()
        self.seq_tl.scrubbed.connect(self._on_seq_scrub)
        self.seq_tl.released.connect(self.schedule_live)
        self.seq_tl.hide()
        tl.addWidget(self.tl, 1)
        tl.addWidget(self.seq_tl, 1)
        tl.addWidget(self.tl_lbl)
        lay.addLayout(tl)

        # cut marks
        self.marks_row = QWidget()
        mk = QHBoxLayout(self.marks_row)
        mk.setContentsMargins(0, 0, 0, 0)
        mk.setSpacing(8)
        bi = QPushButton("⟦  بداية اللقطة  (I)", objectName="Chip")
        bi.clicked.connect(self.mark_in)
        bo = QPushButton("نهاية اللقطة  (O)  ⟧", objectName="Chip")
        bo.clicked.connect(self.mark_out)
        self.mark_lbl = QLabel("حدد بداية ونهاية اللقطة، بعدين أضفها للمونتاج", objectName="Muted")
        ba = QPushButton("أضف للمونتاج  (A)", objectName="Accent")
        ba.clicked.connect(self.add_segment)
        mk.addWidget(bi)
        mk.addWidget(bo)
        mk.addWidget(self.mark_lbl, 1)
        mk.addWidget(ba)
        lay.addWidget(self.marks_row)
        # keyboard: English + the same physical keys on an Arabic layout
        keys = [("I", "ه", self.mark_in), ("O", "خ", self.mark_out), ("A", "ش", self.add_segment),
                ("N", "ى", self.next_clip), ("P", "ح", self.prev_clip),
                ("Space", None, self.toggle_play),
                ("Right", None, lambda: self.step(1.0)), ("Left", None, lambda: self.step(-1.0)),
                ("Shift+Right", None, lambda: self.step(5.0)), ("Shift+Left", None, lambda: self.step(-5.0)),
                (".", "ز", lambda: self.step_frame(1)), (",", "و", lambda: self.step_frame(-1))]
        for k1, k2, fn in keys:
            for k in (k1, k2):
                if k:
                    QShortcut(QKeySequence(k), self, activated=fn)
        return p

    # ---- fast cut view (real video player, no rendering)
    def _cut_widget(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        if HAVE_MM:
            self.cut_video = QVideoWidget()
            self.cut_video.setStyleSheet("background:#000;")
            self.cut_player = QMediaPlayer(self)
            self.cut_audio = QAudioOutput(self)
            self.cut_player.setAudioOutput(self.cut_audio)
            self.cut_player.setVideoOutput(self.cut_video)
            self.cut_player.positionChanged.connect(self._cut_pos)
            self.cut_player.mediaStatusChanged.connect(self._cut_status)
            self.cut_player.playbackStateChanged.connect(self._cut_state)
            self._pending_seek = None
            lay.addWidget(self.cut_video, 1)
        else:
            self.cut_player = None
            lbl = QLabel("وضع القص يحتاج مكتبة QtMultimedia", objectName="Muted")
            lbl.setAlignment(Qt.AlignCenter)
            lay.addWidget(lbl, 1)
        bar = QHBoxLayout()
        bar.setSpacing(6)
        self.prev_btn = QPushButton("المقطع السابق (P)", objectName="Chip")
        self.prev_btn.clicked.connect(self.prev_clip)
        b5b = QPushButton("−5ث", objectName="Chip")
        b5b.clicked.connect(lambda: self.step(-5))
        bfb = QPushButton("◀ فريم", objectName="Chip")
        bfb.clicked.connect(lambda: self.step_frame(-1))
        self.play_btn = QPushButton("▶  تشغيل", objectName="Accent")
        self.play_btn.setMinimumWidth(110)
        self.play_btn.clicked.connect(self.toggle_play)
        bff = QPushButton("فريم ▶", objectName="Chip")
        bff.clicked.connect(lambda: self.step_frame(1))
        b5f = QPushButton("+5ث", objectName="Chip")
        b5f.clicked.connect(lambda: self.step(5))
        self.next_btn = QPushButton("المقطع التالي (N) ⏭", objectName="Chip")
        self.next_btn.clicked.connect(self.next_clip)
        self.cut_sound = Toggle("🔈")
        self.cut_sound.set_now(True)
        self.cut_sound.toggled.connect(lambda on: self.cut_player and self.cut_audio.setMuted(not on))
        bar.addWidget(self.next_btn)
        bar.addStretch(1)
        for b in (b5f, bff, self.play_btn, bfb, b5b):
            bar.addWidget(b)
        bar.addStretch(1)
        bar.addWidget(self.cut_sound)
        bar.addWidget(self.prev_btn)
        lay.addLayout(bar)
        hint = QLabel("مسافة: تشغيل/إيقاف  •  ← →: ثانية  •  Shift: ‏5 ثواني  •  , .: فريم  •  "
                      "I بداية  •  O نهاية  •  A أضف  •  N التالي", objectName="Hint")
        hint.setWordWrap(True)
        hint.setAlignment(Qt.AlignCenter)
        lay.addWidget(hint)
        return w

    def _in_cut_view(self):
        return self.stack.currentIndex() == 3 and self.cut_player is not None

    def _seek(self, sec, from_player=False):
        d = self.current()
        if not d:
            return
        sec = min(max(0.0, sec), d["info"].duration)
        self.tl.set_pos(sec)
        self._tl_label()
        if self.cut_player and not from_player:
            if self.cut_player.mediaStatus() in (QMediaPlayer.MediaStatus.LoadingMedia,
                                                 QMediaPlayer.MediaStatus.NoMedia):
                self._pending_seek = sec
            else:
                self.cut_player.setPosition(int(sec * 1000))
        if not self._in_cut_view():
            self.schedule_preview()

    def _on_scrub(self, sec):
        self._seek(sec)

    def _on_scrub_release(self):
        if self._in_cut_view():
            self.preview_stale = True
        else:
            self.schedule_live()

    def _cut_pos(self, ms):
        if self.cut_player and self.cut_player.playbackState() == QMediaPlayer.PlaybackState.PlayingState \
                and not self.tl._drag:
            self.tl.set_pos(ms / 1000)
            self._tl_label()

    def _cut_status(self, st):
        if st in (QMediaPlayer.MediaStatus.LoadedMedia, QMediaPlayer.MediaStatus.BufferedMedia) \
                and self._pending_seek is not None:
            self.cut_player.setPosition(int(self._pending_seek * 1000))
            self._pending_seek = None

    def _cut_state(self, state):
        playing = state == QMediaPlayer.PlaybackState.PlayingState
        self.play_btn.setText("⏸  إيقاف" if playing else "▶  تشغيل")
        if not playing:
            self.preview_stale = True

    def toggle_play(self):
        if not self.cut_player or not self.current():
            return
        if not self._in_cut_view():
            self.view_group.button(3).setChecked(True)
            self._set_view(3)
        if self.cut_player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.cut_player.pause()
            self._seek(self.cut_player.position() / 1000, from_player=True)
        else:
            self.cut_player.play()

    def step(self, sec):
        if self.cut_player and self.cut_player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.cut_player.pause()
        self._seek(self.cur_time() + sec)

    def step_frame(self, n):
        d = self.current()
        if d:
            self.step(n / max(1.0, d["info"].fps))

    def next_clip(self):
        r = self.listw.currentRow()
        if r < self.listw.count() - 1:
            self.listw.setCurrentRow(r + 1)

    def prev_clip(self):
        r = self.listw.currentRow()
        if r > 0:
            self.listw.setCurrentRow(r - 1)

    def _load_strip(self, d):
        if d.get("strip"):
            self.tl.set_strip(d["strip"])
            return
        self.tl.set_strip(None)
        dur = max(0.5, d["info"].duration)
        n = 24
        png = os.path.join(self.tmp, f"strip_{abs(hash(d['path']))}.png")
        fast = ["-skip_frame", "nokey"] if dur > 60 else []

        def job():
            E.run_quiet([E.FFMPEG, "-y", "-v", "error", *fast, "-i", d["path"], "-an",
                         "-vf", f"fps={n / dur:.5f},scale=-2:72,tile={n}x1", "-frames:v", "1", png],
                        timeout=180)
            return png
        w = FuncWorker(job)

        def got(res, path=d["path"]):
            if isinstance(res, str) and os.path.exists(res):
                pm = QPixmap(res)
                for i in range(self.listw.count()):
                    dd = self.listw.item(i).data(Qt.UserRole)
                    if dd["path"] == path:
                        dd["strip"] = pm
                        self.listw.item(i).setData(Qt.UserRole, dd)
                cur = self.current()
                if cur and cur["path"] == path:
                    self.tl.set_strip(pm)
        w.result.connect(got)
        w.finished.connect(lambda w=w: self._workers.remove(w) if w in self._workers else None)
        self._workers.append(w)
        w.start()

    def _montage_panel(self):
        p = QFrame(objectName="Panel")
        lay = QVBoxLayout(p)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(6)
        head = QHBoxLayout()
        ic = QLabel("", objectName="CardIcon")
        set_card_icon(ic, "🎬")
        ic.setAlignment(Qt.AlignCenter)
        head.addWidget(ic)
        head.addWidget(QLabel("المونتاج", objectName="CardTitle"))
        self.mont_info = QLabel("ما فيه لقطات — اسحب اللقطات لترتيبها", objectName="Muted")
        head.addWidget(self.mont_info)
        head.addStretch(1)
        head.addWidget(QLabel("الانتقال"))
        self.trans_cb = QComboBox()
        self.trans_cb.setMaxVisibleItems(16)
        self.trans_cb.setToolTip("الانتقال بين اللقطات في المونتاج")
        for v, tt in E.TRANSITION_NAMES:
            self.trans_cb.addItem(tt, v)
        head.addWidget(self.trans_cb)
        self.trans_dur = QComboBox()
        for tt, v in [("سريع 0.25ث", 0.25), ("عادي 0.35ث", 0.35), ("بطيء 0.6ث", 0.6)]:
            self.trans_dur.addItem(tt, v)
        self.trans_dur.setCurrentIndex(1)
        head.addWidget(self.trans_dur)
        dl = QPushButton("حذف اللقطة", objectName="Chip")
        dl.clicked.connect(self.remove_segment)
        cl = QPushButton("مسح", objectName="Chip")
        cl.clicked.connect(self.clear_segments)
        head.addWidget(cl)
        lay.addLayout(head)
        self.seglist = QListWidget()
        self.seglist.setItemDelegate(SegDelegate())
        self.seglist.setFlow(QListView.LeftToRight)
        self.seglist.setWrapping(False)
        self.seglist.setDragDropMode(QAbstractItemView.InternalMove)
        self.seglist.setDefaultDropAction(Qt.MoveAction)
        self.seglist.setFixedHeight(SegDelegate.H + 22)
        QShortcut(QKeySequence("K"), self, activated=lambda: self.set_kill_moment())
        QShortcut(QKeySequence("ن"), self, activated=lambda: self.set_kill_moment())
        self.seglist.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.seglist.itemDoubleClicked.connect(self._jump_segment)
        self.seglist.model().rowsMoved.connect(lambda *_: (self.seglist.viewport().update(),
                                                           self._update_montage_info()))
        self.seglist.setFixedHeight(SegDelegate.H + 14)
        lay.addWidget(self.seglist)
        self.seglist.hide()             # the layered timeline shows (and reorders) the shots now
        lay.insertWidget(0, self._tool_dock())
        self.layers = LayerTimeline()
        self.layers.segClicked.connect(self._layer_seg)
        self.layers.segMoved.connect(self._layer_move)
        self.layers.scrubbed.connect(self._layer_scrub)
        self.layers.rangeChanged.connect(self._layer_range)
        self.layers.rangeDone.connect(self._layer_range_done)
        lay.addWidget(self.layers)
        fxr = self._fx_row()
        lay.addWidget(fxr)
        fxr.hide()
        self.layers_timer = QTimer(self, interval=900)
        self.layers_timer.timeout.connect(self._refresh_layers)
        self.layers_timer.start()
        return p

    def _tool_dock(self):
        """Tool tiles under the preview: cutting tools on «المونتاج», effects on «الأنيميشن»."""
        self.tiles = {}
        self.dock_stack = QStackedWidget()

        def build(groups):
            w = QFrame(objectName="Dock")
            h = QHBoxLayout(w)
            h.setContentsMargins(8, 6, 8, 6)
            h.setSpacing(6)
            for gi, grp in enumerate(groups):
                if gi:
                    f = QFrame(objectName="DockSep")
                    f.setFixedWidth(1)
                    h.addWidget(f)
                for key, txt, tip, fn, acc in grp:
                    t = ToolTile(key, txt, tip, acc)
                    if fn is None:
                        t.setCheckable(True)
                        t.toggled.connect(lambda on, k=key: self._tile_fx(k, on))
                    else:
                        t.clicked.connect(fn)
                    if key in ("slow", "range"):
                        t.setCheckable(True)
                    self.tiles[key] = t
                    h.addWidget(t)
            h.addStretch(1)
            sc = QScrollArea()
            sc.setWidget(w)
            sc.setWidgetResizable(True)
            sc.setFrameShape(QFrame.NoFrame)
            sc.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            sc.setFixedHeight(w.sizeHint().height() + 10)
            return sc

        cut = [[("target", "لقط الأكشن", "يدور على الكلات واللحظات القوية ويقصها لك",
                 lambda: self._find_highlights(False), True)],
               [("sparkle", "الأنيميشن ←", "روح لقسم الأنيميشن: سلو، زووم، قلتش، انتقالات…",
                 lambda: self.set_page(9), False),
                ("play", "جرّب", "رندر سريع للقطة", self._fx_preview, False),
                ("trash", "حذف", "احذف اللقطة المحددة", self.remove_segment, False)]]
        anim = [[("range", "حدد جزء", "حدد جزء من اللقطة (اسحب الحدين يمين ويسار على التايملاين)\n"
                  "والإفكتات تصير على هذا الجزء بس", self._toggle_range, True)],
                [("slow", "سلو موشن", "سلو بكيرف سرعة — اضغط عشان تختار الكيرف", self.open_slowmo, False),
                 ("zoom", "زووم", "زووم داخل", None, False),
                 ("zoomout", "زووم آوت", "يبدأ مقرّب ويطلع", None, False),
                 ("shake", "هزة", "هزة كاميرا", None, False),
                 ("flash", "فلاش", "فلاش أبيض", None, False)],
                [("glitch", "قلتش", "تقطيع ألوان وتشويش", None, False),
                 ("rgb", "RGB", "انفصال ألوان", None, False),
                 ("bw", "أبيض وأسود", "يصير أبيض وأسود", None, False),
                 ("blur", "بلر", "تغبيش", None, False)],
                [("trans", "انتقال", "الانتقال بعد هذي اللقطة", self._pick_transition, False),
                 ("bolt", "لحظة الكل", "بدون «حدد جزء»: الإفكت يصير عند لحظة الكل (حرّك الشريط واضغط)",
                  self.set_kill_moment, False)],
                [("layout", "للكل", "طبّق أنيميشن هذي اللقطة على كل اللقطات", self._fx_apply_all, False),
                 ("play", "جرّب", "رندر سريع للقطة بأنيميشنها", self._fx_preview, False)]]
        self.dock_stack.addWidget(build(cut))
        self.dock_stack.addWidget(build(anim))
        self.dock_stack.setFixedHeight(max(self.dock_stack.widget(0).height(), self.dock_stack.widget(1).height()))
        return self.dock_stack

    def _cur_sg(self):
        it = self._cur_seg_item()
        return (it, it.data(Qt.UserRole)) if it else (None, None)

    def _store_sg(self, it, sg):
        it.setData(Qt.UserRole, sg)
        self._fx_load()
        self._rebuild_seq()
        self._update_montage_info()
        self._refresh_layers()

    def _toggle_range(self):
        it, sg = self._cur_sg()
        if not it:
            self.tiles["range"].setChecked(False)
            self.status.setText("اختر لقطة من التايملاين أول")
            return
        fx = dict(sg.get("fx") or {})
        if fx.get("range"):
            fx.pop("range")
            self.status.setText("شلت تحديد الجزء — الأنيميشن يرجع على لحظة الكل")
        else:
            d = sg["end"] - sg["start"]
            vid = (self.layers.data or {}).get("video", [])
            k = self.seglist.currentRow()
            mid = d / 2
            if 0 <= k < len(vid) and vid[k]["a"] <= self.layers.pos <= vid[k]["b"]:
                mid = self._out_to_src(sg, self.layers.pos - vid[k]["a"])
            a = max(0.0, min(d - 0.3, mid - 1.0))
            b = min(d, a + 2.0)
            fx["range"] = [round(sg["start"] + a, 3), round(sg["start"] + b, 3)]
            self.status.setText("✂ اسحب الحدّين البرتقاليين على التايملاين — وبعدين اختر الأنيميشن")
        sg["fx"] = fx
        self._store_sg(it, sg)

    def _out_to_src(self, sg, local):
        lo, hi = 0.0, sg["end"] - sg["start"]
        for _ in range(24):
            m = (lo + hi) / 2
            if E.seg_out_time(sg, m) < local:
                lo = m
            else:
                hi = m
        return lo

    def _layer_range(self, k, a_out, b_out):
        """Timeline handles moved -> store the part in source seconds."""
        if not (0 <= k < self.seglist.count()):
            return
        it = self.seglist.item(k)
        sg = it.data(Qt.UserRole)
        vid = self.layers.data.get("video", [])
        base = vid[k]["a"]
        fx = dict(sg.get("fx") or {})
        ra = self._out_to_src(sg, a_out - base)       # the block is drawn with the current effects
        rb = self._out_to_src(sg, b_out - base)
        fx["range"] = [round(sg["start"] + min(ra, rb), 3), round(sg["start"] + max(ra, rb), 3)]
        sg["fx"] = fx
        it.setData(Qt.UserRole, sg)
        self.status.setText(f"✂ الجزء: {fmt_time(fx['range'][0])} ← {fmt_time(fx['range'][1])}")

    def _layer_range_done(self):
        self._rebuild_seq()
        self._update_montage_info()
        self._refresh_layers()

    def _pick_transition(self):
        it, sg = self._cur_sg()
        if not it:
            self.status.setText("اختر لقطة أول")
            return
        if self.seglist.currentRow() >= self.seglist.count() - 1:
            self.status.setText("هذي آخر لقطة — الانتقال يكون بين لقطة واللي بعدها")
            return
        m = QMenu(self)
        cur = sg.get("tr") or "default"
        opts = [("default", "مثل الكل (" + self.trans_cb.currentText() + ")"), ("none", "✂️ بدون انتقال")]
        opts += [(k, t) for k, t in E.TRANSITION_NAMES if k not in ("none",)]
        for k, t in opts:
            a = m.addAction(t)
            a.setCheckable(True)
            a.setChecked(k == cur)
            a.triggered.connect(lambda _=False, k=k: self._set_transition(k))
        m.exec(QCursor.pos())

    def _set_transition(self, k):
        it, sg = self._cur_sg()
        if not it:
            return
        sg["tr"] = "" if k == "default" else k
        self._store_sg(it, sg)
        name = dict(E.TRANSITION_NAMES).get(k, "مثل الكل")
        self.status.setText(f"الانتقال بعد لقطة {self.seglist.currentRow() + 1}: {name}")

    def _layer_scrub(self, t):
        vid = (self.layers.data or {}).get("video", [])
        for k, it in enumerate(vid):
            if it["a"] <= t <= it["b"]:
                sg = self.seglist.item(k).data(Qt.UserRole)
                local, lo, hi = t - it["a"], 0.0, sg["end"] - sg["start"]
                for _ in range(24):            # invert the speed curve: output time -> source time
                    mid = (lo + hi) / 2
                    if E.seg_out_time(sg, mid) < local:
                        lo = mid
                    else:
                        hi = mid
                if self.seglist.currentRow() != k:
                    self.seglist.setCurrentRow(k)
                    self._jump_segment(self.seglist.item(k))
                self._seek(sg["start"] + lo)
                return

    def _layer_move(self, a, b):
        it = self.seglist.takeItem(a)
        self.seglist.insertItem(b, it)
        self.seglist.setCurrentRow(b)
        self.seglist.viewport().update()
        self._update_montage_info()
        self._rebuild_seq()
        self._refresh_layers()

    def _layer_seg(self, k):
        if 0 <= k < self.seglist.count():
            self.seglist.setCurrentRow(k)
            self._jump_segment(self.seglist.item(k))

    def _refresh_layers(self):
        if not hasattr(self, "layers") or not self.layers.isVisible():
            return
        try:
            segs = self.segments()
            durs = self._seq_durs()
            off = self.intro_dur.value() if self.intro_on.isChecked() else 0.0
            data = {"intro": [{"a": 0.0, "b": off, "label": "انترو"}] if off else []}
            vid = []
            starts, mtotal = E.montage_offsets(segs, durs, self.read_settings_light())
            for k, (sg, d) in enumerate(zip(segs, durs)):
                acc = off + starts[k]
                it = {"a": acc, "b": acc + d, "label": f"لقطة {k + 1}", "thumb": sg.get("thumb"),
                      "tr": E.seg_transition(segs, k, self.read_settings_light()) if k < len(segs) - 1 else ""}
                fx = E.seg_fx(sg)
                rg = E.seg_range(sg)
                if rg:
                    it["range"] = (acc + E.seg_out_time(sg, rg[0]), acc + E.seg_out_time(sg, rg[1]))
                    it["fxnames"] = " + ".join(n for k, n in FX_LABELS if fx.get(k))
                if fx:
                    t0, A, B, extra = E.seg_timing(sg)
                    if not rg:
                        it["kill"] = acc + E.seg_out_time(sg, t0)
                    if fx.get("slow"):
                        it["slow"] = (acc + A, acc + A + (B - A) + extra)
                vid.append(it)
            total = off + mtotal if segs else 0.0
            data["video"] = vid
            data["text"] = []
            for L in self.text_layers:
                a = off + float(L.get("start") or 0)
                b = off + float(L.get("end") or 0) if float(L.get("end") or 0) > 0 else total
                lab = "صورة" if L.get("type") == "image" else (L.get("text") or "").replace("\n", " ")
                data["text"].append({"a": a, "b": max(a + 0.2, b), "label": lab})
            data["cap"] = []
            if segs and getattr(self, "cap_show", None) is not None and self.cap_show.isChecked():
                for ln in self._cap_words_montage_cached():
                    data["cap"].append({"a": off + ln[0]["s"], "b": off + ln[-1]["e"],
                                        "label": " ".join(w["w"] for w in ln)})
            data["music"] = [{"a": off, "b": total, "label": "🎵 " + self.music_name}] \
                if self.music_name and total else []
            data["total"] = max(total, 1.0)
            self.layers.sel = self.seglist.currentRow()
            self.layers.set_data(data)
        except Exception:  # noqa — a drawing helper must never break editing
            pass

    def _cap_words_montage_cached(self):
        key = (tuple((sg["path"], sg["start"], sg["end"]) for sg in self.segments()), id(self.transcripts),
               len(self.transcripts) if hasattr(self.transcripts, "__len__") else 0)
        if getattr(self, "_capc_key", None) != key:
            try:
                n = int(self.cap_style.get("words", 4))
                self._capc = CAP.chunk(self._cap_words_montage()[0], n)
            except Exception:  # noqa
                self._capc = []
            self._capc_key = key
        return self._capc

    # ---- montage logic
    def _mark_text(self):
        a, b = self.cut_in, self.cut_out
        if a is None and b is None:
            self.mark_lbl.setText("حدد بداية ونهاية اللقطة، بعدين أضفها للمونتاج")
            return
        sa = fmt_time(a) if a is not None else "البداية"
        sb = fmt_time(b) if b is not None else "النهاية"
        d = self.current()
        dur = ((b if b is not None else (d["info"].duration if d else 0)) - (a or 0))
        self.mark_lbl.setText(f"اللقطة: من {sa} إلى {sb}  ({max(0, dur):.1f} ث)")

    def _sync_marks(self):
        self.tl.mark_in = self.cut_in
        self.tl.mark_out = self.cut_out
        self.tl.update()
        self._mark_text()

    def _sync_player_time(self):
        if self.cut_player and self.cut_player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.tl.set_pos(self.cut_player.position() / 1000)

    def mark_in(self):
        if not self.current():
            return
        self._sync_player_time()
        self.cut_in = self.cur_time()
        if self.cut_out is not None and self.cut_out <= self.cut_in:
            self.cut_out = None
        self._sync_marks()

    def mark_out(self):
        if not self.current():
            return
        self._sync_player_time()
        self.cut_out = self.cur_time()
        if self.cut_in is not None and self.cut_in >= self.cut_out:
            self.cut_in = None
        self._sync_marks()

    def add_segment(self):
        d = self.current()
        if not d:
            return
        a = self.cut_in or 0.0
        b = self.cut_out if self.cut_out is not None else d["info"].duration
        if b - a < 0.3:
            QMessageBox.information(self, APP_NAME, "اللقطة قصيرة مرة — حدد بداية ونهاية أبعد.")
            return
        self._append_segment(d["path"], d["info"], a, b, dict(self.default_fx(), at=None))
        self.cut_in = self.cut_out = None
        self._sync_marks()

    def _append_segment(self, path, info, a, b, fx=None, update=True):
        if fx is None and getattr(self, "_recipe_kills", False):
            fx = dict(zoom=True, flash=True, slow=True, slow_curve="hero", slow_speed=0.3, slow_len=1.4,
                      slow_smooth="flow")
        seg = {"path": path, "info": info, "start": round(a, 2), "end": round(b, 2),
               "thumb": None, "fx": fx or {}}
        it = QListWidgetItem()
        it.setData(Qt.UserRole, seg)
        it.setToolTip(f"{Path(path).name}\n{fmt_time(a)} → {fmt_time(b)}\nدبل كليك للانتقال")
        self.seglist.addItem(it)
        self.seglist.scrollToItem(it)
        png = os.path.join(self.tmp, f"seg_{self.seglist.count()}_{int(time.time() * 1000)}.png")
        tt = (fx or {}).get("at")
        tt = tt if tt is not None else a + min(0.5, (b - a) / 2)

        def job():
            E.run_quiet([E.FFMPEG, "-y", "-v", "error", "-ss", str(tt),
                         "-i", path, "-frames:v", "1", "-vf", "scale=240:-2", png], timeout=30)
            return png
        w = FuncWorker(job)

        def got(res, it=it):
            if isinstance(res, str) and os.path.exists(res):
                dd = it.data(Qt.UserRole)
                if dd is not None:
                    dd["thumb"] = QPixmap(res)
                    it.setData(Qt.UserRole, dd)
                    self._rebuild_seq()
        w.result.connect(got)
        w.finished.connect(lambda w=w: self._workers.remove(w) if w in self._workers else None)
        self._workers.append(w)
        w.start()
        if update:
            self._update_montage_info()

    # ---- kill effects (per segment)
    def default_fx(self):
        return {}

    def _fx_row(self):
        row = QWidget()
        h = QHBoxLayout(row)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(8)
        self.fx_lbl = QLabel("💥 الإفكتات:", objectName="Muted")
        h.addWidget(self.fx_lbl)
        self.fx_toggles = {}
        for k, txt in (("zoom", "زووم"), ("shake", "هزة"), ("flash", "فلاش"), ("slow", "سلو")):
            tg = Toggle(txt)
            tg.toggled.connect(lambda on, k=k: self._fx_set(k, on))
            self.fx_toggles[k] = tg
            h.addWidget(tg)
        self.slow_btn = QPushButton("🐢 كيرف السلو", objectName="Accent")
        self.slow_btn.setToolTip("سلو موشن بكيرف سرعة: سريع ← بطيء ← سريع، أو ارسم كيرفك")
        self.slow_btn.clicked.connect(self.open_slowmo)
        h.addWidget(self.slow_btn)
        h.addStretch(1)
        kb = QPushButton("لحظة الكل (K)", objectName="Chip")
        kb.setToolTip("حرّك الشريط على لحظة الكل بالضبط واضغط — الإفكتات تصير عندها")
        kb.clicked.connect(self.set_kill_moment)
        allb = QPushButton("للكل", objectName="Chip")
        allb.setToolTip("طبّق نفس الإفكتات على كل اللقطات")
        allb.clicked.connect(self._fx_apply_all)
        tryb = QPushButton("▶ جرّب", objectName="Accent")
        tryb.setToolTip("يرندر اللقطة المحددة بإفكتاتها ويشغلها في «لايف»")
        tryb.clicked.connect(self._fx_preview)
        for b in (kb, allb, tryb):
            h.addWidget(b)
        self.seglist.currentRowChanged.connect(self._fx_load)
        row.setEnabled(False)
        self.fx_row = row
        return row

    def _cur_seg_item(self):
        return self.seglist.currentItem()

    def _fx_load(self, *_):
        it = self._cur_seg_item()
        self.fx_row.setEnabled(it is not None)
        fx = (it.data(Qt.UserRole).get("fx") or {}) if it else {}
        for k, tg in self.fx_toggles.items():
            tg.set_now(bool(fx.get(k)))
        for k, t in getattr(self, "tiles", {}).items():
            if k in E.FX_KEYS or k == "range":
                t.blockSignals(True)
                t.setChecked(bool(fx.get(k)))
                t.blockSignals(False)
        if it:
            at = fx.get("at")
            self.fx_lbl.setText(f"💥 لقطة {self.seglist.currentRow() + 1}" +
                                (f" — الكل عند {fmt_time(at)}" if at is not None else ""))

    def _fx_set(self, k, on):
        it = self._cur_seg_item()
        if not it:
            return
        sg = it.data(Qt.UserRole)
        fx = dict(sg.get("fx") or {})
        fx[k] = on
        sg["fx"] = fx
        it.setData(Qt.UserRole, sg)
        self._rebuild_seq()
        self._update_montage_info()

    def _tile_fx(self, k, on):
        if not self._cur_seg_item():
            self.tiles[k].blockSignals(True)
            self.tiles[k].setChecked(False)
            self.tiles[k].blockSignals(False)
            self.status.setText("اختر لقطة من التايملاين أول")
            return
        if k in self.fx_toggles:
            self.fx_toggles[k].set_now(on)
        self._fx_set(k, on)
        self._refresh_layers()

    def open_slowmo(self):
        it = self._cur_seg_item()
        if not it:
            QMessageBox.information(self, APP_NAME, "اختر لقطة من المونتاج أول.")
            return
        sg = it.data(Qt.UserRole)
        dlg = SlowMoDialog(self, sg)
        if dlg.exec() != QDialog.Accepted:
            return
        if dlg.removed:
            fx = dict(sg.get("fx") or {})
            fx["slow"] = False
            new = {"__all__": False, "fx": fx}
        else:
            new = {"__all__": dlg.all_cb.isChecked(), "fx": dlg.result_fx()}
        keys = ("slow", "slow_curve", "slow_speed", "slow_len", "slow_smooth", "slow_points")
        targets = range(self.seglist.count()) if new["__all__"] else [self.seglist.currentRow()]
        for i in targets:
            x = self.seglist.item(i)
            g = x.data(Qt.UserRole)
            fx = dict(g.get("fx") or {})
            for k in keys:
                if k in new["fx"]:
                    fx[k] = new["fx"][k]
                else:
                    fx.pop(k, None)
            g["fx"] = fx
            x.setData(Qt.UserRole, g)
        self._fx_load()
        self._rebuild_seq()
        self._update_montage_info()

    def _fx_apply_all(self):
        it = self._cur_seg_item()
        if not it:
            return
        src = it.data(Qt.UserRole).get("fx") or {}
        for i in range(self.seglist.count()):
            x = self.seglist.item(i)
            sg = x.data(Qt.UserRole)
            fx = dict(sg.get("fx") or {})
            for k in E.FX_KEYS:
                fx[k] = bool(src.get(k))
            for k in ("slow_curve", "slow_speed", "slow_len", "slow_smooth", "slow_points"):
                if k in src:
                    fx[k] = src[k]
            sg["fx"] = fx
            x.setData(Qt.UserRole, sg)
        self._rebuild_seq()
        self._update_montage_info()
        self.status.setText("✓ طبّقت الإفكتات على كل اللقطات")

    def set_kill_moment(self):
        it = self._cur_seg_item()
        d = self.current()
        if not it or not d:
            return
        sg = it.data(Qt.UserRole)
        self._sync_player_time()
        t0 = self.cur_time()
        if sg["path"] != d["path"] or not (sg["start"] <= t0 <= sg["end"]):
            QMessageBox.information(self, APP_NAME, "حرّك الشريط داخل هذي اللقطة (على لحظة الكل) وبعدين اضغط.\n"
                                    "دبل كليك على اللقطة يوديك لها.")
            return
        fx = dict(sg.get("fx") or {})
        fx["at"] = round(t0, 2)
        if not any(fx.get(k) for k in ("zoom", "shake", "flash", "slow")):
            fx.update(zoom=True, flash=True)
        sg["fx"] = fx
        it.setData(Qt.UserRole, sg)
        self._fx_load()
        self._rebuild_seq()
        self._update_montage_info()

    def _fx_preview(self):
        it = self._cur_seg_item()
        if not it or not self.player or self.export_worker:
            return
        sg = {k: v for k, v in it.data(Qt.UserRole).items() if k != "thumb"}
        s = self.read_settings()
        s.quality, s.fps, s.text_pngs, s.cap_stream = 28, "30", [], []
        s.transition = "none"
        dst = os.path.join(self.tmp, f"fxprev_{int(time.time() * 1000)}.mp4")
        gpu = self.gpu_ok and s.use_gpu
        self.status.setText("▶ أرندر اللقطة بإفكتاتها…")

        def job():
            cmd, _ = E.montage_command([sg], s, dst, gpu)
            r = E.run_quiet([c for c in cmd if c not in ("-progress", "pipe:1")], cwd=str(E.LUT_DIR), timeout=600)
            if r.returncode != 0 and gpu:
                cmd, _ = E.montage_command([sg], s, dst, False)
                r = E.run_quiet([c for c in cmd if c not in ("-progress", "pipe:1")], cwd=str(E.LUT_DIR),
                                timeout=600)
            return dst if r.returncode == 0 else Exception((r.stderr or "")[-400:])
        w = FuncWorker(job)

        def got(res):
            if isinstance(res, Exception):
                self.status.setText("❌ ما زبطت المعاينة")
                return
            self.view_group.button(2).setVisible(True)
            self.view_group.button(2).setChecked(True)
            self.stack.setCurrentIndex(2)
            if self.cut_player:
                self.cut_player.pause()
            self.player.setSource(QUrl.fromLocalFile(res))
            self.player.play()
            self._live_badge("▶ معاينة الإفكتات", ACCENT2)
            self.status.setText("▶ هذي اللقطة بإفكتاتها — ارجع لـ «✂️ قص» تكمل")
        w.result.connect(got)
        w.finished.connect(lambda w=w: self._workers.remove(w) if w in self._workers else None)
        self._workers.append(w)
        w.start()

    # ---- automatic highlights
    def _auto_card(self, lay):
        f, c = card("⚡", "لقط الأكشن تلقائيًا", "البرنامج يسمع المقطع ويلقط لحظات الرمي والكلات")
        g = QGridLayout()
        g.setHorizontalSpacing(8)
        self.hl_count = QComboBox()
        for tt, v in [("3 لقطات", 3), ("5 لقطات", 5), ("8 لقطات", 8), ("12 لقطة", 12)]:
            self.hl_count.addItem(tt, v)
        self.hl_count.setCurrentIndex(1)
        self.hl_len = QComboBox()
        for tt, v in [("قصيرة (4 ث)", (3.0, 1.0)), ("عادية (6 ث)", (4.0, 2.0)), ("طويلة (9 ث)", (6.0, 3.0))]:
            self.hl_len.addItem(tt, v)
        self.hl_len.setCurrentIndex(1)
        self.hl_track = QComboBox()
        self.hl_track.addItem("صوت اللعبة (كل الصوت)", -1)
        g.addWidget(QLabel("كم لقطة"), 0, 0)
        g.addWidget(self.hl_count, 0, 1)
        g.addWidget(QLabel("طولها"), 1, 0)
        g.addWidget(self.hl_len, 1, 1)
        g.addWidget(QLabel("اسمع من"), 2, 0)
        g.addWidget(self.hl_track, 2, 1)
        c.addLayout(g)
        c.addWidget(QLabel("إفكتات تنحط على اللقطات تلقائيًا:"))
        fr = QGridLayout()
        self.hl_fx = {}
        for n_, (k, txt, on) in enumerate((("zoom", "🔍 زووم", True), ("flash", "⚡ فلاش", True),
                                           ("shake", "📳 هزة", False), ("slow", "🐢 سلو موشن", False))):
            tg = Toggle(txt)
            tg.set_now(on)
            self.hl_fx[k] = tg
            fr.addWidget(tg, n_ // 2, n_ % 2)
        c.addLayout(fr)
        b1 = QPushButton("لقط الأكشن من المقطع الحالي", objectName="Primary")
        b1.setStyleSheet("font-size:13px;padding:10px;")
        b1.clicked.connect(lambda: self._find_highlights(False))
        b2 = QPushButton("من كل المقاطع", objectName="Accent")
        b2.clicked.connect(lambda: self._find_highlights(True))
        c.addWidget(b1)
        c.addWidget(b2)
        self.hl_status = QLabel("", objectName="Muted")
        self.hl_status.setWordWrap(True)
        c.addWidget(self.hl_status)
        self.hl_btns = (b1, b2)
        lay.addWidget(f)

    def _hl_fill_tracks(self):
        pool = [self.listw.item(k).data(Qt.UserRole) for k in range(self.listw.count())]
        n = max([len(d["info"].audio_tracks) for d in pool] or [0])
        best = next((d for d in pool if len(d["info"].audio_tracks) == n), None)
        cur = self.hl_track.currentData()
        self.hl_track.blockSignals(True)
        self.hl_track.clear()
        self.hl_track.addItem("صوت اللعبة (كل الصوت)", -1)
        for i in range(n):
            title = best["info"].audio_tracks[i]["title"] if best else ""
            self.hl_track.addItem(f"تراك {i + 1}" + (f" — {title}" if title else ""), i)
        self.hl_track.setCurrentIndex(max(0, self.hl_track.findData(cur)))
        self.hl_track.blockSignals(False)

    def _find_highlights(self, all_clips):
        if all_clips:
            clips = [self.listw.item(k).data(Qt.UserRole) for k in range(self.listw.count())]
        else:
            clips = [self.current()] if self.current() else []
        clips = [d for d in clips if d and d["info"].audio_tracks]
        if not clips:
            QMessageBox.information(self, APP_NAME, "أضف مقطع فيه صوت أول.")
            return
        n = int(self.hl_count.currentData())
        before, after = self.hl_len.currentData()
        track = int(self.hl_track.currentData())
        s = self.read_settings()
        for b in self.hl_btns:
            b.setEnabled(False)
        self.hl_status.setText("⏳ أسمع المقاطع وأدوّر على الأكشن…")
        jobs = [(d["path"], d["info"]) for d in clips]

        def job():
            return [(p, info, HL.find(p, info, n, before, after, track, s)) for p, info in jobs]
        w = FuncWorker(job)
        w.result.connect(self._highlights_ready)
        w.finished.connect(lambda w=w: self._workers.remove(w) if w in self._workers else None)
        self._workers.append(w)
        w.start()

    def _highlights_ready(self, res):
        for b in self.hl_btns:
            b.setEnabled(True)
        if isinstance(res, Exception):
            self.hl_status.setText(f"❌ صار خطأ: {res}")
            return
        fx_on = {k: tg.isChecked() for k, tg in self.hl_fx.items()}
        total = 0
        for path, info, hls in res:
            for k in range(self.listw.count()):
                dd = self.listw.item(k).data(Qt.UserRole)
                if dd["path"] == path:
                    dd["hl"] = [h["peak"] for h in hls]
                    self.listw.item(k).setData(Qt.UserRole, dd)
            for h in hls:
                self._append_segment(path, info, h["start"], h["end"], dict(fx_on, at=h["peak"]), update=False)
                total += 1
        self._update_montage_info()
        cur = self.current()
        self.tl.markers = cur.get("hl", []) if cur else []
        self.tl.update()
        self.hl_status.setText(f"✅ لقطت {total} لقطة أكشن وحطيتها في المونتاج تحت. احذف اللي ما تبيه."
                               if total else "ما لقيت أكشن واضح — جرّب «اسمع من» تراك اللعبة.")

    def remove_segment(self):
        r = self.seglist.currentRow()
        if r >= 0 and not self.export_worker:
            self.seglist.takeItem(r)
            self._update_montage_info()

    def clear_segments(self):
        if not self.export_worker:
            self.seglist.clear()
            self._update_montage_info()

    def segments(self):
        return [self.seglist.item(i).data(Qt.UserRole) for i in range(self.seglist.count())]

    def _update_montage_info(self):
        segs = self.segments()
        if not segs:
            self.mont_info.setText("ما فيه لقطات — حدد I و O وأضف")
        else:
            tot = sum(s["end"] - s["start"] for s in segs)
            self.mont_info.setText(f"{len(segs)} لقطات • {fmt_time(tot)}  —  اسحب اللقطات لترتيبها")
        had = getattr(self, "_seg_count", 0)
        self._seg_count = len(segs)
        self.mont_toggle.setEnabled(bool(segs))
        self.mont_toggle.setText(f"صدّر المونتاج كمقطع واحد ({len(segs)} لقطات)" if segs
                                 else "صدّر المونتاج كمقطع واحد (ما فيه لقطات)")
        self.mont_toggle.updateGeometry()
        if not segs:
            self.mont_toggle.set_now(False)
        elif had == 0:
            self.mont_toggle.set_now(True)
        self._rebuild_seq()
        self._update_export_btn()
        if getattr(self, "page", 0) == 2:
            self._cap_refresh_table()

    def _jump_segment(self, it):
        seg = it.data(Qt.UserRole)
        for i in range(self.listw.count()):
            if self.listw.item(i).data(Qt.UserRole)["path"] == seg["path"]:
                self.listw.setCurrentRow(i)
                break
        self._seek(seg["start"])
        self.cut_in, self.cut_out = seg["start"], seg["end"]
        self._sync_marks()

    def _live_widget(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        bar = QHBoxLayout()
        self.live_split = Toggle("نص قبل / نص بعد")
        self.live_split.set_now(True)
        self.live_split.toggled.connect(self.schedule_live)
        bar.addWidget(self.live_split)
        bar.addSpacing(12)
        bar.addWidget(QLabel("المدة"))
        self.live_dur = QComboBox()
        for t, v in [("3 ثواني", 3), ("5 ثواني", 5), ("8 ثواني", 8)]:
            self.live_dur.addItem(t, v)
        self.live_dur.setCurrentIndex(1)
        self.live_dur.currentIndexChanged.connect(self.schedule_live)
        bar.addWidget(self.live_dur)
        bar.addStretch(1)
        self.live_sound = Toggle("🔈 الصوت")
        self.live_sound.set_now(True)
        self.live_sound.toggled.connect(lambda on: hasattr(self, "audio_out") and
                                        self.audio_out.setMuted(not on))
        bar.addWidget(self.live_sound)
        rb = QPushButton("⟳ رندر الحين", objectName="Chip")
        rb.clicked.connect(self.refresh_live)
        bar.addWidget(rb)
        lay.addLayout(bar)
        hint = QLabel("المعاينة اللايف تشتغل وتعيد نفسها، وكل ما تغيّر إعداد يرندرها من جديد تلقائيًا "
                      "(بجودة معاينة أخف عشان تكون سريعة — التصدير النهائي بالجودة الكاملة).",
                      objectName="Hint")
        hint.setWordWrap(True)
        lay.addWidget(hint)
        if HAVE_MM:
            self.video = QVideoWidget()
            self.video.setStyleSheet("background:#000;border-radius:12px;")
            self.player = QMediaPlayer(self)
            self.player.setVideoOutput(self.video)
            self.audio_out = QAudioOutput(self)
            self.player.setAudioOutput(self.audio_out)
            try:
                self.player.setLoops(QMediaPlayer.Loops.Infinite)
            except AttributeError:
                self.player.setLoops(-1)
            lay.addWidget(self.video, 1)
        else:
            self.player = None
            lbl = QLabel("المعاينة اللايف تحتاج مكتبة QtMultimedia", objectName="Muted")
            lbl.setAlignment(Qt.AlignCenter)
            lay.addWidget(lbl, 1)
        self.live_files: list[str] = []
        return w

    # ---------------- pages ----------------
    PAGE_VIEWS = {0: [3, 2, 4], 9: [3, 2], 1: [4, 0, 1, 2], 2: [1, 2], 3: [2, 1], 4: [1, 2], 7: [4, 1, 2, 0]}
    PAGE_DEFAULT = {0: 3, 1: 0, 2: 1, 3: 2, 4: 1, 7: 1, 9: 3}
    LEFT_OF = {0: 0, 1: 1, 2: 2, 3: 3, 4: 3, 7: 0, 9: 0}

    def _fade_in(self, w):
        """Quick, soft fade when a panel changes (skipped for anything holding a video surface)."""
        try:
            from PySide6.QtWidgets import QGraphicsOpacityEffect
            from PySide6.QtCore import QPropertyAnimation, QEasingCurve
        except Exception:  # noqa
            return
        eff = QGraphicsOpacityEffect(w)
        w.setGraphicsEffect(eff)
        an = QPropertyAnimation(eff, b"opacity", w)
        an.setDuration(220)
        an.setStartValue(0.0)
        an.setEndValue(1.0)
        an.setEasingCurve(QEasingCurve.OutCubic)
        an.finished.connect(lambda: w.setGraphicsEffect(None))
        an.start()
        w._fade_anim = an

    def set_page(self, i):
        if getattr(self, "page", None) != i and hasattr(self, "right_stack"):
            QTimer.singleShot(0, lambda: [self._fade_in(x) for x in
                                          ((self.main_stack.currentWidget(),) if i in (5, 6, 8)
                                           else (self.left_stack, self.right_stack))])
        self.page = i
        self.page_group.button(i).setChecked(True)
        ic, ttl, sub = self.PAGES[i]
        self.page_title.setText(f"{ic}  {ttl}")
        self.page_sub.setText(sub)
        self.export_btn.setVisible(i not in (5, 6, 8))
        if i == 8:
            self.main_stack.setCurrentIndex(3)
            self._home_refresh()
            return
        if i in (5, 6):
            self.main_stack.setCurrentIndex(i - 4)
            if i == 6:
                if self.last_out and self.last_out != self.pub_path and os.path.exists(self.last_out):
                    self._pub_set(self.last_out)
            elif i == 5 and not self.dl_url.text():
                link = DL.find_link(QApplication.clipboard().text())
                if link:
                    self.dl_url.setText(link)
            return
        self.main_stack.setCurrentIndex(0)
        self.left_stack.setCurrentIndex(self.LEFT_OF[i])
        self.right_stack.setCurrentIndex(self.RIGHT_OF.get(i, i))
        ic, ttl, sub = self.PAGES[i]
        self.page_title.setText(f"{ic}  {ttl}")
        self.page_sub.setText(sub)
        self.montage_panel_w.setVisible(i in (0, 9))
        self.marks_row.setVisible(i == 0)
        if hasattr(self, "dock_stack"):
            self.dock_stack.setCurrentIndex(1 if i == 9 else 0)
            self.layers.range_edit = i == 9
            self.layers.update()
        allowed = self.PAGE_VIEWS[i]
        for vid in (0, 1, 2, 3):
            self.view_group.button(vid).setVisible(vid in allowed)
        seq = i not in (0, 9) and self.seglist.count() > 0
        self.tl.setVisible(not seq)
        self.seq_tl.setVisible(seq)
        if seq:
            self._rebuild_seq()
        view = self.stack.currentIndex() if self.stack.currentIndex() in allowed else self.PAGE_DEFAULT[i]
        self.view_group.button(view).setChecked(True)
        self.preview_stale = True
        self._set_view(view)
        self._tl_label()
        if i == 1:
            self._refresh_library()
        if i == 2:
            self._cap_fill_tracks()
            self._cap_refresh_table()
        if i in (3, 4):
            # show the audio tracks of the clip that has the most tracks (montage or list)
            pool = [sg for sg in self.segments()] or \
                [self.listw.item(k).data(Qt.UserRole) for k in range(self.listw.count())]
            if pool:
                best = max(pool, key=lambda x: len(x["info"].audio_tracks))
                full = next((self.listw.item(k).data(Qt.UserRole) for k in range(self.listw.count())
                             if self.listw.item(k).data(Qt.UserRole)["path"] == best["path"]), best)
                self._build_audio_ui(full)
            self._update_summary()

    def _seq_durs(self):
        return [max(0.2, sg["end"] - sg["start"]) + E.seg_timing(sg)[3] for sg in self.segments()]

    def _rebuild_seq(self):
        segs = self.segments()
        if not segs:
            self.seq_tl.blocks = []
            self.seq_tl.update()
            if self.page != 0:
                self.tl.show()
                self.seq_tl.hide()
            return
        durs = self._seq_durs()
        total = sum(durs)
        self.seq_tl.set_duration(total)
        blocks, acc = [], 0.0
        for sg, d in zip(segs, durs):
            blocks.append((acc, acc + d, sg.get("thumb")))
            acc += d
        self.seq_tl.blocks = blocks
        self.seq_tl.set_pos(min(self.seq_tl.pos, total))
        if self.page != 0:
            self.tl.hide()
            self.seq_tl.show()

    def _seq_mode(self):
        return self.page != 0 and self.seglist.count() > 0

    def preview_target(self):
        """(clip-dict, time) the preview should show: a montage position on pages 2/3."""
        if self._seq_mode():
            segs, durs = self.segments(), self._seq_durs()
            t, acc = self.seq_tl.pos, 0.0
            for k, (sg, d) in enumerate(zip(segs, durs)):
                if t < acc + d or k == len(segs) - 1:
                    local = max(0.0, t - acc)
                    _t0, A, B, extra = E.seg_timing(sg)
                    if extra > 0 and local > A:
                        local = A + (local - A) * E.SLOW_SPEED if local <= A + (B - A) / E.SLOW_SPEED \
                            else local - extra
                    return sg, sg["start"] + min(sg["end"] - sg["start"] - 0.05, local)
                acc += d
        d = self.current()
        return d, self.tl.pos

    def _on_seq_scrub(self, sec):
        self._tl_label()
        self.preview_timer.start()

    def _design_widget(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        bar = QHBoxLayout()
        tip = QLabel("✋ اسحب الكام واللعب بالماوس • كبّر وصغّر من الزوايا • الخط الأحمر = بالنص بالضبط",
                     objectName="Hint")
        bar.addWidget(tip, 1)
        self.custom_cam_tg = Toggle("الكام")
        self.custom_cam_tg.set_now(True)
        self.custom_cam_tg.toggled.connect(self._design_cam_toggle)
        bar.addWidget(self.custom_cam_tg)
        presets = [("كام فوق", [0.0, 0.36, 1.0, 0.48], [0.5, 0.05, 0.56]),
                   ("كام تحت", [0.0, 0.3, 1.0, 0.42], [0.5, 0.74, 0.5]),
                   ("كام بالركن", [0.0, 0.0, 1.0, 1.0], [0.8, 0.04, 0.34])]
        for name, gb, cm in presets:
            b = QPushButton(name, objectName="Chip")
            b.setToolTip("نقطة بداية — بعدها عدّل بيدك")
            b.clicked.connect(lambda _=False, gb=gb, cm=cm: self._design_preset(gb, cm))
            bar.addWidget(b)
        lay.addLayout(bar)
        self.design = LayoutCanvas()
        self.design.changed.connect(self._design_changed)
        lay.addWidget(self.design, 1)
        self.design_btn = self.view_group.button(4)
        return w

    def _design_preset(self, gb, cm):
        self.design.game = list(gb)
        self.design.cam = list(cm)
        self.design.update()
        self._design_changed()

    def _design_cam_toggle(self, on):
        self.design.cam_on = on
        self.design.update()
        self.preview_stale = True

    def _design_changed(self):
        cx, top, cw = self.design.cam
        self.cam_w.setValue(cw, silent=True)
        self.cam_x.setValue(cx, silent=True)
        self.cam_y.setValue(min(0.8, top), silent=True)
        self.preview_stale = True

    def _design_load(self):
        d, tt = self.preview_target()
        self.design.cam = [self.cam_x.value(), self.cam_y.value(), self.cam_w.value()]
        if not d:
            self.design.set_source(None, self.facecam_rect)
            return
        key = (d["path"], round(tt, 1), self.cam_overlay.get("name"), tuple(self.cam_overlay.get("hole") or []),
               tuple(self.facecam_rect))
        if getattr(self, "_design_key", None) == key:
            self.design.zoom, self.design.center = self.zoom.value(), self.crop_c.value()
            self.design.update()
            return
        self._design_key = key
        png = os.path.join(self.tmp, "design_src.png")
        ok, _ = E.run_frame(E.frame_command(d["path"], png, tt, None, d["info"]))
        ov = None
        name = self.cam_overlay.get("name")
        if name:
            frames = getattr(self, "_ov_frames", None)
            if frames:
                ov = QImage(frames[-1])
            else:
                path = E.OVERLAY_DIR / name
                if path.suffix.lower() == ".png":
                    ov = QImage(str(path))
                else:
                    op = os.path.join(self.tmp, "design_ov.png")
                    if E.overlay_first_frame(name, E.overlay_codec(name), op):
                        ov = QImage(op)
        self.design.set_source(QImage(png) if ok else None, self.facecam_rect, ov, self.cam_overlay.get("hole"),
                               self.zoom.value(), self.crop_c.value())


    def _set_view(self, i):
        if i == 4 and self.layout_cb.currentData() != "vertical_custom":
            i = 1
        self.stack.setCurrentIndex(i)
        if i == 4:
            self._design_load()
        if i != 3 and self.cut_player:
            self.cut_player.pause()
        if i == 2:
            self.refresh_live()
        elif self.player:
            self.player.pause()
        if i in (0, 1) and getattr(self, "preview_stale", True):
            self.preview_stale = False
            self.refresh_preview()

    def cur_time(self):
        return self.tl.pos

    def _tl_label(self, *_):
        if self._seq_mode():
            self.tl_lbl.setText(fmt_time(self.seq_tl.pos))
        else:
            self.tl_lbl.setText(fmt_time(self.cur_time()))

    def _clear_preview(self):
        self.compare.set_images(None, None)
        self.final_view.set_images(None, None)
        if getattr(self, "cut_player", None):
            self.cut_player.stop()
            self.cut_player.setSource(QUrl())
        self.tl.set_strip(None)
        if self.player:
            self.player.stop()

    def schedule_preview(self):
        if not self._loading and hasattr(self, "design") and self.stack.currentIndex() == 4:
            self.design.zoom, self.design.center = self.zoom.value(), self.crop_c.value()
            self.design.update()
            QTimer.singleShot(0, self._design_load)
        if not self._loading:
            self.preview_timer.start()
            self.schedule_live()

    def refresh_preview(self):
        d, tt = self.preview_target()
        if not d:
            return
        if self.preview_running:
            self.preview_pending = True
            return
        self.preview_running = True
        self.gen += 1
        self.compare.busy = self.final_view.busy = True
        self.compare.update()
        self.final_view.update()
        ps = self.read_settings()
        t_out = self.seq_tl.pos if self._seq_mode() else max(0.0, tt - (d.get("ts") or 0))
        W, H = E.out_dims(ps, d["info"])
        ps.text_pngs = render_texts(ps.text_layers, W, H, self.tmp, at=t_out)
        if ps.cap_on:
            cp = caption_still(self.cap_lines_ctx(), self.cap_style, W, H, t_out, self.tmp)
            if cp:
                ps.text_pngs.append([cp, 0, 0])
        w = PreviewWorker(self.gen, d["path"], tt, ps, d["info"], self.tmp, self.frame_cache)
        w.done.connect(self._preview_done)
        w.finished.connect(lambda w=w: self._workers.remove(w) if w in self._workers else None)
        self._workers.append(w)
        w.start()

    def _preview_done(self, gen, before, enh, final, err):
        self.preview_running = False
        self.compare.busy = self.final_view.busy = False
        if gen == self.gen:
            b, a, f = QPixmap(before), QPixmap(enh), QPixmap(final)
            s = self.read_settings()
            self.compare.guard = list(self.facecam_rect) if s.protect_face else None
            self.final_view.guard = (list(self.facecam_rect)
                                     if s.protect_face and s.layout == "landscape" else None)
            self.compare.set_images(b if not b.isNull() else None, a if not a.isNull() else None)
            self.final_view.set_images(None, f if not f.isNull() else None)
            self.err_lbl.setVisible(bool(err))
            self.err_lbl.setText(("خطأ في المعاينة: " + err.strip().splitlines()[-1]) if err.strip() else "")
        keep = {f"enh_{gen}.png", f"final_{gen}.png"}
        for old in Path(self.tmp).glob("*_*.png"):
            if (old.name.startswith("enh_") or old.name.startswith("final_")) and old.name not in keep:
                try:
                    old.unlink()
                except OSError:
                    pass
        if self.preview_pending:
            self.preview_pending = False
            self.refresh_preview()

    # ---- live ----
    def schedule_live(self, *_):
        if not self._loading and self.stack.currentIndex() == 2:
            self.live_timer.start()

    def refresh_live(self):
        d, tt = self.preview_target()
        if not d or not self.player or self.export_worker:
            return
        if self.live_running:
            self.live_pending = True
            return
        self.live_running = True
        self.live_gen += 1
        self._live_badge("⏺ يرندر…", ACCENT2)
        dur = float(self.live_dur.currentData())
        t = min(tt, max(0.0, d["info"].duration - dur))
        s = self.read_settings()
        t_out = self.seq_tl.pos if self._seq_mode() else max(0.0, t - (d.get("ts") or 0))
        W, H = E.out_dims(s, d["info"])
        items = []
        for it in render_texts(s.text_layers, W, H, self.tmp):
            a, b = it[1] - t_out, (it[2] - t_out if it[2] else 0)
            if it[2] and b <= 0:
                continue
            anim = it[3] if a >= 0 else "none"
            items.append([it[0], max(0.0, a), max(0.0, b) if it[2] else 0, anim, it[4], it[5]])
        s.text_pngs = items
        if s.cap_on:
            lines = []
            for ln in self.cap_lines_ctx():
                if ln["e"] > t_out and ln["s"] < t_out + dur:
                    lines.append(dict(ln, s=ln["s"] - t_out, e=ln["e"] - t_out,
                                      words=[dict(w, s=w["s"] - t_out, e=w["e"] - t_out) for w in ln["words"]]))
            s.cap_stream = build_caption_stream(lines, self.cap_style, W, H, dur, self.tmp,
                                                f"live{self.live_gen}") if lines else []
        w = LiveWorker(self.live_gen, d["path"], t, dur, s, d["info"],
                       self.live_split.isChecked() and True, self.gpu_ok and s.use_gpu, self.tmp)
        w.done.connect(self._live_done)
        w.finished.connect(lambda w=w: self._workers.remove(w) if w in self._workers else None)
        self._workers.append(w)
        w.start()

    def _live_badge(self, text, color):
        self.live_state.show()
        self.live_state.setText(text)
        c = QColor(color)
        self.live_state.setStyleSheet(
            f"background:rgba({c.red()},{c.green()},{c.blue()},0.15);color:{color};"
            f"border:1px solid rgba({c.red()},{c.green()},{c.blue()},0.4);")

    def _live_done(self, gen, path, err):
        self.live_running = False
        if path and gen == self.live_gen:
            self.player.setSource(QUrl.fromLocalFile(path))
            if self.stack.currentIndex() == 2:
                self.player.play()
            self.live_files.append(path)
            self._live_badge("● LIVE", BAD)
            while len(self.live_files) > 2:
                old = self.live_files.pop(0)
                try:
                    os.remove(old)
                except OSError:
                    pass
        elif not path:
            self._live_badge("خطأ في الرندر", BAD)
            self.err_lbl.setVisible(True)
            self.err_lbl.setText("خطأ في المعاينة اللايف: " + (err.strip().splitlines() or [""])[-1])
        if self.live_pending:
            self.live_pending = False
            self.refresh_live()

    # ---------------- settings ----------------
    def _scroll_panel(self):
        p = QFrame(objectName="Panel")
        p.setMinimumWidth(390)
        outer = QVBoxLayout(p)
        outer.setContentsMargins(8, 10, 8, 10)
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        inner = QWidget()
        lay = QVBoxLayout(inner)
        lay.setContentsMargins(8, 4, 8, 4)
        lay.setSpacing(12)
        sc.setWidget(inner)
        outer.addWidget(sc)
        p.scroll = sc
        return p, lay

    def _settings_panel(self):
        self.filters_panel, lay = self._scroll_panel()
        self.text_panel, lay_t = self._scroll_panel()
        self.audio_panel, lay_a = self._scroll_panel()
        self.export_panel, lay_e = self._scroll_panel()
        self.cam_panel, lay_c = self._scroll_panel()

        # style
        f, c = card("🎨", "الستايل", "اختر ستايل جاهز، بعدين عدّل على ذوقك")
        self.preset = QComboBox()
        self._fill_presets()
        self.preset.activated.connect(self._apply_preset)
        c.addWidget(self.preset)
        r = QHBoxLayout()
        sv = QPushButton("حفظ ستايلي", objectName="Chip")
        sv.clicked.connect(self._save_preset)
        dl = QPushButton("حذف", objectName="Chip")
        dl.clicked.connect(self._delete_preset)
        r.addWidget(sv)
        r.addWidget(dl)
        r.addStretch(1)
        c.addLayout(r)
        lay.addWidget(f)

        # facecam protection
        f, c = card("🎥", "مكان الكام", "البرنامج يلقى الكام ويخليها مثل ما هي — بدون فلتر")
        self.protect = Toggle("احمِ الفيس كام (يبقى أصلي 100%)")
        self.protect.toggled.connect(self.schedule_preview)
        c.addWidget(self.protect)
        r = QHBoxLayout()
        self.detect_btn = QPushButton("تحديد تلقائي", objectName="Accent")
        self.detect_btn.clicked.connect(self._auto_detect)
        man = QPushButton("تعديل يدوي", objectName="Chip")
        man.clicked.connect(self._pick_facecam)
        r.addWidget(self.detect_btn, 1)
        r.addWidget(man)
        c.addLayout(r)
        self.face_msg = QLabel("اضغط «تحديد تلقائي» وأنا ألقى مكان الكاميرا", objectName="Muted")
        self.face_msg.setWordWrap(True)
        c.addWidget(self.face_msg)
        self.face_pad = LabeledSlider("وسّع التحديد (يشمل إطارك واسمك)", 0, 0.4, 0.0, fmt=pct,
                                      tip="لو إطار OBS حقك أو اسمك طالع برا المربع، كبّر هذا")
        c.addWidget(self.face_pad)
        add_card_reset(f, self.face_pad.reset, "رجّع توسيع التحديد للأساسي")
        lay_c.addWidget(f)

        # colour
        f, c = card("🌈", "الألوان")
        self.lut = QComboBox()
        c.addWidget(QLabel("الفلتر (LUT)"))
        lr = QHBoxLayout()
        lr.addWidget(self.lut, 1)
        imp = QPushButton("استيراد…", objectName="Chip")
        imp.setToolTip("أضف أي فلتر .cube عندك")
        imp.clicked.connect(self._import_lut)
        lr.addWidget(imp)
        c.addLayout(lr)
        self.lut_str = LabeledSlider("قوة الفلتر", 0, 2, 1.0, fmt=pct,
                                     tip="100% = الفلتر كامل. فوق 100% = أقوى من الفلتر الأصلي")
        self.contrast = LabeledSlider("التباين", 0.7, 1.4, 1.0)
        self.bright = LabeledSlider("السطوع", -0.15, 0.15, 0.0, fmt=signed)
        self.sat = LabeledSlider("التشبّع", 0.5, 1.6, 1.0)
        self.vib = LabeledSlider("الحيوية (Vibrance)", 0, 1, 0.0, fmt=pct,
                                 tip="يقوّي الألوان الباهتة بدون ما يحرق الألوان القوية")
        self.gamma = LabeledSlider("الظلال (Gamma)", 0.7, 1.4, 1.0, tip="أعلى = يفتح المناطق الغامقة")
        for w in (self.lut_str, self.contrast, self.bright, self.sat, self.vib, self.gamma):
            c.addWidget(w)
        add_card_reset(f, lambda _=False, w=f: reset_sliders(w),
                       "رجّع قوة الفلتر والتباين والسطوع وباقي الألوان للأساسي (الفلتر نفسه يبقى)")
        lay.addWidget(f)

        # audio
        f, c = card("🔊", "الصوت", "تراكات OBS — ارفع ونزّل كل تراك لحاله (ينطبق على كل المقاطع)")
        self.audio_wrap = QWidget()
        self.audio_lay = QVBoxLayout(self.audio_wrap)
        self.audio_lay.setContentsMargins(0, 0, 0, 0)
        self.audio_lay.setSpacing(8)
        self.audio_empty = QLabel("أضف مقطع عشان أعرض تراكات الصوت", objectName="Muted")
        self.audio_lay.addWidget(self.audio_empty)
        c.addWidget(self.audio_wrap)
        add_card_reset(f, self._reset_audio, "رجّع كل التراكات 100% وشغّالة")
        lay_a.addWidget(f)

        # background music
        f, c = card("🎵", "موسيقى خلفية", "حط أغنية ورا المقطع أو المونتاج كامل")
        mrow = QHBoxLayout()
        self.music_lbl = QLabel("ما فيه موسيقى", objectName="Muted")
        self.music_lbl.setWordWrap(True)
        self.music_lbl.setMinimumWidth(60)
        mrow.addWidget(self.music_lbl, 1)
        mb = QPushButton("اختر أغنية", objectName="Accent")
        mb.clicked.connect(self._import_music)
        mx = QPushButton("✕", objectName="Chip")
        mx.clicked.connect(self._clear_music)
        mrow.addWidget(mb)
        mrow.addWidget(mx)
        c.addLayout(mrow)
        self.music_box = QWidget()
        ml = QVBoxLayout(self.music_box)
        ml.setContentsMargins(0, 0, 0, 0)
        ml.setSpacing(8)
        self.music_vol = LabeledSlider("صوت الموسيقى", 0, 1.5, 0.35, fmt=pct)
        self.music_start = LabeledSlider("تبدأ من (داخل الأغنية)", 0, 1, 0.0, scale=10, fmt=fmt_time)
        self.music_fin = LabeledSlider("دخول تدريجي", 0, 5, 1.0, scale=10, fmt=lambda v: f"{v:.1f} ث")
        self.music_fout = LabeledSlider("خروج تدريجي", 0, 8, 2.0, scale=10, fmt=lambda v: f"{v:.1f} ث")
        self.music_loop = Toggle("كرر الأغنية لو المقطع أطول")
        self.music_loop.set_now(True)
        self.music_duck = Toggle("نزّل الموسيقى تلقائيًا لما تتكلم / يصير أكشن")
        for w in (self.music_vol, self.music_start, self.music_fin, self.music_fout,
                  self.music_loop, self.music_duck):
            ml.addWidget(w)
        for w in (self.music_vol, self.music_start, self.music_fin, self.music_fout):
            w.changed.connect(self.schedule_live)
        self.music_loop.toggled.connect(self.schedule_live)
        self.music_duck.toggled.connect(self.schedule_live)
        mh = QLabel("اسمعها في «● لايف» قبل التصدير", objectName="Hint")
        mh.setWordWrap(True)
        ml.addWidget(mh)
        c.addWidget(self.music_box)
        self.music_box.hide()
        self.music_name = ""
        add_card_reset(f, self._reset_music, "رجّع إعدادات الموسيقى للأساسي (الأغنية تبقى)")
        lay_a.addWidget(f)
        nx3 = QPushButton("التالي: التصدير  ←", objectName="Accent")
        nx3.clicked.connect(lambda: self.set_page(4))
        lay_a.addWidget(nx3)
        lay_a.addStretch(1)

        # realism
        f, c = card("✨", "وضع الواقعية", "إضاءة سينمائية، عمق، توهج خفيف للإضاءات، وحبيبات فيلم")
        self.realism = LabeledSlider("قوة الواقعية", 0, 1, 0.0, fmt=pct,
                                     tip="يعطي إحساس واقعي سينمائي للمقطع.\n"
                                         "(مو DLSS 5 — هذا تأثير على الفيديو نفسه)")
        c.addWidget(self.realism)
        add_card_reset(f, self.realism.reset)
        lay.addWidget(f)

        # ReShade-style looks
        f, c = card("🎮", "ريشيد (ReShade)", "دقة وتفاصيل وHDR وتوهج — ستايل ريشيد على مقطعك")
        grid = QGridLayout()
        grid.setSpacing(6)
        self.rs_group = QButtonGroup(self)
        self.rs_keys = [k for k, _ in E.RESHADE_NAMES]
        tips = {"": "بدون ريشيد", "clean": "تفاصيل أوضح وعمق خفيف — يناسب كل شي",
                "hdr": "ظلال أعمق وإضاءات أقوى وتفاصيل بارزة", "cinematic": "توهج وألوان أفلام وحبيبات",
                "pro": "حدة عالية وألوان قوية — العدو يبان أوضح", "dream": "توهج ناعم وألوان دافية"}
        for n, (k, t) in enumerate(E.RESHADE_NAMES):
            b = QPushButton(t, objectName="Chip")
            b.setCheckable(True)
            b.setToolTip(tips.get(k, ""))
            b.setMinimumHeight(34)
            self.rs_group.addButton(b, n)
            grid.addWidget(b, n // 3, n % 3)
        self.rs_group.button(0).setChecked(True)
        self.rs_group.idClicked.connect(lambda _: (self._rs_vis(), self.schedule_preview()))
        c.addLayout(grid)
        self.rs_str = LabeledSlider("قوة الريشيد", 0, 1.5, 1.0, fmt=pct)
        c.addWidget(self.rs_str)
        rh = QLabel("الريشيد الأصلي يشتغل داخل اللعبة وقت اللعب. هنا نسوي نفس الستايل على المقطع بعد التسجيل",
                    objectName="Hint")
        rh.setWordWrap(True)
        c.addWidget(rh)
        add_card_reset(f, lambda: (self.rs_group.button(0).setChecked(True), self.rs_str.reset(),
                                   self._rs_vis(), self.schedule_preview()))
        lay.addWidget(f)
        self._rs_vis()

        # clarity
        f, c = card("🔎", "الوضوح والحدة")
        self.denoise = LabeledSlider("إزالة التشويش", 0, 3, 1, scale=1,
                                     fmt=lambda v: ["إيقاف", "خفيف", "متوسط", "قوي"][int(v)],
                                     tip="يشيل البكسلة والتشويش الخفيف من التسجيل")
        self.sharp = LabeledSlider("الحدة الذكية (CAS)", 0, 1, 0.45, fmt=pct,
                                   tip="نفس فكرة FidelityFX CAS — تحدّد التفاصيل بدون هالات")
        c.addWidget(self.denoise)
        c.addWidget(self.sharp)
        add_card_reset(f, lambda _=False, w=f: reset_sliders(w))
        lay.addWidget(f)

        # layout
        f, c = card("📐", "الشكل")
        self.layout_cb = QComboBox()
        for t, v in [("تحسين فقط — نفس شكل المقطع", "landscape"),
                     ("تحويل لعمودي — ستايل الستريم (ضبابي + كام + لعب)", "vertical_stream"),
                     ("✋ كوستم — حرّك الكام واللعب بيدك", "vertical_custom"),
                     ("تحويل لعمودي — اللعب بالنص وخلفه ضبابي", "vertical_game"),
                     ("تحويل لعمودي — خلفية ضبابية", "vertical_blur"),
                     ("تحويل لعمودي — فيس كام + اللعب", "vertical_facecam"),
                     ("تحويل لعمودي — قص للوسط", "vertical_crop")]:
            self.layout_cb.addItem(t, v)
        c.addWidget(self.layout_cb)
        self.res_box = QWidget()
        rl = QVBoxLayout(self.res_box)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.addWidget(QLabel("الدقة"))
        self.res_cb = QComboBox()
        for t, v in [("نفس المقطع (ننصح فيها للتيك توك)", "source"), ("1080p", "1080"),
                     ("1440p (2K) — ليوتيوب", "1440"), ("2160p (4K) — ليوتيوب", "2160")]:
            self.res_cb.addItem(t, v)
        rl.addWidget(self.res_cb)
        c.addWidget(self.res_box)
        self.zoom = LabeledSlider("تكبير اللعب", 1.0, 2.0, 1.0, fmt=pct)
        self.crop_c = LabeledSlider("مكان القص (يسار ← → يمين)", 0, 1, 0.5, fmt=pct)
        c.addWidget(self.zoom)
        c.addWidget(self.crop_c)
        self.face_box = QWidget()
        fl = QVBoxLayout(self.face_box)
        fl.setContentsMargins(0, 4, 0, 0)
        fl.setSpacing(10)
        fh_ = QLabel("حجم الكاميرا ومكانها من قسم «الكام»", objectName="Hint")
        fh_.setWordWrap(True)
        fl.addWidget(fh_)
        self.face_ratio = LabeledSlider("حجم الكاميرا من الشاشة", 0.25, 0.55, 0.4, fmt=pct)
        fl.addWidget(self.face_ratio)
        self.face_pos = QComboBox()
        self.face_pos.addItem("الكاميرا فوق", True)
        self.face_pos.addItem("الكاميرا تحت", False)
        fl.addWidget(self.face_pos)
        # (face_box goes to the cam page)

        # stream layout
        self.stream_box = QWidget()
        stl = QVBoxLayout(self.stream_box)
        stl.setContentsMargins(0, 4, 0, 0)
        stl.setSpacing(10)
        sh = QLabel("", objectName="Hint")
        sh.setWordWrap(True)
        self.stream_hint = sh
        stl.addWidget(sh)
        self.game_h = LabeledSlider("طول اللعب", 0.4, 0.95, 0.80, fmt=pct)
        self.game_y = LabeledSlider("مكان اللعب (فوق ← → تحت)", 0.2, 0.8, 0.56, fmt=pct)
        self.cam_w = LabeledSlider("حجم الكام", 0.2, 1.0, 0.5, fmt=pct)
        self.cam_x = LabeledSlider("مكان الكام (يسار ← → يمين)", 0, 1, 0.5, fmt=pct)
        self.cam_y = LabeledSlider("ارتفاع الكام (فوق ← → تحت)", 0, 0.8, 0.09, fmt=pct)
        stl.addWidget(self.game_h)
        stl.addWidget(self.game_y)
        self.cam_place_box = QWidget()
        cpl = QVBoxLayout(self.cam_place_box)
        cpl.setContentsMargins(0, 0, 0, 0)
        cpl.setSpacing(10)
        stl = cpl
        for w in (self.cam_w, self.cam_x, self.cam_y):
            stl.addWidget(w)
        stl.addWidget(QLabel("إطار الكام"))
        orow2 = QHBoxLayout()
        self.ov_lbl = QLabel("بدون إطار", objectName="Muted")
        self.ov_lbl.setWordWrap(True)
        self.ov_lbl.setMinimumWidth(60)
        orow2.addWidget(self.ov_lbl, 1)
        ovb = QPushButton("إضافة إطار (PNG / WEBM)", objectName="Accent")
        ovb.setToolTip("ارفع إطار الفيس كام حقك (نفس اللي تستخدمه في OBS).\n"
                       "لو فيه فتحة شفافة بالنص، أحط الكام داخلها تلقائيًا.")
        ovb.clicked.connect(self._import_overlay)
        ovx = QPushButton("✕", objectName="Chip")
        ovx.clicked.connect(self._clear_overlay)
        orow2.addWidget(ovb)
        orow2.addWidget(ovx)
        stl.addLayout(orow2)
        self.ov_hole_btn = QPushButton("حدد فتحة الكام بنفسك", objectName="Chip")
        self.ov_hole_btn.setToolTip("لو الكام ما جات في مكانها داخل الإطار: ارسم مستطيل على الفتحة")
        self.ov_hole_btn.clicked.connect(self._pick_overlay_hole)
        self.ov_hole_btn.hide()
        stl.addWidget(self.ov_hole_btn)
        self.border_box = QWidget()
        bl = QHBoxLayout(self.border_box)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.addWidget(QLabel("أو حد بسيط:"))
        self.cam_border = QComboBox()
        for tt, v in [("بدون", "none"), ("أبيض", "white"), ("أسود", "black"), ("أزرق NOVA", "accent")]:
            self.cam_border.addItem(tt, v)
        bl.addWidget(self.cam_border, 1)
        stl.addWidget(self.border_box)
        c.addWidget(self.stream_box)

        # camera colour (shared by facecam layouts)
        self.cam_color_box = QWidget()
        ccl = QVBoxLayout(self.cam_color_box)
        ccl.setContentsMargins(0, 4, 0, 0)
        ccl.setSpacing(8)
        self.face_lut_lbl = QLabel("فلتر الكاميرا")
        ccl.addWidget(self.face_lut_lbl)
        self.face_lut = QComboBox()
        ccl.addWidget(self.face_lut)
        self.face_str = LabeledSlider("قوة فلتر الكاميرا", 0, 2, 0.7, fmt=pct)
        ccl.addWidget(self.face_str)
        self.layout_card = f
        add_card_reset(f, self._reset_layout,
                       "رجّع إعدادات الشكل للأساسي (حجم ومكان الكام واللعب).\n"
                       "وتقدر بعد تختار نفس الشكل مرة ثانية من القائمة")
        lay.addWidget(f)

        # ---- cam page: frame, size, colour
        f, c = card("🖼️", "إطار الكام وحجمها", "حط إطارك من OBS (PNG أو WEBM) والكام تنحط داخله تلقائيًا")
        self.cam_layout_hint = QLabel("الإطار وحجم الكام يشتغلون مع شكل «ستايل الستريم» أو «فيس كام + اللعب».",
                                      objectName="Hint")
        self.cam_layout_hint.setWordWrap(True)
        c.addWidget(self.cam_layout_hint)
        self.cam_to_stream = QPushButton("حوّله لستايل الستريم", objectName="Accent")
        self.cam_to_stream.clicked.connect(
            lambda: self.layout_cb.setCurrentIndex(self.layout_cb.findData("vertical_stream")))
        c.addWidget(self.cam_to_stream)
        c.addWidget(self.cam_place_box)
        c.addWidget(self.face_box)
        self.cam_card = f
        add_card_reset(f, self._reset_cam, "رجّع حجم الكام ومكانها للأساسي (الإطار يبقى)")
        lay_c.addWidget(f)
        f, c = card("🌈", "لون الكام", "فلتر خفيف للكام لحالها")
        c.addWidget(self.cam_color_box)
        self.cam_color_hint = QLabel("الكام محمية (أصلية 100%) — طفّي الحماية من «مكان الكام» لو تبي تلوّنها.",
                                     objectName="Muted")
        self.cam_color_hint.setWordWrap(True)
        c.addWidget(self.cam_color_hint)
        lay_c.addWidget(f)
        lay_c.addStretch(1)

        # text & logos
        self._build_intro_card(lay_t)
        self._build_caption_style_card(lay_t)
        self._build_text_card(lay_t)
        nx2 = QPushButton("التالي: الصوت  ←", objectName="Accent")
        nx2.clicked.connect(lambda: self.set_page(3))
        lay_t.addWidget(nx2)
        lay_t.addStretch(1)

        # export
        f, c = card("🚀", "التصدير")
        self.codec = QComboBox()
        for t, v in [("H.264 — الأفضل لتيك توك وانستقرام", "h264"),
                     ("HEVC (H.265) — جودة أعلى بحجم أقل", "hevc"),
                     ("AV1 — الأحدث (يوتيوب)", "av1")]:
            self.codec.addItem(t, v)
        c.addWidget(self.codec)
        self.quality = QComboBox()
        for t, v in [("الجودة: قصوى", 15), ("الجودة: عالية جدًا (ننصح فيها)", 17),
                     ("الجودة: عالية", 20), ("الجودة: متوسطة — حجم صغير", 23)]:
            self.quality.addItem(t, v)
        c.addWidget(self.quality)
        self.fps = QComboBox()
        for t, v in [("الفريمات: نفس المقطع", "source"), ("60 فريم", "60"), ("30 فريم", "30")]:
            self.fps.addItem(t, v)
        c.addWidget(self.fps)
        self.gpu_chk = Toggle("استخدم كرت NVIDIA (أسرع بكثير)")
        self.gpu_chk.set_now(True)
        c.addWidget(self.gpu_chk)
        c.addWidget(QLabel("مجلد الحفظ"))
        orow = QHBoxLayout()
        self.out_dir = QLineEdit(readOnly=True, placeholderText="بجانب المقطع الأصلي")
        orow.addWidget(self.out_dir, 1)
        ob = QPushButton("…", objectName="Chip")
        ob.clicked.connect(self._choose_out)
        oc = QPushButton("✕", objectName="Chip")
        oc.clicked.connect(lambda: self.out_dir.setText(""))
        orow.addWidget(ob)
        orow.addWidget(oc)
        c.addLayout(orow)
        self.mont_toggle = Toggle("صدّر المونتاج كمقطع واحد (ما فيه لقطات)")
        self.mont_toggle.setEnabled(False)
        self.mont_toggle.toggled.connect(lambda *_: (self._update_export_btn(), self._update_summary()))
        c.insertWidget(0, self.mont_toggle)
        lay_e.addWidget(f)

        # quick platform presets
        f, c = card("📱", "جاهز للمنصة", "إعدادات مضبوطة على تيك توك والريلز بضغطة")
        pr = QHBoxLayout()
        for t, fn in (("🎵 تيك توك", lambda: self._platform_preset("tiktok")),
                      ("📸 ريلز", lambda: self._platform_preset("reels")),
                      ("▶️ يوتيوب", lambda: self._platform_preset("youtube"))):
            b = QPushButton(t, objectName="Chip")
            b.clicked.connect(fn)
            pr.addWidget(b)
        c.addLayout(pr)
        self.preset_msg = QLabel("", objectName="Hint")
        self.preset_msg.setWordWrap(True)
        self.preset_msg.hide()
        c.addWidget(self.preset_msg)
        lay_e.addWidget(f)

        # fade in / out of the whole video
        f, c = card("🌗", "تلاشي البداية والنهاية", "يبدأ ويخلص بنعومة")
        self.fade_in = LabeledSlider("تلاشي في البداية", 0, 3, 0.0, scale=10, fmt=lambda v: "إيقاف" if v < 0.05 else f"{v:.1f} ث")
        self.fade_out = LabeledSlider("تلاشي في النهاية", 0, 4, 0.0, scale=10, fmt=lambda v: "إيقاف" if v < 0.05 else f"{v:.1f} ث")
        self.fade_color = QComboBox()
        self.fade_color.addItem("للأسود ⬛", "black")
        self.fade_color.addItem("للأبيض ⚪", "white")
        for w in (self.fade_in, self.fade_out):
            c.addWidget(w)
        c.addWidget(self.fade_color)
        add_card_reset(f, lambda _=False, w=f: reset_sliders(w))
        lay_e.addWidget(f)
        lay_e.addStretch(1)
        nxt = QPushButton("التالي: النصوص والكابشن  ←", objectName="Accent")
        nxt.clicked.connect(lambda: self.set_page(2))
        lay.addWidget(nxt)
        lay.addStretch(1)

        for w in (self.lut_str, self.contrast, self.bright, self.sat, self.vib, self.gamma,
                  self.realism, self.rs_str, self.denoise, self.sharp, self.zoom, self.crop_c,
                  self.face_ratio, self.face_str, self.face_pad, self.game_h, self.game_y,
                  self.cam_w, self.cam_x, self.cam_y):
            w.changed.connect(self.schedule_preview)
        for cb in (self.lut, self.layout_cb, self.res_cb, self.face_pos, self.face_lut, self.fps,
                   self.cam_border):
            cb.currentIndexChanged.connect(self.schedule_preview)
        self.layout_cb.currentIndexChanged.connect(self._update_visibility)
        self._layout_switched = False
        def _sw(*_):
            self._layout_switched = True
            QTimer.singleShot(0, lambda: setattr(self, "_layout_switched", False))
        self.layout_cb.currentIndexChanged.connect(_sw)
        self.layout_cb.activated.connect(self._layout_activated)
        self.protect.toggled.connect(self._update_visibility)
        self.lut.currentIndexChanged.connect(self._sync_library_selection)
        self._fill_luts()

    def _fill_luts(self, select=None, face_select=None):
        cur = select if select is not None else self.lut.currentData()
        fcur = face_select if face_select is not None else self.face_lut.currentData()
        for cb, sel in ((self.lut, cur), (self.face_lut, fcur)):
            cb.blockSignals(True)
            cb.clear()
            cb.addItem("بدون فلتر", "")
            for n in E.list_luts():
                cb.addItem(LUT_NAMES.get(n, n.rsplit(".", 1)[0]), n)
            i = cb.findData(sel or "")
            cb.setCurrentIndex(max(0, i))
            cb.blockSignals(False)

    def _fill_presets(self):
        self.preset.blockSignals(True)
        self.preset.clear()
        self.preset.addItem("— اختر ستايل —", None)
        for k in E.BUILTIN_PRESETS:
            self.preset.addItem("★ " + k, ("b", k))
        for k in self.user_presets:
            self.preset.addItem("● " + k, ("u", k))
        self.preset.blockSignals(False)

    def _apply_preset(self, _i):
        d = self.preset.currentData()
        if not d:
            return
        src, name = d
        vals = (E.BUILTIN_PRESETS if src == "b" else self.user_presets).get(name, {})
        s = self.read_settings()
        base = E.Settings()
        for k in COLOR_KEYS:
            setattr(s, k, vals.get(k, getattr(base, k)))
        self.apply_settings(s)
        self.schedule_preview()

    def _save_preset(self):
        name, ok = QInputDialog.getText(self, "حفظ ستايل", "اسم الستايل:")
        if ok and name.strip():
            s = self.read_settings()
            self.user_presets[name.strip()] = {k: getattr(s, k) for k in COLOR_KEYS}
            self._save_json("presets.json", self.user_presets)
            self._fill_presets()
            self.preset.setCurrentIndex(self.preset.findData(("u", name.strip())))

    def _delete_preset(self):
        d = self.preset.currentData()
        if d and d[0] == "u":
            self.user_presets.pop(d[1], None)
            self._save_json("presets.json", self.user_presets)
            self._fill_presets()
        elif d:
            QMessageBox.information(self, APP_NAME, "الستايلات الجاهزة (★) ما تنحذف.")

    def _import_lut(self):
        files, _ = QFileDialog.getOpenFileNames(self, "اختر فلاتر LUT (تقدر تختار أكثر من واحد)", "",
                                                "LUT (*.cube *.3dl *.dat *.m3d *.csp)")
        self._import_lut_files(files)

    def _import_lut_folder(self):
        d = QFileDialog.getExistingDirectory(self, "اختر مجلد الفلاتر")
        if d:
            files = [str(x) for x in Path(d).rglob("*") if x.suffix.lower() in E.LUT_EXT]
            if not files:
                QMessageBox.information(self, APP_NAME, "ما لقيت فلاتر (.cube / .3dl) في هذا المجلد.")
                return
            self._import_lut_files(files)

    def _import_lut_files(self, files):
        if not files:
            return
        names, bad = [], 0
        for f in files:
            try:
                names.append(E.import_lut(f))
            except OSError:
                bad += 1
        if not names:
            QMessageBox.warning(self, APP_NAME, "ما قدرت أستورد الفلاتر.")
            return
        self._fill_luts(select=names[-1])
        self.lib_cache.clear() if hasattr(self, "lib_cache") else None
        self._refresh_library()
        self.schedule_preview()
        self.status.setText(f"تم استيراد {len(names)} فلتر ✓" + (f" — {bad} ما زبطت" if bad else ""))

    # ---- filter library (page 2, left)
    def _library_panel(self):
        p = QFrame(objectName="Panel")
        p.setMinimumWidth(300)
        lay = QVBoxLayout(p)
        lay.setContentsMargins(14, 16, 14, 14)
        lay.setSpacing(10)
        head = QHBoxLayout()
        ic = QLabel("", objectName="CardIcon")
        set_card_icon(ic, "🎨")
        ic.setAlignment(Qt.AlignCenter)
        head.addWidget(ic)
        head.addWidget(QLabel("مكتبة الفلاتر", objectName="CardTitle"))
        head.addStretch(1)
        rf = QPushButton("⟳", objectName="Chip")
        rf.setToolTip("حدّث الصور على اللقطة الحالية")
        rf.clicked.connect(lambda: (self.lib_cache.clear(), self._refresh_library()))
        head.addWidget(rf)
        lay.addLayout(head)
        row = QHBoxLayout()
        b1 = QPushButton("＋ استيراد فلاتر", objectName="Accent")
        b1.clicked.connect(self._import_lut)
        b2 = QPushButton("من مجلد", objectName="Chip")
        b2.clicked.connect(self._import_lut_folder)
        row.addWidget(b1, 1)
        row.addWidget(b2)
        lay.addLayout(row)
        hint = QLabel("يقبل .cube و .3dl (من دافنشي، Premiere، أو أي باك فلاتر). اضغط على أي فلتر عشان تجربه.",
                      objectName="Muted")
        hint.setWordWrap(True)
        lay.addWidget(hint)
        self.lib = QListWidget(objectName="Library")
        self.lib.setViewMode(QListView.IconMode)
        self.lib.setIconSize(QSize(132, 74))
        self.lib.setGridSize(QSize(146, 120))
        self.lib.setResizeMode(QListView.Adjust)
        self.lib.setMovement(QListView.Static)
        self.lib.setWordWrap(True)
        self.lib.setSpacing(4)
        self.lib.itemClicked.connect(self._lib_clicked)
        lay.addWidget(self.lib, 1)
        self.lib_cache: dict = {}
        self.lib_gen = 0
        return p

    def _lib_clicked(self, it):
        name = it.data(Qt.UserRole)
        i = self.lut.findData(name)
        if i >= 0:
            self.lut.setCurrentIndex(i)
            if name and self.lut_str.value() < 0.999:
                self.lut_str.setValue(1.0)

    def _sync_library_selection(self, *_):
        if not hasattr(self, "lib"):
            return
        cur = self.lut.currentData() or ""
        for i in range(self.lib.count()):
            if (self.lib.item(i).data(Qt.UserRole) or "") == cur:
                self.lib.blockSignals(True)
                self.lib.setCurrentRow(i)
                self.lib.blockSignals(False)
                break

    def _refresh_library(self):
        names = [""] + E.list_luts()
        self.lib.clear()
        for n in names:
            it = QListWidgetItem(LUT_NAMES.get(n, n.rsplit(".", 1)[0]) if n else "بدون فلتر")
            it.setData(Qt.UserRole, n)
            it.setTextAlignment(Qt.AlignHCenter | Qt.AlignTop)
            if n in self.lib_cache:
                it.setIcon(QIcon(self.lib_cache[n]))
            self.lib.addItem(it)
        self._sync_library_selection()
        d, tt = self.preview_target()
        if not d:
            return
        todo = [n for n in names if n not in self.lib_cache]
        if not todo:
            return
        self.lib_gen += 1
        gen, tmp, cache = self.lib_gen, self.tmp, self.frame_cache

        def job():
            key = (d["path"], round(tt, 1))
            src = cache.get(key)
            if not src or not os.path.exists(src):
                src = os.path.join(tmp, f"src_{abs(hash(key))}.png")
                ok, _ = E.run_frame(E.frame_command(d["path"], src, tt, None, d["info"]))
                if not ok:
                    return gen, {}
                cache[key] = src
            out = {}
            for n in todo:
                dst = os.path.join(tmp, f"lib_{gen}_{abs(hash(n))}.png")
                vf = "scale=264:-2" + (f",lut3d=file={n}:interp=tetrahedral" if n else "")
                r = E.run_quiet([E.FFMPEG, "-y", "-v", "error", "-i", src, "-vf", vf,
                                 "-frames:v", "1", dst], cwd=str(E.LUT_DIR), timeout=30)
                if r.returncode == 0:
                    out[n] = dst
            return gen, out
        w = FuncWorker(job)
        w.result.connect(self._library_ready)
        w.finished.connect(lambda w=w: self._workers.remove(w) if w in self._workers else None)
        self._workers.append(w)
        w.start()

    def _library_ready(self, res):
        if isinstance(res, Exception):
            return
        gen, out = res
        for n, path in out.items():
            pm = QPixmap(path)
            if not pm.isNull():
                self.lib_cache[n] = pm
        for i in range(self.lib.count()):
            n = self.lib.item(i).data(Qt.UserRole) or ""
            if n in self.lib_cache:
                self.lib.item(i).setIcon(QIcon(self.lib_cache[n]))

    # ---- summary (page 3, left)
    def _summary_panel(self):
        p = QFrame(objectName="Panel")
        p.setMinimumWidth(280)
        lay = QVBoxLayout(p)
        lay.setContentsMargins(14, 16, 14, 14)
        lay.setSpacing(10)
        f, c = card("📦", "المنتج النهائي", "ملخص اللي بيطلع لك")
        self.summary_lbl = QLabel("", objectName="Muted")
        self.summary_lbl.setWordWrap(True)
        self.summary_lbl.setTextFormat(Qt.RichText)
        self.summary_lbl.setStyleSheet("font-size:13px;color:#CCD8E8;line-height:150%;")
        c.addWidget(self.summary_lbl)
        lay.addWidget(f)
        back = QPushButton("→  رجوع للفلاتر", objectName="Chip")
        back.clicked.connect(lambda: self.set_page(1))
        back.hide()
        lay.addWidget(back)
        lay.addStretch(1)
        return p

    def _update_summary(self, *_):
        if not hasattr(self, "summary_lbl"):
            return
        s = self.read_settings()
        segs = self.segments()
        lines = []
        if self.mont_toggle.isChecked() and segs:
            tot = sum(self._seq_durs())
            lines.append(f"🎬 <b>مونتاج واحد</b> — {len(segs)} لقطات • {fmt_time(tot)}")
            tr = self.trans_cb.currentText()
            lines.append(f"✨ الانتقال: {tr}")
        else:
            lines.append(f"🎞️ <b>كل مقطع لحاله</b> — {self.listw.count()} مقاطع")
        lay_name = self.layout_cb.currentText().split("(")[0].strip()
        lines.append(f"📐 الشكل: {lay_name}")
        lname = LUT_NAMES.get(s.lut, s.lut.rsplit('.', 1)[0]) if s.lut else "بدون"
        lines.append(f"🎨 الفلتر: {lname} ({pct(s.lut_strength)})")
        if s.realism > 0.01:
            lines.append(f"✨ الواقعية: {pct(s.realism)}")
        if s.protect_face:
            lines.append("🎥 الفيس كام محمي")
        if s.text_layers:
            lines.append(f"✍️ نصوص وشعارات: {len(s.text_layers)}")
        ncap = len(self.cap_lines_ctx()) if s.cap_on else 0
        lines.append(f"💬 كابشن: {ncap} سطر" if ncap else "💬 بدون كابشن")
        if s.cam_overlay and s.layout in ("vertical_stream", "vertical_custom"):
            lines.append(f"🖼️ إطار الكام: {s.cam_overlay}")
        on = [str(i + 1) for i, v in enumerate(s.audio_vols) if v > 0.001]
        lines.append(f"🔊 التراكات: {', '.join(on) if on else 'كلها'}")
        lines.append(f"🎵 الموسيقى: {s.music} ({pct(s.music_vol)})" if s.music else "🎵 بدون موسيقى")
        lines.append(f"💾 {self.codec.currentText().split('—')[0].strip()} • {self.quality.currentText()}")
        self.summary_lbl.setText("<br><br>".join(lines))

    # ---- montage side (page 1, right)
    def _montage_side_panel(self):
        p = QFrame(objectName="Panel")
        p.setMinimumWidth(300)
        lay = QVBoxLayout(p)
        lay.setContentsMargins(14, 16, 14, 14)
        lay.setSpacing(12)
        self._auto_card(lay)
        f, c = card("🎬", "طريقة المونتاج", open_=False)
        steps = QLabel("1) اختر مقطع من القائمة\n"
                       "2) شغّل بالمسافة أو اسحب الشريط\n"
                       "3) اضغط I عند بداية اللقطة\n"
                       "4) اضغط O عند نهايتها\n"
                       "5) اضغط A تنضاف للمونتاج\n"
                       "6) N للمقطع اللي بعده وكرر\n"
                       "7) رتّب اللقطات بالسحب تحت", objectName="Muted")
        steps.setStyleSheet("font-size:13px;color:#CCD8E8;line-height:160%;")
        c.addWidget(steps)
        lay.addWidget(f)
        f, c = card("⌨️", "الاختصارات", open_=False)
        keys = QLabel("• المسافة: تشغيل / إيقاف\n• الأسهم: ثانية لورا / لقدام\n"
                      "• Shift مع الأسهم: 5 ثواني\n• الفاصلة والنقطة: فريم فريم\n"
                      "• I و O: بداية ونهاية اللقطة\n• A: أضف للمونتاج\n• K: لحظة الكل (للإفكتات)\n"
                      "• N و P: المقطع التالي / السابق\n• Ctrl+S حفظ • Ctrl+O فتح",
                      objectName="Muted")
        keys.setStyleSheet("font-size:13px;color:#CCD8E8;line-height:160%;")
        c.addWidget(keys)
        lay.addWidget(f)
        tip = QLabel("ما تبي مونتاج؟ عادي — روح للفلاتر على طول وصدّر كل مقطع لحاله.", objectName="Hint")
        tip.setWordWrap(True)
        lay.addWidget(tip)
        lay.addStretch(1)
        nxt = QPushButton("التالي: الفلاتر  ←", objectName="Primary")
        nxt.clicked.connect(lambda: self.set_page(1))
        lay.addWidget(nxt)
        return p

    # ---- text & logo layers
    def _color_btn(self, on_pick):
        b = QPushButton("  ")
        b.setFixedSize(44, 30)
        b.setCursor(Qt.PointingHandCursor)
        b.color = "#FFFFFF"

        def pick():
            c = QColorDialog.getColor(QColor(b.color), self, "اختر اللون")
            if c.isValid():
                self._set_btn_color(b, c.name())
                on_pick()
        b.clicked.connect(pick)
        return b

    def _set_btn_color(self, b, color):
        b.color = color
        b.setStyleSheet(f"background:{color};border:2px solid rgba(255,255,255,0.35);border-radius:8px;")

    def _build_text_card(self, lay):
        f, c = card("✍️", "النصوص والشعارات", "اكتب اسمك أو عنوان بخطوط عربية كثيرة، وحط شعار جنبه")
        tpl = QHBoxLayout()
        for txt, kind in [("@ اسم الحساب", "handle"), ("عنوان كبير", "title"), ("كابشن تحت", "caption")]:
            b = QPushButton(txt, objectName="Chip")
            b.clicked.connect(lambda _=False, k=kind: self._add_text(k))
            tpl.addWidget(b)
        c.addLayout(tpl)
        row = QHBoxLayout()
        b1 = QPushButton("＋ نص", objectName="Accent")
        b1.clicked.connect(lambda: self._add_text("plain"))
        b2 = QPushButton("＋ صورة / ملصق", objectName="Chip")
        b2.clicked.connect(self._add_image_layer)
        b3 = QPushButton("⧉", objectName="Chip")
        b3.setToolTip("نسخ الطبقة")
        b3.clicked.connect(self._dup_text)
        b4 = QPushButton("🗑", objectName="Chip")
        b4.setToolTip("حذف الطبقة")
        b4.clicked.connect(self._del_text)
        for b in (b1, b2, b3, b4):
            row.addWidget(b)
        c.addLayout(row)
        self.txt_list = QListWidget()
        self.txt_list.setFixedHeight(96)
        self.txt_list.setStyleSheet("QListWidget::item{padding:6px;border-radius:8px;}"
                                    "QListWidget::item:selected{background:rgba(56,189,248,0.25);}")
        self.txt_list.currentRowChanged.connect(self._txt_select)
        c.addWidget(self.txt_list)
        el_lbl = QLabel("إيموجي — اضغط عشان تضيفه للنص المحدد، أو شغّل «ملصق لحاله»", objectName="Muted")
        el_lbl.setWordWrap(True)
        c.addWidget(el_lbl)
        c.addWidget(self._emoji_panel())

        ed = QWidget()
        el = QVBoxLayout(ed)
        el.setContentsMargins(0, 0, 0, 0)
        el.setSpacing(8)
        self.txt_text_box = QWidget()
        tl_ = QVBoxLayout(self.txt_text_box)
        tl_.setContentsMargins(0, 0, 0, 0)
        tl_.setSpacing(8)
        self.txt_edit = QPlainTextEdit()
        self.txt_edit.setFixedHeight(62)
        self.txt_edit.setPlaceholderText("اكتب النص هنا…")
        self.txt_edit.setStyleSheet("QPlainTextEdit{background:rgba(0,0,0,0.28);border:1px solid "
                                    "rgba(255,255,255,0.08);border-radius:9px;padding:6px;font-size:14px;}")
        self.txt_edit.textChanged.connect(self._txt_changed)
        tl_.addWidget(self.txt_edit)
        tl_.addWidget(QLabel("الخط"))
        self.txt_font = QComboBox()
        self.txt_font.setMaxVisibleItems(14)
        fill_font_combo(self.txt_font)
        self.txt_font.currentIndexChanged.connect(self._txt_changed)
        tl_.addWidget(self.txt_font)
        r1 = QHBoxLayout()
        self.txt_bold = Toggle("عريض")
        self.txt_bold.toggled.connect(self._txt_changed)
        r1.addWidget(self.txt_bold)
        r1.addStretch(1)
        r1.addWidget(QLabel("اللون"))
        self.txt_color = self._color_btn(self._txt_changed)
        r1.addWidget(self.txt_color)
        tl_.addLayout(r1)
        r2 = QHBoxLayout()
        self.txt_outline = Toggle("حدود")
        self.txt_outline.toggled.connect(self._txt_changed)
        r2.addWidget(self.txt_outline)
        self.txt_ocolor = self._color_btn(self._txt_changed)
        r2.addWidget(self.txt_ocolor)
        r2.addStretch(1)
        self.txt_shadow = Toggle("ظل")
        self.txt_shadow.toggled.connect(self._txt_changed)
        r2.addWidget(self.txt_shadow)
        tl_.addLayout(r2)
        self.txt_ow = LabeledSlider("سماكة الحدود", 1, 20, 6, scale=1, fmt=lambda v: f"{int(v)}")
        tl_.addWidget(self.txt_ow)
        r3 = QHBoxLayout()
        self.txt_box = Toggle("خلفية خلف النص")
        self.txt_box.toggled.connect(self._txt_changed)
        r3.addWidget(self.txt_box)
        r3.addStretch(1)
        self.txt_bcolor = self._color_btn(self._txt_changed)
        r3.addWidget(self.txt_bcolor)
        tl_.addLayout(r3)
        self.txt_bop = LabeledSlider("قوة الخلفية", 0.1, 1, 0.85, fmt=pct)
        tl_.addWidget(self.txt_bop)
        r4 = QHBoxLayout()
        self.txt_icon_lbl = QLabel("بدون أيقونة", objectName="Muted")
        self.txt_icon_lbl.setWordWrap(True)
        self.txt_icon_lbl.setMinimumWidth(50)
        r4.addWidget(self.txt_icon_lbl, 1)
        ib = QPushButton("أيقونة جنب النص", objectName="Chip")
        ib.setToolTip("مثلًا شعار Kick أو Twitch أو TikTok (ملف PNG عندك)")
        ib.clicked.connect(self._pick_icon)
        ix = QPushButton("✕", objectName="Chip")
        ix.clicked.connect(lambda: self._set_icon(""))
        self.txt_icon_side = QComboBox()
        self.txt_icon_side.addItem("يمين", "right")
        self.txt_icon_side.addItem("يسار", "left")
        self.txt_icon_side.currentIndexChanged.connect(self._txt_changed)
        r4.addWidget(ib)
        r4.addWidget(self.txt_icon_side)
        r4.addWidget(ix)
        tl_.addLayout(r4)
        r5 = QHBoxLayout()
        self.txt_glow = Toggle("توهج")
        self.txt_glow.toggled.connect(self._txt_changed)
        r5.addWidget(self.txt_glow)
        self.txt_gcolor = self._color_btn(self._txt_changed)
        r5.addWidget(self.txt_gcolor)
        r5.addStretch(1)
        self.txt_grad = Toggle("لمعان معدني")
        self.txt_grad.setToolTip("تدرج بلونين مع خط لمعان أبيض بالنص")
        self.txt_grad.toggled.connect(self._txt_changed)
        r5.addWidget(self.txt_grad)
        self.txt_color2 = self._color_btn(self._txt_changed)
        r5.addWidget(self.txt_color2)
        tl_.addLayout(r5)
        self.txt_gsize = LabeledSlider("قوة التوهج", 4, 60, 18, scale=1, fmt=lambda v: f"{int(v)}")
        self.txt_gsize.changed.connect(self._txt_changed)
        tl_.addWidget(self.txt_gsize)
        el.addWidget(self.txt_text_box)
        self.txt_img_box = QWidget()
        il = QHBoxLayout(self.txt_img_box)
        il.setContentsMargins(0, 0, 0, 0)
        self.txt_img_lbl = QLabel("", objectName="Muted")
        il.addWidget(self.txt_img_lbl, 1)
        cb = QPushButton("تغيير الصورة", objectName="Chip")
        cb.clicked.connect(self._change_image)
        il.addWidget(cb)
        el.addWidget(self.txt_img_box)
        self.txt_size = LabeledSlider("الحجم", 12, 400, 72, scale=1, fmt=lambda v: f"{int(v)}")
        self.txt_op = LabeledSlider("الشفافية", 0.1, 1, 1.0, fmt=pct)
        self.txt_x = LabeledSlider("المكان (يسار ← → يمين)", 0, 1, 0.5, fmt=pct)
        self.txt_y = LabeledSlider("الارتفاع (فوق ← → تحت)", 0, 1, 0.5, fmt=pct)
        for w in (self.txt_size, self.txt_op, self.txt_x, self.txt_y, self.txt_ow, self.txt_bop):
            w.changed.connect(self._txt_changed)
        el.addWidget(self.txt_size)
        el.addWidget(self.txt_op)
        el.addWidget(self.txt_x)
        el.addWidget(self.txt_y)
        qp = QHBoxLayout()
        for txt, y in [("فوق", 0.1), ("النص", 0.5), ("تحت", 0.86)]:
            b = QPushButton(txt, objectName="Chip")
            b.clicked.connect(lambda _=False, y=y: (self.txt_x.setValue(0.5), self.txt_y.setValue(y)))
            qp.addWidget(b)
        el.addLayout(qp)
        ar = QGridLayout()
        ar.addWidget(QLabel("دخول"), 0, 0)
        self.txt_in = QComboBox()
        for tt, v in [("بدون", "none"), ("تلاشي", "fade"), ("طلوع من تحت", "slide_up"),
                      ("نزول من فوق", "slide_down"), ("دخول من اليمين", "slide_left"),
                      ("دخول من اليسار", "slide_right")]:
            self.txt_in.addItem(tt, v)
        ar.addWidget(self.txt_in, 0, 1)
        ar.addWidget(QLabel("خروج"), 0, 2)
        self.txt_out = QComboBox()
        for tt, v in [("بدون", "none"), ("تلاشي", "fade")]:
            self.txt_out.addItem(tt, v)
        ar.addWidget(self.txt_out, 0, 3)
        self.txt_in.currentIndexChanged.connect(self._txt_changed)
        self.txt_out.currentIndexChanged.connect(self._txt_changed)
        el.addLayout(ar)
        self.txt_adur = LabeledSlider("سرعة الحركة", 0.15, 1.5, 0.4, fmt=lambda v: f"{v:.2f} ث")
        self.txt_adur.changed.connect(self._txt_changed)
        el.addWidget(self.txt_adur)
        tr = QGridLayout()
        self.txt_from = QDoubleSpinBox(suffix=" ث", decimals=1, maximum=99999, singleStep=0.5)
        self.txt_to = QDoubleSpinBox(suffix=" ث", decimals=1, maximum=99999, singleStep=0.5)
        self.txt_from.setSpecialValueText("من البداية")
        self.txt_to.setSpecialValueText("للنهاية")
        self.txt_from.valueChanged.connect(self._txt_changed)
        self.txt_to.valueChanged.connect(self._txt_changed)
        tr.addWidget(QLabel("يظهر من"), 0, 0)
        tr.addWidget(self.txt_from, 0, 1)
        tr.addWidget(QLabel("إلى"), 0, 2)
        tr.addWidget(self.txt_to, 0, 3)
        el.addLayout(tr)
        self.txt_editor = ed
        ed.hide()
        c.addWidget(ed)
        self.txt_empty = QLabel("ما فيه نصوص — اختر قالب فوق أو «＋ نص»", objectName="Muted")
        c.addWidget(self.txt_empty)
        lay.addWidget(f)

    def _layer_label(self, L):
        if L.get("type") == "image":
            return f"🖼️  {L.get('image') or 'صورة'}"
        t0 = (L.get("text") or "").replace("\n", " ")
        return f"✍️  {t0[:28] or '(فاضي)'}   •   {L.get('font')}"

    def _txt_refresh_list(self, select=None):
        self.txt_list.blockSignals(True)
        self.txt_list.clear()
        for L in self.text_layers:
            self.txt_list.addItem(self._layer_label(L))
        self.txt_list.blockSignals(False)
        has = bool(self.text_layers)
        self.txt_empty.setVisible(not has)
        if has:
            r = len(self.text_layers) - 1 if select is None else select
            self.txt_list.setCurrentRow(max(0, min(r, len(self.text_layers) - 1)))
            self._txt_select(self.txt_list.currentRow())
        else:
            self.txt_editor.hide()

    def _emoji_panel(self):
        box = QFrame()
        box.setStyleSheet("QFrame{background:rgba(2,8,18,0.45);border:1px solid rgba(125,211,252,0.10);"
                          "border-radius:12px;}")
        v = QVBoxLayout(box)
        v.setContentsMargins(8, 8, 8, 8)
        v.setSpacing(6)
        top = QHBoxLayout()
        top.setSpacing(4)
        self.emoji_tabs = QButtonGroup(box)
        for i, (ic, name, _e) in enumerate(EMOJI_SETS):
            b = QPushButton(f"{ic}", objectName="Seg")
            b.setToolTip(name)
            b.setCheckable(True)
            b.setFixedSize(36, 32)
            b.setStyleSheet("padding:0;font-size:16px;")
            self.emoji_tabs.addButton(b, i)
            top.addWidget(b)
        top.addStretch(1)
        v.addLayout(top)
        top = QHBoxLayout()
        self.emoji_as_sticker = Toggle("كل إيموجي يصير ملصق لحاله")
        self.emoji_as_sticker.setToolTip("مطفي: الإيموجي ينضاف داخل النص اللي تكتبه\n"
                                         "شغّال: كل إيموجي يصير ملصق كبير لحاله تتحكم بمكانه وحجمه")
        top.addWidget(self.emoji_as_sticker)
        top.addStretch(1)
        v.addLayout(top)
        self.emoji_grid_w = QWidget()
        self.emoji_grid = QGridLayout(self.emoji_grid_w)
        self.emoji_grid.setContentsMargins(0, 0, 0, 0)
        self.emoji_grid.setSpacing(3)
        v.addWidget(self.emoji_grid_w)
        self.emoji_tabs.idClicked.connect(self._emoji_fill)
        self.emoji_tabs.button(0).setChecked(True)
        self._emoji_fill(0)
        return box

    def _emoji_fill(self, i):
        while self.emoji_grid.count():
            it = self.emoji_grid.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        ems = EMOJI_SETS[i][2].split()
        cols = 8
        for k, e in enumerate(ems):
            b = QToolButton(objectName="Emoji")
            b.setFixedSize(34, 34)
            b.setText(e)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, e=e: self._emoji_pick(e))
            self.emoji_grid.addWidget(b, k // cols, k % cols)

    def _emoji_pick(self, e):
        r = self.txt_list.currentRow()
        if self.emoji_as_sticker.isChecked() or r < 0 or self.text_layers[r].get("type") == "image":
            L = new_text_layer("plain")
            L.update(text=e, size=170, bold=False, shadow=True, outline=False,
                     x=0.5, y=0.3 + 0.05 * (len(self.text_layers) % 6))
            self.text_layers.append(L)
            self._txt_refresh_list()
            self._after_text_change()
            return
        cur = self.txt_edit.textCursor()
        cur.insertText(e)
        self.txt_edit.setTextCursor(cur)
        self.txt_edit.setFocus()

    def _add_text(self, kind):
        L = new_text_layer(kind)
        if L["font"] not in BUNDLED_FONTS + SYSTEM_AR_FONTS and BUNDLED_FONTS:
            L["font"] = BUNDLED_FONTS[0]
        if self.layout_cb.currentData() == "landscape" and kind == "handle":
            L["y"] = 0.08
        self.text_layers.append(L)
        self._txt_refresh_list()
        self._after_text_change()
        self.txt_edit.setFocus()
        self.txt_edit.selectAll()

    def _add_image_layer(self):
        f, _ = QFileDialog.getOpenFileName(self, "اختر صورة / شعار", "", "Images (*.png *.jpg *.jpeg *.webp)")
        if not f:
            return
        L = new_text_layer("plain")
        L.update(type="image", image=import_sticker(f), size=180, y=0.5, text="")
        self.text_layers.append(L)
        self._txt_refresh_list()
        self._after_text_change()

    def _change_image(self):
        r = self.txt_list.currentRow()
        if r < 0:
            return
        f, _ = QFileDialog.getOpenFileName(self, "اختر صورة / شعار", "", "Images (*.png *.jpg *.jpeg *.webp)")
        if f:
            self.text_layers[r]["image"] = import_sticker(f)
            self._txt_refresh_list(select=r)
            self._after_text_change()

    def _dup_text(self):
        r = self.txt_list.currentRow()
        if r >= 0:
            L = dict(self.text_layers[r])
            L["y"] = min(0.95, float(L.get("y", 0.5)) + 0.06)
            self.text_layers.insert(r + 1, L)
            self._txt_refresh_list(select=r + 1)
            self._after_text_change()

    def _del_text(self):
        r = self.txt_list.currentRow()
        if r >= 0:
            self.text_layers.pop(r)
            self._txt_refresh_list(select=r - 1 if r > 0 else 0)
            self._after_text_change()

    def _pick_icon(self):
        f, _ = QFileDialog.getOpenFileName(self, "اختر أيقونة (PNG)", "", "Images (*.png *.jpg *.jpeg *.webp)")
        if f:
            self._set_icon(import_sticker(f))

    def _set_icon(self, name):
        r = self.txt_list.currentRow()
        if r < 0:
            return
        self.text_layers[r]["icon"] = name
        self.txt_icon_lbl.setText(f"🖼️ {name}" if name else "بدون أيقونة")
        self._after_text_change()

    def _txt_select(self, r):
        if r < 0 or r >= len(self.text_layers):
            self.txt_editor.hide()
            return
        L = self.text_layers[r]
        self._txt_loading = True
        img = L.get("type") == "image"
        self.txt_text_box.setVisible(not img)
        self.txt_img_box.setVisible(img)
        self.txt_op.setVisible(img)
        self.txt_img_lbl.setText(f"🖼️ {L.get('image')}")
        self.txt_edit.setPlainText(L.get("text", ""))
        i = self.txt_font.findData(L.get("font"))
        self.txt_font.setCurrentIndex(max(0, i))
        self.txt_bold.set_now(bool(L.get("bold")))
        self.txt_outline.set_now(bool(L.get("outline")))
        self.txt_shadow.set_now(bool(L.get("shadow")))
        self.txt_box.set_now(bool(L.get("box")))
        self._set_btn_color(self.txt_color, L.get("color", "#FFFFFF"))
        self._set_btn_color(self.txt_ocolor, L.get("outline_color", "#000000"))
        self._set_btn_color(self.txt_bcolor, L.get("box_color", "#000000"))
        for w, k, d in ((self.txt_size, "size", 72), (self.txt_x, "x", 0.5), (self.txt_y, "y", 0.5),
                        (self.txt_ow, "outline_w", 6), (self.txt_bop, "box_opacity", 0.85),
                        (self.txt_op, "opacity", 1.0)):
            w.setValue(float(L.get(k, d)), silent=True)
        self.txt_icon_side.setCurrentIndex(max(0, self.txt_icon_side.findData(L.get("icon_side", "right"))))
        self.txt_glow.set_now(bool(L.get("glow")))
        self.txt_grad.set_now(bool(L.get("gradient")))
        self._set_btn_color(self.txt_gcolor, L.get("glow_color", "#38BDF8"))
        self._set_btn_color(self.txt_color2, L.get("color2", "#38BDF8"))
        self.txt_gsize.setValue(float(L.get("glow_size", 18)), silent=True)
        self.txt_in.setCurrentIndex(max(0, self.txt_in.findData(L.get("anim_in", "fade"))))
        self.txt_out.setCurrentIndex(max(0, self.txt_out.findData(L.get("anim_out", "none"))))
        self.txt_adur.setValue(float(L.get("anim_dur", 0.4)), silent=True)
        self.txt_icon_lbl.setText(f"🖼️ {L['icon']}" if L.get("icon") else "بدون أيقونة")
        self.txt_from.setValue(float(L.get("start") or 0))
        self.txt_to.setValue(float(L.get("end") or 0))
        self.txt_editor.show()
        self._txt_loading = False

    def _txt_changed(self, *_):
        if self._txt_loading:
            return
        r = self.txt_list.currentRow()
        if r < 0 or r >= len(self.text_layers):
            return
        L = self.text_layers[r]
        L.update(
            text=self.txt_edit.toPlainText(), font=self.txt_font.currentData() or L.get("font"),
            bold=self.txt_bold.isChecked(), color=self.txt_color.color,
            outline=self.txt_outline.isChecked(), outline_color=self.txt_ocolor.color,
            outline_w=self.txt_ow.value(), shadow=self.txt_shadow.isChecked(),
            box=self.txt_box.isChecked(), box_color=self.txt_bcolor.color, box_opacity=self.txt_bop.value(),
            icon_side=self.txt_icon_side.currentData(), size=self.txt_size.value(),
            x=self.txt_x.value(), y=self.txt_y.value(), opacity=self.txt_op.value(),
            start=self.txt_from.value(), end=self.txt_to.value(),
            glow=self.txt_glow.isChecked(), glow_color=self.txt_gcolor.color, glow_size=self.txt_gsize.value(),
            gradient=self.txt_grad.isChecked(), color2=self.txt_color2.color,
            anim_in=self.txt_in.currentData(), anim_out=self.txt_out.currentData(),
            anim_dur=self.txt_adur.value())
        it = self.txt_list.item(r)
        if it:
            it.setText(self._layer_label(L))
        self._after_text_change()

    def _after_text_change(self):
        if self.page != 0 and self.stack.currentIndex() == 0:
            # text shows on the final picture
            self.view_group.button(1).setChecked(True)
            self._set_view(1)
        self.schedule_preview()

    # ---- auto captions
    def _caption_panel(self):
        p = QFrame(objectName="Panel")
        p.setMinimumWidth(320)
        lay = QVBoxLayout(p)
        lay.setContentsMargins(14, 16, 14, 14)
        lay.setSpacing(10)
        f, c = card("🎙️", "الكابشن التلقائي", "البرنامج يسمع كلامك ويكتبه على المقطع (عربي و English)")
        if not CAP.available():
            w = QLabel("ميزة الكابشن تحتاج مكتبة إضافية — سكّر البرنامج وشغّل Run.bat مرة ثانية "
                       "عشان تتثبت تلقائيًا.", objectName="Hint")
            w.setWordWrap(True)
            c.addWidget(w)
        g = QGridLayout()
        g.setHorizontalSpacing(8)
        g.setVerticalSpacing(8)
        self.cap_lang = QComboBox()
        for tt, v in [("عربي", "ar"), ("English", "en"), ("تلقائي (يكتشف اللغة)", "")]:
            self.cap_lang.addItem(tt, v)
        self.cap_quality = QComboBox()
        self.cap_quality.addItem("سريع", "fast")
        self.cap_quality.addItem("دقيق — أحسن للهجة (أبطأ)", "accurate")
        self.cap_track = QComboBox()
        self.cap_track.addItem("كل الصوت (حسب الميكس)", -1)
        g.addWidget(QLabel("لغة الكلام"), 0, 0)
        g.addWidget(self.cap_lang, 0, 1)
        g.addWidget(QLabel("الدقة"), 1, 0)
        g.addWidget(self.cap_quality, 1, 1)
        g.addWidget(QLabel("اسمع من"), 2, 0)
        g.addWidget(self.cap_track, 2, 1)
        c.addLayout(g)
        tip = QLabel("💡 لو صوت المايك على تراك لحاله في OBS، اختره هنا — الدقة تطلع أعلى بكثير.",
                     objectName="Muted")
        tip.setWordWrap(True)
        c.addWidget(tip)
        self.cap_btn = QPushButton("سوّ الكابشن تلقائيًا", objectName="Primary")
        self.cap_btn.setStyleSheet("font-size:14px;padding:11px;")
        self.cap_btn.clicked.connect(self._cap_generate)
        self.cap_btn.setEnabled(CAP.available())
        c.addWidget(self.cap_btn)
        self.cap_status = QLabel("", objectName="Muted")
        self.cap_status.setWordWrap(True)
        c.addWidget(self.cap_status)
        self.cap_bar = GradientBar()
        self.cap_bar.hide()
        c.addWidget(self.cap_bar)
        self.cap_show = Toggle("اعرض الكابشن على المقطع")
        self.cap_show.set_now(True)
        self.cap_show.toggled.connect(self.schedule_preview)
        c.addWidget(self.cap_show)
        for cb in (self.cap_lang, self.cap_quality, self.cap_track):
            cb.currentIndexChanged.connect(self._cap_changed)
        lay.addWidget(f)
        f, c = card("📝", "الكلام", "دبل كليك على أي سطر عشان تصحح الكلام")
        self.cap_table = QTableWidget(0, 2)
        self.cap_table.setHorizontalHeaderLabels(["الوقت", "الكلام"])
        self.cap_table.verticalHeader().hide()
        self.cap_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.cap_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.cap_table.setMinimumHeight(230)
        self.cap_table.itemChanged.connect(self._cap_edit)
        self.cap_table.cellClicked.connect(self._cap_jump)
        c.addWidget(self.cap_table)
        rb = QHBoxLayout()
        clr = QPushButton("امسح الكابشن", objectName="Chip")
        clr.clicked.connect(self._cap_clear)
        rb.addWidget(clr)
        rb.addStretch(1)
        c.addLayout(rb)
        lay.addWidget(f, 1)
        return p

    def _build_caption_style_card(self, lay):
        f, c = card("💬", "شكل الكابشن", "كيف يطلع كلامك على المقطع")
        pr = QHBoxLayout()
        looks = {
            "تيك توك": dict(mode="word", anim="pop", hl="#38BDF8", stroke=True, glow=False, box=False, size=84),
            "مربع": dict(mode="box", anim="pop", hl="#38BDF8", stroke=False, glow=False, box=False, size=80),
            "نيون": dict(mode="line", anim="fade", stroke=False, glow=True, glow_color="#38BDF8", size=80),
            "كلمة كبيرة": dict(mode="single", anim="pop", stroke=True, glow=True, size=130),
        }
        for name, vals in looks.items():
            b = QPushButton(name, objectName="Chip")
            b.clicked.connect(lambda _=False, v=vals: (self.cap_style.update(v), self._cap_style_to_ui(),
                                                       self._cap_changed()))
            pr.addWidget(b)
        c.addLayout(pr)
        g = QGridLayout()
        self.cap_mode = QComboBox()
        for tt, v in [("كلمة كلمة — تتلوّن", "word"), ("كلمة كلمة — مربع ملوّن", "box"),
                      ("سطر كامل", "line"), ("كلمة وحدة كبيرة", "single")]:
            self.cap_mode.addItem(tt, v)
        self.cap_anim = QComboBox()
        for tt, v in [("نطّة (Pop)", "pop"), ("تلاشي", "fade"), ("بدون", "none")]:
            self.cap_anim.addItem(tt, v)
        g.addWidget(QLabel("الطريقة"), 0, 0)
        g.addWidget(self.cap_mode, 0, 1)
        g.addWidget(QLabel("الحركة"), 1, 0)
        g.addWidget(self.cap_anim, 1, 1)
        c.addLayout(g)
        c.addWidget(QLabel("الخط"))
        self.cap_font = QComboBox()
        self.cap_font.setMaxVisibleItems(14)
        fill_font_combo(self.cap_font)
        c.addWidget(self.cap_font)
        self.cap_size = LabeledSlider("حجم الخط", 30, 200, 84, scale=1, fmt=lambda v: f"{int(v)}")
        c.addWidget(self.cap_size)
        r1 = QHBoxLayout()
        self.cap_bold = Toggle("عريض")
        r1.addWidget(self.cap_bold)
        r1.addStretch(1)
        r1.addWidget(QLabel("اللون"))
        self.cap_color = self._color_btn(self._cap_changed)
        r1.addWidget(self.cap_color)
        r1.addWidget(QLabel("الكلمة الحالية"))
        self.cap_hl = self._color_btn(self._cap_changed)
        r1.addWidget(self.cap_hl)
        c.addLayout(r1)
        r2 = QHBoxLayout()
        self.cap_stroke = Toggle("ستروك")
        r2.addWidget(self.cap_stroke)
        self.cap_scolor = self._color_btn(self._cap_changed)
        r2.addWidget(self.cap_scolor)
        r2.addStretch(1)
        self.cap_glow = Toggle("توهج")
        r2.addWidget(self.cap_glow)
        self.cap_gcolor = self._color_btn(self._cap_changed)
        r2.addWidget(self.cap_gcolor)
        c.addLayout(r2)
        self.cap_sw = LabeledSlider("سماكة الستروك", 1, 20, 7, scale=1, fmt=lambda v: f"{int(v)}")
        c.addWidget(self.cap_sw)
        r3 = QHBoxLayout()
        self.cap_box = Toggle("خلفية خلف الكابشن")
        r3.addWidget(self.cap_box)
        r3.addStretch(1)
        self.cap_bcolor = self._color_btn(self._cap_changed)
        r3.addWidget(self.cap_bcolor)
        c.addLayout(r3)
        self.cap_y = LabeledSlider("مكان الكابشن (فوق ← → تحت)", 0.1, 0.92, 0.74, fmt=pct)
        self.cap_words = LabeledSlider("كلمات بالسطر", 1, 7, 4, scale=1, fmt=lambda v: f"{int(v)}")
        c.addWidget(self.cap_y)
        c.addWidget(self.cap_words)
        self.cap_upper = Toggle("حروف كبيرة للإنجليزي")
        c.addWidget(self.cap_upper)
        for w in (self.cap_size, self.cap_sw, self.cap_y, self.cap_words):
            w.changed.connect(self._cap_changed)
        for tg in (self.cap_bold, self.cap_stroke, self.cap_glow, self.cap_box, self.cap_upper):
            tg.toggled.connect(self._cap_changed)
        for cb in (self.cap_mode, self.cap_anim, self.cap_font):
            cb.currentIndexChanged.connect(self._cap_changed)
        self._cap_loading = False
        lay.addWidget(f)

    def _cap_style_to_ui(self):
        st = self.cap_style
        self._cap_loading = True
        for cb, k in ((self.cap_mode, "mode"), (self.cap_anim, "anim"), (self.cap_font, "font"),
                      (self.cap_lang, "lang"), (self.cap_quality, "quality"), (self.cap_track, "track")):
            i = cb.findData(st.get(k))
            if i >= 0:
                cb.setCurrentIndex(i)
        self.cap_size.setValue(float(st.get("size", 84)), silent=True)
        self.cap_sw.setValue(float(st.get("stroke_w", 7)), silent=True)
        self.cap_y.setValue(float(st.get("y", 0.74)), silent=True)
        self.cap_words.setValue(float(st.get("words", 4)), silent=True)
        for tg, k in ((self.cap_bold, "bold"), (self.cap_stroke, "stroke"), (self.cap_glow, "glow"),
                      (self.cap_box, "box"), (self.cap_upper, "upper")):
            tg.set_now(bool(st.get(k)))
        for b, k in ((self.cap_color, "color"), (self.cap_hl, "hl"), (self.cap_scolor, "stroke_color"),
                     (self.cap_gcolor, "glow_color"), (self.cap_bcolor, "box_color")):
            self._set_btn_color(b, st.get(k, "#FFFFFF"))
        self._cap_loading = False

    def _cap_changed(self, *_):
        if getattr(self, "_cap_loading", True):
            return
        old_words = int(self.cap_style.get("words", 4))
        self.cap_style.update(
            mode=self.cap_mode.currentData(), anim=self.cap_anim.currentData(),
            font=self.cap_font.currentData() or "Cairo", size=self.cap_size.value(),
            bold=self.cap_bold.isChecked(), color=self.cap_color.color, hl=self.cap_hl.color,
            stroke=self.cap_stroke.isChecked(), stroke_color=self.cap_scolor.color,
            stroke_w=self.cap_sw.value(), glow=self.cap_glow.isChecked(), glow_color=self.cap_gcolor.color,
            box=self.cap_box.isChecked(), box_color=self.cap_bcolor.color, y=self.cap_y.value(),
            words=int(self.cap_words.value()), upper=self.cap_upper.isChecked(),
            lang=self.cap_lang.currentData(), quality=self.cap_quality.currentData(),
            track=self.cap_track.currentData())
        if old_words != int(self.cap_style["words"]):
            self._cap_refresh_table()
        if self.page != 0 and self.stack.currentIndex() == 0:
            self.view_group.button(1).setChecked(True)
            self._set_view(1)
        self.schedule_preview()

    def _cap_fill_tracks(self):
        pool = [self.listw.item(k).data(Qt.UserRole) for k in range(self.listw.count())]
        n = max([len(d["info"].audio_tracks) for d in pool] or [0])
        cur = self.cap_track.currentData()
        self.cap_track.blockSignals(True)
        self.cap_track.clear()
        self.cap_track.addItem("كل الصوت (حسب الميكس)", -1)
        best = next((d for d in pool if len(d["info"].audio_tracks) == n), None)
        for i in range(n):
            title = best["info"].audio_tracks[i]["title"] if best else ""
            self.cap_track.addItem(f"تراك {i + 1}" + (f" — {title}" if title else ""), i)
        i = self.cap_track.findData(cur if cur is not None else self.cap_style.get("track", -1))
        self.cap_track.setCurrentIndex(max(0, i))
        self.cap_track.blockSignals(False)

    # mapping transcript words (clip time) -> output time
    def _cap_words_clip(self, d, ts=0.0, te=0.0):
        if not d:
            return []
        ts = ts or 0.0
        te = te or d["info"].duration
        out = []
        for i, w in enumerate(self.transcripts.get(d["path"]) or []):
            if w["e"] > ts and w["s"] < te:
                out.append({"s": max(0.0, w["s"] - ts), "e": min(te, w["e"]) - ts, "w": w["w"],
                            "p": d["path"], "i": i})
        return out

    def _montage_td(self, durs):
        n = len(durs)
        tr = self.trans_cb.currentData()
        if n < 2 or tr not in E.TRANSITIONS[1:]:
            return 0.0
        td = min(float(self.trans_dur.currentData()), min(durs) / 2.5)
        return td if td >= 0.05 else 0.0

    def _cap_words_montage(self):
        segs, durs = self.segments(), self._seq_durs()
        starts, total = E.montage_offsets(segs, durs, self.read_settings_light())
        out = []
        for sg, off in zip(segs, starts):
            for i, w in enumerate(self.transcripts.get(sg["path"]) or []):
                if w["e"] > sg["start"] and w["s"] < sg["end"]:
                    ws = E.seg_out_time(sg, max(0.0, w["s"] - sg["start"]))
                    we = E.seg_out_time(sg, min(sg["end"], w["e"]) - sg["start"])
                    out.append({"s": ws + off, "e": we + off, "w": w["w"], "p": sg["path"], "i": i})
        return out, total

    def read_settings_light(self):
        """Just what montage timing needs (cheap)."""
        st = E.Settings()
        st.transition = self.trans_cb.currentData()
        st.transition_dur = float(self.trans_dur.currentData())
        return st

    def cap_lines_ctx(self):
        n = int(self.cap_style.get("words", 4))
        if self.seglist.count() and (self._seq_mode() or (self.page in (2, 3, 4) and self.mont_toggle.isChecked())):
            return CAP.chunk(self._cap_words_montage()[0], n)
        d = self.current()
        return CAP.chunk(self._cap_words_clip(d, d["ts"], d["te"]) if d else [], n)

    def _cap_refresh_table(self):
        if not hasattr(self, "cap_table"):
            return
        self._cap_lines_cache = self.cap_lines_ctx()
        self.cap_table.blockSignals(True)
        self.cap_table.setRowCount(len(self._cap_lines_cache))
        for r, ln in enumerate(self._cap_lines_cache):
            ti = QTableWidgetItem(fmt_time(ln["s"]))
            ti.setFlags(ti.flags() & ~Qt.ItemIsEditable)
            ti.setForeground(QColor("#8496B0"))
            self.cap_table.setItem(r, 0, ti)
            self.cap_table.setItem(r, 1, QTableWidgetItem(" ".join(w["w"] for w in ln["words"])))
        self.cap_table.blockSignals(False)
        if not self._cap_lines_cache:
            have = any(self.transcripts.get(p) for p in self._cap_paths())
            self.cap_status.setText("" if have else "ما فيه كابشن للحين — اضغط «سوّ الكابشن تلقائيًا».")

    def _cap_paths(self):
        if self.seglist.count():
            seen = []
            for sg in self.segments():
                if sg["path"] not in seen:
                    seen.append(sg["path"])
            return seen
        return [self.listw.item(k).data(Qt.UserRole)["path"] for k in range(self.listw.count())]

    def _cap_jump(self, r, _c):
        lines = getattr(self, "_cap_lines_cache", [])
        if 0 <= r < len(lines):
            t0 = lines[r]["s"] + 0.05
            if self._seq_mode():
                self.seq_tl.set_pos(t0)
                self._on_seq_scrub(t0)
            else:
                d = self.current()
                if d:
                    self._seek(t0 + (d["ts"] or 0))

    def _cap_edit(self, item):
        if item.column() != 1:
            return
        lines = getattr(self, "_cap_lines_cache", [])
        r = item.row()
        if not (0 <= r < len(lines)):
            return
        ws = lines[r]["words"]
        path = ws[0]["p"]
        idx = sorted({w["i"] for w in ws if w["p"] == path})
        src = self.transcripts.get(path) or []
        if not idx or idx[-1] >= len(src):
            return
        i0, i1 = idx[0], idx[-1]
        s0, e0 = src[i0]["s"], src[i1]["e"]
        toks = item.text().split()
        new = []
        if toks:
            step = (e0 - s0) / len(toks)
            new = [{"s": round(s0 + j * step, 3), "e": round(s0 + (j + 1) * step, 3), "w": tk}
                   for j, tk in enumerate(toks)]
        self.transcripts[path] = src[:i0] + new + src[i1 + 1:]
        self._save_json("transcripts.json", self.transcripts)
        QTimer.singleShot(0, self._cap_refresh_table)
        self.schedule_preview()

    def _cap_clear(self):
        for pth in self._cap_paths():
            self.transcripts.pop(pth, None)
        self._save_json("transcripts.json", self.transcripts)
        self._cap_refresh_table()
        self.schedule_preview()

    def _cap_generate(self):
        if self.cap_worker or not CAP.available():
            return
        jobs = []
        for pth in self._cap_paths():
            for k in range(self.listw.count()):
                d = self.listw.item(k).data(Qt.UserRole)
                if d["path"] == pth and d["info"].audio_tracks:
                    jobs.append((pth, d["info"]))
                    break
        if not jobs:
            QMessageBox.information(self, APP_NAME, "أضف مقاطع فيها صوت أول.")
            return
        self.cap_btn.setEnabled(False)
        self.cap_bar.show()
        self.cap_bar.setValue(0)
        self.cap_worker = CaptionWorker(jobs, self.cap_style.get("lang", "ar"),
                                        self.cap_style.get("quality", "fast"),
                                        int(self.cap_style.get("track", -1)), self.read_settings(), self.tmp)
        self.cap_worker.log.connect(self.cap_status.setText)
        self.cap_worker.prog.connect(self.cap_bar.setValue)
        self.cap_worker.done.connect(self._cap_done)
        self.cap_worker.start()

    def _cap_done(self, res):
        self.cap_worker = None
        self.cap_btn.setEnabled(True)
        self.cap_bar.hide()
        if isinstance(res, Exception):
            self.cap_status.setText(f"❌ صار خطأ: {res}")
            QMessageBox.warning(self, APP_NAME, "ما قدرت أسوي الكابشن:\n\n" + str(res)[-800:] +
                                "\n\nتأكد إن النت شغال أول مرة (عشان ينزّل نموذج الكلام).")
            return
        n = 0
        for pth, words in res.items():
            self.transcripts[pth] = words
            n += len(words)
        self._save_json("transcripts.json", self.transcripts)
        self.cap_status.setText(f"✅ خلصت — {n} كلمة. صحح أي سطر بالدبل كليك.")
        self._cap_refresh_table()
        self.view_group.button(1).setChecked(True)
        self._set_view(1)
        self.schedule_preview()

    # ---- projects (.vibory)
    def _project_dict(self):
        clips = [{"path": d["path"], "ts": d["ts"], "te": d["te"]}
                 for d in (self.listw.item(k).data(Qt.UserRole) for k in range(self.listw.count()))]
        segs = [{"path": sg["path"], "start": sg["start"], "end": sg["end"], "fx": sg.get("fx") or {}}
                for sg in self.segments()]
        used = {c["path"] for c in clips} | {s_["path"] for s_ in segs}
        return {"app": "NOVA Studio", "version": VERSION, "clips": clips, "segments": segs,
                "settings": self.read_settings().to_dict(),
                "transcripts": {k: v for k, v in self.transcripts.items() if k in used}}

    def save_project(self, as_new=False):
        if not self.listw.count():
            QMessageBox.information(self, APP_NAME, "ما فيه شي تحفظه — أضف مقاطع أول.")
            return
        path = self.project_path
        if not path or as_new:
            start = str(Path(self.listw.item(0).data(Qt.UserRole)["path"]).parent / "مشروعي.nova")
            path, _ = QFileDialog.getSaveFileName(self, "حفظ المشروع", start, "NOVA Project (*.nova)")
            if not path:
                return
            if not path.lower().endswith((".nova", ".vibory")):
                path += ".nova"
        try:
            Path(path).write_text(json.dumps(self._project_dict(), ensure_ascii=False, indent=1), encoding="utf-8")
        except OSError as ex:
            QMessageBox.warning(self, APP_NAME, f"ما قدرت أحفظ:\n{ex}")
            return
        self.project_path = path
        self.project_lbl.setText(Path(path).stem)
        self.setWindowTitle(f"{Path(path).stem} — {APP_LATIN} {VERSION}")
        self.status.setText(f"💾 انحفظ المشروع: {Path(path).name}")
        self._add_recent(path)

    def open_project(self):
        path, _ = QFileDialog.getOpenFileName(self, "فتح مشروع", "", "NOVA Project (*.nova *.vibory)")
        if path:
            self.load_project(path)

    def load_project(self, path, is_autosave=False):
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        except Exception as ex:  # noqa
            QMessageBox.warning(self, APP_NAME, f"ما قدرت أفتح المشروع:\n{ex}")
            return
        if self.export_worker:
            return
        self.listw.clear()
        self.seglist.clear()
        missing = []
        for c in data.get("clips", []):
            if os.path.exists(c["path"]):
                self.add_files([c["path"]])
                it = self.listw.item(self.listw.count() - 1)
                dd = it.data(Qt.UserRole)
                dd["ts"], dd["te"] = c.get("ts", 0.0), c.get("te", 0.0)
                it.setData(Qt.UserRole, dd)
            else:
                missing.append(c["path"])
        infos = {self.listw.item(k).data(Qt.UserRole)["path"]: self.listw.item(k).data(Qt.UserRole)["info"]
                 for k in range(self.listw.count())}
        for sg in data.get("segments", []):
            info = infos.get(sg["path"])
            if info is None and os.path.exists(sg["path"]):
                info = E.probe(sg["path"])
            if info is not None:
                self._append_segment(sg["path"], info, sg["start"], sg["end"], sg.get("fx") or {}, update=False)
        self.transcripts.update(data.get("transcripts", {}))
        if data.get("settings"):
            self.apply_settings(E.Settings.from_dict(data["settings"]))
        self._update_montage_info()
        if not is_autosave:
            self._add_recent(path)
            self.project_path = path
            self.project_lbl.setText(Path(path).stem)
            self.setWindowTitle(f"{Path(path).stem} — {APP_LATIN} {VERSION}")
        if self.listw.count():
            self.listw.setCurrentRow(0)
        self.status.setText("📂 رجعت المشروع ✓" + (f" — {len(missing)} مقطع ما لقيته" if missing else ""))
        if missing:
            QMessageBox.warning(self, APP_NAME, "هذي المقاطع ما لقيتها (يمكن انتقلت أو انحذفت):\n\n" +
                                "\n".join(Path(m).name for m in missing))

    # ---------------- intro ----------------
    def _build_intro_card(self, lay):
        f, c = card("🎬", "الانترو", "انترو من عندك، أو اسمك وشعارك بأنيميشن — أو بدون")
        self.intro_on = Toggle("")          # internal state (the choice below drives it)
        self.intro_on.hide()
        seg = QHBoxLayout()
        seg.setSpacing(4)
        self.intro_kind_g = QButtonGroup(self)
        for i, (t, k) in enumerate((("بدون انترو", "none"), ("انترو من عندي", "video"),
                                    ("اسمك", "text"), ("شعارك", "logo"))):
            bt = QPushButton(t, objectName="Seg")
            bt.setCheckable(True)
            bt.kind = k
            self.intro_kind_g.addButton(bt, i)
            seg.addWidget(bt)
        self.intro_kind_g.button(0).setChecked(True)
        self.intro_kind_g.idClicked.connect(lambda *_: self._intro_kind_changed())
        c.addLayout(seg)
        self.intro_body = QWidget()
        b = QVBoxLayout(self.intro_body)
        b.setContentsMargins(0, 4, 0, 0)
        b.setSpacing(10)
        # text
        self.intro_text_box = QWidget()
        tb = QVBoxLayout(self.intro_text_box)
        tb.setContentsMargins(0, 0, 0, 0)
        tb.setSpacing(8)
        self.intro_text = QLineEdit()
        self.intro_text.setPlaceholderText("اسمك — مثال: VIBORY أو @iivibory")
        tb.addWidget(self.intro_text)
        fr = QHBoxLayout()
        self.intro_font = QComboBox()
        fill_font_combo(self.intro_font)
        i = self.intro_font.findData("Bebas Neue")
        self.intro_font.setCurrentIndex(max(0, i))
        fr.addWidget(self.intro_font, 1)
        self.intro_color = self._color_btn(lambda: None)
        self.intro_color.setToolTip("لون النص")
        fr.addWidget(self.intro_color)
        tb.addLayout(fr)
        b.addWidget(self.intro_text_box)
        # logo
        self.intro_logo_box = QWidget()
        lb = QHBoxLayout(self.intro_logo_box)
        lb.setContentsMargins(0, 0, 0, 0)
        self.intro_logo_lbl = QLabel("ما اخترت شعار", objectName="Muted")
        lb.addWidget(self.intro_logo_lbl, 1)
        pk = QPushButton("اختر شعار (PNG)", objectName="Chip")
        pk.clicked.connect(self._intro_pick_logo)
        lb.addWidget(pk)
        b.addWidget(self.intro_logo_box)
        self.intro_logo_name = ""
        # video
        self.intro_video_box = QWidget()
        vb = QVBoxLayout(self.intro_video_box)
        vb.setContentsMargins(0, 0, 0, 0)
        vb.setSpacing(8)
        vr = QHBoxLayout()
        self.intro_video_cb = QComboBox()
        self.intro_video_cb.setToolTip("الانتروهات اللي استوردتها — تنحفظ هنا عشان ما تستوردها كل مرة")
        vr.addWidget(self.intro_video_cb, 1)
        pv = QPushButton("استيراد انترو…", objectName="Accent")
        pv.clicked.connect(self._intro_pick_video)
        vr.addWidget(pv)
        dv = QPushButton("✕", objectName="Chip")
        dv.setToolTip("شيل الانترو هذا من القائمة")
        dv.clicked.connect(self._intro_remove_video)
        vr.addWidget(dv)
        vb.addLayout(vr)
        self.intro_video_lbl = QLabel("MP4 أو MOV أو WEBM — يتحط قبل مقطعك بنفس مقاسه", objectName="Muted")
        self.intro_video_lbl.setWordWrap(True)
        vb.addWidget(self.intro_video_lbl)
        b.addWidget(self.intro_video_box)
        self.intro_video_path = ""
        self._intro_fill_videos()
        # animation
        self.intro_anim_box = QWidget()
        ab = QVBoxLayout(self.intro_anim_box)
        ab.setContentsMargins(0, 0, 0, 0)
        ab.setSpacing(8)
        ab.addWidget(QLabel("الأنيميشن"))
        grid = QGridLayout()
        grid.setSpacing(5)
        self.intro_anim_g = QButtonGroup(self)
        for i, (k, t) in enumerate(IN.ANIMS):
            bt = QPushButton(t, objectName="Chip")
            bt.setCheckable(True)
            bt.key = k
            self.intro_anim_g.addButton(bt, i)
            grid.addWidget(bt, i // 2, i % 2)
        self.intro_anim_g.button(0).setChecked(True)
        ab.addLayout(grid)
        self.intro_dur = LabeledSlider("المدة", 1.5, 4.0, 2.5, scale=10, fmt=lambda v: f"{v:.1f} ث")
        ab.addWidget(self.intro_dur)
        br = QHBoxLayout()
        br.addWidget(QLabel("الخلفية"))
        self.intro_bg = QComboBox()
        for t, v in (("أول لقطة من مقطعك (ضبابية)", "blur"), ("سماء NOVA الليلية", "night"), ("أسود", "black")):
            self.intro_bg.addItem(t, v)
        br.addWidget(self.intro_bg, 1)
        ab.addLayout(br)
        gr = QHBoxLayout()
        gr.addWidget(QLabel("لون التوهج"))
        self.intro_glow = self._color_btn(lambda: None)
        self._set_btn_color(self.intro_glow, ACCENT)
        gr.addWidget(self.intro_glow)
        gr.addStretch(1)
        self.intro_sfx = Toggle("صوت ووووش")
        self.intro_sfx.set_now(True)
        gr.addWidget(self.intro_sfx)
        ab.addLayout(gr)
        b.addWidget(self.intro_anim_box)
        self.intro_prev_btn = QPushButton("معاينة الانترو", objectName="Accent")
        self.intro_prev_btn.setIcon(QIcon(line_icon("play", 16, "#DFF5FF")))
        self.intro_prev_btn.clicked.connect(self._intro_preview)
        b.addWidget(self.intro_prev_btn)
        c.addWidget(self.intro_body)
        lay.addWidget(f)
        self._intro_vis()

    def _intro_kind(self):
        bt = self.intro_kind_g.checkedButton()
        k = bt.kind if bt else "none"
        return k if k != "none" else "text"

    def _intro_kind_changed(self):
        bt = self.intro_kind_g.checkedButton()
        self.intro_on.set_now(bool(bt) and bt.kind != "none")
        if bt and bt.kind == "video" and not self.intro_video_cb.currentData():
            QTimer.singleShot(0, self._intro_pick_video)
        self._intro_vis()

    def _intro_fill_videos(self, select=None):
        cur = select if select is not None else self.intro_video_cb.currentData()
        self.intro_video_cb.blockSignals(True)
        self.intro_video_cb.clear()
        for p in sorted(intro_dir().glob("intro_*")):
            if p.suffix.lower() in (".mp4", ".mov", ".mkv", ".webm", ".m4v"):
                self.intro_video_cb.addItem(p.stem.split("__", 1)[-1], str(p))
        if not self.intro_video_cb.count():
            self.intro_video_cb.addItem("ما فيه انترو — اضغط «استيراد»", "")
        i = self.intro_video_cb.findData(cur or "")
        self.intro_video_cb.setCurrentIndex(max(0, i))
        self.intro_video_cb.blockSignals(False)

    def _intro_remove_video(self):
        p = self.intro_video_cb.currentData()
        if p and os.path.exists(p):
            try:
                os.remove(p)
            except OSError:
                pass
        self._intro_fill_videos()

    def _intro_vis(self):
        on = self.intro_on.isChecked()
        k = self._intro_kind()
        self.intro_body.setVisible(on)
        self.intro_text_box.setVisible(k == "text")
        self.intro_logo_box.setVisible(k == "logo")
        self.intro_video_box.setVisible(k == "video")
        self.intro_anim_box.setVisible(k != "video")

    def _intro_pick_logo(self):
        f, _ = QFileDialog.getOpenFileName(self, "اختر شعارك", "", "Images (*.png *.webp *.jpg *.jpeg)")
        if not f:
            return
        name = "logo_" + hashlib.sha1(Path(f).read_bytes()).hexdigest()[:10] + Path(f).suffix.lower()
        shutil.copy(f, intro_dir() / name)
        self.intro_logo_name = name
        self.intro_logo_lbl.setText("✓ " + Path(f).name)

    def _intro_pick_video(self):
        f, _ = QFileDialog.getOpenFileName(self, "استيراد انترو", "", "Video (*.mp4 *.mov *.mkv *.webm *.m4v)")
        if not f:
            if not self.intro_video_cb.currentData():
                self.intro_kind_g.button(0).setChecked(True)
                self._intro_kind_changed()
            return
        safe = re.sub(r"[^\w\- ]+", "_", Path(f).stem)[:40] or "intro"
        dst = intro_dir() / f"intro_{hashlib.sha1(f.encode()).hexdigest()[:6]}__{safe}{Path(f).suffix.lower()}"
        try:
            shutil.copy(f, dst)
        except OSError as ex:
            QMessageBox.warning(self, APP_NAME, f"ما قدرت أستورد الانترو:\n{ex}")
            return
        self._intro_fill_videos(select=str(dst))
        self.intro_kind_g.button(1).setChecked(True)
        self.intro_on.set_now(True)
        self._intro_vis()

    def _intro_settings_into(self, st: E.Settings):
        st.intro_on = self.intro_on.isChecked()
        st.intro_kind = self._intro_kind()
        st.intro_text = self.intro_text.text()
        st.intro_font = self.intro_font.currentData() or "Bebas Neue"
        st.intro_color = self.intro_color.color
        st.intro_glow = self.intro_glow.color
        st.intro_logo = self.intro_logo_name
        st.intro_video = self.intro_video_cb.currentData() or ""
        bt = self.intro_anim_g.checkedButton()
        st.intro_anim = bt.key if bt else "zoom_punch"
        st.intro_dur = self.intro_dur.value()
        st.intro_bg = self.intro_bg.currentData() or "blur"
        st.intro_sfx = self.intro_sfx.isChecked()
        return st

    def _intro_apply(self, st: E.Settings):
        self.intro_on.set_now(bool(st.intro_on))
        kinds = ["none", "video", "text", "logo"]
        k = st.intro_kind if st.intro_on and st.intro_kind in kinds else "none"
        self.intro_kind_g.button(kinds.index(k)).setChecked(True)
        self.intro_text.setText(st.intro_text or "")
        self.intro_font.setCurrentIndex(max(0, self.intro_font.findData(st.intro_font or "Bebas Neue")))
        self._set_btn_color(self.intro_color, st.intro_color or "#FFFFFF")
        self._set_btn_color(self.intro_glow, st.intro_glow or ACCENT)
        self.intro_logo_name = st.intro_logo or ""
        self.intro_logo_lbl.setText("✓ شعارك" if self.intro_logo_name else "ما اخترت شعار")
        self._intro_fill_videos(select=st.intro_video or "")
        if st.intro_anim in IN.ANIM_KEYS:
            self.intro_anim_g.button(IN.ANIM_KEYS.index(st.intro_anim)).setChecked(True)
        self.intro_dur.setValue(float(st.intro_dur or 2.5), silent=True)
        self.intro_bg.setCurrentIndex(max(0, self.intro_bg.findData(st.intro_bg or "blur")))
        self.intro_sfx.set_now(bool(st.intro_sfx))
        self._intro_vis()

    def _intro_preview(self):
        if self._intro_kind() == "video":
            p = self.intro_video_cb.currentData()
            if p and os.path.exists(p):
                self._intro_preview_ready(p)
            return
        st = self.read_settings()
        st.intro_on = True
        src, info, start = "", None, 0.0
        segs = self.segments()
        if segs:
            src, info, start = segs[0]["path"], segs[0]["info"], segs[0]["start"]
        elif self.listw.count():
            d = self.listw.currentItem().data(Qt.UserRole) if self.listw.currentItem() else \
                self.listw.item(0).data(Qt.UserRole)
            src, info, start = d["path"], d["info"], d["ts"]
        if info is None:
            info = E.MediaInfo(width=1080, height=1920, fps=30, duration=0)
            st.intro_bg = "night" if st.intro_bg == "blur" else st.intro_bg
        self.intro_prev_btn.setEnabled(False)
        self.intro_prev_btn.setText("أجهز المعاينة…")
        tmp = os.path.join(tempfile.gettempdir(), "nova_intro")
        os.makedirs(tmp, exist_ok=True)
        w = FuncWorker(lambda: prepare_intro(st, info, src, start, tmp, preview=True))
        w.result.connect(self._intro_preview_ready)
        self._workers.append(w)
        w.start()

    def _intro_preview_ready(self, path):
        self.intro_prev_btn.setEnabled(True)
        self.intro_prev_btn.setText("معاينة الانترو")
        if isinstance(path, Exception) or not path:
            QMessageBox.warning(self, APP_NAME, f"ما قدرت أسوي المعاينة:\n{path}")
            return
        if not HAVE_MM:
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))
            return
        dlg = QDialog(self)
        dlg.setWindowTitle("معاينة الانترو")
        v = QVBoxLayout(dlg)
        vw = QVideoWidget()
        vw.setMinimumSize(300, 533)
        v.addWidget(vw, 1)
        pl = QMediaPlayer(dlg)
        ao = QAudioOutput(dlg)
        pl.setAudioOutput(ao)
        pl.setVideoOutput(vw)
        pl.setLoops(QMediaPlayer.Infinite)
        pl.setSource(QUrl.fromLocalFile(path))
        dlg.resize(380, 700)
        pl.play()
        dlg.finished.connect(pl.stop)
        dlg.exec()

    # ---------------- undo / redo ----------------
    def _hist_state(self) -> str:
        sd = self.read_settings().to_dict()
        for k in ("text_pngs", "cap_stream", "output_dir", "intro_clip"):
            sd.pop(k, None)
        segs = [{"path": sg["path"], "start": round(sg["start"], 3), "end": round(sg["end"], 3),
                 "fx": sg.get("fx") or {}} for sg in self.segments()]
        trims = [[d["path"], round(d["ts"], 3), round(d["te"], 3)]
                 for d in (self.listw.item(k).data(Qt.UserRole) for k in range(self.listw.count()))]
        return json.dumps({"s": sd, "g": segs, "t": trims}, sort_keys=True, ensure_ascii=False, default=str)

    def _hist_tick(self):
        if self._hist_busy or self._loading or self.export_worker:
            return
        try:
            cur = self._hist_state()
        except Exception:  # noqa
            return
        if not self._hist:
            self._hist, self._hist_i = [cur], 0
            return
        if cur == self._hist[self._hist_i]:
            self._hist_pending = None
            return
        if cur != self._hist_pending:          # still changing: wait until it settles
            self._hist_pending = cur
            return
        del self._hist[self._hist_i + 1:]
        self._hist.append(cur)
        if len(self._hist) > 120:
            self._hist.pop(0)
        self._hist_i = len(self._hist) - 1
        self._hist_pending = None

    def _text_focus(self):
        w = QApplication.focusWidget()
        return w if isinstance(w, (QLineEdit, QPlainTextEdit, QTextEdit)) else None

    def undo(self):
        w = self._text_focus()
        if w is not None:
            w.undo()
            return
        if self._hist_pending and self._hist and self._hist_pending != self._hist[self._hist_i]:
            self._hist_tick()
            self._hist_tick()
        if self._hist_i <= 0:
            self.status.setText("↶ ما فيه شي أتراجع عنه")
            return
        self._hist_i -= 1
        self._hist_restore(self._hist[self._hist_i])
        self.status.setText(f"↶ تراجعت خطوة  •  باقي {self._hist_i} خطوة")

    def redo(self):
        w = self._text_focus()
        if w is not None:
            w.redo()
            return
        if self._hist_i >= len(self._hist) - 1:
            self.status.setText("↷ ما فيه شي أرجعه")
            return
        self._hist_i += 1
        self._hist_restore(self._hist[self._hist_i])
        self.status.setText("↷ رجّعت الخطوة")

    def _hist_restore(self, state: str):
        self._hist_busy = True
        try:
            d = json.loads(state)
            sd = dict(d["s"])
            st = E.Settings.from_dict(sd)
            st.output_dir = self.out_dir.text()
            self.apply_settings(st)
            trims = {p: (a, b) for p, a, b in d.get("t", [])}
            for k in range(self.listw.count()):
                it = self.listw.item(k)
                dd = it.data(Qt.UserRole)
                if dd["path"] in trims:
                    dd["ts"], dd["te"] = trims[dd["path"]]
                    it.setData(Qt.UserRole, dd)
            want = d.get("g", [])
            have = [{"path": sg["path"], "start": round(sg["start"], 3), "end": round(sg["end"], 3),
                     "fx": sg.get("fx") or {}} for sg in self.segments()]
            if want != have:
                infos = {self.listw.item(k).data(Qt.UserRole)["path"]: self.listw.item(k).data(Qt.UserRole)["info"]
                         for k in range(self.listw.count())}
                self.seglist.clear()
                for sg in want:
                    info = infos.get(sg["path"]) or (E.probe(sg["path"]) if os.path.exists(sg["path"]) else None)
                    if info is not None:
                        self._append_segment(sg["path"], info, sg["start"], sg["end"], sg.get("fx") or {},
                                             update=False)
                self._update_montage_info()
            try:
                self._txt_refresh_list()
            except Exception:  # noqa
                pass
            self.schedule_preview()
            # store what the UI really shows now, so rounding doesn't create a fake new step
            self._hist[self._hist_i] = self._hist_state()
            self._hist_pending = None
        finally:
            self._hist_busy = False

    def _autosave(self):
        if self.listw.count():
            try:
                (data_dir() / "autosave.vibory").write_text(json.dumps(self._project_dict(), ensure_ascii=False),
                                                            encoding="utf-8")
            except OSError:
                pass

    def _offer_restore(self):
        p = data_dir() / "autosave.vibory"
        if self.listw.count() or not p.exists():
            return
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except Exception:  # noqa
            return
        n, m = len(data.get("clips", [])), len(data.get("segments", []))
        if not n:
            return
        r = QMessageBox.question(self, APP_NAME, f"تبي ترجع لآخر شغل؟\n\n{n} مقاطع" +
                                 (f" • {m} لقطات في المونتاج" if m else ""))
        if r == QMessageBox.Yes:
            self.load_project(str(p), is_autosave=True)

    # ---- update check (GitHub releases)
    def _check_update(self):
        def job():
            req = urllib.request.Request(f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest",
                                         headers={"User-Agent": "NOVA-Studio"})
            with urllib.request.urlopen(req, timeout=6) as r:
                d = json.loads(r.read().decode("utf-8"))
            setup = next((a.get("browser_download_url") for a in d.get("assets", [])
                          if str(a.get("name", "")).lower().endswith("setup.exe")), "")
            return d.get("tag_name", ""), d.get("html_url", ""), setup
        w = FuncWorker(job)
        w.result.connect(self._update_ready)
        w.finished.connect(lambda w=w: self._workers.remove(w) if w in self._workers else None)
        self._workers.append(w)
        w.start()

    def _update_ready(self, res):
        if isinstance(res, Exception) or not res or not res[0]:
            return
        tag, url, setup = (list(res) + ["", "", ""])[:3]

        def ver(x):
            return tuple(int(n) for n in re.findall(r"\d+", x)[:3]) or (0,)
        if ver(tag) > ver(VERSION):
            self._update_url = url or self._update_url
            self._update_setup = setup
            self._update_tag = tag
            self.update_btn.setText(f"⬆️  حدّث الحين {tag}")
            self.update_btn.show()

    def _do_update(self):
        setup = getattr(self, "_update_setup", "")
        # running from source (Run.bat) or no installer attached -> open the download page
        if not (getattr(sys, "frozen", False) and os.name == "nt" and setup):
            webbrowser.open(self._update_url)
            return
        if self.export_worker:
            QMessageBox.information(self, APP_NAME, "خلّ التصدير يخلص أول، بعدين حدّث.")
            return
        r = QMessageBox.question(self, APP_NAME,
                                 f"فيه إصدار جديد {getattr(self, '_update_tag', '')} 🎉\n\n"
                                 "أنزّله وأثبّته الحين؟ البرنامج بيتقفل ويرجع يفتح لحاله.\n"
                                 "(مشروعك ينحفظ تلقائيًا)")
        if r != QMessageBox.Yes:
            return
        self._autosave()
        dst = os.path.join(tempfile.gettempdir(), "NovaStudio-Setup.exe")
        self.update_btn.setEnabled(False)
        self.update_btn.setText("⬇️ أنزّل التحديث… 0%")
        self.upd_worker = UpdateWorker(setup, dst)
        self.upd_worker.progress.connect(lambda f: self.update_btn.setText(f"⬇️ أنزّل التحديث… {int(f * 100)}%"))
        self.upd_worker.done.connect(self._update_downloaded)
        self.upd_worker.start()

    def _update_downloaded(self, res):
        if isinstance(res, Exception):
            self.update_btn.setEnabled(True)
            self.update_btn.setText(f"⬆️  حدّث الحين {getattr(self, '_update_tag', '')}")
            QMessageBox.warning(self, APP_NAME, f"ما قدرت أنزّل التحديث:\n{res}\n\nأفتح لك صفحة التحميل.")
            webbrowser.open(self._update_url)
            return
        try:
            subprocess.Popen([res, "/SILENT", "/SUPPRESSMSGBOXES", "/CLOSEAPPLICATIONS", "/NORESTART"],
                             close_fds=True)
        except OSError as ex:
            QMessageBox.warning(self, APP_NAME, f"ما قدرت أشغّل التحديث:\n{ex}")
            return
        self._save_json("settings.json", self.read_settings().to_dict())
        QApplication.quit()

    # ---- guided tour
    def _offer_tour(self):
        ui = self._load_json("ui.json", {})
        ui["tour_offered"] = True
        self._save_json("ui.json", ui)
        r = QMessageBox.question(self, APP_NAME, "هلا فيك في NOVA Studio ✨\n\n"
                                 "تبي جولة سريعة تشرح لك البرنامج خطوة خطوة؟\n"
                                 "(تقدر تشوفها بعدين من زر «❔ شرح البرنامج»)")
        if r == QMessageBox.Yes:
            self.start_tour()

    def start_tour(self):
        if self.tour:
            return
        S = []

        def add(page, w, title, text):
            S.append({"page": page, "w": w, "title": title, "text": text})
        add(0, lambda: self.page_group.button(0).parentWidget(), "مراحل البرنامج",
            "على اليمين مراحل البرنامج بالترتيب:\n⬇️ التحميل • ✂️ المونتاج • 🎨 الفلاتر • ✍️ النصوص والكابشن • "
            "🔊 الصوت • 🚀 التصدير • 📤 النشر.\nاضغط على أي مرحلة تنتقل لها.")
        add(5, lambda: self.dl_url, "⬇️ جيب مقاطعك",
            "انسخ رابط أي مقطع من تيك توك أو إنستقرام (أو رابط حسابك كامل) والبرنامج يلقطه من الحافظة. "
            "اضغط «جلب» بعدين «حمّل المحدد» — وينضاف للبرنامج على طول.")
        add(0, lambda: self.left_stack.widget(0), "مقاطعك",
            "اضغط «إضافة مقاطع» أو اسحب مقاطعك على البرنامج. وتحت تقدر تقص المقطع لو بتصدّره لحاله.")
        add(0, lambda: self.stack, "مشغّل القص",
            "يشغّل المقطع بسرعة بدون انتظار. المسافة تشغّل وتوقف، والأسهم تقدّم وترجّع.")
        add(0, lambda: self.tl, "شريط المقطع",
            "اسحب عليه عشان تتنقل. اللقطة اللي تحددها تتلوّن بالأخضر.")
        add(0, lambda: self.marks_row, "حدد اللقطة",
            "I = بداية • O = نهاية • A = أضفها للمونتاج • N = المقطع اللي بعده.")
        add(0, lambda: self.montage_panel_w, "المونتاج",
            "لقطاتك تتجمع هنا. اسحبها لترتيبها، واختر الانتقال بينها.")
        add(1, lambda: self.left_stack.widget(1), "مكتبة الفلاتر",
            "اضغط أي فلتر وجرّبه على لقطتك. «＋ استيراد فلاتر» يضيف فلاترك (.cube / .3dl).")
        add(1, lambda: self.view_group.button(0).parentWidget(), "طرق المعاينة",
            "«قبل / بعد» للمقارنة • «الشكل النهائي» • «● لايف» فيديو بالصوت يتحدث مع كل تعديل.")
        add(1, lambda: card_of(self.lut), "الألوان",
            "قوة الفلتر توصل لـ 200%، ومعها التباين والسطوع والتشبع والحيوية.")
        add(1, lambda: card_of(self.protect), "الفيس كام",
            "«تحديد تلقائي» يلقى الكام بنفسه، و«احمِ الفيس كام» يخلي وجهك بدون فلاتر.")
        add(1, lambda: card_of(self.layout_cb), "الشكل",
            "تحسين فقط، أو تحويل لعمودي: ستريم (كام + لعب)، أو اللعب بالنص وخلفه ضبابي، وغيرها.")
        add(2, lambda: self.left_stack.widget(2), "الكابشن التلقائي",
            "اختر اللغة واضغط «سوّ الكابشن» — البرنامج يسمع كلامك ويكتبه. وتقدر تصحح أي سطر.")
        add(2, lambda: card_of(self.cap_mode), "شكل الكابشن",
            "كلمة كلمة تتلوّن، مربع ملوّن، سطر كامل، أو كلمة كبيرة — مع ستروك وتوهج وحركة.")
        add(2, lambda: card_of(self.txt_list), "النصوص والشعارات",
            "اسمك أو عنوان بـ 45 خط عربي، مع ستروك وتوهج ولمعان وحركة دخول وخروج، وشعار جنبه.")
        add(3, lambda: card_of(self.audio_wrap), "الصوت",
            "كل تراكات OBS هنا — شغّل أو طفّ أي تراك وتحكم بصوته.")
        add(3, lambda: card_of(self.music_lbl), "موسيقى خلفية",
            "حط أغنية ورا المقطع، وخلها تنخفض لحالها لما تتكلم.")
        add(4, lambda: self.left_stack.widget(3), "الملخص",
            "قبل التصدير شوف ملخص كل شي بيطلع في المقطع.")
        add(4, lambda: card_of(self.codec), "إعدادات التصدير",
            "مونتاج واحد أو كل مقطع لحاله، والجودة، وكرت NVIDIA يسرّع.")
        add(4, lambda: self.export_btn, "صدّر! 🚀",
            "اضغط هنا ويطلع مقطعك.")
        add(6, lambda: card_of(self.pub_score), "📤 فحص الخوارزمية",
            "بعد التصدير يفحص البرنامج مقطعك: المقاس والدقة والمدة وقوة أول 3 ثواني — "
            "وهذي أهم الأشياء اللي تقيسها خوارزمية تيك توك وإنستقرام.")
        add(6, lambda: self.pub_tt, "انشر بضغطة",
            "اكتب الكابشن واختر الهاشتاقات، واضغط «انشر» — البرنامج ينسخ الكابشن ويفتح لك صفحة الرفع ومجلد المقطع. "
            "وتقدر تعيد الشرح أي وقت من زر «❔ شرح».")
        self.tour = TourOverlay(self, S)

    # ---- music
    def _import_music(self):
        f, _ = QFileDialog.getOpenFileName(
            self, "اختر أغنية", "", "Audio (*.mp3 *.wav *.m4a *.aac *.ogg *.opus *.flac *.wma *.mp4 *.mkv *.mov *.webm)")
        if not f:
            return
        try:
            name = E.import_music(f)
        except OSError as ex:
            QMessageBox.warning(self, APP_NAME, f"ما قدرت أضيف الأغنية:\n{ex}")
            return
        self._set_music(name)
        self.schedule_live()
        self._update_summary()

    def _set_music(self, name, start=None):
        self.music_name = name if E.music_exists(name) else ""
        if not self.music_name:
            self.music_lbl.setText("ما فيه موسيقى")
            self.music_box.hide()
            return
        dur = E.music_duration(self.music_name)
        self.music_start.s.setRange(0, max(1, int(dur * 10)))
        if start is not None:
            self.music_start.setValue(start, silent=True)
        self.music_lbl.setText(f"🎵 {self.music_name}  ({fmt_time(dur)})")
        self.music_box.show()

    def _clear_music(self):
        self._set_music("")
        self.schedule_live()
        self._update_summary()

    def _choose_out(self):
        d = QFileDialog.getExistingDirectory(self, "اختر مجلد الحفظ", self.out_dir.text())
        if d:
            self.out_dir.setText(d)

    # ---- audio tracks
    def _build_audio_ui(self, d):
        for w in self.audio_rows:
            w.setParent(None)
            w.deleteLater()
        self.audio_rows = []
        tracks = d["info"].audio_tracks
        self.audio_empty.setVisible(not tracks)
        if not tracks:
            self.audio_empty.setText("هذا المقطع ما فيه صوت")
            return
        while len(self.audio_vols) < len(tracks):
            self.audio_vols.append(1.0)
        for i, tr in enumerate(tracks):
            row = QFrame()
            row.setStyleSheet("QFrame{background:rgba(0,0,0,0.18);border-radius:10px;}")
            rl = QVBoxLayout(row)
            rl.setContentsMargins(10, 8, 10, 8)
            rl.setSpacing(4)
            top = QHBoxLayout()
            on = Toggle(f"تراك {i + 1}" + (f" — {tr['title']}" if tr["title"] else ""))
            v = self.audio_vols[i]
            on.set_now(v > 0.001)
            top.addWidget(on, 1)
            lvl = QLabel("…", objectName="Badge")
            lvl.setStyleSheet("background:rgba(255,255,255,0.06);color:#8496B0;padding:2px 8px;")
            top.addWidget(lvl)
            rl.addLayout(top)
            sl = LabeledSlider("مستوى الصوت", 0, 2, 1.0, fmt=pct)
            sl.setValue(v if v > 0.001 else 1.0, silent=True)
            sl.setEnabled(v > 0.001)
            rl.addWidget(sl)
            row.lvl, row.toggle, row.slider = lvl, on, sl

            def changed(*_, i=i, on=on, sl=sl):
                self.audio_vols[i] = sl.value() if on.isChecked() else 0.0
                sl.setEnabled(on.isChecked())
                self.schedule_live()
            on.toggled.connect(changed)
            sl.changed.connect(changed)
            self.audio_lay.addWidget(row)
            self.audio_rows.append(row)
        if "levels" in d:
            self._show_levels(d["levels"])
        else:
            w = FuncWorker(lambda d=d: (d["path"], E.track_levels(d["path"], d["info"])))
            w.result.connect(self._levels_ready)
            w.finished.connect(lambda w=w: self._workers.remove(w) if w in self._workers else None)
            self._workers.append(w)
            w.start()

    def _levels_ready(self, res):
        if isinstance(res, Exception):
            return
        path, levels = res
        for i in range(self.listw.count()):
            dd = self.listw.item(i).data(Qt.UserRole)
            if dd["path"] == path:
                dd["levels"] = levels
                self.listw.item(i).setData(Qt.UserRole, dd)
        cur = self.current()
        if cur and cur["path"] == path:
            self._show_levels(levels)

    def _show_levels(self, levels):
        for row, db in zip(self.audio_rows, levels):
            if db <= -60:
                row.lvl.setText("صامت")
                row.lvl.setStyleSheet(f"background:rgba(251,113,133,0.15);color:{BAD};padding:2px 8px;")
                row.lvl.setToolTip("هذا التراك ما فيه صوت في أول المقطع")
            else:
                row.lvl.setText(f"{db:.0f} dB")
                row.lvl.setStyleSheet(f"background:rgba(52,211,153,0.12);color:{GOOD};padding:2px 8px;")
                row.lvl.setToolTip("أعلى مستوى صوت في التراك")

    def _import_overlay(self):
        f, _ = QFileDialog.getOpenFileName(self, "اختر إطار الكام", "",
                                           "Frames (*.png *.webm *.mov *.gif *.webp *.jpg *.jpeg)")
        if not f:
            return
        try:
            name = E.import_overlay(f)
        except OSError as ex:
            QMessageBox.warning(self, APP_NAME, f"ما قدرت أضيف الإطار:\n{ex}")
            return
        codec = E.overlay_codec(name)
        frames = [str(E.OVERLAY_DIR / name)]
        if codec:
            shutil.rmtree(os.path.join(self.tmp, "ovframes"), ignore_errors=True)
            frames = E.overlay_frames(name, codec, os.path.join(self.tmp, "ovframes"))
            if not frames:
                QMessageBox.warning(self, APP_NAME, "ما قدرت أقرأ ملف الإطار.")
                return
        self._ov_frames = frames
        size, hole = FC.overlay_info(frames)
        if not size:
            QMessageBox.warning(self, APP_NAME, "ما قدرت أقرأ الإطار.")
            return
        self.cam_overlay = {"name": name, "size": size, "hole": hole, "codec": codec}
        full = hole == [0, 0, 1, 1]
        self.ov_lbl.setText(f"الإطار{' المتحرك' if codec else ''}: {name}" +
                            ("" if full else "  ✓ لقيت الفتحة"))
        self.ov_hole_btn.show()
        if full:
            r = QMessageBox.question(self, APP_NAME,
                                     "ما قدرت ألقى فتحة الكام في الإطار تلقائيًا.\n"
                                     "تبي تحددها بنفسك؟ (ترسم مستطيل على مكان الكام)")
            if r == QMessageBox.Yes:
                QTimer.singleShot(0, self._pick_overlay_hole)
        if self.layout_cb.currentData() not in ("vertical_stream", "vertical_custom"):
            self.layout_cb.setCurrentIndex(self.layout_cb.findData("vertical_stream"))
        self._update_visibility()
        self.view_group.button(1).setChecked(True)
        self._set_view(1)
        self.schedule_preview()

    def _pick_overlay_hole(self):
        ov = self.cam_overlay
        if not ov.get("name"):
            return
        frames = getattr(self, "_ov_frames", None)
        if not frames or not all(os.path.exists(f) for f in frames):
            frames = E.overlay_frames(ov["name"], ov.get("codec", ""), os.path.join(self.tmp, "ovframes")) \
                if ov.get("codec") else [str(E.OVERLAY_DIR / ov["name"])]
            self._ov_frames = frames
        if not frames:
            return
        # show the most complete frame on a checkerboard so the see-through part is obvious
        src = QImage(frames[-1])
        bg = QPixmap(src.size())
        p = QPainter(bg)
        t = 24
        for yy in range(0, src.height(), t):
            for xx in range(0, src.width(), t):
                p.fillRect(xx, yy, t, t, QColor("#2A3A52") if (xx // t + yy // t) % 2 else QColor("#1A2638"))
        p.drawImage(0, 0, src)
        p.end()
        hole = ov.get("hole") or [0.1, 0.1, 0.8, 0.8]
        dlg = FacecamDialog(self, bg, hole if hole != [0, 0, 1, 1] else [0.1, 0.1, 0.8, 0.8])
        dlg.setWindowTitle("حدد فتحة الكام داخل الإطار")
        if dlg.exec() == QDialog.Accepted:
            r = [round(float(v), 4) for v in dlg.picker.r]
            if r[2] > 0.02 and r[3] > 0.02:
                ov["hole"] = r
                self.ov_lbl.setText(f"الإطار{' المتحرك' if ov.get('codec') else ''}: {ov['name']}  ✓ الفتحة محددة")
                self.schedule_preview()

    def _clear_overlay(self):
        self.ov_hole_btn.hide()
        self.cam_overlay = {"name": "", "size": [0, 0], "hole": [], "codec": ""}
        self.ov_lbl.setText("بدون إطار")
        self._update_visibility()
        self.schedule_preview()

    def _auto_detect(self):
        d, _t = self.preview_target()
        if not d:
            QMessageBox.information(self, APP_NAME, "أضف مقطع أول.")
            return
        self.detect_btn.setEnabled(False)
        self.detect_btn.setText("⏳ أدوّر على الكاميرا…")
        w = FuncWorker(lambda: FC.detect(d["path"], d["info"]))
        w.result.connect(self._detected)
        w.finished.connect(lambda w=w: self._workers.remove(w) if w in self._workers else None)
        self._workers.append(w)
        w.start()

    def _detected(self, res):
        self.detect_btn.setEnabled(True)
        self.detect_btn.setText("🔍 تحديد تلقائي")
        if isinstance(res, Exception):
            self.face_msg.setText(f"صار خطأ: {res}")
            return
        rect, msg = res
        self.face_msg.setText(msg)
        if rect:
            self.facecam_rect = rect
            if not self.protect.isChecked() and self.layout_cb.currentData() != "vertical_facecam":
                self.protect.setChecked(True)
            v = 1 if self.layout_cb.currentData() in ("vertical_stream", "vertical_facecam") else 0
            if self.layout_cb.currentData() == "vertical_custom":
                v = 4
            self.view_group.button(v).setChecked(True)
            self._set_view(v)
            self.schedule_preview()

    def _pick_facecam(self):
        d, tt = self.preview_target()
        if not d:
            QMessageBox.information(self, APP_NAME, "أضف مقطع أول.")
            return
        png = os.path.join(self.tmp, "pick.png")
        ok, err = E.run_frame(E.frame_command(d["path"], png, tt, None, d["info"]))
        if not ok:
            QMessageBox.warning(self, APP_NAME, "ما قدرت أطلع صورة من المقطع.\n" + err[-400:])
            return
        dlg = FacecamDialog(self, QPixmap(png), self.facecam_rect)
        if dlg.exec() == QDialog.Accepted:
            self.facecam_rect = dlg.rect()
            self.face_msg.setText("تم تحديد الفيس كام يدويًا ✓")
            self.schedule_preview()

    def _layout_activated(self, *_):
        # picking the SAME layout again = restore its default settings
        if not self._layout_switched:
            self._reset_layout()
        self._layout_switched = False

    def _reset_cam(self, *_):
        reset_sliders(self.cam_place_box)
        reset_sliders(self.face_box)
        self.face_pos.setCurrentIndex(0)
        if not self.cam_overlay["name"]:
            self.cam_border.setCurrentIndex(0)
        self.schedule_preview()

    def _reset_layout(self, *_):
        reset_sliders(self.layout_card)
        reset_sliders(self.cam_place_box)
        reset_sliders(self.face_box)
        self.face_pos.setCurrentIndex(0)
        if not self.cam_overlay["name"]:
            self.cam_border.setCurrentIndex(0)
        self.schedule_preview()

    def _reset_music(self, *_):
        for w in (self.music_vol, self.music_start, self.music_fin, self.music_fout):
            w.reset()
        self.music_loop.set_now(True)
        self.music_duck.set_now(False)
        self.schedule_live()

    def _reset_audio(self, *_):
        for row in getattr(self, "audio_rows", []):
            row.toggle.set_now(True)
            row.slider.setEnabled(True)
            row.slider.setValue(1.0, silent=True)
        self.audio_vols = [1.0] * len(self.audio_vols)
        self.schedule_live()

    def _update_visibility(self, *_):
        if hasattr(self, "ov_hole_btn"):
            self.ov_hole_btn.setVisible(bool(self.cam_overlay.get("name")))
        lay = self.layout_cb.currentData()
        self.res_box.setVisible(lay == "landscape")
        self.zoom.setVisible(lay in ("vertical_blur", "vertical_stream", "vertical_game", "vertical_custom"))
        self.crop_c.setVisible(lay in ("vertical_crop", "vertical_facecam", "vertical_blur", "vertical_game",
                                       "vertical_stream", "vertical_custom"))
        self.face_box.setVisible(lay == "vertical_facecam")
        custom = lay == "vertical_custom"
        self.stream_box.setVisible(lay in ("vertical_stream", "vertical_game", "vertical_custom"))
        self.game_h.setVisible(not custom)
        self.game_y.setVisible(not custom)
        self.cam_place_box.setVisible(lay in ("vertical_stream", "vertical_custom"))
        if hasattr(self, "design_btn"):
            self.design_btn.setVisible(custom)
            self.custom_cam_tg.setVisible(custom)
            if custom and self.stack.currentIndex() != 4 and not getattr(self, "_loading", False):
                self.view_group.button(4).setChecked(True)
                self._set_view(4)
            elif not custom and self.stack.currentIndex() == 4:
                self.view_group.button(1).setChecked(True)
                self._set_view(1)
        self.stream_hint.setText(
            "✋ كوستم: من «صمّم» فوق المعاينة اسحب الكام واللعب بالماوس، وكبّرهم وصغّرهم من الزوايا"
            if custom else
            "خلفية ضبابية، واللعب بالنص، والكام فوقه بإطارك — الإطار وحجم الكام من قسم «الكام»"
            if lay == "vertical_stream" else
            "اللعب بالنص وفوقه وتحته نسخة ضبابية من اللعبة — تحكم بطول اللعب ومكانه وتكبيره. "
            "وتقدر تكتب اسمك في المساحة الضبابية من بطاقة «النصوص»")
        self.border_box.setVisible(not self.cam_overlay["name"])
        prot = self.protect.isChecked()
        self.cam_color_box.setVisible(lay in ("vertical_facecam", "vertical_stream", "vertical_custom") and not prot)
        if hasattr(self, "cam_layout_hint"):
            camlay = lay in ("vertical_stream", "vertical_facecam", "vertical_custom")
            self.cam_layout_hint.setVisible(not camlay)
            self.cam_to_stream.setVisible(not camlay)
            self.cam_color_hint.setVisible(prot or not camlay)
            self.cam_color_hint.setText(
                "الكام محمية (أصلية 100%) — طفّي الحماية من «مكان الكام» لو تبي تلوّنها." if prot else
                "لون الكام يشتغل مع شكل «ستايل الستريم» أو «فيس كام + اللعب».")

    def _rs_vis(self):
        if hasattr(self, "rs_str"):
            self.rs_str.setVisible(self.rs_group.checkedId() > 0)

    def read_settings(self) -> E.Settings:
        st = self._intro_settings_into(self._read_settings_base())
        if hasattr(self, "rs_group"):
            st.rs_preset = self.rs_keys[max(0, self.rs_group.checkedId())]
            st.rs_strength = self.rs_str.value()
        if hasattr(self, "design"):
            st.game_box = list(self.design.game)
            st.custom_cam = self.custom_cam_tg.isChecked()
        return st

    def _read_settings_base(self) -> E.Settings:
        return E.Settings(
            lut=self.lut.currentData() or "", lut_strength=self.lut_str.value(),
            contrast=self.contrast.value(), brightness=self.bright.value(),
            saturation=self.sat.value(), gamma=self.gamma.value(), vibrance=self.vib.value(),
            realism=self.realism.value(),
            denoise=int(self.denoise.value()), sharpen=self.sharp.value(),
            layout=self.layout_cb.currentData(), resolution=self.res_cb.currentData(),
            crop_center=self.crop_c.value(), game_zoom=self.zoom.value(),
            protect_face=self.protect.isChecked(),
            facecam_rect=list(self.facecam_rect), facecam_ratio=self.face_ratio.value(),
            facecam_top=bool(self.face_pos.currentData()),
            facecam_lut=self.face_lut.currentData() or "", facecam_lut_strength=self.face_str.value(),
            facecam_pad=self.face_pad.value(), game_h=self.game_h.value(), game_y=self.game_y.value(),
            cam_w=self.cam_w.value(), cam_x=self.cam_x.value(), cam_y=self.cam_y.value(),
            cam_border=self.cam_border.currentData(), cam_overlay=self.cam_overlay["name"],
            cam_overlay_size=list(self.cam_overlay["size"]), cam_overlay_hole=list(self.cam_overlay["hole"]),
            cam_overlay_codec=self.cam_overlay.get("codec", ""), audio_vols=list(self.audio_vols),
            transition=self.trans_cb.currentData(), transition_dur=float(self.trans_dur.currentData()),
            music=self.music_name, music_vol=self.music_vol.value(), music_start=self.music_start.value(),
            music_fade_in=self.music_fin.value(), music_fade_out=self.music_fout.value(),
            music_loop=self.music_loop.isChecked(), music_duck=self.music_duck.isChecked(),
            text_layers=[dict(L) for L in self.text_layers],
            cap_on=self.cap_show.isChecked(), cap_style=dict(self.cap_style),
            codec=self.codec.currentData(), quality=int(self.quality.currentData()),
            use_gpu=self.gpu_chk.isChecked(), fps=self.fps.currentData(),
            output_dir=self.out_dir.text(),
            fade_in=self.fade_in.value(), fade_out=self.fade_out.value(),
            fade_color=self.fade_color.currentData() or "black",
        )

    def apply_settings(self, s: E.Settings):
        self._loading = True
        if hasattr(self, "intro_on"):
            self._intro_apply(s)
        if hasattr(self, "rs_group"):
            k = s.rs_preset if s.rs_preset in self.rs_keys else ""
            self.rs_group.button(self.rs_keys.index(k)).setChecked(True)
            self.rs_str.setValue(float(s.rs_strength or 1.0), silent=True)
            self._rs_vis()
        if hasattr(self, "design"):
            self.design.game = list(E.custom_game_box(s))
            self.design.cam = [s.cam_x, s.cam_y, s.cam_w]
            self.custom_cam_tg.set_now(bool(s.custom_cam))
            self.design.cam_on = bool(s.custom_cam)
        self._fill_luts(select=s.lut, face_select=s.facecam_lut)
        for w, v in ((self.lut_str, s.lut_strength), (self.contrast, s.contrast),
                     (self.bright, s.brightness), (self.sat, s.saturation), (self.vib, s.vibrance),
                     (self.gamma, s.gamma), (self.realism, s.realism), (self.denoise, s.denoise),
                     (self.sharp, s.sharpen), (self.zoom, s.game_zoom), (self.crop_c, s.crop_center),
                     (self.face_ratio, s.facecam_ratio), (self.face_str, s.facecam_lut_strength),
                     (self.face_pad, s.facecam_pad), (self.game_h, s.game_h), (self.game_y, s.game_y),
                     (self.cam_w, s.cam_w), (self.cam_x, s.cam_x), (self.cam_y, s.cam_y)):
            w.setValue(v, silent=True)
        for cb, v in ((self.layout_cb, s.layout), (self.res_cb, s.resolution),
                      (self.face_pos, bool(s.facecam_top)), (self.codec, s.codec),
                      (self.quality, int(s.quality)), (self.fps, s.fps), (self.cam_border, s.cam_border)):
            cb.blockSignals(True)
            i = cb.findData(v)
            cb.setCurrentIndex(max(0, i))
            cb.blockSignals(False)
        self.facecam_rect = list(s.facecam_rect)
        name = s.cam_overlay if E.overlay_exists(s.cam_overlay) else ""
        self.cam_overlay = {"name": name, "size": list(s.cam_overlay_size) if name else [0, 0],
                            "hole": list(s.cam_overlay_hole) if name else [],
                            "codec": s.cam_overlay_codec if name else ""}
        self.ov_lbl.setText(f"الإطار: {name}" if name else "بدون إطار")
        self.audio_vols = [float(v) for v in (s.audio_vols or [])]
        for w, v in ((self.music_vol, s.music_vol), (self.music_fin, s.music_fade_in),
                     (self.music_fout, s.music_fade_out)):
            w.setValue(v, silent=True)
        self.music_loop.set_now(bool(s.music_loop))
        self.music_duck.set_now(bool(s.music_duck))
        self._set_music(s.music, s.music_start)
        self.text_layers = [dict(new_text_layer(), **L) for L in (s.text_layers or [])]
        self.cap_style = dict(CAP_DEFAULT, **(s.cap_style or {}))
        self.cap_show.set_now(bool(s.cap_on))
        self._cap_style_to_ui()
        self._txt_refresh_list()
        self.fade_in.setValue(float(s.fade_in or 0), silent=True)
        self.fade_out.setValue(float(s.fade_out or 0), silent=True)
        self.fade_color.setCurrentIndex(max(0, self.fade_color.findData(s.fade_color or "black")))
        for cb, v in ((self.trans_cb, s.transition), (self.trans_dur, float(s.transition_dur))):
            i = cb.findData(v)
            if i >= 0:
                cb.setCurrentIndex(i)
        self.protect.set_now(bool(s.protect_face))
        self.gpu_chk.set_now(bool(s.use_gpu))
        self.out_dir.setText(s.output_dir or "")
        self._loading = False
        self._update_visibility()

    def _platform_preset(self, kind):
        """One click: codec / quality / fps / shape tuned for the platform."""
        self.codec.setCurrentIndex(max(0, self.codec.findData("h264")))
        self.quality.setCurrentIndex(max(0, self.quality.findData(17)))
        if kind in ("tiktok", "reels"):
            self.fps.setCurrentIndex(max(0, self.fps.findData("60" if kind == "tiktok" else "30")))
            if self.layout_cb.currentData() == "landscape":
                self.layout_cb.setCurrentIndex(max(0, self.layout_cb.findData("vertical_blur")))
            msg = ("تيك توك: عمودي 9:16، H.264، 60 فريم. التطبيق يعرض لين 1080p، فأي دقة أعلى بتنضغط."
                   if kind == "tiktok" else
                   "ريلز: عمودي 9:16، H.264، 30 فريم (إنستقرام يضغط الـ 60 لـ 30 غالبًا). "
                   "خلّه أقل من 3 دقايق عشان يوصل لناس ما يتابعونك.")
        else:
            self.fps.setCurrentIndex(max(0, self.fps.findData("60")))
            self.layout_cb.setCurrentIndex(max(0, self.layout_cb.findData("landscape")))
            self.res_cb.setCurrentIndex(max(0, self.res_cb.findData("1440")))
            msg = "يوتيوب: عرضي 16:9، 1440p — يوتيوب يعطي جودة أعلى (VP9) للمقاطع اللي فوق 1080p."
        self.preset_msg.setText("✓ " + msg)
        self.preset_msg.show()
        self._update_summary()

    # ---------------- bottom / export ----------------
    def _bottom_bar(self):
        p = QFrame(objectName="Panel")
        lay = QHBoxLayout(p)
        lay.setContentsMargins(18, 12, 18, 12)
        lay.setSpacing(12)
        col = QVBoxLayout()
        col.setSpacing(6)
        self.status = QLabel("جاهز — اسحب مقاطعك وابدأ", objectName="Muted")
        self.pbar = GradientBar()
        col.addWidget(self.status)
        col.addWidget(self.pbar)
        lay.addLayout(col, 1)
        self.open_btn = QPushButton("فتح مجلد الحفظ")
        self.open_btn.clicked.connect(self._open_out)
        self.open_btn.setEnabled(False)
        self.cancel_btn = QPushButton("إيقاف", objectName="Danger")
        self.cancel_btn.clicked.connect(self.cancel_export)
        self.cancel_btn.hide()
        self.publish_btn = QPushButton("انشره")
        self.publish_btn.setObjectName("Accent")
        self.publish_btn.setToolTip("افحص المقطع وانشره على تيك توك وإنستقرام")
        self.publish_btn.clicked.connect(lambda: self.set_page(6))
        self.publish_btn.hide()
        lay.addWidget(self.publish_btn)
        lay.addWidget(self.open_btn)
        lay.addWidget(self.cancel_btn)
        self.last_out = ""
        return p

    def _update_export_btn(self):
        if not hasattr(self, "export_btn"):
            return
        if hasattr(self, "mont_toggle") and self.mont_toggle.isChecked() and self.seglist.count():
            self.export_btn.setEnabled(self.export_worker is None)
            self.export_btn.setText(f"  صدّر المونتاج ({self.seglist.count()})")
            return
        n = self.listw.count()
        self.export_btn.setEnabled(n > 0 and self.export_worker is None)
        self.export_btn.setText(f"  تصدير ({n})" if n > 1 else "  تصدير")

    def _set_item(self, row, **kw):
        it = self.listw.item(row)
        if it:
            d = it.data(Qt.UserRole)
            d.update(kw)
            it.setData(Qt.UserRole, d)

    def start_export(self):
        if self.export_worker:
            return
        if self.mont_toggle.isChecked() and self.seglist.count():
            return self.start_montage()
        if self.listw.count() == 0:
            return
        if self.player:
            self.player.pause()
        s = self.read_settings()
        jobs = []
        for i in range(self.listw.count()):
            d = self.listw.item(i).data(Qt.UserRole)
            self._set_item(i, status="wait", prog=0.0)
            jobs.append((i, d["path"], d["info"], d["ts"], d["te"]))
        self.jobs_total = len(jobs)
        self.jobs_done = 0
        use_gpu = s.use_gpu and self.gpu_ok
        self.export_worker = ExportWorker(jobs, s, use_gpu)
        self.export_worker.texts = {}
        self.export_worker.caps = {}
        for row, _src, info, _a, _b in jobs:
            W, H = E.out_dims(s, info)
            self.export_worker.texts[row] = render_texts(s.text_layers, W, H, self.tmp)
            if s.cap_on:
                d = self.listw.item(row).data(Qt.UserRole)
                lines = CAP.chunk(self._cap_words_clip(d, d["ts"], d["te"]), int(self.cap_style.get("words", 4)))
                if lines:
                    self.status.setText("✍️ أجهّز الكابشن…")
                    QApplication.processEvents()
                    total = (d["te"] or info.duration) - (d["ts"] or 0)
                    self.export_worker.caps[row] = build_caption_stream(
                        lines, self.cap_style, W, H, total, self.tmp, f"exp{row}_{int(time.time())}")
        self.export_worker.progress.connect(self._on_progress)
        self.export_worker.item_done.connect(self._on_item_done)
        self.export_worker.finished_all.connect(self._on_all_done)
        self.export_btn.setEnabled(False)
        self.cancel_btn.show()
        self.export_worker.start()
        self._save_json("settings.json", s.to_dict())

    def start_montage(self):
        if self.player:
            self.player.pause()
        s = self.read_settings()
        segs = [{k: v for k, v in sg.items() if k != "thumb"} for sg in self.segments()]
        W, H = E.out_dims(s, segs[0]["info"])
        s.text_pngs = render_texts(s.text_layers, W, H, self.tmp)
        if s.cap_on:
            words, total = self._cap_words_montage()
            lines = CAP.chunk(words, int(self.cap_style.get("words", 4)))
            if lines:
                self.status.setText("✍️ أجهّز الكابشن…")
                QApplication.processEvents()
                s.cap_stream = build_caption_stream(lines, self.cap_style, W, H, total, self.tmp,
                                                    f"mont_{int(time.time())}")
        self.jobs_total, self.jobs_done = 1, 0
        self.export_worker = MontageWorker(segs, s, s.use_gpu and self.gpu_ok)
        self.export_worker.progress.connect(self._on_progress)
        self.export_worker.item_done.connect(self._on_item_done)
        self.export_worker.finished_all.connect(self._on_all_done)
        self.export_btn.setEnabled(False)
        self.cancel_btn.show()
        self.export_worker.start()
        self._save_json("settings.json", s.to_dict())

    def _on_progress(self, row, frac, eta):
        if row < 0:
            self.pbar.setValue(frac)
            self.status.setText(f"🎬 جاري تصدير المونتاج — {int(frac * 100)}%   {eta}")
            return
        self._set_item(row, status="run", prog=frac)
        total = (self.jobs_done + frac) / max(1, self.jobs_total)
        self.pbar.setValue(total)
        name = Path(self.listw.item(row).data(Qt.UserRole)["path"]).name
        self.status.setText(f"جاري تصدير {row + 1}/{self.jobs_total}: {name}  —  "
                            f"{int(frac * 100)}%   {eta}")

    def _on_item_done(self, row, ok, msg):
        self.jobs_done += 1
        if row >= 0:
            self._set_item(row, status="ok" if ok else "err", prog=1.0 if ok else 0.0)
        if ok:
            self.last_out = msg
            self.open_btn.setEnabled(True)
        elif msg != "أُلغي":
            QMessageBox.warning(self, APP_NAME, "صار خطأ في التصدير:\n\n" + msg[-1200:])

    def _on_all_done(self, ok, total):
        self.export_worker = None
        self.cancel_btn.hide()
        self._update_export_btn()
        if ok == total:
            self.pbar.setValue(1.0)
        self.status.setText(f"خلصنا ✅  تم تصدير {ok} من {total}" if ok else "ما تم تصدير شي")
        QApplication.alert(self)
        if ok:
            self.publish_btn.show()

    def cancel_export(self):
        if self.export_worker:
            self.export_worker.cancel()
            self.status.setText("جاري الإيقاف…")

    def _open_out(self):
        if self.last_out:
            if os.name == "nt":
                subprocess.Popen(["explorer", "/select,", os.path.normpath(self.last_out)])
            else:
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(self.last_out).parent)))

    def closeEvent(self, e):
        if self.export_worker:
            r = QMessageBox.question(self, APP_NAME, "فيه تصدير شغال. توقفه وتطلع؟")
            if r != QMessageBox.Yes:
                e.ignore()
                return
            self.export_worker.cancel()
            self.export_worker.wait(5000)
        if self.player:
            self.player.stop()
        if self.cut_player:
            self.cut_player.stop()
        self._save_json("settings.json", self.read_settings().to_dict())
        self._autosave()
        super().closeEvent(e)


class GradientBar(QWidget):
    def __init__(self):
        super().__init__()
        self.v = 0.0
        self.setFixedHeight(10)

    def setValue(self, v):
        self.v = max(0.0, min(1.0, v))
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect())
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 18))
        p.drawRoundedRect(r, 5, 5)
        if self.v > 0:
            w = r.width() * self.v
            fr = QRectF(r.right() - w, r.top(), w, r.height())  # RTL fill
            g = QLinearGradient(fr.topLeft(), fr.topRight())
            g.setColorAt(0, QColor(ACCENT2))
            g.setColorAt(1, QColor(ACCENT))
            p.setBrush(QBrush(g))
            p.drawRoundedRect(fr, 5, 5)


# --------------------------------------------------------------------------
_AVATAR = None


def make_logo(size=64) -> QPixmap:
    """NOVA logo (logo.png next to the app); falls back to a drawn sparkle."""
    global _AVATAR
    if _AVATAR is None:
        path = E.base_dir() / "logo.png"
        _AVATAR = QPixmap(str(path)) if path.exists() else QPixmap()
    if not _AVATAR.isNull():
        return _AVATAR.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#070D19"))
    p.drawEllipse(QRectF(0, 0, size, size))
    pen = QPen(QColor(ACCENT), size * 0.08)
    pen.setCapStyle(Qt.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    p.drawEllipse(QRectF(size * 0.2, size * 0.2, size * 0.6, size * 0.6))
    p.drawLine(QPointF(size * 0.4, size * 0.38), QPointF(size * 0.4, size * 0.47))
    p.drawLine(QPointF(size * 0.6, size * 0.38), QPointF(size * 0.61, size * 0.47))
    p.drawArc(QRectF(size * 0.34, size * 0.4, size * 0.32, size * 0.22), 200 * 16, 140 * 16)
    p.end()
    return pm


def main():
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("NOVA.Studio")
        except Exception:  # noqa
            pass
    app = QApplication(sys.argv)
    app.setApplicationName(DATA_NAME)
    app.setApplicationDisplayName(APP_LATIN)
    app.setOrganizationName("Saql")
    app.setLayoutDirection(Qt.RightToLeft)
    app.setStyle("Fusion")
    load_fonts()
    app.setFont(QFont(UI_FONT if UI_FONT in BUNDLED_FONTS else "Segoe UI", 10))
    app.setStyleSheet(QSS)
    ico = QIcon()
    for s in (16, 32, 48, 64, 128, 256):
        ico.addPixmap(make_logo(s))
    app.setWindowIcon(ico)
    w = MainWindow()
    w.show()
    if len(sys.argv) > 1:
        w.add_files(sys.argv[1:])
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
