from __future__ import annotations

import base64
import ctypes
import json
import math
import random
import re
import struct
import subprocess
import threading
import time
import tkinter as tk
import wave
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from tkinter import simpledialog
from tkinter import font as tkfont
from tkinter import messagebox
from tkinter import ttk
from typing import Any, Callable
from urllib.parse import quote
from urllib.request import Request, urlopen

try:
    import winsound
except ImportError:
    winsound = None


APP_DIR = Path(__file__).resolve().parent
SETTINGS_FILE = APP_DIR / "settings.json"
SFX_DIR = APP_DIR / "sfx"
INSTANCE_MUTEX_NAME = "Global\\DesktopPetCodexStyleSingleInstance"

TRANSPARENT = "#ff00ff"
TICK_MS = 33
PET_SCALE = 0.86
PET_PIVOT_X = 120
PET_PIVOT_Y = 116
NORMAL_WIDTH = 240
NORMAL_HEIGHT = 190
BROADCAST_WIDTH = 430
BROADCAST_HEIGHT = 330
BROADCAST_RUN_FRAMES = 22
BROADCAST_RETURN_FRAMES = 20
VISIBILITY_CHECK_FRAMES = 90
WINDOW_EDGE_MARGIN = 8
PET_VISIBLE_LEFT = 38
PET_VISIBLE_TOP = 22
PET_VISIBLE_RIGHT = 202
PET_VISIBLE_BOTTOM = 184
PET_TASKBAR_OVERLAP = 42
PET_SIZE_MIN = 0.65
PET_SIZE_MAX = 1.45
RESIZE_HANDLE_SIZE = 34
RESIZE_REVEAL_MARGIN = 18

if hasattr(ctypes, "WINFUNCTYPE"):
    WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_longlong, ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p)
else:
    WNDPROC = None

WM_APP = 0x8000
WM_TRAYICON = WM_APP + 1
WM_LBUTTONUP = 0x0202
WM_LBUTTONDBLCLK = 0x0203
WM_RBUTTONUP = 0x0205
WM_CONTEXTMENU = 0x007B
WM_DESTROY = 0x0002
WM_NULL = 0x0000
NIM_ADD = 0x00000000
NIM_MODIFY = 0x00000001
NIM_DELETE = 0x00000002
NIF_MESSAGE = 0x00000001
NIF_ICON = 0x00000002
NIF_TIP = 0x00000004
IMAGE_ICON = 1
LR_LOADFROMFILE = 0x00000010
MF_STRING = 0x00000000
TPM_RIGHTBUTTON = 0x0002
TPM_RETURNCMD = 0x0100
TRAY_CMD_SHOW = 1001
TRAY_CMD_QUIT = 1002
SPI_GETWORKAREA = 0x0030
ERROR_ALREADY_EXISTS = 183
TRAY_CLASS_NAME = "DesktopPetTrayMessageWindow"
TRAY_ICON_FILE = APP_DIR / "pet_tray.ico"


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class RECT(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    ]


class WNDCLASSW(ctypes.Structure):
    _fields_ = [
        ("style", ctypes.c_uint),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", ctypes.c_void_p),
        ("hIcon", ctypes.c_void_p),
        ("hCursor", ctypes.c_void_p),
        ("hbrBackground", ctypes.c_void_p),
        ("lpszMenuName", ctypes.c_wchar_p),
        ("lpszClassName", ctypes.c_wchar_p),
    ]


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [
        ("cbSize", ctypes.c_ulong),
        ("hWnd", ctypes.c_void_p),
        ("uID", ctypes.c_uint),
        ("uFlags", ctypes.c_uint),
        ("uCallbackMessage", ctypes.c_uint),
        ("hIcon", ctypes.c_void_p),
        ("szTip", ctypes.c_wchar * 128),
        ("dwState", ctypes.c_ulong),
        ("dwStateMask", ctypes.c_ulong),
        ("szInfo", ctypes.c_wchar * 256),
        ("uVersion", ctypes.c_uint),
        ("szInfoTitle", ctypes.c_wchar * 64),
        ("dwInfoFlags", ctypes.c_ulong),
    ]

DEFAULT_SETTINGS: dict[str, Any] = {
    "language": "zh",
    "model": "codex",
    "topmost": True,
    "pet_size": 1.0,
    "hourly_report": True,
    "report_interval_minutes": 60,
    "weather_location": "Shanghai",
    "weather_province": "上海市",
    "weather_city": "上海市",
    "weather_district": "浦东新区",
    "weather_province_code": "310000",
    "weather_city_code": "310000",
    "weather_district_code": "",
    "amap_weather_key": "",
    "weather_latitude": 31.2304,
    "weather_longitude": 121.4737,
    "alarm_enabled": False,
    "alarm_time": "",
    "alarm_text": "",
}

MODEL_IDS = (
    "codex",
    "assistant",
    "avatar",
    "mage",
    "mochi",
    "capsule",
    "orb",
)

LANGUAGES = (
    ("zh", "中文"),
    ("en", "English"),
    ("ja", "日本語"),
)

TEXT = {
    "zh": {
        "title": "桌面小宠物",
        "menu_hello": "打招呼",
        "menu_walk": "散步",
        "menu_nap": "小睡",
        "menu_report_time": "报时",
        "menu_weather": "天气预报",
        "menu_weather_city": "设置天气位置",
        "menu_weather_api_key": "设置高德天气 Key",
        "menu_hourly_report": "自动播报",
        "menu_report_interval": "设置播报间隔",
        "menu_alarm": "设置播报闹钟",
        "menu_alarm_enabled": "启用闹钟",
        "weather_select_title": "选择天气位置",
        "weather_province": "省 / 直辖市",
        "weather_city": "市",
        "weather_district": "区 / 县",
        "weather_save": "保存",
        "weather_cancel": "取消",
        "weather_loading": "加载中...",
        "weather_load_failed": "获取失败，可直接输入",
        "weather_resolving": "定位中...",
        "weather_resolved": "定位已保存",
        "weather_resolve_failed": "位置已保存，定位稍后重试",
        "weather_api_key_set": "天气 Key 已保存",
        "weather_api_key_clear": "天气 Key 已清除",
        "menu_model": "宠物模型",
        "menu_language": "语言",
        "menu_topmost": "始终置顶",
        "menu_about": "关于",
        "menu_quit": "退出",
        "model_codex": "Codex 小助手",
        "model_assistant": "口袋助手",
        "model_avatar": "像素伙伴",
        "model_mage": "小小法师",
        "model_mochi": "软乎团子",
        "model_capsule": "胶囊助手",
        "model_orb": "星环核心",
        "ready": "准备好了",
        "cheer": "我在",
        "walk": "巡逻一下",
        "nap": "Zzz...",
        "checking_weather": "看天气中...",
        "weather_unavailable": "天气暂不可用",
        "weather_city_set": "天气位置已设置",
        "interval_set": "播报间隔已设置",
        "alarm_set": "闹钟已设置",
        "alarm_off": "闹钟已关闭",
        "alarm_invalid": "闹钟格式不对",
        "alarm_time_up": "闹钟时间到",
        "model_changed": "已切换",
        "language_changed": "已切换语言",
        "about": "一个轻量的 Windows 桌面小宠物。\n可以拖拽、双击互动，也可以右键切换模型和语言。",
    },
    "en": {
        "title": "Desktop Pet",
        "menu_hello": "Say hello",
        "menu_walk": "Walk around",
        "menu_nap": "Take a nap",
        "menu_report_time": "Tell time",
        "menu_weather": "Weather",
        "menu_weather_city": "Set weather location",
        "menu_weather_api_key": "Set AMap weather key",
        "menu_hourly_report": "Auto report",
        "menu_report_interval": "Set report interval",
        "menu_alarm": "Set report alarm",
        "menu_alarm_enabled": "Enable alarm",
        "weather_select_title": "Choose weather location",
        "weather_province": "Province / region",
        "weather_city": "City",
        "weather_district": "District",
        "weather_save": "Save",
        "weather_cancel": "Cancel",
        "weather_loading": "Loading...",
        "weather_load_failed": "Load failed. You can type it.",
        "weather_resolving": "Locating...",
        "weather_resolved": "Location saved.",
        "weather_resolve_failed": "Location saved. Will retry later.",
        "weather_api_key_set": "Weather key saved.",
        "weather_api_key_clear": "Weather key cleared.",
        "menu_model": "Pet model",
        "menu_language": "Language",
        "menu_topmost": "Always on top",
        "menu_about": "About",
        "menu_quit": "Quit",
        "model_codex": "Codex Buddy",
        "model_assistant": "Pocket Assistant",
        "model_avatar": "Pixel Pal",
        "model_mage": "Tiny Mage",
        "model_mochi": "Soft Mochi",
        "model_capsule": "Capsule Helper",
        "model_orb": "Orbit Core",
        "ready": "Ready.",
        "cheer": "I'm here.",
        "walk": "Patrol.",
        "nap": "Zzz...",
        "checking_weather": "Checking weather...",
        "weather_unavailable": "Weather unavailable.",
        "weather_city_set": "Weather location saved.",
        "interval_set": "Interval saved.",
        "alarm_set": "Alarm saved.",
        "alarm_off": "Alarm off.",
        "alarm_invalid": "Invalid alarm format.",
        "alarm_time_up": "Alarm time.",
        "model_changed": "Changed.",
        "language_changed": "Language changed.",
        "about": "A lightweight Windows desktop pet.\nDrag it, double-click it, or right-click to change model and language.",
    },
    "ja": {
        "title": "デスクトップペット",
        "menu_hello": "あいさつ",
        "menu_walk": "散歩",
        "menu_nap": "おやすみ",
        "menu_report_time": "時刻",
        "menu_weather": "天気",
        "menu_weather_city": "天気の場所",
        "menu_weather_api_key": "高徳天気 Key を設定",
        "menu_hourly_report": "自動お知らせ",
        "menu_report_interval": "間隔を設定",
        "menu_alarm": "アラームを設定",
        "menu_alarm_enabled": "アラームを有効化",
        "weather_select_title": "天気の場所を選択",
        "weather_province": "省 / 地域",
        "weather_city": "市",
        "weather_district": "区 / 県",
        "weather_save": "保存",
        "weather_cancel": "キャンセル",
        "weather_loading": "読み込み中...",
        "weather_load_failed": "取得できません。直接入力できます。",
        "weather_resolving": "位置確認中...",
        "weather_resolved": "位置を保存しました",
        "weather_resolve_failed": "位置を保存しました。後で再試行します。",
        "weather_api_key_set": "天気 Key を保存しました",
        "weather_api_key_clear": "天気 Key を削除しました",
        "menu_model": "ペットモデル",
        "menu_language": "言語",
        "menu_topmost": "常に手前",
        "menu_about": "情報",
        "menu_quit": "終了",
        "model_codex": "Codex バディ",
        "model_assistant": "ポケット助手",
        "model_avatar": "ピクセル仲間",
        "model_mage": "小さな魔法使い",
        "model_mochi": "もちもち",
        "model_capsule": "カプセル助手",
        "model_orb": "オービットコア",
        "ready": "準備できたよ",
        "cheer": "いるよ",
        "walk": "パトロール",
        "nap": "Zzz...",
        "checking_weather": "天気確認中...",
        "weather_unavailable": "天気を取得できません",
        "weather_city_set": "天気の場所を保存しました",
        "interval_set": "間隔を保存しました",
        "alarm_set": "アラームを保存しました",
        "alarm_off": "アラームをオフにしました",
        "alarm_invalid": "アラーム形式が正しくありません",
        "alarm_time_up": "アラームの時間です",
        "model_changed": "変更しました",
        "language_changed": "言語を変更しました",
        "about": "軽量な Windows デスクトップペットです。\nドラッグ、ダブルクリック、右クリックでモデルや言語を変更できます。",
    },
}

CHINA_REGIONS: dict[str, dict[str, tuple[str, ...]]] = {
    "北京市": {"北京市": ("东城区", "西城区", "朝阳区", "海淀区", "丰台区", "通州区", "昌平区", "大兴区")},
    "上海市": {"上海市": ("黄浦区", "徐汇区", "静安区", "浦东新区", "闵行区", "宝山区", "嘉定区", "松江区")},
    "天津市": {"天津市": ("和平区", "河西区", "南开区", "滨海新区", "西青区", "津南区", "武清区")},
    "重庆市": {"重庆市": ("渝中区", "江北区", "沙坪坝区", "九龙坡区", "南岸区", "渝北区", "巴南区")},
    "湖北省": {
        "武汉市": ("江岸区", "江汉区", "硚口区", "武昌区", "洪山区", "汉阳区", "青山区", "东西湖区", "江夏区"),
        "襄阳市": ("襄城区", "樊城区", "襄州区", "枣阳市", "宜城市", "老河口市", "南漳县", "谷城县", "保康县"),
        "宜昌市": ("西陵区", "伍家岗区", "点军区", "夷陵区", "宜都市", "枝江市", "当阳市"),
        "荆州市": ("沙市区", "荆州区", "松滋市", "公安县", "监利市", "洪湖市"),
    },
    "广东省": {
        "广州市": ("越秀区", "荔湾区", "天河区", "海珠区", "白云区", "番禺区", "黄埔区"),
        "深圳市": ("福田区", "罗湖区", "南山区", "宝安区", "龙岗区", "龙华区", "光明区"),
        "佛山市": ("禅城区", "南海区", "顺德区", "三水区", "高明区"),
        "东莞市": ("莞城区", "南城街道", "东城街道", "万江街道", "长安镇", "虎门镇"),
    },
    "浙江省": {
        "杭州市": ("上城区", "拱墅区", "西湖区", "滨江区", "萧山区", "余杭区", "临平区"),
        "宁波市": ("海曙区", "江北区", "北仑区", "鄞州区", "镇海区", "奉化区"),
        "温州市": ("鹿城区", "龙湾区", "瓯海区", "瑞安市", "乐清市"),
    },
    "江苏省": {
        "南京市": ("玄武区", "秦淮区", "建邺区", "鼓楼区", "浦口区", "江宁区", "雨花台区"),
        "苏州市": ("姑苏区", "虎丘区", "吴中区", "相城区", "吴江区", "昆山市", "常熟市"),
        "无锡市": ("梁溪区", "锡山区", "惠山区", "滨湖区", "新吴区", "江阴市"),
    },
    "四川省": {
        "成都市": ("锦江区", "青羊区", "金牛区", "武侯区", "成华区", "双流区", "郫都区"),
        "绵阳市": ("涪城区", "游仙区", "安州区", "江油市", "三台县"),
        "德阳市": ("旌阳区", "罗江区", "广汉市", "什邡市", "绵竹市"),
    },
    "河南省": {
        "郑州市": ("中原区", "二七区", "管城回族区", "金水区", "惠济区", "新郑市", "荥阳市"),
        "洛阳市": ("老城区", "西工区", "涧西区", "洛龙区", "偃师区"),
        "南阳市": ("宛城区", "卧龙区", "邓州市", "镇平县", "方城县"),
    },
    "湖南省": {
        "长沙市": ("芙蓉区", "天心区", "岳麓区", "开福区", "雨花区", "望城区", "长沙县"),
        "株洲市": ("荷塘区", "芦淞区", "石峰区", "天元区", "醴陵市"),
        "岳阳市": ("岳阳楼区", "云溪区", "君山区", "汨罗市", "临湘市"),
    },
    "山东省": {
        "济南市": ("历下区", "市中区", "槐荫区", "天桥区", "历城区", "章丘区"),
        "青岛市": ("市南区", "市北区", "李沧区", "崂山区", "黄岛区", "城阳区", "即墨区"),
        "烟台市": ("芝罘区", "福山区", "牟平区", "莱山区", "龙口市", "莱州市"),
    },
    "福建省": {
        "福州市": ("鼓楼区", "台江区", "仓山区", "晋安区", "马尾区", "长乐区", "福清市"),
        "厦门市": ("思明区", "湖里区", "集美区", "海沧区", "同安区", "翔安区"),
        "泉州市": ("鲤城区", "丰泽区", "洛江区", "晋江市", "石狮市", "南安市"),
    },
    "陕西省": {
        "西安市": ("新城区", "碑林区", "莲湖区", "雁塔区", "未央区", "长安区", "灞桥区"),
        "宝鸡市": ("渭滨区", "金台区", "陈仓区", "凤翔区"),
    },
    "安徽省": {
        "合肥市": ("瑶海区", "庐阳区", "蜀山区", "包河区", "肥东县", "肥西县"),
        "芜湖市": ("镜湖区", "弋江区", "鸠江区", "湾沚区", "无为市"),
    },
    "江西省": {
        "南昌市": ("东湖区", "西湖区", "青云谱区", "青山湖区", "红谷滩区", "南昌县"),
        "赣州市": ("章贡区", "南康区", "赣县区", "瑞金市", "信丰县"),
    },
    "河北省": {
        "石家庄市": ("长安区", "桥西区", "新华区", "裕华区", "藁城区", "鹿泉区"),
        "唐山市": ("路南区", "路北区", "古冶区", "开平区", "丰南区", "丰润区"),
    },
    "辽宁省": {
        "沈阳市": ("和平区", "沈河区", "大东区", "皇姑区", "铁西区", "浑南区"),
        "大连市": ("中山区", "西岗区", "沙河口区", "甘井子区", "金州区", "旅顺口区"),
    },
    "广西壮族自治区": {
        "南宁市": ("兴宁区", "青秀区", "江南区", "西乡塘区", "良庆区", "邕宁区"),
        "桂林市": ("秀峰区", "叠彩区", "象山区", "七星区", "临桂区", "阳朔县"),
    },
    "云南省": {
        "昆明市": ("五华区", "盘龙区", "官渡区", "西山区", "呈贡区", "安宁市"),
        "大理白族自治州": ("大理市", "祥云县", "宾川县", "弥渡县"),
    },
    "贵州省": {
        "贵阳市": ("南明区", "云岩区", "花溪区", "乌当区", "观山湖区", "清镇市"),
        "遵义市": ("红花岗区", "汇川区", "播州区", "赤水市", "仁怀市"),
    },
    "海南省": {
        "海口市": ("秀英区", "龙华区", "琼山区", "美兰区"),
        "三亚市": ("海棠区", "吉阳区", "天涯区", "崖州区"),
    },
}

PROVINCE_AD_CODES: dict[str, str] = {
    "北京市": "110000",
    "天津市": "120000",
    "河北省": "130000",
    "山西省": "140000",
    "内蒙古自治区": "150000",
    "辽宁省": "210000",
    "吉林省": "220000",
    "黑龙江省": "230000",
    "上海市": "310000",
    "江苏省": "320000",
    "浙江省": "330000",
    "安徽省": "340000",
    "福建省": "350000",
    "江西省": "360000",
    "山东省": "370000",
    "河南省": "410000",
    "湖北省": "420000",
    "湖南省": "430000",
    "广东省": "440000",
    "广西壮族自治区": "450000",
    "海南省": "460000",
    "重庆市": "500000",
    "四川省": "510000",
    "贵州省": "520000",
    "云南省": "530000",
    "西藏自治区": "540000",
    "陕西省": "610000",
    "甘肃省": "620000",
    "青海省": "630000",
    "宁夏回族自治区": "640000",
    "新疆维吾尔自治区": "650000",
    "台湾省": "710000",
    "香港特别行政区": "810000",
    "澳门特别行政区": "820000",
}

CHINA_CITY_OPTIONS: dict[str, tuple[str, ...]] = {
    "北京市": ("北京市",),
    "天津市": ("天津市",),
    "上海市": ("上海市",),
    "重庆市": ("重庆市",),
    "河北省": ("石家庄市", "唐山市", "秦皇岛市", "邯郸市", "邢台市", "保定市", "张家口市", "承德市", "沧州市", "廊坊市", "衡水市"),
    "山西省": ("太原市", "大同市", "阳泉市", "长治市", "晋城市", "朔州市", "晋中市", "运城市", "忻州市", "临汾市", "吕梁市"),
    "内蒙古自治区": ("呼和浩特市", "包头市", "乌海市", "赤峰市", "通辽市", "鄂尔多斯市", "呼伦贝尔市", "巴彦淖尔市", "乌兰察布市", "兴安盟", "锡林郭勒盟", "阿拉善盟"),
    "辽宁省": ("沈阳市", "大连市", "鞍山市", "抚顺市", "本溪市", "丹东市", "锦州市", "营口市", "阜新市", "辽阳市", "盘锦市", "铁岭市", "朝阳市", "葫芦岛市"),
    "吉林省": ("长春市", "吉林市", "四平市", "辽源市", "通化市", "白山市", "松原市", "白城市", "延边朝鲜族自治州"),
    "黑龙江省": ("哈尔滨市", "齐齐哈尔市", "鸡西市", "鹤岗市", "双鸭山市", "大庆市", "伊春市", "佳木斯市", "七台河市", "牡丹江市", "黑河市", "绥化市", "大兴安岭地区"),
    "江苏省": ("南京市", "无锡市", "徐州市", "常州市", "苏州市", "南通市", "连云港市", "淮安市", "盐城市", "扬州市", "镇江市", "泰州市", "宿迁市"),
    "浙江省": ("杭州市", "宁波市", "温州市", "嘉兴市", "湖州市", "绍兴市", "金华市", "衢州市", "舟山市", "台州市", "丽水市"),
    "安徽省": ("合肥市", "芜湖市", "蚌埠市", "淮南市", "马鞍山市", "淮北市", "铜陵市", "安庆市", "黄山市", "滁州市", "阜阳市", "宿州市", "六安市", "亳州市", "池州市", "宣城市"),
    "福建省": ("福州市", "厦门市", "莆田市", "三明市", "泉州市", "漳州市", "南平市", "龙岩市", "宁德市"),
    "江西省": ("南昌市", "景德镇市", "萍乡市", "九江市", "新余市", "鹰潭市", "赣州市", "吉安市", "宜春市", "抚州市", "上饶市"),
    "山东省": ("济南市", "青岛市", "淄博市", "枣庄市", "东营市", "烟台市", "潍坊市", "济宁市", "泰安市", "威海市", "日照市", "临沂市", "德州市", "聊城市", "滨州市", "菏泽市"),
    "河南省": ("郑州市", "开封市", "洛阳市", "平顶山市", "安阳市", "鹤壁市", "新乡市", "焦作市", "濮阳市", "许昌市", "漯河市", "三门峡市", "南阳市", "商丘市", "信阳市", "周口市", "驻马店市", "济源市"),
    "湖北省": ("武汉市", "黄石市", "十堰市", "宜昌市", "襄阳市", "鄂州市", "荆门市", "孝感市", "荆州市", "黄冈市", "咸宁市", "随州市", "恩施土家族苗族自治州", "仙桃市", "潜江市", "天门市", "神农架林区"),
    "湖南省": ("长沙市", "株洲市", "湘潭市", "衡阳市", "邵阳市", "岳阳市", "常德市", "张家界市", "益阳市", "郴州市", "永州市", "怀化市", "娄底市", "湘西土家族苗族自治州"),
    "广东省": ("广州市", "韶关市", "深圳市", "珠海市", "汕头市", "佛山市", "江门市", "湛江市", "茂名市", "肇庆市", "惠州市", "梅州市", "汕尾市", "河源市", "阳江市", "清远市", "东莞市", "中山市", "潮州市", "揭阳市", "云浮市"),
    "广西壮族自治区": ("南宁市", "柳州市", "桂林市", "梧州市", "北海市", "防城港市", "钦州市", "贵港市", "玉林市", "百色市", "贺州市", "河池市", "来宾市", "崇左市"),
    "海南省": ("海口市", "三亚市", "三沙市", "儋州市"),
    "四川省": ("成都市", "自贡市", "攀枝花市", "泸州市", "德阳市", "绵阳市", "广元市", "遂宁市", "内江市", "乐山市", "南充市", "眉山市", "宜宾市", "广安市", "达州市", "雅安市", "巴中市", "资阳市", "阿坝藏族羌族自治州", "甘孜藏族自治州", "凉山彝族自治州"),
    "贵州省": ("贵阳市", "六盘水市", "遵义市", "安顺市", "毕节市", "铜仁市", "黔西南布依族苗族自治州", "黔东南苗族侗族自治州", "黔南布依族苗族自治州"),
    "云南省": ("昆明市", "曲靖市", "玉溪市", "保山市", "昭通市", "丽江市", "普洱市", "临沧市", "楚雄彝族自治州", "红河哈尼族彝族自治州", "文山壮族苗族自治州", "西双版纳傣族自治州", "大理白族自治州", "德宏傣族景颇族自治州", "怒江傈僳族自治州", "迪庆藏族自治州"),
    "西藏自治区": ("拉萨市", "日喀则市", "昌都市", "林芝市", "山南市", "那曲市", "阿里地区"),
    "陕西省": ("西安市", "铜川市", "宝鸡市", "咸阳市", "渭南市", "延安市", "汉中市", "榆林市", "安康市", "商洛市"),
    "甘肃省": ("兰州市", "嘉峪关市", "金昌市", "白银市", "天水市", "武威市", "张掖市", "平凉市", "酒泉市", "庆阳市", "定西市", "陇南市", "临夏回族自治州", "甘南藏族自治州"),
    "青海省": ("西宁市", "海东市", "海北藏族自治州", "黄南藏族自治州", "海南藏族自治州", "果洛藏族自治州", "玉树藏族自治州", "海西蒙古族藏族自治州"),
    "宁夏回族自治区": ("银川市", "石嘴山市", "吴忠市", "固原市", "中卫市"),
    "新疆维吾尔自治区": ("乌鲁木齐市", "克拉玛依市", "吐鲁番市", "哈密市", "昌吉回族自治州", "博尔塔拉蒙古自治州", "巴音郭楞蒙古自治州", "阿克苏地区", "克孜勒苏柯尔克孜自治州", "喀什地区", "和田地区", "伊犁哈萨克自治州", "塔城地区", "阿勒泰地区", "石河子市", "阿拉尔市", "图木舒克市", "五家渠市", "北屯市", "铁门关市", "双河市", "可克达拉市", "昆玉市", "胡杨河市", "新星市", "白杨市"),
    "台湾省": ("台北市", "新北市", "桃园市", "台中市", "台南市", "高雄市", "基隆市", "新竹市", "嘉义市"),
    "香港特别行政区": ("香港特别行政区",),
    "澳门特别行政区": ("澳门特别行政区",),
}

WEATHER_COORDINATES: dict[str, tuple[float, float]] = {
    "北京市|北京市": (39.9042, 116.4074),
    "上海市|上海市": (31.2304, 121.4737),
    "天津市|天津市": (39.3434, 117.3616),
    "重庆市|重庆市": (29.5630, 106.5516),
    "湖北省|武汉市": (30.5928, 114.3055),
    "湖北省|襄阳市": (32.0089, 112.1224),
    "湖北省|襄阳市|襄城区": (32.0108, 112.1345),
    "湖北省|襄阳市|樊城区": (32.0454, 112.1354),
    "湖北省|襄阳市|襄州区": (32.0884, 112.2118),
    "湖北省|宜昌市": (30.6919, 111.2864),
    "湖北省|荆州市": (30.3348, 112.2407),
    "广东省|广州市": (23.1291, 113.2644),
    "广东省|深圳市": (22.5431, 114.0579),
    "广东省|佛山市": (23.0215, 113.1214),
    "广东省|东莞市": (23.0207, 113.7518),
    "浙江省|杭州市": (30.2741, 120.1551),
    "浙江省|宁波市": (29.8683, 121.5440),
    "浙江省|温州市": (27.9949, 120.6994),
    "江苏省|南京市": (32.0603, 118.7969),
    "江苏省|苏州市": (31.2989, 120.5853),
    "江苏省|无锡市": (31.4912, 120.3119),
    "四川省|成都市": (30.5728, 104.0668),
    "四川省|绵阳市": (31.4675, 104.6796),
    "四川省|德阳市": (31.1268, 104.3979),
    "河南省|郑州市": (34.7466, 113.6254),
    "河南省|洛阳市": (34.6197, 112.4540),
    "河南省|南阳市": (32.9908, 112.5283),
    "湖南省|长沙市": (28.2282, 112.9388),
    "湖南省|株洲市": (27.8278, 113.1339),
    "湖南省|岳阳市": (29.3571, 113.1287),
    "山东省|济南市": (36.6512, 117.1201),
    "山东省|青岛市": (36.0671, 120.3826),
    "山东省|烟台市": (37.4645, 121.4479),
    "福建省|福州市": (26.0745, 119.2965),
    "福建省|厦门市": (24.4798, 118.0894),
    "福建省|泉州市": (24.8741, 118.6757),
    "陕西省|西安市": (34.3416, 108.9398),
    "陕西省|宝鸡市": (34.3619, 107.2377),
    "安徽省|合肥市": (31.8206, 117.2272),
    "安徽省|芜湖市": (31.3525, 118.4331),
    "江西省|南昌市": (28.6829, 115.8582),
    "江西省|赣州市": (25.8311, 114.9348),
    "河北省|石家庄市": (38.0428, 114.5149),
    "河北省|唐山市": (39.6305, 118.1802),
    "辽宁省|沈阳市": (41.8057, 123.4315),
    "辽宁省|大连市": (38.9140, 121.6147),
    "广西壮族自治区|南宁市": (22.8170, 108.3669),
    "广西壮族自治区|桂林市": (25.2736, 110.2900),
    "云南省|昆明市": (25.0389, 102.7183),
    "云南省|大理白族自治州": (25.6065, 100.2676),
    "贵州省|贵阳市": (26.6470, 106.6302),
    "贵州省|遵义市": (27.7254, 106.9274),
    "海南省|海口市": (20.0440, 110.1999),
    "海南省|三亚市": (18.2528, 109.5119),
}


def clamp(value: int, low: int, high: int) -> int:
    return max(low, min(high, value))


def clamp_float(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def ensure_tray_icon_file() -> Path:
    if TRAY_ICON_FILE.exists():
        return TRAY_ICON_FILE

    size = 32
    pixels = [(0, 0, 0, 0) for _ in range(size * size)]

    def set_pixel(x: int, y: int, color: tuple[int, int, int, int]) -> None:
        if 0 <= x < size and 0 <= y < size:
            pixels[y * size + x] = color

    def fill_rect(x1: int, y1: int, x2: int, y2: int, color: tuple[int, int, int, int]) -> None:
        for y in range(y1, y2 + 1):
            for x in range(x1, x2 + 1):
                set_pixel(x, y, color)

    def fill_ellipse(cx: int, cy: int, rx: int, ry: int, color: tuple[int, int, int, int]) -> None:
        for y in range(cy - ry, cy + ry + 1):
            for x in range(cx - rx, cx + rx + 1):
                if ((x - cx) ** 2) / max(1, rx * rx) + ((y - cy) ** 2) / max(1, ry * ry) <= 1:
                    set_pixel(x, y, color)

    dark = (25, 35, 58, 255)
    blue = (71, 118, 255, 255)
    light = (214, 232, 255, 255)
    cyan = (108, 232, 255, 255)
    white = (255, 255, 255, 255)

    fill_ellipse(16, 13, 12, 9, dark)
    fill_ellipse(16, 12, 10, 7, light)
    fill_rect(8, 11, 24, 18, dark)
    fill_rect(10, 12, 22, 17, dark)
    fill_rect(12, 13, 13, 15, cyan)
    fill_rect(19, 13, 20, 15, cyan)
    fill_ellipse(16, 23, 8, 7, blue)
    fill_rect(10, 20, 22, 25, blue)
    fill_rect(14, 22, 18, 26, white)
    fill_rect(15, 21, 17, 27, white)
    fill_rect(9, 25, 12, 28, dark)
    fill_rect(20, 25, 23, 28, dark)
    fill_rect(5, 13, 7, 18, blue)
    fill_rect(25, 13, 27, 18, blue)
    fill_rect(15, 2, 17, 5, blue)
    fill_ellipse(16, 3, 3, 3, blue)

    xor = bytearray()
    for y in range(size - 1, -1, -1):
        for x in range(size):
            r, g, b, a = pixels[y * size + x]
            xor.extend((b, g, r, a))

    and_mask = bytes(size * 4)
    header = struct.pack("<IIIHHIIIIII", 40, size, size * 2, 1, 32, 0, len(xor), 0, 0, 0, 0)
    image = header + bytes(xor) + and_mask
    icon_dir = struct.pack("<HHH", 0, 1, 1)
    icon_entry = struct.pack("<BBBBHHII", size, size, 0, 0, 1, 32, len(image), 22)
    try:
        TRAY_ICON_FILE.write_bytes(icon_dir + icon_entry + image)
    except OSError:
        pass
    return TRAY_ICON_FILE


def load_settings() -> dict[str, Any]:
    settings = DEFAULT_SETTINGS.copy()
    loaded_keys: set[str] = set()
    if SETTINGS_FILE.exists():
        try:
            loaded = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                loaded_keys = set(loaded.keys())
                settings.update(loaded)
        except (OSError, json.JSONDecodeError):
            pass

    if settings["language"] not in TEXT:
        settings["language"] = DEFAULT_SETTINGS["language"]
    if settings["model"] not in MODEL_IDS:
        settings["model"] = DEFAULT_SETTINGS["model"]
    settings["topmost"] = bool(settings.get("topmost", True))
    try:
        settings["pet_size"] = clamp_float(float(settings.get("pet_size", 1.0)), PET_SIZE_MIN, PET_SIZE_MAX)
    except (TypeError, ValueError):
        settings["pet_size"] = DEFAULT_SETTINGS["pet_size"]
    settings["hourly_report"] = bool(settings.get("hourly_report", True))
    try:
        settings["report_interval_minutes"] = clamp(int(settings.get("report_interval_minutes", 60)), 1, 1440)
    except (TypeError, ValueError):
        settings["report_interval_minutes"] = DEFAULT_SETTINGS["report_interval_minutes"]
    if not isinstance(settings.get("weather_location"), str) or not settings["weather_location"].strip():
        settings["weather_location"] = DEFAULT_SETTINGS["weather_location"]
    if not {"weather_province", "weather_city", "weather_district"} & loaded_keys:
        settings["weather_province"] = ""
        settings["weather_city"] = str(settings["weather_location"])
        settings["weather_district"] = ""
        settings["weather_latitude"] = None
        settings["weather_longitude"] = None
    for key in ("weather_province", "weather_city", "weather_district"):
        if not isinstance(settings.get(key), str):
            settings[key] = ""
    if not settings["weather_province"] and not settings["weather_city"] and not settings["weather_district"]:
        settings["weather_city"] = str(settings["weather_location"])
    for key in ("weather_province_code", "weather_city_code", "weather_district_code"):
        if not isinstance(settings.get(key), str):
            settings[key] = ""
    if not isinstance(settings.get("amap_weather_key"), str):
        settings["amap_weather_key"] = ""
    for key in ("weather_latitude", "weather_longitude"):
        try:
            value = settings.get(key)
            settings[key] = None if value in ("", None) else float(value)
        except (TypeError, ValueError):
            settings[key] = None
    settings["alarm_enabled"] = bool(settings.get("alarm_enabled", False))
    alarm_time = settings.get("alarm_time")
    alarm_valid = False
    if isinstance(alarm_time, str) and re.fullmatch(r"\d{2}:\d{2}", alarm_time):
        hour, minute = (int(part) for part in alarm_time.split(":"))
        alarm_valid = hour <= 23 and minute <= 59
    if not alarm_valid:
        settings["alarm_time"] = ""
        settings["alarm_enabled"] = False
    if not isinstance(settings.get("alarm_text"), str):
        settings["alarm_text"] = ""
    return settings


@dataclass
class DragState:
    active: bool = False
    start_x: int = 0
    start_y: int = 0
    start_pointer_x: int = 0
    start_pointer_y: int = 0
    start_window_x: int = 0
    start_window_y: int = 0


@dataclass
class ResizeState:
    active: bool = False
    start_pointer_x: int = 0
    start_pointer_y: int = 0
    start_size: float = 1.0


def claim_single_instance() -> ctypes.c_void_p | None:
    try:
        handle = ctypes.windll.kernel32.CreateMutexW(None, True, INSTANCE_MUTEX_NAME)
        if not handle:
            return None
        if ctypes.windll.kernel32.GetLastError() == ERROR_ALREADY_EXISTS:
            ctypes.windll.kernel32.CloseHandle(handle)
            return None
        return handle
    except AttributeError:
        return ctypes.c_void_p(1)


def release_single_instance(handle: ctypes.c_void_p | None) -> None:
    if not handle or handle == ctypes.c_void_p(1):
        return
    try:
        ctypes.windll.kernel32.ReleaseMutex(handle)
        ctypes.windll.kernel32.CloseHandle(handle)
    except AttributeError:
        pass


class DesktopPet:
    def __init__(self) -> None:
        self.settings = load_settings()
        self.root = tk.Tk()
        self.root.title(self.text_from_settings("title"))
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", self.settings["topmost"])
        self.root.configure(bg=TRANSPARENT)

        try:
            self.root.attributes("-transparentcolor", TRANSPARENT)
        except tk.TclError:
            pass

        self.pet_size = float(self.settings["pet_size"])
        self.width, self.height = self.normal_window_size()
        self.canvas = tk.Canvas(
            self.root,
            width=self.width,
            height=self.height,
            bg=TRANSPARENT,
            highlightthickness=0,
        )
        self.canvas.pack()

        self.drag = DragState()
        self.resize = ResizeState()
        self.frame = 0
        self.last_visibility_check_frame = 0
        self.mode = "idle"
        self.direction = 1
        self.velocity = 1.8
        self.mode_until = 0
        self.message_until = 160
        self.hover_active = False
        self.hover_x = PET_PIVOT_X
        self.resize_handle_visible = False

        self.language_var = tk.StringVar(value=self.settings["language"])
        self.model_var = tk.StringVar(value=self.settings["model"])
        self.topmost_var = tk.BooleanVar(value=self.settings["topmost"])
        self.hourly_report_var = tk.BooleanVar(value=self.settings["hourly_report"])
        self.alarm_enabled_var = tk.BooleanVar(value=self.settings["alarm_enabled"])
        self.bubble_font = tkfont.Font(family="Segoe UI", size=10, weight="bold")
        self.message = self.text("ready")
        self.weather_location = str(self.settings["weather_location"])
        self.weather_province = str(self.settings["weather_province"])
        self.weather_city = str(self.settings["weather_city"])
        self.weather_district = str(self.settings["weather_district"])
        self.weather_province_code = str(self.settings["weather_province_code"])
        self.weather_city_code = str(self.settings["weather_city_code"])
        self.weather_district_code = str(self.settings["weather_district_code"])
        self.weather_latitude = self.settings["weather_latitude"]
        self.weather_longitude = self.settings["weather_longitude"]
        self.admin_area_cache: dict[str, list[dict[str, Any]]] = {}
        self.report_interval_minutes = int(self.settings["report_interval_minutes"])
        self.alarm_time = str(self.settings["alarm_time"])
        self.alarm_text = str(self.settings["alarm_text"])
        self.last_alarm_key = ""
        self.weather_cache: dict[str, Any] | None = None
        self.weather_busy = False
        self.weather_kind = "cloud"
        self.tray_icon_added = False
        self.tray_wndproc = None
        self.tray_hwnd = None
        self.tray_class_registered = False
        self.tray_icon_handle = None
        self.pending_tray_action = ""
        self.topmost_relaxed_for_taskbar = False
        self.next_hourly_report_at = time.monotonic() + self.report_interval_seconds()
        self.broadcast_active = False
        self.broadcast_start_frame = 0
        self.broadcast_end_frame = 0
        self.broadcast_return_frame: int | None = None
        self.broadcast_origin = (0, 0, self.width, self.height)
        self.broadcast_stage_origin = (0, 0, BROADCAST_WIDTH, BROADCAST_HEIGHT)
        self.broadcast_target = (0, 0, BROADCAST_WIDTH, BROADCAST_HEIGHT)

        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        x = screen_w - self.width - 80
        y = screen_h - self.height - 100
        self.root.geometry(f"{self.width}x{self.height}+{x}+{y}")

        self.menu = tk.Menu(self.root, tearoff=False)
        self.build_menu()

        self.canvas.bind("<ButtonPress-1>", self.start_drag)
        self.canvas.bind("<B1-Motion>", self.drag_pet)
        self.canvas.bind("<ButtonRelease-1>", self.stop_drag)
        self.root.bind("<ButtonPress-1>", self.start_drag)
        self.root.bind("<B1-Motion>", self.drag_pet)
        self.root.bind("<ButtonRelease-1>", self.stop_drag)
        self.canvas.bind("<Double-Button-1>", lambda _event: self.cheer())
        self.canvas.bind("<Button-3>", self.show_menu)
        self.canvas.bind("<Enter>", self.start_hover)
        self.canvas.bind("<Motion>", self.track_hover)
        self.canvas.bind("<Leave>", self.stop_hover)
        self.canvas.configure(cursor="hand2")
        self.root.protocol("WM_DELETE_WINDOW", self.quit)
        self.root.after(150, self.setup_tray_icon)
        self.root.after(300, lambda: self.keep_window_visible(force=True))
        self.root.after(120, self.process_tray_action)

        self.root.after(TICK_MS, self.update)

    def text_from_settings(self, key: str) -> str:
        language = str(self.settings.get("language", "zh"))
        return TEXT.get(language, TEXT["zh"]).get(key, TEXT["zh"].get(key, key))

    def text(self, key: str) -> str:
        language = self.language_var.get() if hasattr(self, "language_var") else "zh"
        return TEXT.get(language, TEXT["zh"]).get(key, TEXT["zh"].get(key, key))

    def normal_window_size(self) -> tuple[int, int]:
        return int(NORMAL_WIDTH * self.pet_size), int(NORMAL_HEIGHT * self.pet_size)

    def save_settings(self) -> None:
        self.settings["language"] = self.language_var.get()
        self.settings["model"] = self.model_var.get()
        self.settings["topmost"] = self.topmost_var.get()
        self.settings["pet_size"] = round(self.pet_size, 3)
        self.settings["hourly_report"] = self.hourly_report_var.get()
        self.settings["report_interval_minutes"] = self.report_interval_minutes
        self.settings["weather_location"] = self.weather_location
        self.settings["weather_province"] = self.weather_province
        self.settings["weather_city"] = self.weather_city
        self.settings["weather_district"] = self.weather_district
        self.settings["weather_province_code"] = self.weather_province_code
        self.settings["weather_city_code"] = self.weather_city_code
        self.settings["weather_district_code"] = self.weather_district_code
        self.settings["weather_latitude"] = self.weather_latitude
        self.settings["weather_longitude"] = self.weather_longitude
        self.settings["alarm_enabled"] = self.alarm_enabled_var.get()
        self.settings["alarm_time"] = self.alarm_time
        self.settings["alarm_text"] = self.alarm_text
        try:
            SETTINGS_FILE.write_text(
                json.dumps(self.settings, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError:
            pass

    def build_menu(self) -> None:
        self.menu = tk.Menu(self.root, tearoff=False)
        self.menu.add_command(label=self.text("menu_hello"), command=self.cheer)
        self.menu.add_command(label=self.text("menu_walk"), command=self.walk)
        self.menu.add_command(label=self.text("menu_nap"), command=self.nap)
        self.menu.add_separator()
        self.menu.add_command(label=self.text("menu_report_time"), command=self.report_time)
        self.menu.add_command(label=self.text("menu_weather"), command=self.show_weather)
        self.menu.add_command(label=self.text("menu_weather_city"), command=self.set_weather_location)
        self.menu.add_checkbutton(
            label=self.text("menu_hourly_report"),
            variable=self.hourly_report_var,
            command=self.toggle_hourly_report,
            onvalue=True,
            offvalue=False,
        )
        self.menu.add_command(label=self.report_interval_label(), command=self.set_report_interval)
        self.menu.add_command(label=self.alarm_label(), command=self.set_alarm)
        self.menu.add_checkbutton(
            label=self.text("menu_alarm_enabled"),
            variable=self.alarm_enabled_var,
            command=self.toggle_alarm,
            onvalue=True,
            offvalue=False,
        )
        self.menu.add_separator()

        model_menu = tk.Menu(self.menu, tearoff=False)
        for model_id in MODEL_IDS:
            model_menu.add_radiobutton(
                label=self.text(f"model_{model_id}"),
                variable=self.model_var,
                value=model_id,
                command=lambda selected=model_id: self.set_model(selected),
            )
        self.menu.add_cascade(label=self.text("menu_model"), menu=model_menu)

        language_menu = tk.Menu(self.menu, tearoff=False)
        for language_id, label in LANGUAGES:
            language_menu.add_radiobutton(
                label=label,
                variable=self.language_var,
                value=language_id,
                command=lambda selected=language_id: self.set_language(selected),
            )
        self.menu.add_cascade(label=self.text("menu_language"), menu=language_menu)

        self.menu.add_checkbutton(
            label=self.text("menu_topmost"),
            variable=self.topmost_var,
            command=self.toggle_topmost,
            onvalue=True,
            offvalue=False,
        )
        self.menu.add_separator()
        self.menu.add_command(label=self.text("menu_about"), command=self.show_about)
        self.menu.add_command(label=self.text("menu_quit"), command=self.quit)

    def start_drag(self, event: tk.Event) -> None:
        if self.is_resize_hit(event.x, event.y):
            self.resize.active = True
            self.resize.start_pointer_x = self.root.winfo_pointerx()
            self.resize.start_pointer_y = self.root.winfo_pointery()
            self.resize.start_size = self.pet_size
            self.update_cursor(event.x, event.y)
            return
        self.drag.active = True
        self.drag.start_x = event.x
        self.drag.start_y = event.y
        self.drag.start_pointer_x = self.root.winfo_pointerx()
        self.drag.start_pointer_y = self.root.winfo_pointery()
        self.drag.start_window_x = self.root.winfo_x()
        self.drag.start_window_y = self.root.winfo_y()
        self.mode = "held"
        if self.topmost_var.get():
            try:
                self.root.attributes("-topmost", False)
                self.topmost_relaxed_for_taskbar = True
            except tk.TclError:
                pass

    def drag_pet(self, event: tk.Event) -> None:
        if self.resize.active:
            self.resize_pet()
            return
        if not self.drag.active:
            return
        x = self.drag.start_window_x + self.root.winfo_pointerx() - self.drag.start_pointer_x
        y = self.drag.start_window_y + self.root.winfo_pointery() - self.drag.start_pointer_y
        x, y = self.clamped_window_position(x, y)
        self.root.geometry(f"+{x}+{y}")

    def stop_drag(self, event: tk.Event) -> None:
        if self.resize.active:
            self.resize.active = False
            self.save_settings()
            self.keep_window_visible(force=True)
            self.update_cursor(event.x, event.y)
            return
        self.drag.active = False
        self.mode = "hover" if self.hover_active else "idle"
        self.keep_window_visible(force=True)
        self.update_taskbar_topmost_state()

    def is_resize_hit(self, x: int, y: int) -> bool:
        if self.broadcast_active:
            return False
        return x >= self.width - RESIZE_HANDLE_SIZE and y >= self.height - RESIZE_HANDLE_SIZE

    def update_resize_handle_from_pointer(self) -> None:
        if self.broadcast_active:
            self.resize_handle_visible = False
            return
        if self.resize.active:
            self.resize_handle_visible = True
            return
        try:
            local_x = self.root.winfo_pointerx() - self.root.winfo_x()
            local_y = self.root.winfo_pointery() - self.root.winfo_y()
        except tk.TclError:
            self.resize_handle_visible = False
            return
        self.resize_handle_visible = (
            self.width - RESIZE_HANDLE_SIZE - RESIZE_REVEAL_MARGIN <= local_x <= self.width + RESIZE_REVEAL_MARGIN
            and self.height - RESIZE_HANDLE_SIZE - RESIZE_REVEAL_MARGIN <= local_y <= self.height + RESIZE_REVEAL_MARGIN
        )
        self.canvas.configure(cursor="sizing" if self.resize_handle_visible else "hand2")

    def update_cursor(self, x: int | None = None, y: int | None = None) -> None:
        self.resize_handle_visible = bool(
            self.resize.active or (x is not None and y is not None and self.is_resize_hit(x, y))
        )
        if self.resize_handle_visible:
            self.canvas.configure(cursor="sizing")
        else:
            self.canvas.configure(cursor="hand2")

    def resize_pet(self) -> None:
        dx = self.root.winfo_pointerx() - self.resize.start_pointer_x
        dy = self.root.winfo_pointery() - self.resize.start_pointer_y
        delta = (dx + dy) / ((NORMAL_WIDTH + NORMAL_HEIGHT) * 0.7)
        new_size = clamp_float(self.resize.start_size + delta, PET_SIZE_MIN, PET_SIZE_MAX)
        if abs(new_size - self.pet_size) < 0.005:
            return
        self.pet_size = new_size
        self.width, self.height = self.normal_window_size()
        self.canvas.config(width=self.width, height=self.height)
        x, y = self.clamped_window_position(self.root.winfo_x(), self.root.winfo_y(), self.width, self.height)
        self.root.geometry(f"{self.width}x{self.height}+{x}+{y}")

    def bring_pet_to_front(self) -> None:
        try:
            self.root.deiconify()
            self.keep_window_visible(force=True)
            self.refresh_topmost()
            self.root.lift()
        except tk.TclError:
            pass

    def keep_window_visible(self, force: bool = False) -> None:
        if self.drag.active or self.resize.active or self.broadcast_active:
            return
        if not force and self.frame - self.last_visibility_check_frame < VISIBILITY_CHECK_FRAMES:
            return
        self.last_visibility_check_frame = self.frame
        self.recover_if_offscreen()
        self.refresh_topmost()

    def refresh_topmost(self) -> None:
        if not self.topmost_var.get():
            return
        self.update_taskbar_topmost_state()

    def update_taskbar_topmost_state(self) -> None:
        if not self.topmost_var.get():
            return
        try:
            should_relax = self.should_relax_topmost_for_taskbar()
            if should_relax and not self.topmost_relaxed_for_taskbar:
                self.root.attributes("-topmost", False)
                self.topmost_relaxed_for_taskbar = True
            elif not should_relax and self.topmost_relaxed_for_taskbar:
                self.root.attributes("-topmost", True)
                self.root.lift()
                self.topmost_relaxed_for_taskbar = False
            elif not should_relax:
                self.root.attributes("-topmost", True)
                self.root.lift()
        except tk.TclError:
            pass

    def should_relax_topmost_for_taskbar(self) -> bool:
        try:
            body_bottom = self.root.winfo_y() + int(PET_VISIBLE_BOTTOM * PET_SCALE * self.pet_size)
            return body_bottom > self.work_area_bottom() - WINDOW_EDGE_MARGIN
        except tk.TclError:
            return False

    def work_area_bottom(self) -> int:
        try:
            rect = RECT()
            ok = ctypes.windll.user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(rect), 0)
            if ok and rect.bottom > 0:
                return int(rect.bottom)
        except Exception:
            pass
        return self.root.winfo_screenheight()

    def recover_if_offscreen(self) -> None:
        try:
            x = self.root.winfo_x()
            y = self.root.winfo_y()
        except tk.TclError:
            return

        new_x, new_y = self.clamped_window_position(x, y)
        if new_x != x or new_y != y:
            self.root.geometry(f"+{new_x}+{new_y}")

    def clamped_window_position(self, x: int, y: int, width: int | None = None, height: int | None = None) -> tuple[int, int]:
        width = max(1, self.width if width is None else width)
        height = max(1, self.height if height is None else height)
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        work_bottom = self.work_area_bottom()
        body_left = int(PET_VISIBLE_LEFT * PET_SCALE * self.pet_size)
        body_top = int(PET_VISIBLE_TOP * PET_SCALE * self.pet_size)
        body_right = int(PET_VISIBLE_RIGHT * PET_SCALE * self.pet_size)
        body_bottom = int(PET_VISIBLE_BOTTOM * PET_SCALE * self.pet_size)
        min_x = WINDOW_EDGE_MARGIN - body_left
        min_y = WINDOW_EDGE_MARGIN - body_top
        max_x = max(min_x, screen_w - body_right - WINDOW_EDGE_MARGIN)
        taskbar_height = max(0, screen_h - work_bottom)
        overlap = min(int(PET_TASKBAR_OVERLAP * self.pet_size), max(0, taskbar_height - WINDOW_EDGE_MARGIN))
        max_body_bottom = min(screen_h - WINDOW_EDGE_MARGIN, work_bottom + overlap)
        max_y = max(min_y, max_body_bottom - body_bottom)
        return clamp(x, min_x, max_x), clamp(y, min_y, max_y)

    def start_hover(self, event: tk.Event) -> None:
        self.hover_active = True
        self.hover_x = event.x
        self.update_cursor(event.x, event.y)
        if self.mode == "idle":
            self.mode = "hover"

    def track_hover(self, event: tk.Event) -> None:
        self.hover_x = event.x
        self.hover_active = True
        self.update_cursor(event.x, event.y)
        if self.mode == "idle":
            self.mode = "hover"

    def stop_hover(self, _event: tk.Event) -> None:
        self.hover_active = False
        self.update_cursor()
        if self.mode == "hover":
            self.mode = "idle"

    def show_menu(self, event: tk.Event) -> None:
        self.menu.tk_popup(event.x_root, event.y_root)

    def setup_tray_icon(self) -> None:
        if self.tray_icon_added or WNDPROC is None:
            return
        try:
            user32 = ctypes.windll.user32
            shell32 = ctypes.windll.shell32
            self.tray_hwnd = self.create_tray_message_window()
            if not self.tray_hwnd:
                return
            data = self.tray_icon_data(self.tray_hwnd)
            if not shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(data)):
                user32.DestroyWindow(self.tray_hwnd)
                self.tray_hwnd = None
                return
            self.tray_icon_added = True
        except Exception:
            self.tray_icon_added = False

    def create_tray_message_window(self) -> int:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        kernel32.GetModuleHandleW.argtypes = [ctypes.c_wchar_p]
        kernel32.GetModuleHandleW.restype = ctypes.c_void_p
        hinstance = kernel32.GetModuleHandleW(None)
        self.tray_wndproc = WNDPROC(self.tray_window_proc)

        window_class = WNDCLASSW()
        window_class.lpfnWndProc = self.tray_wndproc
        window_class.hInstance = hinstance
        window_class.lpszClassName = TRAY_CLASS_NAME
        try:
            user32.RegisterClassW(ctypes.byref(window_class))
            self.tray_class_registered = True
        except Exception:
            pass

        user32.CreateWindowExW.argtypes = [
            ctypes.c_ulong,
            ctypes.c_wchar_p,
            ctypes.c_wchar_p,
            ctypes.c_ulong,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_void_p,
        ]
        user32.CreateWindowExW.restype = ctypes.c_void_p
        hwnd = user32.CreateWindowExW(
            0,
            TRAY_CLASS_NAME,
            TRAY_CLASS_NAME,
            0,
            0,
            0,
            0,
            0,
            None,
            None,
            hinstance,
            None,
        )
        return int(hwnd or 0)

    def tray_icon_data(self, hwnd: int) -> NOTIFYICONDATAW:
        icon = self.tray_icon_handle
        if not icon:
            icon_path = ensure_tray_icon_file()
            ctypes.windll.user32.LoadImageW.argtypes = [
                ctypes.c_void_p,
                ctypes.c_wchar_p,
                ctypes.c_uint,
                ctypes.c_int,
                ctypes.c_int,
                ctypes.c_uint,
            ]
            ctypes.windll.user32.LoadImageW.restype = ctypes.c_void_p
            icon = ctypes.windll.user32.LoadImageW(None, str(icon_path), IMAGE_ICON, 32, 32, LR_LOADFROMFILE)
        if not icon:
            icon = ctypes.windll.user32.LoadIconW(None, 32512)
        if icon:
            self.tray_icon_handle = icon
        data = NOTIFYICONDATAW()
        data.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        data.hWnd = hwnd
        data.uID = 1
        data.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP
        data.uCallbackMessage = WM_TRAYICON
        data.hIcon = icon
        data.szTip = self.text("title")[:127]
        return data

    def tray_window_proc(self, hwnd: int, msg: int, wparam: int, lparam: int) -> int:
        try:
            if msg == WM_TRAYICON:
                event = int(lparam)
                if event in {WM_LBUTTONUP, WM_RBUTTONUP, WM_CONTEXTMENU}:
                    self.pending_tray_action = "menu"
                    return 0
                if event == WM_LBUTTONDBLCLK:
                    self.pending_tray_action = "show"
                    return 0
            if msg == WM_DESTROY:
                return 0
        except Exception:
            return 0
        ctypes.windll.user32.DefWindowProcW.argtypes = [
            ctypes.c_void_p,
            ctypes.c_uint,
            ctypes.c_void_p,
            ctypes.c_void_p,
        ]
        ctypes.windll.user32.DefWindowProcW.restype = ctypes.c_longlong
        return ctypes.windll.user32.DefWindowProcW(hwnd, msg, wparam, lparam)

    def process_tray_action(self) -> None:
        action = self.pending_tray_action
        self.pending_tray_action = ""
        if action == "menu":
            self.show_tray_menu()
        elif action == "show":
            self.bring_pet_to_front()
            self.cheer()
        try:
            self.root.after(120, self.process_tray_action)
        except tk.TclError:
            pass

    def tray_show_label(self) -> str:
        if self.language_var.get() == "en":
            return "Show pet"
        if self.language_var.get() == "ja":
            return "表示"
        return "显示宠物"

    def show_tray_menu(self) -> None:
        point = POINT()
        menu = None
        try:
            user32 = ctypes.windll.user32
            user32.GetCursorPos(ctypes.byref(point))
            user32.CreatePopupMenu.restype = ctypes.c_void_p
            user32.AppendMenuW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_wchar_p]
            user32.DestroyMenu.argtypes = [ctypes.c_void_p]
            menu = user32.CreatePopupMenu()
            if not menu:
                return
            user32.AppendMenuW(menu, MF_STRING, TRAY_CMD_SHOW, self.tray_show_label())
            user32.AppendMenuW(menu, MF_STRING, TRAY_CMD_QUIT, self.text("menu_quit"))
            user32.SetForegroundWindow(self.tray_hwnd or self.root.winfo_id())
            user32.TrackPopupMenu.argtypes = [
                ctypes.c_void_p,
                ctypes.c_uint,
                ctypes.c_int,
                ctypes.c_int,
                ctypes.c_int,
                ctypes.c_void_p,
                ctypes.c_void_p,
            ]
            user32.TrackPopupMenu.restype = ctypes.c_int
            command = user32.TrackPopupMenu(
                menu,
                TPM_RIGHTBUTTON | TPM_RETURNCMD,
                point.x,
                point.y,
                0,
                self.tray_hwnd or self.root.winfo_id(),
                None,
            )
            user32.PostMessageW(self.tray_hwnd or self.root.winfo_id(), WM_NULL, 0, 0)
            if command == TRAY_CMD_SHOW:
                self.bring_pet_to_front()
                self.cheer()
            elif command == TRAY_CMD_QUIT:
                self.quit()
        except Exception:
            pass
        finally:
            if menu:
                try:
                    ctypes.windll.user32.DestroyMenu(menu)
                except Exception:
                    pass

    def remove_tray_icon(self) -> None:
        if not self.tray_icon_added:
            return
        try:
            data = self.tray_icon_data(self.tray_hwnd or self.root.winfo_id())
            ctypes.windll.shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(data))
        except Exception:
            pass
        try:
            if self.tray_hwnd:
                ctypes.windll.user32.DestroyWindow(self.tray_hwnd)
        except Exception:
            pass
        try:
            if self.tray_icon_handle:
                ctypes.windll.user32.DestroyIcon(self.tray_icon_handle)
        except Exception:
            pass
        self.tray_hwnd = None
        self.tray_icon_handle = None
        self.tray_icon_added = False

    def quit(self) -> None:
        self.remove_tray_icon()
        self.root.destroy()

    def set_model(self, model_id: str) -> None:
        if model_id not in MODEL_IDS:
            return
        self.model_var.set(model_id)
        self.mode = "cheer"
        self.mode_until = self.frame + 70
        self.say(self.text("model_changed"))
        self.save_settings()

    def set_language(self, language_id: str) -> None:
        if language_id not in TEXT:
            return
        self.language_var.set(language_id)
        self.weather_cache = None
        self.root.title(self.text("title"))
        self.build_menu()
        self.say(self.text("language_changed"))
        self.save_settings()

    def toggle_topmost(self) -> None:
        try:
            self.root.attributes("-topmost", self.topmost_var.get())
        except tk.TclError:
            pass
        self.refresh_topmost()
        self.save_settings()

    def toggle_hourly_report(self) -> None:
        self.next_hourly_report_at = time.monotonic() + self.report_interval_seconds()
        self.save_settings()

    def report_interval_seconds(self) -> int:
        return max(1, int(self.report_interval_minutes)) * 60

    def report_interval_label(self) -> str:
        return f"{self.text('menu_report_interval')}：{self.report_interval_minutes} min"

    def alarm_label(self) -> str:
        if self.alarm_time:
            suffix = self.alarm_time
            if self.alarm_text.strip():
                suffix = f"{suffix} {self.alarm_text.strip()}"
            return f"{self.text('menu_alarm')}：{suffix}"
        return self.text("menu_alarm")

    def set_report_interval(self) -> None:
        value = simpledialog.askinteger(
            self.text("menu_report_interval"),
            self.interval_prompt(),
            initialvalue=self.report_interval_minutes,
            minvalue=1,
            maxvalue=1440,
            parent=self.root,
        )
        if value is None:
            return
        self.report_interval_minutes = clamp(int(value), 1, 1440)
        self.next_hourly_report_at = time.monotonic() + self.report_interval_seconds()
        self.say(f"{self.text('interval_set')}：{self.report_interval_minutes} min", 120)
        self.save_settings()
        self.build_menu()

    def interval_prompt(self) -> str:
        if self.language_var.get() == "zh":
            return "请输入自动播报间隔，单位：分钟（1-1440）"
        if self.language_var.get() == "ja":
            return "自動お知らせの間隔を分で入力してください（1-1440）"
        return "Enter the auto report interval in minutes (1-1440)."

    def toggle_alarm(self) -> None:
        if self.alarm_enabled_var.get() and not self.alarm_time:
            self.alarm_enabled_var.set(False)
            self.set_alarm()
            return
        self.save_settings()

    def set_alarm(self) -> None:
        value = simpledialog.askstring(
            self.text("menu_alarm"),
            self.alarm_prompt(),
            initialvalue=self.alarm_input_value(),
            parent=self.root,
        )
        if value is None:
            return

        parsed = self.parse_alarm_input(value)
        if parsed is None:
            self.say(self.text("alarm_invalid"), 120)
            return

        alarm_time, alarm_text = parsed
        if not alarm_time:
            self.alarm_time = ""
            self.alarm_text = ""
            self.alarm_enabled_var.set(False)
            self.say(self.text("alarm_off"), 110)
        else:
            self.alarm_time = alarm_time
            self.alarm_text = alarm_text
            self.alarm_enabled_var.set(True)
            self.last_alarm_key = ""
            self.say(f"{self.text('alarm_set')}：{self.alarm_label_value()}", 130)

        self.save_settings()
        self.build_menu()

    def alarm_prompt(self) -> str:
        if self.language_var.get() == "zh":
            return "请输入闹钟时间，例如 08:30；也可以写 08:30 起床啦。留空表示关闭。"
        if self.language_var.get() == "ja":
            return "アラーム時刻を入力してください。例：08:30 または 08:30 起きる。空欄でオフ。"
        return "Enter an alarm time, e.g. 08:30 or 08:30 Wake up. Leave blank to turn it off."

    def alarm_input_value(self) -> str:
        if not self.alarm_time:
            return ""
        if self.alarm_text.strip():
            return f"{self.alarm_time} {self.alarm_text.strip()}"
        return self.alarm_time

    def alarm_label_value(self) -> str:
        if self.alarm_text.strip():
            return f"{self.alarm_time} {self.alarm_text.strip()}"
        return self.alarm_time

    def parse_alarm_input(self, value: str) -> tuple[str, str] | None:
        stripped = value.strip()
        if not stripped or stripped.lower() in {"off", "disable", "cancel", "关闭", "取消", "オフ"}:
            return "", ""

        match = re.fullmatch(r"(\d{1,2})[:：](\d{2})\s*(.*)", stripped)
        if not match:
            return None

        hour = int(match.group(1))
        minute = int(match.group(2))
        if hour > 23 or minute > 59:
            return None
        return f"{hour:02d}:{minute:02d}", match.group(3).strip()

    def show_about(self) -> None:
        messagebox.showinfo(self.text("title"), self.text("about"))

    def say(self, message: str, frames: int = 120) -> None:
        self.message = message
        self.message_until = self.frame + frames

    def play_sound_effect(self, effect: str) -> None:
        if winsound is None:
            return
        threading.Thread(target=self.sound_effect_worker, args=(effect,), daemon=True).start()

    def sound_effect_worker(self, effect: str) -> None:
        if winsound is None:
            return
        try:
            if effect == "dash":
                path = self.ensure_sound_file("dash_whoosh.wav", "dash")
            elif effect == "return":
                path = self.ensure_sound_file("return_whoosh.wav", "return")
            else:
                return
            winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        except (RuntimeError, OSError):
            pass

    def ensure_sound_file(self, file_name: str, effect: str) -> Path:
        path = SFX_DIR / file_name
        if path.exists():
            return path
        SFX_DIR.mkdir(exist_ok=True)
        if effect == "dash":
            self.write_whoosh(path, 420, 2050, 0.34, 0.9)
        else:
            self.write_whoosh(path, 1050, 360, 0.20, 0.45)
        return path

    def write_whoosh(self, path: Path, start_freq: int, end_freq: int, duration: float, volume: float) -> None:
        sample_rate = 22050
        total_samples = int(sample_rate * duration)
        phase = 0.0
        with wave.open(str(path), "wb") as sound_file:
            sound_file.setnchannels(1)
            sound_file.setsampwidth(2)
            sound_file.setframerate(sample_rate)
            for index in range(total_samples):
                t = index / sample_rate
                progress = t / duration
                freq = start_freq + (end_freq - start_freq) * (progress ** 0.72)
                phase += math.tau * freq / sample_rate
                envelope = math.sin(math.pi * progress)
                flutter = 0.74 + 0.26 * math.sin(math.tau * 38 * t)
                hiss = math.sin(math.tau * (freq * 1.9) * t) * 0.18
                sample = math.sin(phase) * 0.82 + hiss
                value = int(15500 * volume * envelope * flutter * sample)
                sound_file.writeframesraw(struct.pack("<h", clamp(value, -32767, 32767)))

    def speak_async(self, message: str, extra_delay_ms: int = 0) -> None:
        speech = message.strip()
        if not speech:
            return
        delay_ms = max(0, extra_delay_ms)
        if self.broadcast_active and self.broadcast_return_frame is None:
            arrival_frame = self.broadcast_start_frame + BROADCAST_RUN_FRAMES
            delay_ms += max(0, arrival_frame - self.frame) * TICK_MS
        self.root.after(delay_ms, lambda text=speech: self.start_speech(text))

    def start_speech(self, speech: str) -> None:
        threading.Thread(target=self.speech_worker, args=(speech,), daemon=True).start()

    def speech_worker(self, message: str) -> None:
        language = self.language_var.get()
        culture = {"zh": "zh-CN", "en": "en-US", "ja": "ja-JP"}.get(language, "zh-CN")
        escaped = message.replace("'", "''")
        script = f"""
Add-Type -AssemblyName System.Speech
$speaker = New-Object System.Speech.Synthesis.SpeechSynthesizer
$speaker.Rate = 1
$speaker.Volume = 90
$voices = $speaker.GetInstalledVoices([System.Globalization.CultureInfo]::GetCultureInfo('{culture}'))
if ($voices.Count -gt 0) {{
    $speaker.SelectVoice($voices[0].VoiceInfo.Name)
}}
$speaker.Speak('{escaped}')
"""
        encoded = base64.b64encode(script.encode("utf-16le")).decode("ascii")
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            subprocess.run(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-WindowStyle",
                    "Hidden",
                    "-EncodedCommand",
                    encoded,
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=20,
                creationflags=creationflags,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            pass

    def report_time(self) -> None:
        self.begin_broadcast(115)
        self.mode = "time_report"
        self.mode_until = self.frame + 115
        self.say(self.time_message(), 115)
        self.speak_async(self.time_speech_message())

    def finish_time_report(self, weather: dict[str, Any] | None) -> None:
        self.extend_broadcast(145)
        if weather:
            self.weather_kind = weather["kind"]
            self.mode = f"weather_{self.weather_kind}"
            self.mode_until = self.frame + 145
            message = f"{self.time_message()}，{weather['summary']}"
            self.say(self.time_weather_bubble_message(weather), 145)
            self.speak_async(self.time_message())
            self.speak_async(weather["summary"], extra_delay_ms=1500)
        else:
            message = f"{self.time_message()}，{self.text('weather_unavailable')}"
            self.say(message, 135)
            self.speak_async(self.time_message())
            self.speak_async(self.text("weather_unavailable"), extra_delay_ms=1400)

    def show_weather(self) -> None:
        self.begin_broadcast(110)
        self.mode = "weather_cloud"
        self.mode_until = self.frame + 100
        self.say(self.text("checking_weather"), 90)
        self.fetch_weather(lambda weather: self.finish_weather_report(weather))

    def finish_weather_report(self, weather: dict[str, Any] | None) -> None:
        self.extend_broadcast(140)
        if weather:
            self.weather_kind = weather["kind"]
            self.mode = f"weather_{self.weather_kind}"
            self.mode_until = self.frame + 140
            self.say(self.weather_bubble_message(weather), 140)
            self.speak_async(weather["summary"])
        else:
            self.mode = "weather_cloud"
            self.mode_until = self.frame + 110
            self.say(self.text("weather_unavailable"), 120)
            self.speak_async(self.text("weather_unavailable"))

    def set_weather_location(self) -> None:
        window = tk.Toplevel(self.root)
        window.title(self.text("weather_select_title"))
        window.resizable(False, False)
        window.attributes("-topmost", self.topmost_var.get())
        window.transient(self.root)

        frame = ttk.Frame(window, padding=14)
        frame.grid(row=0, column=0, sticky="nsew")

        province_var = tk.StringVar(value=self.weather_province)
        city_var = tk.StringVar(value=self.weather_city)
        district_var = tk.StringVar(value=self.weather_district)
        area_state: dict[str, Any] = {
            "province_code": self.weather_province_code,
            "city_code": self.weather_city_code,
            "district_code": self.weather_district_code,
            "city_options": {},
            "district_options": {},
        }

        province_values = tuple(PROVINCE_AD_CODES.keys())
        city_values = (self.weather_city,) if self.weather_city else ()
        district_values = (self.weather_district,) if self.weather_district else ()

        ttk.Label(frame, text=self.text("weather_province")).grid(row=0, column=0, sticky="w", pady=(0, 4))
        province_box = ttk.Combobox(frame, textvariable=province_var, values=province_values, width=24)
        province_box.grid(row=1, column=0, sticky="ew", pady=(0, 10))

        ttk.Label(frame, text=self.text("weather_city")).grid(row=2, column=0, sticky="w", pady=(0, 4))
        city_box = ttk.Combobox(frame, textvariable=city_var, values=city_values, width=24)
        city_box.grid(row=3, column=0, sticky="ew", pady=(0, 10))

        ttk.Label(frame, text=self.text("weather_district")).grid(row=4, column=0, sticky="w", pady=(0, 4))
        district_box = ttk.Combobox(frame, textvariable=district_var, values=district_values, width=24)
        district_box.grid(row=5, column=0, sticky="ew", pady=(0, 12))

        button_frame = ttk.Frame(frame)
        button_frame.grid(row=6, column=0, sticky="e")

        def option_map(items: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
            return {str(item["name"]): item for item in items if item.get("name")}

        def area_coordinates(item: dict[str, Any] | None) -> tuple[float, float] | None:
            if not item:
                return None
            latitude = item.get("latitude")
            longitude = item.get("longitude")
            if latitude is None or longitude is None:
                return None
            return float(latitude), float(longitude)

        def load_children(adcode: str, on_done: Callable[[list[dict[str, Any]]], None], on_failed: Callable[[], None]) -> None:
            if not adcode:
                on_failed()
                return
            if adcode in self.admin_area_cache:
                on_done(self.admin_area_cache[adcode])
                return

            def worker() -> None:
                try:
                    items = self.fetch_admin_children(adcode)
                    self.admin_area_cache[adcode] = items
                    self.root.after(1, lambda: on_done(items))
                except Exception:
                    self.root.after(1, on_failed)

            threading.Thread(target=worker, daemon=True).start()

        def load_cities(province_name: str, keep_value: bool = False) -> None:
            province_code = PROVINCE_AD_CODES.get(province_name, "")
            area_state["province_code"] = province_code
            area_state["city_code"] = ""
            area_state["district_code"] = ""
            area_state["city_options"] = {}
            area_state["district_options"] = {}
            city_box["values"] = (self.text("weather_loading"),)
            district_box["values"] = ()
            if not keep_value:
                city_var.set("")
                district_var.set("")

            def done(items: list[dict[str, Any]]) -> None:
                area_state["city_options"] = option_map(items)
                values = tuple(area_state["city_options"].keys())
                city_box["values"] = values
                if keep_value and city_var.get() in area_state["city_options"]:
                    area_state["city_code"] = str(area_state["city_options"][city_var.get()].get("code", ""))
                    load_districts(city_var.get(), keep_value=True)
                elif values:
                    city_var.set(values[0])
                    area_state["city_code"] = str(area_state["city_options"][values[0]].get("code", ""))
                    load_districts(values[0])

            def failed() -> None:
                city_box["values"] = (self.text("weather_load_failed"),)

            load_children(province_code, done, failed)

        def load_districts(city_name: str, keep_value: bool = False) -> None:
            city_item = area_state["city_options"].get(city_name)
            city_code = str(city_item.get("code", "")) if city_item else area_state.get("city_code", "")
            area_state["city_code"] = city_code
            area_state["district_code"] = ""
            area_state["district_options"] = {}
            district_box["values"] = (self.text("weather_loading"),)
            if not keep_value:
                district_var.set("")

            def done(items: list[dict[str, Any]]) -> None:
                area_state["district_options"] = option_map(items)
                values = tuple(area_state["district_options"].keys())
                district_box["values"] = values
                if keep_value and district_var.get() in area_state["district_options"]:
                    area_state["district_code"] = str(area_state["district_options"][district_var.get()].get("code", ""))
                elif values:
                    district_var.set(values[0])
                    area_state["district_code"] = str(area_state["district_options"][values[0]].get("code", ""))

            def failed() -> None:
                district_box["values"] = (self.text("weather_load_failed"),)

            load_children(city_code, done, failed)

        def update_city_values(_event: tk.Event | None = None) -> None:
            load_cities(province_var.get())

        def update_district_values(_event: tk.Event | None = None) -> None:
            load_districts(city_var.get())

        def save_choice() -> None:
            province = province_var.get().strip()
            city = city_var.get().strip()
            district = district_var.get().strip()
            if not any((province, city, district)):
                self.say(self.text("alarm_invalid"), 100)
                return
            window.destroy()
            city_item = area_state["city_options"].get(city)
            district_item = area_state["district_options"].get(district)
            coordinates = area_coordinates(district_item) or area_coordinates(city_item)
            self.apply_weather_location_choice(
                province,
                city,
                district,
                str(area_state.get("province_code", "")),
                str(city_item.get("code", area_state.get("city_code", ""))) if city_item else str(area_state.get("city_code", "")),
                str(district_item.get("code", area_state.get("district_code", ""))) if district_item else str(area_state.get("district_code", "")),
                coordinates,
            )

        province_box.bind("<<ComboboxSelected>>", update_city_values)
        city_box.bind("<<ComboboxSelected>>", update_district_values)

        ttk.Button(button_frame, text=self.text("weather_cancel"), command=window.destroy).grid(row=0, column=0, padx=(0, 8))
        ttk.Button(button_frame, text=self.text("weather_save"), command=save_choice).grid(row=0, column=1)

        x = self.root.winfo_x() + 24
        y = self.root.winfo_y() + 24
        window.geometry(f"+{x}+{y}")
        window.grab_set()
        if province_var.get() in PROVINCE_AD_CODES:
            load_cities(province_var.get(), keep_value=True)

    def apply_weather_location_choice(
        self,
        province: str,
        city: str,
        district: str,
        province_code: str = "",
        city_code: str = "",
        district_code: str = "",
        coordinates: tuple[float, float] | None = None,
    ) -> None:
        self.weather_province = province
        self.weather_city = city
        self.weather_district = district
        self.weather_province_code = province_code
        self.weather_city_code = city_code
        self.weather_district_code = district_code
        self.weather_location = self.weather_display_name(province, city, district)
        if coordinates:
            self.weather_latitude, self.weather_longitude = coordinates
        else:
            self.weather_latitude = None
            self.weather_longitude = None
        self.weather_cache = None
        self.say(self.text("weather_resolved") if coordinates else self.text("weather_resolving"), 100)
        self.save_settings()

        if coordinates:
            return

        threading.Thread(
            target=self.resolve_weather_location_worker,
            args=(province, city, district, self.language_var.get()),
            daemon=True,
        ).start()

    def resolve_weather_location_worker(self, province: str, city: str, district: str, language: str) -> None:
        coordinates = self.resolve_weather_coordinates(province, city, district, language)
        self.root.after(1, lambda: self.finish_weather_location_resolve(coordinates))

    def finish_weather_location_resolve(self, coordinates: tuple[float, float] | None) -> None:
        if coordinates:
            self.weather_latitude, self.weather_longitude = coordinates
            self.say(f"{self.text('weather_resolved')}：{self.weather_location}", 120)
        else:
            self.say(self.text("weather_resolve_failed"), 140)
        self.weather_cache = None
        self.save_settings()

    def weather_display_name(self, province: str | None = None, city: str | None = None, district: str | None = None) -> str:
        parts = [part.strip() for part in (province, city, district) if part and part.strip()]
        deduped: list[str] = []
        for part in parts:
            if part not in deduped:
                deduped.append(part)
        return " ".join(deduped) or self.weather_location

    def weather_query_name(self, province: str, city: str, district: str) -> str:
        parts = [part for part in (district.strip(), city.strip(), province.strip(), "中国") if part]
        return " ".join(dict.fromkeys(parts))

    def resolve_weather_coordinates(self, province: str, city: str, district: str, language: str) -> tuple[float, float] | None:
        built_in = self.built_in_weather_coordinates(province, city, district)
        if built_in:
            return built_in

        queries = [
            self.weather_query_name(province, city, district),
            self.weather_query_name(province, city, ""),
            self.weather_query_name("", city, district),
            self.weather_display_name(province, city, district),
        ]
        seen: set[str] = set()
        for query in queries:
            if not query or query in seen:
                continue
            seen.add(query)
            try:
                coordinates = self.geocode_weather_query(query, language, province, city, district)
            except Exception:
                coordinates = None
            if coordinates:
                return coordinates
        return None

    def built_in_weather_coordinates(self, province: str, city: str, district: str) -> tuple[float, float] | None:
        keys = [
            f"{province}|{city}|{district}",
            f"{province}|{city}",
            city,
            self.weather_display_name(province, city, district),
        ]
        for key in keys:
            if key in WEATHER_COORDINATES:
                return WEATHER_COORDINATES[key]
        return None

    def geocode_weather_query(self, query: str, language: str, province: str, city: str, district: str) -> tuple[float, float] | None:
        wttr_language = self.weather_query_language(language)
        request = Request(
            f"https://geocoding-api.open-meteo.com/v1/search?name={quote(query)}&count=10&language={wttr_language}&format=json&countryCode=CN",
            headers={"User-Agent": "DesktopPet/1.0", "Accept-Language": self.accept_language_header(language)},
        )
        with urlopen(request, timeout=8) as response:
            payload = json.loads(response.read().decode("utf-8"))
        results = payload.get("results")
        if not isinstance(results, list):
            return None

        best_score = -1
        best_coordinates: tuple[float, float] | None = None
        targets = tuple(part for part in (province, city, district) if part)
        for result in results:
            if not isinstance(result, dict):
                continue
            latitude = result.get("latitude")
            longitude = result.get("longitude")
            if latitude is None or longitude is None:
                continue
            score = 0
            if result.get("country_code") == "CN":
                score += 4
            searchable = " ".join(str(result.get(key, "")) for key in ("name", "admin1", "admin2", "admin3", "admin4"))
            for target in targets:
                if target and target in searchable:
                    score += 2
            if score > best_score:
                best_score = score
                best_coordinates = (float(latitude), float(longitude))
        return best_coordinates

    def fetch_admin_children(self, adcode: str) -> list[dict[str, Any]]:
        request = Request(
            f"https://geo.datav.aliyun.com/areas_v3/bound/{quote(adcode)}_full.json",
            headers={"User-Agent": "DesktopPet/1.0"},
        )
        with urlopen(request, timeout=8) as response:
            payload = json.loads(response.read().decode("utf-8"))
        features = payload.get("features")
        if not isinstance(features, list):
            return []

        areas: list[dict[str, Any]] = []
        for feature in features:
            if not isinstance(feature, dict):
                continue
            properties = feature.get("properties")
            if not isinstance(properties, dict):
                continue
            name = properties.get("name")
            code = properties.get("adcode")
            if not name or code is None:
                continue
            latitude = None
            longitude = None
            center = properties.get("center") or properties.get("centroid")
            if isinstance(center, list) and len(center) >= 2:
                try:
                    longitude = float(center[0])
                    latitude = float(center[1])
                except (TypeError, ValueError):
                    latitude = None
                    longitude = None
            areas.append(
                {
                    "name": str(name),
                    "code": str(code),
                    "latitude": latitude,
                    "longitude": longitude,
                }
            )
        return areas

    def time_message(self) -> str:
        now = datetime.now()
        if self.language_var.get() == "zh":
            return f"现在 {now.hour:02d}:{now.minute:02d}"
        if self.language_var.get() == "ja":
            return f"今は {now.hour:02d}:{now.minute:02d}"
        return f"It's {now.hour:02d}:{now.minute:02d}"

    def time_speech_message(self) -> str:
        now = datetime.now()
        if self.language_var.get() == "zh":
            return self.format_chinese_time(now.hour, now.minute)
        return self.time_message()

    def format_chinese_time(self, hour: int, minute: int) -> str:
        if hour < 6:
            period = "凌晨"
        elif hour < 12:
            period = "上午"
        elif hour == 12:
            period = "中午"
        elif hour < 18:
            period = "下午"
        else:
            period = "晚上"

        display_hour = hour % 12 or 12
        hour_text = self.chinese_number(display_hour)
        if minute == 0:
            minute_text = "整"
        elif minute < 10:
            minute_text = f"零{self.chinese_number(minute)}分"
        else:
            minute_text = f"{self.chinese_number(minute)}分"
        return f"现在{period}{hour_text}点{minute_text}。"

    def chinese_number(self, value: int) -> str:
        digits = "零一二三四五六七八九"
        if value < 10:
            return digits[value]
        if value == 10:
            return "十"
        if value < 20:
            return f"十{digits[value % 10]}"
        tens = value // 10
        ones = value % 10
        if ones == 0:
            return f"{digits[tens]}十"
        return f"{digits[tens]}十{digits[ones]}"

    def fetch_weather(self, callback: Callable[[dict[str, Any] | None], None]) -> None:
        language = self.language_var.get()
        location_name = self.weather_display_name(self.weather_province, self.weather_city, self.weather_district)
        location_key = f"{location_name}|{self.weather_latitude}|{self.weather_longitude}"
        cache_matches = (
            self.weather_cache
            and self.weather_cache.get("language") == language
            and self.weather_cache.get("location_key") == location_key
            and time.monotonic() - float(self.weather_cache["fetched_at"]) < 1800
        )
        if cache_matches:
            self.root.after(1, lambda: callback(self.weather_cache))
            return
        if self.weather_busy:
            self.root.after(1, lambda: callback(None))
            return

        self.weather_busy = True
        province = self.weather_province
        city = self.weather_city
        district = self.weather_district
        latitude = self.weather_latitude
        longitude = self.weather_longitude

        def worker() -> None:
            weather: dict[str, Any] | None = None
            try:
                lat = latitude
                lon = longitude
                if lat is None or lon is None:
                    coordinates = self.resolve_weather_coordinates(province, city, district, language)
                    if coordinates is None:
                        weather = self.fetch_text_weather(location_name, language, location_key)
                        return
                    lat, lon = coordinates
                    self.root.after(1, lambda la=lat, lo=lon: self.save_weather_coordinates(la, lo))

                request = Request(
                    (
                        "https://api.open-meteo.com/v1/forecast"
                        f"?latitude={lat:.4f}&longitude={lon:.4f}"
                        "&current=temperature_2m,weather_code"
                        "&timezone=auto"
                    ),
                    headers={"User-Agent": "DesktopPet/1.0"},
                )
                with urlopen(request, timeout=8) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                current = payload["current"]
                code = int(current["weather_code"])
                temp = self.format_temperature(current["temperature_2m"])
                condition = self.weather_code_text(code, language)
                weather = {
                    "summary": self.format_weather_summary(location_name, condition, temp, language),
                    "condition": condition,
                    "temperature": temp,
                    "kind": self.weather_kind_from_code(code),
                    "fetched_at": time.monotonic(),
                    "language": language,
                    "location": location_name,
                    "location_key": location_key,
                }
                self.weather_cache = weather
            except Exception:
                weather = None
            finally:
                self.root.after(1, lambda: self.finish_weather_fetch(callback, weather))

        threading.Thread(target=worker, daemon=True).start()

    def fetch_text_weather(self, location_name: str, language: str, location_key: str) -> dict[str, Any]:
        wttr_language = self.weather_query_language(language)
        request = Request(
            f"https://wttr.in/{quote(location_name)}?format=j1&lang={wttr_language}",
            headers={
                "User-Agent": "DesktopPet/1.0",
                "Accept-Language": self.accept_language_header(language),
            },
        )
        with urlopen(request, timeout=8) as response:
            payload = json.loads(response.read().decode("utf-8"))
        current = payload["current_condition"][0]
        condition = self.localized_weather_condition(current, wttr_language)
        condition = self.localize_condition_text(condition, language)
        temp = self.format_temperature(current["temp_C"])
        weather = {
            "summary": self.format_weather_summary(location_name, condition, temp, language),
            "condition": condition,
            "temperature": temp,
            "kind": self.weather_kind_from_text(condition),
            "fetched_at": time.monotonic(),
            "language": language,
            "location": location_name,
            "location_key": location_key,
        }
        self.weather_cache = weather
        return weather

    def finish_weather_fetch(self, callback: Callable[[dict[str, Any] | None], None], weather: dict[str, Any] | None) -> None:
        self.weather_busy = False
        callback(weather)

    def save_weather_coordinates(self, latitude: float, longitude: float) -> None:
        self.weather_latitude = latitude
        self.weather_longitude = longitude
        self.save_settings()

    def format_temperature(self, value: object) -> str:
        try:
            temperature = float(value)
        except (TypeError, ValueError):
            return str(value)
        if temperature.is_integer():
            return str(int(temperature))
        return f"{temperature:.1f}"

    def weather_code_text(self, code: int, language: str) -> str:
        zh = {
            0: "晴",
            1: "晴间多云",
            2: "多云",
            3: "阴",
            45: "有雾",
            48: "有雾",
            51: "小毛毛雨",
            53: "毛毛雨",
            55: "较强毛毛雨",
            56: "冻毛毛雨",
            57: "较强冻毛毛雨",
            61: "小雨",
            63: "中雨",
            65: "大雨",
            66: "冻雨",
            67: "较强冻雨",
            71: "小雪",
            73: "中雪",
            75: "大雪",
            77: "米雪",
            80: "阵雨",
            81: "较强阵雨",
            82: "强阵雨",
            85: "阵雪",
            86: "强阵雪",
            95: "雷雨",
            96: "雷雨伴冰雹",
            99: "强雷雨伴冰雹",
        }
        en = {
            0: "clear",
            1: "mainly clear",
            2: "partly cloudy",
            3: "overcast",
            45: "foggy",
            48: "rime fog",
            51: "light drizzle",
            53: "drizzle",
            55: "heavy drizzle",
            56: "freezing drizzle",
            57: "heavy freezing drizzle",
            61: "light rain",
            63: "rain",
            65: "heavy rain",
            66: "freezing rain",
            67: "heavy freezing rain",
            71: "light snow",
            73: "snow",
            75: "heavy snow",
            77: "snow grains",
            80: "rain showers",
            81: "heavy rain showers",
            82: "violent rain showers",
            85: "snow showers",
            86: "heavy snow showers",
            95: "thunderstorm",
            96: "thunderstorm with hail",
            99: "heavy thunderstorm with hail",
        }
        ja = {
            0: "晴れ",
            1: "晴れ時々くもり",
            2: "くもりがち",
            3: "くもり",
            45: "霧",
            48: "霧氷",
            51: "弱い霧雨",
            53: "霧雨",
            55: "強い霧雨",
            56: "凍る霧雨",
            57: "強い凍る霧雨",
            61: "小雨",
            63: "雨",
            65: "強い雨",
            66: "凍雨",
            67: "強い凍雨",
            71: "小雪",
            73: "雪",
            75: "大雪",
            77: "細雪",
            80: "にわか雨",
            81: "強いにわか雨",
            82: "激しいにわか雨",
            85: "にわか雪",
            86: "強いにわか雪",
            95: "雷雨",
            96: "ひょうを伴う雷雨",
            99: "強いひょうを伴う雷雨",
        }
        table = {"zh": zh, "en": en, "ja": ja}.get(language, zh)
        fallback = {"zh": "多云", "en": "cloudy", "ja": "くもり"}.get(language, "多云")
        return table.get(code, fallback)

    def weather_kind_from_code(self, code: int) -> str:
        if code in {95, 96, 99}:
            return "storm"
        if code in {71, 73, 75, 77, 85, 86}:
            return "snow"
        if code in {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82}:
            return "rain"
        if code in {0, 1}:
            return "sun"
        return "cloud"

    def weather_query_language(self, language: str) -> str:
        return {"zh": "zh", "en": "en", "ja": "ja"}.get(language, "zh")

    def accept_language_header(self, language: str) -> str:
        return {"zh": "zh-CN,zh;q=0.9", "en": "en-US,en;q=0.9", "ja": "ja-JP,ja;q=0.9"}.get(language, "zh-CN,zh;q=0.9")

    def localized_weather_condition(self, current: dict[str, Any], wttr_language: str) -> str:
        language_key = f"lang_{wttr_language}"
        localized = current.get(language_key)
        if isinstance(localized, list) and localized and isinstance(localized[0], dict):
            value = localized[0].get("value")
            if isinstance(value, str) and value.strip():
                return value.strip()
        description = current.get("weatherDesc")
        if isinstance(description, list) and description and isinstance(description[0], dict):
            value = description[0].get("value")
            if isinstance(value, str) and value.strip():
                return value.strip()
        return ""

    def localize_condition_text(self, condition: str, language: str) -> str:
        text = condition.strip()
        if language == "en" or not text:
            return text

        lowered = text.lower()
        if language == "zh":
            if any(word in lowered for word in ("thunder", "storm")):
                return "雷雨"
            if any(word in lowered for word in ("snow", "sleet", "ice", "blizzard")):
                return "下雪"
            if any(word in lowered for word in ("rain", "drizzle", "shower")):
                return "下雨"
            if any(word in lowered for word in ("clear", "sunny", "sun")):
                return "晴"
            if any(word in lowered for word in ("partly", "cloud", "overcast")):
                return "多云"
            if any(word in lowered for word in ("mist", "fog", "haze")):
                return "有雾"
            return text

        if any(word in lowered for word in ("thunder", "storm")):
            return "雷雨"
        if any(word in lowered for word in ("snow", "sleet", "ice", "blizzard")):
            return "雪"
        if any(word in lowered for word in ("rain", "drizzle", "shower")):
            return "雨"
        if any(word in lowered for word in ("clear", "sunny", "sun")):
            return "晴れ"
        if any(word in lowered for word in ("partly", "cloud", "overcast")):
            return "くもり"
        if any(word in lowered for word in ("mist", "fog", "haze")):
            return "霧"
        return text

    def format_weather_summary(self, location: str, condition: str, temp: str, language: str) -> str:
        if language == "zh":
            return f"{location}现在{condition}，{temp}°C"
        if language == "ja":
            return f"{location}は{condition}、{temp}°C"
        return f"{location}: {condition}, {temp}°C"

    def weather_line(self, weather: dict[str, Any]) -> str:
        condition = str(weather.get("condition") or "")
        temperature = str(weather.get("temperature") or "")
        if self.language_var.get() == "en":
            return f"{condition}, {temperature}°C".strip(", ")
        if self.language_var.get() == "ja":
            return f"{condition}、{temperature}°C"
        return f"现在{condition}，{temperature}°C"

    def weather_bubble_message(self, weather: dict[str, Any]) -> str:
        location = str(weather.get("location") or self.weather_display_name(self.weather_province, self.weather_city, self.weather_district))
        return f"{location}\n{self.weather_line(weather)}"

    def time_weather_bubble_message(self, weather: dict[str, Any]) -> str:
        location = str(weather.get("location") or self.weather_display_name(self.weather_province, self.weather_city, self.weather_district))
        return f"{location}\n{self.time_message()}\n{self.weather_line(weather)}"

    def weather_kind_from_text(self, condition: str) -> str:
        text = condition.lower()
        if any(word in text for word in ("thunder", "storm", "雷")):
            return "storm"
        if any(word in text for word in ("snow", "sleet", "ice", "blizzard", "雪")):
            return "snow"
        if any(word in text for word in ("rain", "drizzle", "shower", "雨")):
            return "rain"
        if any(word in text for word in ("sun", "clear", "晴")):
            return "sun"
        if any(word in text for word in ("cloud", "overcast", "mist", "fog", "haze", "云", "雲", "阴", "曇", "霧", "雾")):
            return "cloud"
        return "cloud"

    def check_hourly_report(self) -> None:
        if not self.hourly_report_var.get():
            return
        now = time.monotonic()
        if now >= self.next_hourly_report_at:
            self.next_hourly_report_at = now + self.report_interval_seconds()
            if not self.broadcast_active:
                self.report_time()

    def check_alarm(self) -> None:
        if not self.alarm_enabled_var.get() or not self.alarm_time or self.broadcast_active:
            return

        now = datetime.now()
        if now.strftime("%H:%M") != self.alarm_time:
            return

        alarm_key = now.strftime("%Y%m%d%H%M")
        if alarm_key == self.last_alarm_key:
            return

        self.last_alarm_key = alarm_key
        self.trigger_alarm()

    def trigger_alarm(self) -> None:
        message = self.alarm_message()
        self.begin_broadcast(150)
        self.mode = "time_report"
        self.mode_until = self.frame + 140
        self.say(message, 140)
        self.speak_async(message)

    def alarm_message(self) -> str:
        alarm_text = self.alarm_text.strip() or self.text("alarm_time_up")
        if self.language_var.get() == "en":
            return f"{self.time_message()}. {alarm_text}"
        if self.language_var.get() == "ja":
            return f"{self.time_message()}、{alarm_text}"
        return f"{self.time_message()}，{alarm_text}"

    def begin_broadcast(self, frames: int) -> None:
        if self.broadcast_active:
            self.extend_broadcast(frames)
            return

        self.broadcast_active = True
        self.broadcast_start_frame = self.frame
        self.broadcast_end_frame = self.frame + frames
        self.broadcast_return_frame = None
        self.broadcast_origin = (
            self.root.winfo_x(),
            self.root.winfo_y(),
            self.width,
            self.height,
        )

        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        stage_x = self.broadcast_origin[0] + int(PET_PIVOT_X * self.pet_size) - (BROADCAST_WIDTH // 2 - 28)
        stage_y = self.broadcast_origin[1] + int(PET_PIVOT_Y * self.pet_size) - (BROADCAST_HEIGHT // 2 + 22)
        self.broadcast_stage_origin = (stage_x, stage_y, BROADCAST_WIDTH, BROADCAST_HEIGHT)
        target_x = (screen_w - BROADCAST_WIDTH) // 2
        target_y = (screen_h - BROADCAST_HEIGHT) // 2
        self.broadcast_target = (target_x, target_y, BROADCAST_WIDTH, BROADCAST_HEIGHT)
        self.apply_broadcast_geometry(self.broadcast_stage_origin, self.broadcast_stage_origin, 1.0)
        self.play_sound_effect("dash")

    def extend_broadcast(self, frames: int) -> None:
        if not self.broadcast_active:
            self.begin_broadcast(frames)
            return
        self.broadcast_end_frame = max(self.broadcast_end_frame, self.frame + frames)
        self.broadcast_return_frame = None

    def update_broadcast_window(self) -> None:
        if not self.broadcast_active:
            return

        if self.frame < self.broadcast_end_frame:
            progress = clamp(
                int((self.frame - self.broadcast_start_frame) / BROADCAST_RUN_FRAMES * 1000),
                0,
                1000,
            ) / 1000
            eased = 1 - (1 - progress) ** 3
            self.apply_broadcast_geometry(self.broadcast_stage_origin, self.broadcast_target, eased)
            return

        if self.broadcast_return_frame is None:
            self.broadcast_return_frame = self.frame
            self.play_sound_effect("return")

        progress = clamp(
            int((self.frame - self.broadcast_return_frame) / BROADCAST_RETURN_FRAMES * 1000),
            0,
            1000,
        ) / 1000
        eased = progress * progress * (3 - 2 * progress)
        return_target = (
            self.broadcast_origin[0],
            self.broadcast_origin[1],
            BROADCAST_WIDTH,
            BROADCAST_HEIGHT,
        )
        self.apply_broadcast_geometry(self.broadcast_target, return_target, eased)
        if progress >= 1:
            self.broadcast_active = False
            self.width = self.broadcast_origin[2]
            self.height = self.broadcast_origin[3]
            self.canvas.config(width=self.width, height=self.height)
            self.root.geometry(f"{self.width}x{self.height}+{self.broadcast_origin[0]}+{self.broadcast_origin[1]}")
            self.update_taskbar_topmost_state()

    def apply_broadcast_geometry(self, start: tuple[int, int, int, int], end: tuple[int, int, int, int], progress: float) -> None:
        x = int(start[0] + (end[0] - start[0]) * progress)
        y = int(start[1] + (end[1] - start[1]) * progress)
        width = int(start[2] + (end[2] - start[2]) * progress)
        height = int(start[3] + (end[3] - start[3]) * progress)
        if width != self.width or height != self.height:
            self.width = width
            self.height = height
            self.canvas.config(width=width, height=height)
            self.root.geometry(f"{width}x{height}+{x}+{y}")
        else:
            self.root.geometry(f"+{x}+{y}")

    def broadcast_scale(self) -> float:
        if not self.broadcast_active:
            return 1.0
        if self.broadcast_return_frame is not None:
            progress = clamp(
                int((self.frame - self.broadcast_return_frame) / BROADCAST_RETURN_FRAMES * 1000),
                0,
                1000,
            ) / 1000
            return 1.36 - 0.36 * progress
        progress = clamp(
            int((self.frame - self.broadcast_start_frame) / BROADCAST_RUN_FRAMES * 1000),
            0,
            1000,
        ) / 1000
        return 1.0 + 0.36 * progress

    def broadcast_is_running(self) -> bool:
        return self.broadcast_active and self.broadcast_return_frame is None and self.frame < self.broadcast_start_frame + BROADCAST_RUN_FRAMES

    def cheer(self) -> None:
        self.mode = "cheer"
        self.mode_until = self.frame + 90
        self.say(self.text("cheer"))

    def walk(self) -> None:
        self.mode = "walk"
        self.mode_until = self.frame + random.randint(180, 320)
        self.direction = random.choice([-1, 1])
        self.say(self.text("walk"))

    def nap(self) -> None:
        self.mode = "nap"
        self.mode_until = self.frame + 220
        self.message_until = 0

    def update(self) -> None:
        self.frame += 1
        if not self.drag.active:
            self.check_alarm()
            self.check_hourly_report()
            self.maybe_change_mode()
            self.move_if_needed()
            self.update_broadcast_window()
            self.keep_window_visible()
            self.update_resize_handle_from_pointer()
        self.draw()
        self.root.after(TICK_MS, self.update)

    def maybe_change_mode(self) -> None:
        timed_modes = {
            "cheer",
            "walk",
            "nap",
            "time_report",
            "weather_sun",
            "weather_cloud",
            "weather_rain",
            "weather_snow",
            "weather_storm",
        }
        if self.mode in timed_modes and self.frame < self.mode_until:
            return

        if self.hover_active:
            self.mode = "hover"
            return

        if self.mode != "idle":
            self.mode = "idle"

        if random.random() < 0.006:
            random.choice([self.walk, self.cheer, self.nap])()

    def move_if_needed(self) -> None:
        if self.mode != "walk":
            return

        x = self.root.winfo_x() + int(self.direction * self.velocity)
        y = self.root.winfo_y()
        max_x = self.root.winfo_screenwidth() - self.width

        if x <= 0 or x >= max_x:
            self.direction *= -1
            x = clamp(x, 0, max_x)

        self.root.geometry(f"+{x}+{y}")

    def draw(self) -> None:
        self.canvas.delete("all")
        before_scene = set(self.canvas.find_all())
        body_y = 104 + int(math.sin(self.frame / 9) * 2)
        if self.mode == "cheer":
            body_y -= int(abs(math.sin(self.frame / 5)) * 12)
        if self.mode == "hover":
            body_y -= int(abs(math.sin(self.frame / 8)) * 3)
        if self.mode == "nap":
            body_y += 12

        self.draw_shadow(body_y)
        before_pet = set(self.canvas.find_all())
        drawers: dict[str, Callable[[int], None]] = {
            "codex": self.draw_codex_pet,
            "assistant": self.draw_assistant_pet,
            "avatar": self.draw_avatar_pet,
            "mage": self.draw_mage_pet,
            "mochi": self.draw_mochi_pet,
            "capsule": self.draw_capsule_pet,
            "orb": self.draw_orb_pet,
        }
        drawers.get(self.model_var.get(), self.draw_codex_pet)(body_y)
        self.scale_pet_items(before_pet)
        self.draw_context_action(body_y)
        self.transform_broadcast_scene(before_scene)
        if self.frame < self.message_until:
            self.draw_bubble()
        self.scale_scene_for_pet_size(before_scene)
        self.draw_resize_handle()

    def draw_shadow(self, body_y: int) -> None:
        if self.broadcast_active:
            self.canvas.create_oval(78, body_y + 58, 162, body_y + 74, fill="#c6cfdd", outline="")
        else:
            self.canvas.create_oval(78, body_y + 58, 162, body_y + 74, fill="#6f7686", outline="", stipple="gray50")

    def scale_pet_items(self, before_pet: set[int]) -> None:
        if PET_SCALE == 1:
            return
        for item_id in set(self.canvas.find_all()) - before_pet:
            self.canvas.scale(item_id, PET_PIVOT_X, PET_PIVOT_Y, PET_SCALE, PET_SCALE)

    def transform_broadcast_scene(self, before_scene: set[int]) -> None:
        if not self.broadcast_active:
            return

        scale = self.broadcast_scale()
        center_x = self.width // 2 - 28
        center_y = self.height // 2 + 22
        target_x = center_x
        target_y = center_y
        if self.broadcast_return_frame is not None:
            progress = clamp(
                int((self.frame - self.broadcast_return_frame) / BROADCAST_RETURN_FRAMES * 1000),
                0,
                1000,
            ) / 1000
            eased = progress * progress * (3 - 2 * progress)
            normal_x = int(PET_PIVOT_X * self.pet_size)
            normal_y = int(PET_PIVOT_Y * self.pet_size)
            target_x = int(center_x + (normal_x - center_x) * eased)
            target_y = int(center_y + (normal_y - center_y) * eased)
        dx = target_x - PET_PIVOT_X
        dy = target_y - PET_PIVOT_Y
        for item_id in set(self.canvas.find_all()) - before_scene:
            self.canvas.scale(item_id, PET_PIVOT_X, PET_PIVOT_Y, scale, scale)
            self.canvas.move(item_id, dx, dy)

    def scale_scene_for_pet_size(self, before_scene: set[int]) -> None:
        if self.broadcast_active or abs(self.pet_size - 1.0) < 0.005:
            return
        for item_id in set(self.canvas.find_all()) - before_scene:
            self.canvas.scale(item_id, 0, 0, self.pet_size, self.pet_size)

    def draw_resize_handle(self) -> None:
        if self.broadcast_active or not self.resize_handle_visible:
            return
        size = 26
        x2 = self.width - 10
        y2 = self.height - 10
        x1 = x2 - size
        y1 = y2 - size
        pulse = 1 if self.resize.active else 0
        self.round_rect(x1 + 2, y1 + 3, x2 + 2, y2 + 3, 8, fill="#000000", outline="", stipple="gray25")
        self.round_rect(x1 - pulse, y1 - pulse, x2 + pulse, y2 + pulse, 8, fill="#ffffff", outline="#d9d9d9", width=1)
        self.canvas.create_line(
            x1 + 8,
            y1 + 18,
            x2 - 8,
            y2 - 8,
            fill="#202124",
            width=2,
            arrow=tk.BOTH,
            arrowshape=(6, 7, 3),
        )
        self.canvas.create_line(x1 + 8, y1 + 18, x1 + 8, y1 + 13, fill="#202124", width=2, capstyle=tk.ROUND)
        self.canvas.create_line(x1 + 8, y1 + 18, x1 + 13, y1 + 18, fill="#202124", width=2, capstyle=tk.ROUND)
        self.canvas.create_line(x2 - 8, y2 - 8, x2 - 8, y2 - 13, fill="#202124", width=2, capstyle=tk.ROUND)
        self.canvas.create_line(x2 - 8, y2 - 8, x2 - 13, y2 - 8, fill="#202124", width=2, capstyle=tk.ROUND)

    def round_rect(self, x1: int, y1: int, x2: int, y2: int, radius: int, **kwargs: object) -> None:
        points = [
            x1 + radius, y1, x2 - radius, y1, x2, y1, x2, y1 + radius,
            x2, y2 - radius, x2, y2, x2 - radius, y2, x1 + radius, y2,
            x1, y2, x1, y2 - radius, x1, y1 + radius, x1, y1,
        ]
        self.canvas.create_polygon(points, smooth=True, splinesteps=24, **kwargs)

    def hover_sway(self) -> int:
        return int(math.sin(self.frame / 5) * 6) if self.mode == "hover" else 0

    def look_shift(self) -> int:
        if self.mode != "hover":
            return 0
        return clamp((self.hover_x - PET_PIVOT_X) // 24, -3, 3)

    def is_active_arm_mode(self) -> bool:
        return self.mode in {"cheer", "hover"} or self.broadcast_active

    def draw_eye_pair(self, body_y: int, left_x: int, right_x: int, color: str, glow: str) -> None:
        blink = self.frame % 120 in range(0, 7)
        sleep = self.mode == "nap"
        look = self.look_shift()
        if sleep or blink:
            self.canvas.create_line(left_x, body_y - 5, left_x + 15, body_y - 5, fill=color, width=4, capstyle=tk.ROUND)
            self.canvas.create_line(right_x, body_y - 5, right_x + 15, body_y - 5, fill=color, width=4, capstyle=tk.ROUND)
            return

        self.canvas.create_oval(left_x + look, body_y - 14, left_x + 15 + look, body_y + 3, fill=color, outline="")
        self.canvas.create_oval(right_x + look, body_y - 14, right_x + 15 + look, body_y + 3, fill=color, outline="")
        self.canvas.create_oval(left_x + 5 + look, body_y - 10, left_x + 10 + look, body_y - 5, fill=glow, outline="")
        self.canvas.create_oval(right_x + 5 + look, body_y - 10, right_x + 10 + look, body_y - 5, fill=glow, outline="")

    def broadcast_is_speaking(self) -> bool:
        if not self.broadcast_active or self.broadcast_return_frame is not None:
            return False
        return self.frame >= self.broadcast_start_frame + BROADCAST_RUN_FRAMES

    def draw_pet_mouth(self, cx: int, cy: int, color: str, fill: str | None = None) -> None:
        if self.broadcast_is_speaking():
            open_size = 4 + int(abs(math.sin(self.frame / 2.2)) * 7)
            self.canvas.create_oval(
                cx - 9,
                cy - open_size // 2,
                cx + 9,
                cy + open_size,
                fill=fill or color,
                outline=color,
                width=2,
            )
            return

        self.canvas.create_arc(
            cx - 12,
            cy - 9,
            cx + 12,
            cy + 8,
            start=205,
            extent=130,
            style=tk.ARC,
            outline=color,
            width=3,
        )

    def draw_codex_pet(self, body_y: int) -> None:
        foot_shift = int(math.sin(self.frame / 5) * 6) if self.mode == "walk" else 0
        pulse = int(math.sin(self.frame / 11) * 3)
        glow = "#75f0ff" if self.mode in {"cheer", "held", "hover"} else "#61d7f2"
        sway = self.hover_sway()
        self.canvas.create_arc(52, body_y - 70 + pulse, 190, body_y + 78 - pulse, start=205, extent=265, style=tk.ARC, outline=glow, width=4)
        self.canvas.create_arc(65, body_y - 58, 177, body_y + 65, start=25, extent=125, style=tk.ARC, outline="#d8fff9", width=2)
        self.canvas.create_line(120, body_y - 57, 120, body_y - 78 + pulse, fill="#151922", width=5, capstyle=tk.ROUND)
        self.canvas.create_oval(110, body_y - 92 + pulse, 130, body_y - 72 + pulse, fill="#151922", outline="#f4f7f4", width=3)
        self.canvas.create_oval(116, body_y - 86 + pulse, 124, body_y - 78 + pulse, fill=glow, outline="")
        if self.mode == "cheer":
            self.canvas.create_line(62, body_y + 4, 33, body_y - 22, fill="#151922", width=6, capstyle=tk.ROUND)
            self.canvas.create_line(178, body_y + 4, 207, body_y - 24, fill="#151922", width=6, capstyle=tk.ROUND)
        elif self.mode == "hover":
            self.canvas.create_line(62, body_y + 5, 38 + sway, body_y - 11, fill="#151922", width=6, capstyle=tk.ROUND)
            self.canvas.create_line(178, body_y + 5, 202 - sway, body_y - 11, fill="#151922", width=6, capstyle=tk.ROUND)
            self.canvas.create_oval(30 + sway, body_y - 18, 38 + sway, body_y - 10, fill=glow, outline="")
            self.canvas.create_oval(202 - sway, body_y - 18, 210 - sway, body_y - 10, fill=glow, outline="")
        elif self.mode == "held":
            self.canvas.create_line(62, body_y + 6, 36, body_y + 20, fill="#151922", width=6, capstyle=tk.ROUND)
            self.canvas.create_line(178, body_y + 6, 204, body_y + 20, fill="#151922", width=6, capstyle=tk.ROUND)
        else:
            self.canvas.create_line(62, body_y + 9, 43, body_y + 36, fill="#151922", width=6, capstyle=tk.ROUND)
            self.canvas.create_line(178, body_y + 9, 197, body_y + 36, fill="#151922", width=6, capstyle=tk.ROUND)
        self.round_rect(49, body_y - 12, 78, body_y + 34, 15, fill="#202630", outline="#f4f7f4", width=3)
        self.round_rect(162, body_y - 12, 191, body_y + 34, 15, fill="#202630", outline="#f4f7f4", width=3)
        self.round_rect(68, body_y - 58, 172, body_y + 67, 42, fill="#151922", outline="#f4f7f4", width=4)
        self.round_rect(80, body_y - 38, 160, body_y + 24, 24, fill="#f4f7f4", outline="", width=0)
        self.round_rect(93, body_y + 33 + foot_shift, 116, body_y + 69 + foot_shift, 11, fill="#151922", outline="#f4f7f4", width=3)
        self.round_rect(124, body_y + 33 - foot_shift, 147, body_y + 69 - foot_shift, 11, fill="#151922", outline="#f4f7f4", width=3)
        self.canvas.create_oval(90, body_y - 48, 112, body_y - 26, fill="#2b323d", outline="")
        self.canvas.create_oval(128, body_y - 48, 150, body_y - 26, fill="#2b323d", outline="")
        self.draw_eye_pair(body_y, 96, 129, "#151922", glow)
        self.draw_pet_mouth(120, body_y + 12, "#151922")
        self.canvas.create_oval(116, body_y + 37, 124, body_y + 45, fill=glow, outline="")
        self.canvas.create_line(120, body_y + 45, 120, body_y + 55, fill=glow, width=2, capstyle=tk.ROUND)
        self.draw_sleep_marks(body_y, "#151922")

    def draw_assistant_pet(self, body_y: int) -> None:
        self.draw_humanoid(body_y, skin="#ffe3c7", outfit="#2a3140", accent="#69e8ff", hair="#20222b", label=None)

    def draw_avatar_pet(self, body_y: int) -> None:
        self.draw_humanoid(body_y, skin="#f5d2b8", outfit="#5567ff", accent="#91fff0", hair="#2b2139", label="01")

    def draw_mage_pet(self, body_y: int) -> None:
        self.draw_humanoid(body_y, skin="#ffe2c0", outfit="#6b4eff", accent="#ffd96d", hair="#463366", label="*")
        self.canvas.create_polygon(78, body_y - 62, 120, body_y - 106, 162, body_y - 62, fill="#6b4eff", outline="#151922", width=4)

    def draw_humanoid(self, body_y: int, skin: str, outfit: str, accent: str, hair: str, label: str | None) -> None:
        foot_shift = int(math.sin(self.frame / 5) * 5) if self.mode == "walk" else 0
        sway = self.hover_sway()
        self.canvas.create_oval(82, body_y - 80, 158, body_y - 15, fill=skin, outline="#151922", width=4)
        self.canvas.create_arc(78, body_y - 83, 162, body_y - 17, start=20, extent=150, style=tk.PIESLICE, fill=hair, outline=hair)
        self.draw_eye_pair(body_y - 42, 99, 126, "#151922", accent)
        self.draw_pet_mouth(120, body_y - 24, "#151922")
        self.round_rect(76, body_y - 17, 164, body_y + 60, 22, fill=outfit, outline="#151922", width=4)
        self.round_rect(93, body_y - 9, 147, body_y + 36, 12, fill="#f6f8ff", outline="#151922", width=3)
        if label:
            self.canvas.create_text(120, body_y + 13, text=label, font=("Segoe UI", 14, "bold"), fill=outfit)
        self.round_rect(91, body_y + 45 + foot_shift, 113, body_y + 75 + foot_shift, 10, fill="#151922", outline="#f7f7f0", width=3)
        self.round_rect(127, body_y + 45 - foot_shift, 149, body_y + 75 - foot_shift, 10, fill="#151922", outline="#f7f7f0", width=3)
        if self.is_active_arm_mode():
            self.canvas.create_line(78, body_y + 3, 45, body_y - 21 + sway, fill=outfit, width=7, capstyle=tk.ROUND)
            self.canvas.create_line(162, body_y + 3, 194, body_y - 12 - sway, fill=outfit, width=7, capstyle=tk.ROUND)
            self.canvas.create_oval(38, body_y - 28 + sway, 50, body_y - 16 + sway, fill=skin, outline="#151922", width=2)
            self.canvas.create_oval(188, body_y - 19 - sway, 200, body_y - 7 - sway, fill=skin, outline="#151922", width=2)
        else:
            self.canvas.create_line(78, body_y + 3, 56, body_y + 33, fill=outfit, width=7, capstyle=tk.ROUND)
            self.canvas.create_line(162, body_y + 3, 184, body_y + 33, fill=outfit, width=7, capstyle=tk.ROUND)
        self.draw_sleep_marks(body_y, "#151922")

    def draw_mochi_pet(self, body_y: int) -> None:
        foot_shift = int(math.sin(self.frame / 5) * 5) if self.mode == "walk" else 0
        glow = "#89ffe8"
        sway = self.hover_sway()
        self.canvas.create_arc(58, body_y - 58, 183, body_y + 76, start=210, extent=260, style=tk.ARC, outline=glow, width=3)
        self.canvas.create_oval(65, body_y - 58, 176, body_y + 66, fill="#fbfbf6", outline="#151922", width=4)
        self.canvas.create_oval(80, body_y + 35 + foot_shift, 109, body_y + 66 + foot_shift, fill="#fbfbf6", outline="#151922", width=3)
        self.canvas.create_oval(131, body_y + 35 - foot_shift, 160, body_y + 66 - foot_shift, fill="#fbfbf6", outline="#151922", width=3)
        if self.is_active_arm_mode():
            self.canvas.create_line(71, body_y + 2, 43, body_y - 16 + sway, fill="#151922", width=5, capstyle=tk.ROUND)
            self.canvas.create_line(169, body_y + 2, 197, body_y - 16 - sway, fill="#151922", width=5, capstyle=tk.ROUND)
        else:
            self.canvas.create_line(71, body_y + 2, 43, body_y + 28, fill="#151922", width=5, capstyle=tk.ROUND)
            self.canvas.create_line(169, body_y + 2, 197, body_y + 28, fill="#151922", width=5, capstyle=tk.ROUND)
        self.draw_eye_pair(body_y + 4, 92, 134, "#151922", glow)
        self.draw_pet_mouth(121, body_y + 19, "#151922")
        self.canvas.create_oval(77, body_y + 10, 96, body_y + 24, fill="#ffd8e2", outline="")
        self.canvas.create_oval(144, body_y + 10, 163, body_y + 24, fill="#ffd8e2", outline="")
        self.canvas.create_text(120, body_y - 42, text="+", font=("Segoe UI", 14, "bold"), fill=glow)
        self.draw_sleep_marks(body_y, "#151922")

    def draw_capsule_pet(self, body_y: int) -> None:
        foot_shift = int(math.sin(self.frame / 5) * 5) if self.mode == "walk" else 0
        sway = self.hover_sway()
        glow = "#ffdd6a"
        self.canvas.create_arc(62, body_y - 75, 178, body_y + 75, start=30, extent=130, style=tk.ARC, outline=glow, width=3)
        self.canvas.create_line(120, body_y - 55, 120, body_y - 80, fill="#151922", width=5, capstyle=tk.ROUND)
        self.canvas.create_oval(111, body_y - 91, 129, body_y - 73, fill=glow, outline="#151922", width=3)
        self.round_rect(70, body_y - 62, 170, body_y + 64, 34, fill="#f5f2e7", outline="#151922", width=4)
        self.round_rect(84, body_y - 34, 156, body_y + 20, 20, fill="#151922", outline="", width=0)
        self.round_rect(91, body_y + 36 + foot_shift, 114, body_y + 68 + foot_shift, 10, fill="#151922", outline="#f5f2e7", width=3)
        self.round_rect(126, body_y + 36 - foot_shift, 149, body_y + 68 - foot_shift, 10, fill="#151922", outline="#f5f2e7", width=3)
        if self.is_active_arm_mode():
            self.canvas.create_line(74, body_y - 2, 41, body_y - 25 + sway, fill="#151922", width=6, capstyle=tk.ROUND)
            self.canvas.create_line(166, body_y - 2, 199, body_y - 25 - sway, fill="#151922", width=6, capstyle=tk.ROUND)
        else:
            self.canvas.create_line(74, body_y - 2, 42, body_y + 16, fill="#151922", width=6, capstyle=tk.ROUND)
            self.canvas.create_line(166, body_y - 2, 198, body_y + 16, fill="#151922", width=6, capstyle=tk.ROUND)
        self.draw_eye_pair(body_y, 96, 129, glow, "#ffffff")
        self.draw_pet_mouth(120, body_y + 11, glow, glow)
        self.canvas.create_oval(102, body_y + 35, 111, body_y + 44, fill=glow, outline="")
        self.canvas.create_oval(129, body_y + 35, 138, body_y + 44, fill=glow, outline="")
        self.draw_sleep_marks(body_y, "#151922")

    def draw_orb_pet(self, body_y: int) -> None:
        foot_shift = int(math.sin(self.frame / 5) * 4) if self.mode == "walk" else 0
        pulse = int(math.sin(self.frame / 10) * 4)
        sway = self.hover_sway()
        glow = "#b9a6ff"
        self.canvas.create_oval(67 - pulse, body_y - 59 - pulse, 173 + pulse, body_y + 47 + pulse, fill="#efeaff", outline=glow, width=4)
        self.canvas.create_arc(42, body_y - 55, 198, body_y + 60, start=200, extent=310, style=tk.ARC, outline="#151922", width=4)
        self.canvas.create_arc(55, body_y - 45, 185, body_y + 51, start=25, extent=115, style=tk.ARC, outline="#ffffff", width=2)
        self.round_rect(73, body_y + 34 + foot_shift, 104, body_y + 65 + foot_shift, 14, fill="#151922", outline=glow, width=3)
        self.round_rect(136, body_y + 34 - foot_shift, 167, body_y + 65 - foot_shift, 14, fill="#151922", outline=glow, width=3)
        if self.is_active_arm_mode():
            self.canvas.create_line(73, body_y + 0, 39, body_y - 25 + sway, fill="#151922", width=6, capstyle=tk.ROUND)
            self.canvas.create_line(167, body_y + 0, 201, body_y - 25 - sway, fill="#151922", width=6, capstyle=tk.ROUND)
        else:
            self.canvas.create_line(73, body_y + 0, 45, body_y + 20, fill="#151922", width=6, capstyle=tk.ROUND)
            self.canvas.create_line(167, body_y + 0, 195, body_y + 20, fill="#151922", width=6, capstyle=tk.ROUND)
        self.draw_eye_pair(body_y, 97, 128, "#151922", glow)
        self.draw_pet_mouth(120, body_y + 18, "#151922")
        self.canvas.create_oval(113, body_y - 43, 127, body_y - 29, fill=glow, outline="")
        self.canvas.create_text(120, body_y - 36, text=".", font=("Segoe UI", 12, "bold"), fill="#ffffff")
        self.draw_sleep_marks(body_y, "#151922")

    def draw_sleep_marks(self, body_y: int, color: str) -> None:
        if self.mode != "nap":
            return
        offset = (self.frame // 12) % 18
        self.canvas.create_text(166 + offset, body_y - 45 - offset, text="Z", font=("Segoe UI", 13, "bold"), fill=color)
        self.canvas.create_text(184 + offset, body_y - 64 - offset, text="z", font=("Segoe UI", 10, "bold"), fill=color)

    def draw_context_action(self, body_y: int) -> None:
        if self.mode == "time_report":
            self.draw_clock_badge(210, body_y + 2)
        elif self.mode == "weather_sun":
            self.draw_sun(211, body_y - 23)
        elif self.mode == "weather_cloud":
            self.draw_cloud(208, body_y - 12)
        elif self.mode == "weather_rain":
            self.draw_cloud(206, body_y - 18)
            self.draw_rain(206, body_y + 9)
        elif self.mode == "weather_snow":
            self.draw_cloud(206, body_y - 18)
            self.draw_snow(207, body_y + 11)
        elif self.mode == "weather_storm":
            self.draw_cloud(206, body_y - 19)
            self.draw_lightning(212, body_y + 7)

        if self.broadcast_active:
            self.draw_broadcast_props(body_y)

    def draw_broadcast_props(self, body_y: int) -> None:
        if self.broadcast_is_running():
            self.draw_speed_lines(36, body_y + 10)

        horn_x = 192
        horn_y = body_y + 10 + int(math.sin(self.frame / 4) * 2)
        pulse = int(abs(math.sin(self.frame / 5)) * 5)
        self.canvas.create_rectangle(
            horn_x - 45,
            horn_y - 10,
            horn_x - 27,
            horn_y + 10,
            fill="#64d6f5",
            outline="#151922",
            width=3,
        )
        self.canvas.create_polygon(
            horn_x - 29,
            horn_y - 10,
            horn_x + 9,
            horn_y - 23,
            horn_x + 9,
            horn_y + 23,
            horn_x - 29,
            horn_y + 10,
            fill="#f7fbff",
            outline="#151922",
            width=3,
        )
        self.canvas.create_polygon(
            horn_x + 4,
            horn_y - 17,
            horn_x + 20,
            horn_y - 11,
            horn_x + 20,
            horn_y + 11,
            horn_x + 4,
            horn_y + 17,
            fill="#dcecff",
            outline="#151922",
            width=3,
        )
        self.canvas.create_line(
            horn_x - 37,
            horn_y + 9,
            horn_x - 27,
            horn_y + 28,
            fill="#151922",
            width=4,
            capstyle=tk.ROUND,
        )
        self.canvas.create_line(
            horn_x - 34,
            horn_y + 12,
            horn_x - 24,
            horn_y + 30,
            fill="#64d6f5",
            width=2,
            capstyle=tk.ROUND,
        )

        for radius in (18, 31, 44):
            self.canvas.create_arc(
                horn_x + radius - pulse,
                horn_y - radius // 2,
                horn_x + radius + 26 + pulse,
                horn_y + radius // 2,
                start=290,
                extent=140,
                outline="#64d6f5",
                width=3,
                style=tk.ARC,
            )

    def draw_speed_lines(self, x: int, y: int) -> None:
        offset = (self.frame * 4) % 34
        for index, length in enumerate((48, 34, 42, 28)):
            line_y = y - 42 + index * 22
            self.canvas.create_line(
                x - offset,
                line_y,
                x + length - offset,
                line_y,
                fill="#9ed8ff",
                width=3,
                capstyle=tk.ROUND,
            )

    def draw_clock_badge(self, cx: int, cy: int) -> None:
        angle = (self.frame % 60) / 60 * math.tau
        self.canvas.create_oval(cx - 22, cy - 22, cx + 22, cy + 22, fill="#f7fbff", outline="#151922", width=3)
        self.canvas.create_oval(cx - 2, cy - 2, cx + 2, cy + 2, fill="#151922", outline="")
        self.canvas.create_line(cx, cy, cx, cy - 13, fill="#151922", width=3, capstyle=tk.ROUND)
        self.canvas.create_line(cx, cy, cx + int(math.sin(angle) * 12), cy - int(math.cos(angle) * 12), fill="#61d7f2", width=3, capstyle=tk.ROUND)

    def draw_sun(self, cx: int, cy: int) -> None:
        pulse = int(math.sin(self.frame / 6) * 2)
        for i in range(8):
            angle = i * math.tau / 8
            self.canvas.create_line(
                cx + int(math.cos(angle) * 22),
                cy + int(math.sin(angle) * 22),
                cx + int(math.cos(angle) * 30),
                cy + int(math.sin(angle) * 30),
                fill="#ffcf4a",
                width=3,
                capstyle=tk.ROUND,
            )
        self.canvas.create_oval(cx - 16 - pulse, cy - 16 - pulse, cx + 16 + pulse, cy + 16 + pulse, fill="#ffd86b", outline="#151922", width=2)

    def draw_cloud(self, cx: int, cy: int) -> None:
        self.canvas.create_oval(cx - 30, cy - 3, cx - 8, cy + 19, fill="#e8f4ff", outline="#151922", width=2)
        self.canvas.create_oval(cx - 15, cy - 15, cx + 15, cy + 18, fill="#e8f4ff", outline="#151922", width=2)
        self.canvas.create_oval(cx + 4, cy - 4, cx + 31, cy + 19, fill="#e8f4ff", outline="#151922", width=2)
        self.canvas.create_rectangle(cx - 27, cy + 4, cx + 29, cy + 20, fill="#e8f4ff", outline="")
        self.canvas.create_line(cx - 27, cy + 20, cx + 29, cy + 20, fill="#151922", width=2)

    def draw_rain(self, cx: int, cy: int) -> None:
        offset = (self.frame // 4) % 10
        for dx in (-22, -7, 8, 23):
            self.canvas.create_line(cx + dx, cy + offset, cx + dx - 5, cy + 12 + offset, fill="#55b8ff", width=3, capstyle=tk.ROUND)

    def draw_snow(self, cx: int, cy: int) -> None:
        offset = (self.frame // 5) % 12
        for dx, base in ((-22, 0), (-6, 5), (12, 1), (27, 7)):
            x = cx + dx
            y = cy + ((offset + base) % 18)
            self.canvas.create_text(x, y, text="*", font=("Segoe UI", 12, "bold"), fill="#8adfff")

    def draw_lightning(self, cx: int, cy: int) -> None:
        self.canvas.create_polygon(cx - 6, cy - 6, cx + 7, cy - 6, cx, cy + 9, cx + 11, cy + 9, cx - 5, cy + 31, cx, cy + 14, cx - 11, cy + 14, fill="#ffd84d", outline="#151922")

    def draw_bubble(self) -> None:
        message = self.message.strip()
        if not message:
            return

        logical_width = BROADCAST_WIDTH if self.broadcast_active else NORMAL_WIDTH
        max_text_width = clamp(logical_width - 56, 88, 260)
        message_lines = message.splitlines() or [message]
        line_widths = [self.bubble_font.measure(line) for line in message_lines]
        text_width = max(line_widths) if line_widths else 0
        bubble_width = clamp(text_width + 30, 58, max_text_width + 30)
        line_count = sum(max(1, math.ceil(width / max_text_width)) for width in line_widths) or 1
        bubble_height = 30 + (line_count - 1) * 16
        pet_center_x = int(PET_PIVOT_X if not self.broadcast_active else self.width // 2 - 28)
        x1 = clamp(pet_center_x - bubble_width // 2, 8, logical_width - bubble_width - 8)
        x2 = x1 + bubble_width
        y1 = 6 if not self.broadcast_active else 22
        y2 = y1 + bubble_height
        tail_x = clamp(pet_center_x, x1 + 24, x2 - 24)
        tail_half = 8
        tail_tip_y = y2 + 10

        self.round_rect(x1 + 2, y1 + 3, x2 + 2, y2 + 3, 15, fill="#000000", outline="", stipple="gray25")
        self.canvas.create_polygon(
            tail_x - tail_half + 2,
            y2 + 1,
            tail_x + tail_half + 2,
            y2 + 1,
            tail_x + 2,
            tail_tip_y + 3,
            fill="#000000",
            outline="",
            stipple="gray25",
        )
        self.round_rect(x1, y1, x2, y2, 15, fill="#ffffff", outline="#dedede", width=1)
        self.canvas.create_polygon(
            tail_x - tail_half,
            y2 - 1,
            tail_x + tail_half,
            y2 - 1,
            tail_x,
            tail_tip_y,
            fill="#ffffff",
            outline="#dedede",
        )
        self.canvas.create_line(tail_x - tail_half + 1, y2 - 1, tail_x + tail_half - 1, y2 - 1, fill="#ffffff", width=2)
        single_line = len(message_lines) == 1 and line_widths and line_widths[0] <= max_text_width
        self.canvas.create_text(
            (x1 + x2) // 2 if single_line else x1 + 15,
            (y1 + y2) // 2,
            text=message,
            width=max_text_width,
            anchor=tk.CENTER if single_line else tk.W,
            justify=tk.CENTER if single_line else tk.LEFT,
            fill="#1f2328",
            font=self.bubble_font,
        )

    def run(self) -> None:
        self.root.mainloop()


def run_app() -> None:
    mutex = claim_single_instance()
    if mutex is None:
        return
    try:
        DesktopPet().run()
    finally:
        release_single_instance(mutex)


if __name__ == "__main__":
    run_app()
